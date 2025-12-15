"""
Main script to compare the Fallout Simulation against HYSPLIT.

This script orchestrates the following:
1. Determines available data dates for both models (handling GRIB/ARL differences).
2. Downloads necessary meteorological data (NOAA ARL and GFS GRIB2).
3. Executes the local Fallout Simulation.
4. Executes HYSPLIT in Trajectory mode.
5. Compares the results quantitatively (Endpoint Error) and visually.
"""

import os
import logging
import re
import traceback
import glob
import argparse
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple

from src.simulation import FalloutSimulation
from src.hysplit_runner import HysplitRunner
from src.hysplit_comparison import plot_comparison, haversine
from src.wind_downloader import download_gfs
from src.config import DT

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def _latest_gfs_date_str(gfs_dir: str) -> Optional[str]:
    if not os.path.isdir(gfs_dir):
        return None
    dates = []
    for fname in os.listdir(gfs_dir):
        m = re.match(r"gfs_(\d{8})_\d{2}_\d{3}\.grib2$", fname)
        if m:
            dates.append(m.group(1))
    return max(dates) if dates else None


def determine_dates(working_dir: str) -> Tuple[datetime, str]:
    """
    Determine the best available dates for HYSPLIT (ARL) and Local (GRIB) models.

    NOMADS (GFS) provides recent high-res data, while NOAA ARL archives usually
    lag behind. This function enables 'Date Decoupling' to verification purposes
    when matching data is unavailable.

    Args:
        working_dir (str): Project working directory.

    Returns:
        Tuple[datetime, str]: (hysplit_date, grib_date_str)
    """
    dt_yesterday = datetime.now() - timedelta(days=1)

    gfs_dir = os.path.join(working_dir, "gfs_data")
    grib_date_str = _latest_gfs_date_str(gfs_dir)
    if grib_date_str is None:
        grib_date_str = dt_yesterday.strftime("%Y%m%d")

    logger.info(f"Target met date: {grib_date_str} (GFS GRIB2 + ARL/HYSPLIT)")
    hysplit_date = datetime.strptime(grib_date_str, "%Y%m%d")

    return hysplit_date, grib_date_str


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Use cached ARL/GFS data only (do not make network requests).",
    )
    parser.add_argument(
        "--hysplit-n",
        type=int,
        default=50,
        help="Number of HYSPLIT trajectories to run (sampled from initial particle cloud).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=0,
        help="Random seed used when sampling particles for HYSPLIT starts.",
    )
    args = parser.parse_args()

    # 1. Configuration
    hysplit_root = r"C:\hysplit\HYSPLIT"
    working_dir = os.path.dirname(os.path.abspath(__file__))

    # Initialise Runner
    logger.info("Initialising HYSPLIT Runner...")
    runner = HysplitRunner(hysplit_root, working_dir)

    # 2. Date Selection
    hysplit_date, grib_date_str = determine_dates(working_dir)

    # 3. Weather Data Acquisition

    # A. Download ARL for HYSPLIT
    logger.info("Step 1a: Downloading ARL data for HYSPLIT...")
    arl_file = None
    if args.no_download:
        hysplit_data_dir = os.path.join(working_dir, "hysplit_data")
        if os.path.isdir(hysplit_data_dir):
            candidates = [
                os.path.join(hysplit_data_dir, f)
                for f in os.listdir(hysplit_data_dir)
                if os.path.isfile(os.path.join(hysplit_data_dir, f))
            ]
            candidates.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            arl_file = candidates[0] if candidates else None
        if not arl_file:
            raise FileNotFoundError(
                "--no-download specified but no cached ARL files were found in 'hysplit_data'."
            )
        logger.info(f"Using cached ARL file: {arl_file}")
    else:
        arl_file = runner.download_arl_data(hysplit_date.strftime("%Y%m%d"))

    if not arl_file:
        logger.warning("ARL download returned None, checking cache...")

    # B. Download GRIB2 for FalloutSimulation
    logger.info("Step 1b: Downloading GFS GRIB2 data for local simulation...")
    try:
        gfs_dir = os.path.join(working_dir, "gfs_data")
        existing = glob.glob(os.path.join(gfs_dir, f"gfs_{grib_date_str}_*.grib2"))
        if existing:
            logger.info(
                f"GRIB2 data already present for {grib_date_str} ({len(existing)} files)"
            )
        else:
            if args.no_download:
                raise FileNotFoundError(
                    f"--no-download specified but no cached GRIB2 files found for date {grib_date_str}."
                )
            grib_dir = download_gfs(target_date=grib_date_str)
            logger.info(f"GRIB2 data ready in: {grib_dir}")
    except Exception as e:
        logger.warning(f"Failed to download GFS GRIB2 data: {e}")

    # 4. Simulation Parameters
    origin_lat = 51.5  # London approx
    origin_lon = -0.1
    yield_kt = 10.0
    duration_hours = 12

    # 5. Run Local Fallout Model
    logger.info("Running Fallout Simulator...")
    logger.info(f"  Yield: {yield_kt} kt")
    logger.info(f"  Centre: ({origin_lat}, {origin_lon})")

    sim_steps = int(duration_hours * 3600 / DT)

    sim = FalloutSimulation(
        yield_kt=yield_kt,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        use_real_wind=True,
        gfs_date=grib_date_str,
    )

    logger.info(f"  Running {sim_steps} steps (dt={DT}s)")
    sim.run(max_steps=sim_steps)

    # 6. Run HYSPLIT (Trajectory Mode)
    logger.info("Running HYSPLIT (Trajectory Mode)...")

    hysplit_data = None
    try:
        # Align run start time
        hysplit_start_time = hysplit_date.replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        # Build multi-start list from initial particle cloud.
        # Snapshot 0 has the initialised cloud state (t=0) from FalloutSimulation.run.
        snap0 = sim.particle_snapshots[0] if sim.particle_snapshots else None
        if snap0 is None:
            raise RuntimeError(
                "No particle snapshots available to seed HYSPLIT trajectories."
            )
        active0 = snap0["active"]
        lats0 = snap0["lats"][active0]
        lons0 = snap0["lons"][active0]
        alts0 = snap0["alts"][active0]

        if len(lats0) == 0:
            raise RuntimeError(
                "No active particles in initial snapshot to seed HYSPLIT."
            )

        n_hys = int(min(args.hysplit_n, len(lats0)))
        rng = np.random.default_rng(args.seed)
        idx = rng.choice(len(lats0), size=n_hys, replace=False)
        start_locations = []
        for i in idx:
            lat = float(lats0[i])
            lon = float(lons0[i])
            alt = float(alts0[i])

            # HYSPLIT expects lon in [-180, 180]
            lon = ((lon + 180.0) % 360.0) - 180.0
            # Guardrails (avoid invalid start points causing hyts_std exit 900)
            lat = float(np.clip(lat, -89.999, 89.999))
            alt = float(np.clip(alt, 1.0, 19999.0))

            start_locations.append((lat, lon, alt))

        logger.info(
            "HYSPLIT multi-start sample (first 5): "
            + ", ".join(
                [
                    f"({lat:.4f},{lon:.4f},{alt:.1f})"
                    for lat, lon, alt in start_locations[:5]
                ]
            )
        )

        tdump_file = runner.run_trajectories(
            start_locations=start_locations,
            start_time=hysplit_start_time,
            duration_hours=duration_hours,
            meteo_file=arl_file,
            run_name=f"traj_multi_{hysplit_start_time.strftime('%Y%m%d_%H')}_{n_hys}",
        )
        logger.info(f"  HYSPLIT output generated: {tdump_file}")

        hysplit_data = runner.parse_tdump(tdump_file)

        if hysplit_data.empty:
            logger.warning("HYSPLIT produced empty output.")
        else:
            logger.info(
                f"  HYSPLIT points parsed: {len(hysplit_data)} (trajectories={hysplit_data['traj'].nunique()})"
            )

    except Exception as e:
        logger.error(f"HYSPLIT run failed: {e}")
        logger.error(traceback.format_exc())
        return

    # 7. Quantitative Comparison (Trajectory)
    if hysplit_data is not None and not hysplit_data.empty:
        logger.info("Generating Metrics (Trajectory Centroid)...")

        # Plot Visual Comparison (will plot all HYSPLIT points)
        plot_comparison(sim.particle_snapshots, hysplit_data, (origin_lat, origin_lon))

        # Calculate RMSE / Endpoint Error
        sim_centroids = []
        for snap in sim.particle_snapshots:
            active_mask = snap.get("active", None)
            if active_mask is not None and np.any(active_mask):
                lats = snap["lats"][active_mask]
                lons = snap["lons"][active_mask]
            else:
                lats = snap["lats"]
                lons = snap["lons"]
            if len(lats) > 0:
                sim_centroids.append(
                    {
                        "time": snap["time"],  # seconds from start
                        "lat": np.mean(lats),
                        "lon": np.mean(lons),
                    }
                )

        if sim_centroids:
            final_sim = sim_centroids[-1]

            # HYSPLIT per-trajectory final endpoints
            hys_final = (
                hysplit_data.sort_values(["traj", "age"])
                .groupby("traj")
                .tail(1)
                .reset_index(drop=True)
            )
            # Mean endpoint error across all HYSPLIT trajectories vs local model centroid
            dists = np.array(
                [
                    haversine(final_sim["lat"], final_sim["lon"], r["lat"], r["lon"])
                    for _, r in hys_final.iterrows()
                ]
            )
            dist_centroid = float(
                haversine(
                    final_sim["lat"],
                    final_sim["lon"],
                    float(hys_final["lat"].mean()),
                    float(hys_final["lon"].mean()),
                )
            )

            print("\n" + "=" * 40)
            print("COMPARISON RESULTS (Trajectory Centroid)")
            print("=" * 40)
            print(f"HYSPLIT trajectories: {len(hys_final)}")
            print(
                f"Final centroid error (Sim centroid vs HYS mean endpoint): {dist_centroid:.2f} km"
            )
            print(
                f"Final per-trajectory error vs Sim centroid: mean={float(np.mean(dists)):.2f} km, median={float(np.median(dists)):.2f} km"
            )
            print("-" * 40)

    else:
        logger.warning("Skipping comparison due to missing HYSPLIT data.")


if __name__ == "__main__":
    main()
