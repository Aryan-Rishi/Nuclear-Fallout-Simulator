import requests
import os
import datetime
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# NOAA READY Server URLs
# Forecast data (Appended, includes analysis + forecast)
# This is usually the best for recent simulations.
# Pattern: hysplit.tCCz.gfsf (Forecast) or .gfsa (Analysis/Appended)
# Note: "gfsa" is often used for the "Analysis" portion, but "gfsf" is the standard forecast user file.
BASE_URL_FORECAST = "https://www.ready.noaa.gov/data/forecast/gfs"

OUT_DIR = "hysplit_data"

def download_arl_data(target_date=None, cycle='00'):
    """
    Download HYSPLIT-compatible ARL data (GFS).
    Prioritizes the pre-packaged forecast files from NOAA.
    """
    os.makedirs(OUT_DIR, exist_ok=True)
    
    if target_date is None:
        target_date = datetime.datetime.now().strftime("%Y%m%d")
        
    # Filename on server
    # For GFS Forecast (current/recent): hysplit.tCCz.gfsf (Forecast)
    # The file "gfsf" is usually available for the CURRENT cycle.
    # Older cycles might not be there.
    # We should try a few variants if 404.
    
    candidates = [
        f"hysplit.t{cycle}z.gfsf", # Forecast
        f"hysplit.t{cycle}z.gfsa", # Analysis/Appended
        f"hysplit.t{cycle}z.gfs",  # Standard
    ]
    
    for server_filename in candidates:
        url = f"{BASE_URL_FORECAST}/{server_filename}"
        local_filename = os.path.join(OUT_DIR, f"gfs_arl_{target_date}_{cycle}_{server_filename[-4:]}.arl")
        
        # Check if local exists
        if os.path.exists(local_filename) and os.path.getsize(local_filename) > 0:
            logger.info(f"ARL File exists: {local_filename}")
            return local_filename
            
        logger.info(f"Attempting download from {url}...")
        try:
            r = requests.get(url, stream=True, timeout=60)
            if r.status_code == 200:
                with open(local_filename, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
                logger.info(f"Download complete: {local_filename} ({os.path.getsize(local_filename)/1024/1024:.2f} MB)")
                return local_filename
            elif r.status_code == 404:
                logger.warning(f"File not found (404): {url}")
            else:
                logger.error(f"Download failed with status {r.status_code}")
        except Exception as e:
            logger.error(f"Download error: {e}")
            
    logger.error("Could not download ARL data from any candidate URL.")
    return None

if __name__ == "__main__":
    download_arl_data()
