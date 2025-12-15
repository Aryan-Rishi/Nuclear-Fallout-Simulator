"""
Script to download GFS (Global Forecast System) GRIB2 data from NOMADS.

Downloads 0.25 degree resolution GRIB2 files covering a specific bounding box
and vertical levels suitable for dispersion modelling.
"""
import requests
import os
import time
import datetime
from typing import Optional

# Configuration
# Default to yesterday to ensure data availability
YESTERDAY = datetime.datetime.now() - datetime.timedelta(days=1)
DATE = YESTERDAY.strftime("%Y%m%d")
CYCLE = "00"
OUT_DIR = "gfs_data"

# Bounding Box: London (51.5N, 0W) +/- 1000km approx
LAT_TOP = 65
LAT_BOTTOM = 35
LON_LEFT = 0
LON_RIGHT = 360

# Full atmospheric column levels
LEVELS = [
    # Upper stratosphere
    "lev_1_mb=on", "lev_2_mb=on", "lev_3_mb=on", "lev_5_mb=on", 
    "lev_7_mb=on", "lev_10_mb=on",
    # Lower stratosphere
    "lev_20_mb=on", "lev_30_mb=on", "lev_50_mb=on", "lev_70_mb=on",
    # Tropopause & Jet Stream
    "lev_100_mb=on", "lev_150_mb=on", "lev_200_mb=on", "lev_250_mb=on", 
    "lev_300_mb=on",
    # Mid-troposphere
    "lev_400_mb=on", "lev_500_mb=on", "lev_600_mb=on", "lev_700_mb=on",
    # Boundary layer
    "lev_850_mb=on", "lev_925_mb=on", "lev_950_mb=on", 
    "lev_975_mb=on", "lev_1000_mb=on",
]

# Variables for fallout modelling & HYSPLIT
VARIABLES = [
    # 3D Variables
    "var_UGRD=on",  # U-Component of Wind
    "var_VGRD=on",  # V-Component of Wind
    "var_TMP=on",   # Temperature
    "var_HGT=on",   # Geopotential Height
    "var_RH=on",    # Relative Humidity
    "var_VVEL=on",  # Vertical Velocity (Pressure)
]


def download_gfs(target_date: Optional[str] = None) -> str:
    """
    Download GFS GRIB2 data for a target date.

    Args:
        target_date (str, optional): Target date in YYYYMMDD format. 
                                     Defaults to yesterday.

    Returns:
        str: Directory containing the downloaded GRIB2 files.
    """
    # Determine date to download
    if target_date is None:
        yesterday = datetime.datetime.now() - datetime.timedelta(days=1)
        date_str = yesterday.strftime("%Y%m%d")
    else:
        date_str = target_date

    print(f"DEBUG: Starting download_gfs for {date_str}...", flush=True)

    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"--- Downloading full atmospheric profile for {date_str} (cycle {CYCLE}) ---")
    print(f"Targeting: Surface (1000 mb) to Stratopause (1 mb)")
    print(f"Region: Lat {LAT_BOTTOM}-{LAT_TOP}, Lon {LON_LEFT}-{LON_RIGHT}")

    # Download 24 hours of forecast data
    for fhour in range(0, 25, 1):
        fhour_str = f"{fhour:03d}"
        filename = f"{OUT_DIR}/gfs_{date_str}_{CYCLE}_{fhour_str}.grib2"

        if os.path.exists(filename):
            print(f"Hour +{fhour_str}: Exists, skipping.")
            continue

        base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"

        query_params = [
            f"file=gfs.t{CYCLE}z.pgrb2.0p25.f{fhour_str}",
            f"subregion=on",
            f"leftlon={LON_LEFT}",
            f"rightlon={LON_RIGHT}",
            f"toplat={LAT_TOP}",
            f"bottomlat={LAT_BOTTOM}",
            f"dir=%2Fgfs.{date_str}%2F{CYCLE}%2Fatmos",
        ]

        # Combine pressure levels and surface levels
        surface_levels = [
            "lev_surface=on", 
            "lev_mean_sea_level=on", 
            "lev_2_m_above_ground=on", 
            "lev_10_m_above_ground=on"
        ]
        
        # Surface Variables
        surface_vars = [
            "var_PRMSL=on", # Pressure at Mean Sea Level
            "var_APCP=on",  # Precip
            "var_TCDC=on",  # Cloud cover
            "var_UGRD=on",  # Winds (10m)
            "var_VGRD=on",  # Winds (10m)
            "var_TMP=on",   # Temp (2m)
        ]

        # Construct full URL
        all_levels = LEVELS + surface_levels
        all_vars = VARIABLES + surface_vars
        
        full_url = f"{base_url}?{'&'.join(all_levels)}&{'&'.join(all_vars)}&{'&'.join(query_params)}"

        print(f"Downloading hour +{fhour_str} ...", end=" ", flush=True)

        success = False
        attempts = 0
        while not success and attempts < 3:
            try:
                r = requests.get(full_url, timeout=60)
                if r.status_code == 200:
                    if len(r.content) == 0:
                        print(f"Failed (empty response)")
                    else:
                        with open(filename, "wb") as f:
                            f.write(r.content)
                        print(f"OK ({len(r.content)} bytes)")
                        success = True
                else:
                    print(f"Status {r.status_code}")
                    attempts += 1
                    print(
                        f"Retry {attempts} (Status {r.status_code})...",
                        end=" ",
                        flush=True,
                    )
                    time.sleep(2)
            except Exception as e:
                attempts += 1
                print(f"Retry {attempts} (Error: {e})...", end=" ", flush=True)
                time.sleep(2)

        if not success:
            print(f"Failed")
        else:
             # Basic validation
             if os.path.getsize(filename) < 10000:
                 print("  WARNING: File too small, may be invalid GRIB.")

    print("\nDownload complete.")
    return OUT_DIR


if __name__ == "__main__":
    download_gfs()
