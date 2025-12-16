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
import csv
import io
import json
import math
from contextlib import redirect_stdout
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


def _circular_mean_deg(angles_deg: np.ndarray) -> float:
    angles = np.deg2rad(np.asarray(angles_deg, dtype=float))
    s = float(np.mean(np.sin(angles)))
    c = float(np.mean(np.cos(angles)))
    if s == 0.0 and c == 0.0:
        return float(np.mean(angles_deg))
    return float(np.rad2deg(math.atan2(s, c)))


def _extract_final_metrics(sim: FalloutSimulation) -> dict:
    final_snap = sim.particle_snapshots[-1]
    active = final_snap.get("active", None)
    lats = final_snap["lats"]
    lons = final_snap["lons"]

    n_total = int(len(lats))
    if active is not None:
        n_active = int(np.sum(active))
        if n_active > 0:
            lats_active = lats[active]
            lons_active = lons[active]
        else:
            # Fallback for centroid/spread: use all particles if none remain active.
            lats_active = lats
            lons_active = lons
    else:
        lats_active = lats
        lons_active = lons
        n_active = n_total

    centroid_lat = (
        float(np.mean(lats_active)) if len(lats_active) else float(np.mean(lats))
    )
    centroid_lon = (
        _circular_mean_deg(lons_active)
        if len(lons_active)
        else _circular_mean_deg(lons)
    )

    rms_radius_km = float("nan")
    try:
        d = haversine(centroid_lat, centroid_lon, lats_active, lons_active)
        rms_radius_km = float(np.sqrt(np.mean(np.asarray(d, dtype=float) ** 2)))
    except Exception:
        pass

    deposited_fraction = (
        float(1.0 - (n_active / n_total)) if n_total > 0 else float("nan")
    )
    return {
        "centroid_lat": centroid_lat,
        "centroid_lon": centroid_lon,
        "rms_radius_km": rms_radius_km,
        "deposited_fraction": deposited_fraction,
        "n_particles_total": n_total,
        "n_particles_active_end": n_active,
    }


def _summarize(values: np.ndarray) -> dict:
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if v.size == 0:
        return {
            "mean": float("nan"),
            "std": float("nan"),
            "ci_lower": float("nan"),
            "ci_upper": float("nan"),
        }
    return {
        "mean": float(np.mean(v)),
        "std": float(np.std(v, ddof=1)) if v.size > 1 else 0.0,
        "ci_lower": float(np.percentile(v, 2.5)),
        "ci_upper": float(np.percentile(v, 97.5)),
    }


def run_ensemble(
    *,
    n_runs: int,
    base_seed: int,
    yield_kt: float,
    origin_lat: float,
    origin_lon: float,
    duration_hours: int,
    gfs_date: str,
    num_particles: int,
    silent: bool = True,
) -> tuple[list[dict], dict]:
    sim_steps = int(duration_hours * 3600 / DT)
    per_run: list[dict] = []

    for i in range(int(n_runs)):
        seed = int(base_seed + i)
        np.random.seed(seed)

        sim = FalloutSimulation(
            yield_kt=yield_kt,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            num_particles=num_particles,
            use_real_wind=True,
            gfs_date=gfs_date,
        )

        if silent:
            with redirect_stdout(io.StringIO()):
                sim.run(max_steps=sim_steps)

        else:
            sim.run(max_steps=sim_steps)

        metrics = _extract_final_metrics(sim)
        metrics.update({"run": i, "seed": seed})
        per_run.append(metrics)

    cent_lat = np.array([r["centroid_lat"] for r in per_run], dtype=float)
    cent_lon = np.array([r["centroid_lon"] for r in per_run], dtype=float)
    rms = np.array([r["rms_radius_km"] for r in per_run], dtype=float)
    dep = np.array([r["deposited_fraction"] for r in per_run], dtype=float)

    mean_lat = float(np.mean(cent_lat))
    mean_lon = _circular_mean_deg(cent_lon)

    centroid_disp_km = np.array(
        [
            haversine(mean_lat, mean_lon, float(lat), float(lon))
            for lat, lon in zip(cent_lat, cent_lon)
        ],
        dtype=float,
    )

    summary = {
        "n_runs": int(n_runs),
        "base_seed": int(base_seed),
        "centroid_lat": _summarize(cent_lat),
        "centroid_lon": _summarize(cent_lon),
        "centroid_dispersion_km": _summarize(centroid_disp_km),
        "rms_radius_km": _summarize(rms),
        "deposited_fraction": _summarize(dep),
        "centroid_mean": {"lat": mean_lat, "lon": mean_lon},
    }

    return per_run, summary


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
        "--ensemble-n",
        type=int,
        default=0,
        help="If >0, run N independent user-model simulations (different seeds) to estimate stochastic uncertainty.",
    )
    parser.add_argument(
        "--ensemble-base-seed",
        type=int,
        default=0,
        help="Base seed for ensemble runs (run i uses seed=base_seed+i).",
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
    num_particles = 1000

    # 5. Run Local Fallout Model
    logger.info("Running Fallout Simulator...")
    logger.info(f"  Yield: {yield_kt} kt")
    logger.info(f"  Centre: ({origin_lat}, {origin_lon})")

    sim_steps = int(duration_hours * 3600 / DT)

    sim = FalloutSimulation(
        yield_kt=yield_kt,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        num_particles=num_particles,
        use_real_wind=True,
        gfs_date=grib_date_str,
    )

    logger.info(f"  Running {sim_steps} steps (dt={DT}s)")
    sim.run(max_steps=sim_steps)

    ensemble_summary = None
    if int(args.ensemble_n) > 0:
        logger.info(
            f"Running ensemble uncertainty test: n={int(args.ensemble_n)} (base_seed={int(args.ensemble_base_seed)})"
        )
        per_run, ensemble_summary = run_ensemble(
            n_runs=int(args.ensemble_n),
            base_seed=int(args.ensemble_base_seed),
            yield_kt=yield_kt,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            duration_hours=duration_hours,
            gfs_date=grib_date_str,
            num_particles=num_particles,
            silent=True,
        )

        out_dir = os.path.join(working_dir, "ensemble_output")
        os.makedirs(out_dir, exist_ok=True)
        run_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = os.path.join(
            out_dir, f"ensemble_{run_tag}_n{int(args.ensemble_n)}.csv"
        )
        json_path = os.path.join(
            out_dir, f"ensemble_{run_tag}_n{int(args.ensemble_n)}.json"
        )

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=[
                    "run",
                    "seed",
                    "centroid_lat",
                    "centroid_lon",
                    "rms_radius_km",
                    "deposited_fraction",
                    "n_particles_total",
                    "n_particles_active_end",
                ],
            )
            writer.writeheader()
            writer.writerows(per_run)

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "context": {
                        "yield_kt": yield_kt,
                        "origin_lat": origin_lat,
                        "origin_lon": origin_lon,
                        "duration_hours": duration_hours,
                        "gfs_date": grib_date_str,
                        "num_particles": num_particles,
                    },
                    "summary": ensemble_summary,
                },
                f,
                indent=2,
            )

        logger.info(f"Ensemble outputs saved: {csv_path}")
        logger.info(f"Ensemble summary saved: {json_path}")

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
        active_indices0 = np.where(active0)[0]
        if len(active_indices0) == 0:
            raise RuntimeError(
                "No active particles in initial snapshot to seed HYSPLIT."
            )

        n_hys = int(min(args.hysplit_n, len(active_indices0)))
        rng = np.random.default_rng(args.seed)
        idx = rng.choice(len(active_indices0), size=n_hys, replace=False)
        sampled_particle_indices = [int(active_indices0[i]) for i in idx]
        start_locations = []
        for pidx in sampled_particle_indices:
            lat = float(snap0["lats"][pidx])
            lon = float(snap0["lons"][pidx])
            alt = float(snap0["alts"][pidx])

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

        # Calculate metrics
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

            final_snap = sim.particle_snapshots[-1]
            active_end = final_snap.get("active", None)
            n_particles_total = int(len(final_snap["lats"]))
            n_particles_active_end = (
                int(np.sum(active_end)) if active_end is not None else n_particles_total
            )

            # --- HYSPLIT per-trajectory final endpoints ---
            hys_final = (
                hysplit_data.sort_values(["traj", "age"])
                .groupby("traj")
                .tail(1)
                .sort_values("traj")
                .reset_index(drop=True)
            )

            # --- Metric 1 (already implemented previously): centroid endpoint error ---
            # Distance between simulation final centroid and mean of HYSPLIT endpoints.
            hys_end_centroid_lat = float(hys_final["lat"].mean())
            hys_end_centroid_lon = float(hys_final["lon"].mean())
            dist_centroid = float(
                haversine(
                    final_sim["lat"],
                    final_sim["lon"],
                    hys_end_centroid_lat,
                    hys_end_centroid_lon,
                )
            )

            # --- Metric 2: per-trajectory endpoint error vs sim centroid (distribution) ---
            dists_vs_sim_centroid = np.array(
                [
                    haversine(final_sim["lat"], final_sim["lon"], r["lat"], r["lon"])
                    for _, r in hys_final.iterrows()
                ]
            )

            # --- Metric 3: matched endpoint error (particle i vs trajectory i) ---
            # This is the most apples-to-apples, since HYSPLIT start locations were sampled
            # from these exact particles at t=0.
            matched_all_mean = np.nan
            matched_all_median = np.nan
            matched_all_count = 0
            matched_active_mean = np.nan
            matched_active_median = np.nan
            matched_active_count = 0
            try:
                sim_lats_end = final_snap["lats"]
                sim_lons_end = final_snap["lons"]
                active_mask_end = active_end

                # Ensure trajectories are 1..n and aligned with sampled_particle_indices order
                max_traj = int(hys_final["traj"].max())
                expected = len(sampled_particle_indices)
                if max_traj == expected and len(hys_final) == expected:
                    matched_all = []
                    matched_active = []
                    for t in range(1, expected + 1):
                        particle_idx = sampled_particle_indices[t - 1]
                        h = hys_final.iloc[t - 1]
                        d_km = haversine(
                            float(sim_lats_end[particle_idx]),
                            float(sim_lons_end[particle_idx]),
                            float(h["lat"]),
                            float(h["lon"]),
                        )
                        matched_all.append(d_km)
                        if active_mask_end is None or bool(
                            active_mask_end[particle_idx]
                        ):
                            matched_active.append(d_km)

                    if matched_all:
                        matched_all = np.array(matched_all, dtype=float)
                        matched_all_count = int(len(matched_all))
                        matched_all_mean = float(np.mean(matched_all))
                        matched_all_median = float(np.median(matched_all))

                    if matched_active:
                        matched_active = np.array(matched_active, dtype=float)
                        matched_active_count = int(len(matched_active))
                        matched_active_mean = float(np.mean(matched_active))
                        matched_active_median = float(np.median(matched_active))
            except Exception:
                pass

            # --- Metric 4: plume spread (RMS radius about each model's endpoint centroid) ---
            # RMS radius is a compact measure of dispersion/spread.
            sim_rms_radius = np.nan
            hys_rms_radius = np.nan
            try:
                final_snap = sim.particle_snapshots[-1]
                sim_lats = final_snap["lats"]
                sim_lons = final_snap["lons"]
                active_mask_end = final_snap.get("active", None)
                if active_mask_end is not None and np.any(active_mask_end):
                    sim_lats = sim_lats[active_mask_end]
                    sim_lons = sim_lons[active_mask_end]

                if len(sim_lats) > 0:
                    sim_d = haversine(
                        final_sim["lat"], final_sim["lon"], sim_lats, sim_lons
                    )
                    sim_rms_radius = float(np.sqrt(np.mean(np.asarray(sim_d) ** 2)))

                hys_d = haversine(
                    hys_end_centroid_lat,
                    hys_end_centroid_lon,
                    hys_final["lat"].to_numpy(),
                    hys_final["lon"].to_numpy(),
                )
                hys_rms_radius = float(np.sqrt(np.mean(np.asarray(hys_d) ** 2)))
            except Exception:
                pass

            # --- Metric 5: centroid-track RMSE over time ---
            # Compare simulation centroid vs mean HYSPLIT position over trajectories at each age.
            track_rmse = np.nan
            track_max = np.nan
            track_n = 0
            try:
                sim_times = np.array([c["time"] for c in sim_centroids], dtype=float)
                sim_lat_track = np.array([c["lat"] for c in sim_centroids], dtype=float)
                sim_lon_track = np.array([c["lon"] for c in sim_centroids], dtype=float)

                hys_mean_by_age = (
                    hysplit_data.groupby("age")[["lat", "lon"]]
                    .mean()
                    .reset_index()
                    .sort_values("age")
                )
                hys_times = hys_mean_by_age["age"].to_numpy(dtype=float) * 3600.0
                hys_lat_track = hys_mean_by_age["lat"].to_numpy(dtype=float)
                hys_lon_track = hys_mean_by_age["lon"].to_numpy(dtype=float)

                # Match each HYSPLIT time to nearest sim time
                d_track = []
                for ht, hlat, hlon in zip(hys_times, hys_lat_track, hys_lon_track):
                    j = int(np.argmin(np.abs(sim_times - ht)))
                    d_track.append(
                        haversine(sim_lat_track[j], sim_lon_track[j], hlat, hlon)
                    )

                if d_track:
                    d_track = np.array(d_track, dtype=float)
                    track_n = int(len(d_track))
                    track_rmse = float(np.sqrt(np.mean(d_track**2)))
                    track_max = float(np.max(d_track))
            except Exception:
                pass

            print("\n" + "=" * 40)
            print("COMPARISON SCORECARD (User model vs HYSPLIT trajectories)")
            print("=" * 40)
            print(f"Run duration: {duration_hours} h")
            print(
                f"User model particles: total={n_particles_total}, active_end={n_particles_active_end}"
            )
            print(f"HYSPLIT trajectories (sampled): n={len(hys_final)}")

            print("\nTEST A: Final centroid location agreement")
            print(
                f"  Metric: distance(Sim final centroid, HYS endpoint centroid) = {dist_centroid:.2f} km"
            )

            print("\nTEST B: Endpoint distribution vs Sim centroid")
            print(
                "  Metric: for each HYS endpoint, distance to Sim final centroid\n"
                + f"  Result: mean={float(np.mean(dists_vs_sim_centroid)):.2f} km, median={float(np.median(dists_vs_sim_centroid)):.2f} km"
            )

            print("\nTEST C: Matched endpoint error (particle-to-trajectory)")
            if matched_all_count > 0:
                print(
                    f"  All sampled (includes deposited): mean={matched_all_mean:.2f} km, median={matched_all_median:.2f} km (n={matched_all_count})"
                )
            else:
                print("  All sampled: n/a")
            if matched_active_count > 0:
                print(
                    f"  Active-only subset: mean={matched_active_mean:.2f} km, median={matched_active_median:.2f} km (n={matched_active_count})"
                )
            else:
                print("  Active-only subset: n/a")

            print("\nTEST D: Endpoint spread (dispersion magnitude)")
            if not np.isnan(sim_rms_radius) and not np.isnan(hys_rms_radius):
                print(
                    f"  Metric: RMS radius about each model endpoint centroid\n  Result: Sim={sim_rms_radius:.2f} km, HYS={hys_rms_radius:.2f} km"
                )
            else:
                print("  n/a")

            print("\nTEST E: Centroid track agreement over time")
            if track_n > 0:
                print(
                    f"  Metric: RMSE of centroid distance over time (HYS mean by age, nearest Sim time)\n  Result: RMSE={track_rmse:.2f} km, max={track_max:.2f} km (n={track_n})"
                )
            else:
                print("  n/a")

            print("\nTEST F: User-model stochastic uncertainty (ensemble)")
            if ensemble_summary is not None:
                cd = ensemble_summary.get("centroid_dispersion_km", {})
                rr = ensemble_summary.get("rms_radius_km", {})
                df = ensemble_summary.get("deposited_fraction", {})
                print(
                    f"  Runs: n={int(ensemble_summary.get('n_runs', 0))} (base_seed={int(ensemble_summary.get('base_seed', 0))})"
                )
                print(
                    "  Centroid dispersion about ensemble mean (km): "
                    + f"mean={float(cd.get('mean', float('nan'))):.2f}, std={float(cd.get('std', float('nan'))):.2f}, "
                    + f"95% CI=[{float(cd.get('ci_lower', float('nan'))):.2f}, {float(cd.get('ci_upper', float('nan'))):.2f}]"
                )
                print(
                    "  RMS radius (km): "
                    + f"mean={float(rr.get('mean', float('nan'))):.2f}, std={float(rr.get('std', float('nan'))):.2f}, "
                    + f"95% CI=[{float(rr.get('ci_lower', float('nan'))):.2f}, {float(rr.get('ci_upper', float('nan'))):.2f}]"
                )
                print(
                    "  Deposited fraction: "
                    + f"mean={float(df.get('mean', float('nan'))):.3f}, std={float(df.get('std', float('nan'))):.3f}, "
                    + f"95% CI=[{float(df.get('ci_lower', float('nan'))):.3f}, {float(df.get('ci_upper', float('nan'))):.3f}]"
                )
                try:
                    ens_mean = ensemble_summary.get("centroid_mean", {})
                    ens_lat = float(ens_mean.get("lat"))
                    ens_lon = float(ens_mean.get("lon"))
                    hys_vs_ens_km = float(
                        haversine(
                            ens_lat, ens_lon, hys_end_centroid_lat, hys_end_centroid_lon
                        )
                    )
                    ci_upper = float(cd.get("ci_upper", float("nan")))
                    print(
                        "  Context vs HYSPLIT: distance(HYS endpoint centroid, ensemble mean centroid) = "
                        + f"{hys_vs_ens_km:.2f} km"
                    )
                    if np.isfinite(ci_upper):
                        within = hys_vs_ens_km <= ci_upper
                        print(
                            "  Within ensemble 95% centroid-dispersion CI? "
                            + ("yes" if within else "no")
                        )
                except Exception:
                    pass
            else:
                print("  Not run (use --ensemble-n > 0)")
            print("-" * 40)

    else:
        logger.warning("Skipping comparison due to missing HYSPLIT data.")


if __name__ == "__main__":
    main()
