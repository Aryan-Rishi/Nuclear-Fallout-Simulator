import os
import logging
from datetime import datetime, timedelta
import numpy as np
from src.simulation import FalloutSimulation
from src.hysplit_runner import HysplitRunner
from src.hysplit_comparison import plot_comparison, calculate_rmse

# Setup logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def main():
    # 1. Configuration
    # HYSPLIT root (User confirmed location)
    hysplit_root = os.path.expanduser("~/hysplit")
    working_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Initialize Runner
    logger.info("Initializing HYSPLIT Runner...")
    runner = HysplitRunner(hysplit_root, working_dir)
    
    # Defaults
    # Use yesterday for data availability
    dt_yesterday = datetime.now() - timedelta(days=1)
    
    # Set start_time to midnight yesterday (cycle 00)
    start_time = dt_yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
    
    date_str = dt_yesterday.strftime("%Y%m%d")

    # 3. GFS Data Strategy: Direct ARL Download
    # User requested to download pre-converted ARL data directly.
    
    from src.wind_downloader_arl import download_arl_data
    
    logger.info("Step 1: Downloading ARL data for HYSPLIT...")
    
    # Try downloading for the calculated date/cycle
    # Note: date_str is YYYYMMDD. 
    # If the date is "yesterday", GFS forecast files (gfsf) might still be available if <24h.
    # But files rotate.
    # Let's try downloading.
    
    arl_file = download_arl_data(target_date=date_str, cycle='00')
    
    if not arl_file or not os.path.exists(arl_file):
        logger.error("Failed to download ARL data.")
        logger.info("Tip: HYSPLIT forecast files on NOAA server are ephemeral (last 48h).")
        return



    # 4. Simulation Parameters
    origin_lat = 51.5  # London approx
    origin_lon = -0.1
    yield_kt = 10.0
    duration_hours = 12

    # 5. Run Local Fallout Model
    logger.info("Running Fallout Simulator...")
    logger.info(f"  Yield: {yield_kt} kt")
    logger.info(f"  Origin: ({origin_lat}, {origin_lon})")
    logger.info(f"  Duration: {duration_hours} hours")
    logger.info(f"  GFS date: {date_str}")

    sim = FalloutSimulation(
        yield_kt=yield_kt,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        use_real_wind=True,
        gfs_date=date_str,  # Use same date as GRIB2 files
    )

    # Calculate simulation steps using DT from config
    from src.config import DT

    sim_steps = int(duration_hours * 3600 / DT)
    logger.info(f"  Running {sim_steps} steps (dt={DT}s)")

    sim.run(max_steps=sim_steps)

    # 6. Run HYSPLIT
    logger.info("Running HYSPLIT...")

    # Calculate mean initial altitude from simulation particles
    if len(sim.particles.alts) > 0:
        mean_altitude = float(np.mean(sim.particles.alts[sim.particles.active]))
        logger.info(
            f"  Starting altitude: {mean_altitude:.0f} m (mean of active particles)"
        )
    else:
        # Fallback: use cloud cap height estimate
        yield_mt = yield_kt / 1000.0
        mean_altitude = 12500 * (yield_mt**0.4) * 0.65  # Approximate mid-cloud height
        logger.info(
            f"  Starting altitude: {mean_altitude:.0f} m (estimated from yield)"
        )

    try:
        tdump_file = runner.run_trajectory(
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            altitude=mean_altitude,
            start_time=start_time,  # Use same start time as GFS forecast
            duration_hours=duration_hours,
            meteo_file=arl_file,
        )
        if not tdump_file or not os.path.exists(tdump_file):
            raise FileNotFoundError(f"HYSPLIT output file not found: {tdump_file}")

        logger.info(f"  HYSPLIT output: {tdump_file}")
        hysplit_data = runner.parse_tdump(tdump_file)

        if hysplit_data.empty:
            logger.warning("HYSPLIT produced empty output")
        else:
            logger.info(f"  HYSPLIT trajectory: {len(hysplit_data)} points")
    except Exception as e:
        logger.error(f"HYSPLIT run failed: {e}")
        import traceback

        logger.error(traceback.format_exc())
        return

    # 7. Compare & Plot
    if not hysplit_data.empty:
        logger.info("Generating comparison...")
        plot_comparison(sim.particle_snapshots, hysplit_data, (origin_lat, origin_lon))

        # Calculate RMSE (simplistic)
        # Taking last point of HYSPLIT and Centroid of Sim
        end_hys = hysplit_data.iloc[-1]
        last_snap = sim.particle_snapshots[-1]
        centroid_lat = np.mean(last_snap["lats"])
        centroid_lon = np.mean(last_snap["lons"])

        dist = calculate_rmse(
            [centroid_lat], [centroid_lon], [end_hys["lat"]], [end_hys["lon"]]
        )
        logger.info(f"Final Position Discrepancy (RMSE): {dist:.2f} km")
    else:
        logger.warning("No HYSPLIT data produced.")


if __name__ == "__main__":
    main()
