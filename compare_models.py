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
    # Default fallback
    dt_yesterday = datetime.now() - timedelta(days=1)
    
    # 1. Determine ARL Date (Prioritise existing cached files)
    hysplit_date = dt_yesterday
    hysplit_data_dir = os.path.join(working_dir, "hysplit_data")
    if os.path.exists(hysplit_data_dir):
        files = os.listdir(hysplit_data_dir)
        gdas_files = [f for f in files if f.startswith("gdas1.")]
        if gdas_files:
            f = gdas_files[0]
            # Parse filename format: gdas1.mmmyy.w#
            match = re.search(r"gdas1\.([a-z]{3})(\d{2})\.w(\d)", f)
            if match:
                mon_str, yr_str, wk_str = match.groups()
                week_num = int(wk_str)
                # First week starts day 1, approx logic for testing
                day_num = (week_num - 1) * 7 + 4 
                try:
                     mon_num = datetime.strptime(mon_str, "%b").month
                     year_num = 2000 + int(yr_str)
                     hysplit_date = datetime(year_num, mon_num, day_num)
                     logger.info(f"Using ARL Date: {hysplit_date.strftime('%Y%m%d')} (derived from {f})")
                except ValueError: 
                    pass

    # 2. Determine GRIB Date
    # Use cached date if known good file exists, else yesterday
    grib_date_str = "20251213" 
    if not os.path.exists(os.path.join(working_dir, "gfs_data", f"gfs_{grib_date_str}_00_000.grib2")):
         grib_date_str = dt_yesterday.strftime("%Y%m%d")
    
    logger.info(f"Using GRIB Date: {grib_date_str}")
    
    if hysplit_date.strftime("%Y%m%d") != grib_date_str:
        logger.warning("DATE MISMATCH: Running Hybrid Model on GRIB date vs HYSPLIT on ARL date.")
        logger.warning("  Use this run to verify PIPELINE functionality, not physics.")
        
    return hysplit_date, grib_date_str


def main():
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
    arl_file = runner.download_arl_data(hysplit_date.strftime("%Y%m%d"))
    
    if not arl_file:
         logger.warning("ARL download returned None, checking cache...")

    # B. Download GRIB2 for FalloutSimulation
    logger.info("Step 1b: Downloading GFS GRIB2 data for local simulation...")
    try:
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

    # Use mean initial altitude of active particles
    if len(sim.particles.alts) > 0:
        mean_altitude = float(np.mean(sim.particles.alts[sim.particles.active]))
    else:
        # Theoretical cloud height fallback
        mean_altitude = 12500 * (0.1**0.4) * 0.65 

    hysplit_data = None
    try:
        # Align run start time
        hysplit_start_time = hysplit_date.replace(hour=0, minute=0, second=0, microsecond=0)
        
        tdump_file = runner.run_trajectory(
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            altitude=mean_altitude,
            start_time=hysplit_start_time,
            duration_hours=duration_hours,
            meteo_file=arl_file,
        )
        logger.info(f"  HYSPLIT output generated: {tdump_file}")
        
        hysplit_data = runner.parse_tdump(tdump_file)
        
        if hysplit_data.empty:
            logger.warning("HYSPLIT produced empty output.")
        else:
            logger.info(f"  HYSPLIT points parsed: {len(hysplit_data)}")
            
    except Exception as e:
        logger.error(f"HYSPLIT run failed: {e}")
        logger.error(traceback.format_exc())
        return

    # 7. Quantitative Comparison (Trajectory)
    if hysplit_data is not None and not hysplit_data.empty:
        logger.info("Generating Metrics (Trajectory Centroid)...")
        
        # Plot Visual Comparison
        plot_comparison(sim.particle_snapshots, hysplit_data, (origin_lat, origin_lon))
        
        # Calculate RMSE / Endpoint Error
        sim_centroids = []
        for snap in sim.particle_snapshots:
            if len(snap['lats']) > 0:
                sim_centroids.append({
                    'time': snap['time'], # seconds from start
                    'lat': np.mean(snap['lats']),
                    'lon': np.mean(snap['lons'])
                })
        
        if sim_centroids:
            final_sim = sim_centroids[-1]
            final_hys = hysplit_data.iloc[-1]
            
            # Calculate distance between final points
            dist = haversine(final_sim['lat'], final_sim['lon'], final_hys['lat'], final_hys['lon'])
            
            print("\n" + "="*40)
            print("COMPARISON RESULTS (Trajectory Centroid)")
            print("="*40)
            print(f"Final Endpoint Error: {dist:.2f} km")
            if dist > 500:
                print("WARNING: Large deviation (Likely due to Date Mismatch Strategy)")
            else:
                print("Result: Good agreement.")
            print("-" * 40)
            
    else:
        logger.warning("Skipping comparison due to missing HYSPLIT data.")


if __name__ == "__main__":
    main()
