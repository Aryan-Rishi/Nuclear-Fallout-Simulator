"""
Script to download HYSPLIT-compatible ARL meteorological data from NOAA.

This script implements a robust strategy to find available data by checking:
1. High-resolution forecast data (0.25 degree).
2. Regular forecast data (1.0 degree).
3. Current 7-day archive (GDAS1).
4. Long-term archive (GDAS1).
"""
import requests
import os
import datetime
import logging
from typing import Optional

# Set up logging
logger = logging.getLogger(__name__)

# NOAA READY Server Constants
BASE_URL_FORECAST = "https://www.ready.noaa.gov/data/forecast/gfs"
BASE_URL_ARCHIVE = "https://www.ready.noaa.gov/data/archives/gdas1"
BASE_URL_CURRENT7 = "https://www.ready.noaa.gov/data/gdas1/current7days"

OUT_DIR = "hysplit_data"


def download_arl_data(target_date: Optional[str] = None, cycle: str = '00') -> Optional[str]:
    """
    Download HYSPLIT-compatible ARL data.
    
    Strategy:
    1. Try Forecast (GFSF/GFS0p25F) for target_date.
    2. Try Daily Appended Analysis (GFSA) for target_date.
    3. Try Current7Days Archive (GDAS1).
    4. Try Monthly Archive (GDAS1).
    
    Args:
        target_date (str, optional): Target date in YYYYMMDD format. 
                                     Defaults to current date.
        cycle (str, optional): Forecast cycle '00', '06', '12', '18'. 
                               Defaults to '00'.
    
    Returns:
        str: Path to the downloaded file, or None if failed.
    """
    if target_date is None:
        target_date = datetime.datetime.now().strftime("%Y%m%d")
        
    os.makedirs(OUT_DIR, exist_ok=True)
    
    dt = datetime.datetime.strptime(target_date, "%Y%m%d")
    
    # --- STRATEGY 1: FORECAST ---
    # Candidates for this date
    candidates = []
    
    # 1. Forecast for specific date
    candidates.append({
        'url': f"{BASE_URL_FORECAST}/{target_date}/hysplit.t{cycle}z.gfs0p25f",
        'name': f"gfs0p25f_{target_date}_{cycle}.arl",
        'desc': "High-Res Forecast (0.25 deg)"
    })
    candidates.append({
        'url': f"{BASE_URL_FORECAST}/{target_date}/hysplit.t{cycle}z.gfsf",
        'name': f"gfsf_{target_date}_{cycle}.arl",
        'desc': "Regular Forecast (1 deg)"
    })
    
    # 2. Daily Appended Analysis (GFSA) - if available
    candidates.append({
        'url': f"{BASE_URL_FORECAST}/{target_date}/hysplit.t{cycle}z.gfsa",
        'name': f"gfsa_{target_date}_{cycle}.arl",
        'desc': "Appended Analysis"
    })
    
    # --- STRATEGY 2: ARCHIVE (GDAS1) ---
    # GDAS1 is weekly: gdas1.mmmyy.w#
    mon_str = dt.strftime("%b").lower()
    year_suffix = dt.strftime("%y")
    day = dt.day
    week = (day - 1) // 7 + 1
    if week > 5: week = 5 # Handle end of month
    
    gdas_filename = f"gdas1.{mon_str}{year_suffix}.w{week}"
    
    # Current7Days (Recent weeks)
    candidates.append({
        'url': f"{BASE_URL_CURRENT7}/{gdas_filename}",
        'name': gdas_filename,
        'desc': f"Current7Days GDAS1 (Week {week})"
    })
    
    # Permanent Archive
    candidates.append({
        'url': f"{BASE_URL_ARCHIVE}/{gdas_filename}",
        'name': gdas_filename,
        'desc': f"Archive GDAS1 (Week {week})"
    })
    
    # Fallback: Previous week calculation (if early in the week)
    if week > 1:
        prev_week = week - 1
        prev_filename = f"gdas1.{mon_str}{year_suffix}.w{prev_week}"
        
        candidates.append({
            'url': f"{BASE_URL_CURRENT7}/{prev_filename}",
            'name': prev_filename,
            'desc': f"Current7Days GDAS1 (Prev Week)"
        })
        candidates.append({
             'url': f"{BASE_URL_ARCHIVE}/{prev_filename}",
             'name': prev_filename,
             'desc': f"Archive GDAS1 (Prev Week)"
        })

    # Priority 0: Check LOCAL CACHE for ANY valid candidate
    # This avoids waiting for network timeouts on preferred candidates (e.g. Forecasts)
    # if we already have a valid fallback (e.g. Archive) locally.
    
    for cand in candidates:
        local_path = os.path.join(OUT_DIR, cand['name'])
        if os.path.exists(local_path) and os.path.getsize(local_path) > 1024*1024:
            logger.info(f"Fast-path: Using cached ARL file: {local_path} ({cand['desc']})")
            return local_path

    # Execute Download
    for cand in candidates:
        url = cand['url']
        local_path = os.path.join(OUT_DIR, cand['name'])
        
        # Check local cache (Already done above, but logic maintained for consistency)
        if os.path.exists(local_path) and os.path.getsize(local_path) > 1024*1024: 
            logger.info(f"Using cached ARL file: {local_path} ({cand['desc']})")
            return local_path
            
        logger.info(f"Checking {cand['desc']}: {url} ...")
        
        try:
            # Note: NOAA servers often reject HEAD requests or handle them differently.
            # We assume GET is safer with a timeout.
            with requests.get(url, stream=True, timeout=20, allow_redirects=True) as r:
                if r.status_code == 200:
                    # Check Content-Type to avoid HTML error pages masking as 200 OK
                    ct = r.headers.get('Content-Type', '').lower()
                    if 'html' in ct:
                        logger.warning(f"  Skipping: returned HTML (likely 404 page despite 200 code)")
                        continue
                        
                    total_size = int(r.headers.get('content-length', 0))
                    
                    logger.info(f"  Downloading {cand['desc']} ({total_size/1024/1024:.1f} MB)...")
                    with open(local_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=8192*4):
                            f.write(chunk)
                            
                    # Verify size
                    if os.path.getsize(local_path) < 10000: # < 10KB is suspicious for ARL
                        logger.warning("  File too small. Deleting.")
                        os.remove(local_path)
                        continue
                        
                    logger.info(f"  Success! Saved to {local_path}")
                    return local_path
                
                elif r.status_code == 404:
                    logger.debug("  Not found (404)")
                else:
                    logger.debug(f"  Status {r.status_code}")
                    
        except Exception as e:
            logger.warning(f"  Connection error: {e}")
            
    logger.error("Failed to download any suitable ARL data.")
    return None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    f = download_arl_data()
    print(f"Result: {f}")
