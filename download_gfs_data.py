import requests
import os
import time
import datetime

# --- CONFIGURATION ---
# Default to yesterday to ensure data availability (NOMADS keeps ~10 days)
YESTERDAY = datetime.datetime.now() - datetime.timedelta(days=1)
DATE = YESTERDAY.strftime("%Y%m%d")  # Format: YYYYMMDD (auto-set to yesterday)
CYCLE = "00"  # Midnight Run

OUT_DIR = "gfs_data"

# Bounding Box: London (51.5N, 0W) +/- 1000km approx
# GFS is global, but we sub-region to save bandwidth
LAT_TOP = 65
LAT_BOTTOM = 35
LON_LEFT = 0  # Start at Prime Meridian
LON_RIGHT = 360  # Full wrap around to avoid meridian crossing issues

# --- FULL ATMOSPHERIC COLUMN ---
# Covers everything from the "Physics Ceiling" (1 mb) down to the Ground (1000 mb)
LEVELS = [
    # === UPPER STRATOSPHERE (High Altitude Burst / Initial Cloud) ===
    "lev_1_mb=on",   # ~48 km (Model Top)
    "lev_2_mb=on",   # ~43 km
    "lev_3_mb=on",   # ~40 km
    "lev_5_mb=on",   # ~36 km
    "lev_7_mb=on",   # ~33 km
    "lev_10_mb=on",  # ~31 km
    # === LOWER STRATOSPHERE (Ozone Layer) ===
    "lev_20_mb=on",  # ~26 km
    "lev_30_mb=on",  # ~24 km
    "lev_50_mb=on",  # ~20 km
    "lev_70_mb=on",  # ~18 km
    # === TROPOPAUSE & JET STREAM (Global Transport Highway) ===
    "lev_100_mb=on",  # ~16 km
    "lev_150_mb=on",  # ~14 km
    "lev_200_mb=on",  # ~12 km (Jet Core)
    "lev_250_mb=on",  # ~10.5 km
    "lev_300_mb=on",  # ~9 km
    # === MID-TROPOSPHERE (Weather Systems) ===
    "lev_400_mb=on",  # ~7 km
    "lev_500_mb=on",  # ~5.5 km
    "lev_600_mb=on",  # ~4.2 km
    "lev_700_mb=on",  # ~3 km
    # === BOUNDARY LAYER (Deposition Zone) ===
    "lev_850_mb=on",  # ~1.5 km
    "lev_925_mb=on",  # ~750 m
    "lev_1000_mb=on", # ~Surface
]

# --- VARIABLES FOR FALLOUT MODELING ---
# UGRD/VGRD: Wind Speed (Horizontal transport)
# TMP: Temperature (Required for Air Density calculation)
# HGT: Geopotential Height (Required to know exact altitude of the pressure layer)
VARIABLES = ["var_UGRD=on", "var_VGRD=on", "var_TMP=on", "var_HGT=on"]

def download_gfs(date=None, cycle="00", forecast_hours=25):
    """
    Download GFS (Global Forecast System) data from NOAA NOMADS.
    
    Args:
        date: Date string in YYYYMMDD format (defaults to yesterday)
        cycle: Model cycle ("00", "06", "12", "18") - default "00" (midnight)
        forecast_hours: Number of forecast hours to download (default 25 for 24h + initial)
    """
    if date is None:
        date = (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y%m%d")
    
    os.makedirs(OUT_DIR, exist_ok=True)
    
    print(f"--- Downloading Full Atmospheric Profile for {date} (Cycle {cycle}) ---")
    print(f"Targeting: Surface (1000 mb) to Stratopause (1 mb)")
    print(f"Region: Lat {LAT_BOTTOM}-{LAT_TOP}, Lon {LON_LEFT}-{LON_RIGHT}")
    
    # Download forecast data
    for fhour in range(0, forecast_hours, 1):
        fhour_str = f"{fhour:03d}"  # GFS forecast hours are three digits (e.g., f000, f024)
        filename = f"{OUT_DIR}/gfs_{date}_{cycle}_{fhour_str}.grib2"
        
        if os.path.exists(filename):
            print(f"Hour +{fhour_str}: Exists, skipping.")
            continue
        
        base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
        query_params = [
            f"file=gfs.t{cycle}z.pgrb2.0p25.f{fhour_str}",
            f"subregion=on",
            f"leftlon={LON_LEFT}",
            f"rightlon={LON_RIGHT}",
            f"toplat={LAT_TOP}",
            f"bottomlat={LAT_BOTTOM}",
            f"dir=%2Fgfs.{date}%2F{cycle}%2Fatmos",
        ]
        
        full_url = f"{base_url}?{'&'.join(LEVELS)}&{'&'.join(VARIABLES)}&{'&'.join(query_params)}"
        
        print(f"Downloading Hour +{fhour_str} ...", end=" ", flush=True)
        
        success = False
        attempts = 0
        while not success and attempts < 3:
            try:
                r = requests.get(full_url, timeout=60)
                if r.status_code == 200:
                    if len(r.content) == 0:
                        print(f"FAILED (Empty Response)")
                    else:
                        with open(filename, "wb") as f:
                            f.write(r.content)
                        print(f"OK ({len(r.content)} bytes)")
                        success = True
                else:
                    print(f"Status {r.status_code}")
                    print(r.text[:200])  # Print error message
                    attempts += 1
                    if attempts < 3:
                        print(f"Retry {attempts} (Status {r.status_code})...", end=" ", flush=True)
                        time.sleep(2)
            except Exception as e:
                attempts += 1
                if attempts < 3:
                    print(f"Retry {attempts} (Error: {e})...", end=" ", flush=True)
                    time.sleep(2)
        
        if not success:
            print(f"FAILED")
    
    print("\nDownload Complete.")
    return OUT_DIR

if __name__ == "__main__":
    download_gfs()

