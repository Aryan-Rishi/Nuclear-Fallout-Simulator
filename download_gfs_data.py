import requests
import os
import time
import datetime

# --- CONFIGURATION ---
# Default to December 1st, 2025
DATE = "20251125"  # Format: YYYYMMDD
CYCLE = "00"  # Midnight Run

OUT_DIR = "gfs_data"

# Bounding Box: Expanded Coverage (Europe + Extended Region)
# Latitude: ~20°N (North Africa) to ~80°N (Arctic)
# Longitude: ~-40°W (mid-Atlantic) to ~60°E (Central Asia)
# Note: GFS uses 0-360 longitude format, so -40°W = 320°E
LAT_TOP = 80      # Northern edge (Arctic)
LAT_BOTTOM = 20   # Southern edge (North Africa)
LON_LEFT = 320    # Western edge (~-40°W, mid-Atlantic)
LON_RIGHT = 60    # Eastern edge (~60°E, Central Asia)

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

def download_gfs(date=None, cycle="00", forecast_hours=49):
    """
    Download GFS (Global Forecast System) data from NOAA NOMADS.
    
    Args:
        date: Date string in YYYYMMDD format (defaults to December 1st, 2025)
        cycle: Model cycle ("00", "06", "12", "18") - default "00" (midnight)
        forecast_hours: Number of forecast hours to download (default 49 for 48h + initial)
    
    Note: Handles longitude wrap-around by splitting into two downloads if needed.
    """
    if date is None:
        date = DATE  # Use default December 1st, 2025
    
    os.makedirs(OUT_DIR, exist_ok=True)
    
    # Check for longitude wrap-around (left > right in 0-360 format)
    # GFS filter doesn't support wrap-around, so we need to handle it
    wrap_around = LON_LEFT > LON_RIGHT
    
    print(f"--- Downloading Full Atmospheric Profile for {date} (Cycle {cycle}) ---")
    print(f"Targeting: Surface (1000 mb) to Stratopause (1 mb)")
    if wrap_around:
        print(f"Region: Lat {LAT_BOTTOM}-{LAT_TOP}, Lon {LON_LEFT}-360°E and 0-{LON_RIGHT}°E (wrap-around)")
        print(f"Note: Splitting wrap-around region into two downloads")
    else:
        print(f"Region: Lat {LAT_BOTTOM}-{LAT_TOP}, Lon {LON_LEFT}-{LON_RIGHT}°E")
    
    # Download forecast data
    rate_limited = False
    for fhour in range(0, forecast_hours, 1):
        fhour_str = f"{fhour:03d}"  # GFS forecast hours are three digits (e.g., f000, f024)
        filename = f"{OUT_DIR}/gfs_{date}_{cycle}_{fhour_str}.grib2"
        
        if os.path.exists(filename):
            print(f"Hour +{fhour_str}: Exists, skipping.")
            continue
        
        base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
        
        # Handle wrap-around by downloading in two parts and merging
        if wrap_around:
            # Part 1: LON_LEFT to 360
            query_params_1 = [
                f"file=gfs.t{cycle}z.pgrb2.0p25.f{fhour_str}",
                f"subregion=on",
                f"leftlon={LON_LEFT}",
                f"rightlon=360",
                f"toplat={LAT_TOP}",
                f"bottomlat={LAT_BOTTOM}",
                f"dir=%2Fgfs.{date}%2F{cycle}%2Fatmos",
            ]
            
            # Part 2: 0 to LON_RIGHT
            query_params_2 = [
                f"file=gfs.t{cycle}z.pgrb2.0p25.f{fhour_str}",
                f"subregion=on",
                f"leftlon=0",
                f"rightlon={LON_RIGHT}",
                f"toplat={LAT_TOP}",
                f"bottomlat={LAT_BOTTOM}",
                f"dir=%2Fgfs.{date}%2F{cycle}%2Fatmos",
            ]
            
            url_1 = f"{base_url}?{'&'.join(LEVELS)}&{'&'.join(VARIABLES)}&{'&'.join(query_params_1)}"
            url_2 = f"{base_url}?{'&'.join(LEVELS)}&{'&'.join(VARIABLES)}&{'&'.join(query_params_2)}"
            
            print(f"Downloading Hour +{fhour_str} (2 parts for wrap-around) ...", end=" ", flush=True)
            
            # Download both parts
            content_parts = []
            success = True
            
            for i, url in enumerate([url_1, url_2], 1):
                part_success = False
                attempts = 0
                while not part_success and attempts < 3 and not rate_limited:
                    try:
                        r = requests.get(url, timeout=60)
                        if r.status_code == 200:
                            if len(r.content) == 0:
                                print(f"\n  Part {i}: FAILED (Empty Response)")
                                success = False
                                break
                            else:
                                content_parts.append(r.content)
                                part_success = True
                        elif r.status_code == 302:
                            print(f"\nStatus 302 (Over Rate Limit from NOMADS)")
                            print("Server indicates you are over the allowed download rate.")
                            print("Stopping further downloads for this run. Please wait 10–15 minutes and try again,")
                            print("or reduce the spatial domain / number of hours you request.")
                            rate_limited = True
                            success = False
                            break
                        else:
                            print(f"\n  Part {i}: Status {r.status_code}")
                            attempts += 1
                            if attempts < 3:
                                time.sleep(2)
                    except Exception as e:
                        attempts += 1
                        if attempts < 3:
                            time.sleep(2)
                        else:
                            print(f"\n  Part {i}: Error - {e}")
                            success = False
                
                if rate_limited or not success:
                    break
                
                # Small delay between parts
                if i == 1:
                    time.sleep(0.5)
            
            if success and len(content_parts) == 2:
                # Merge the two GRIB2 files by concatenating
                # Note: This is a simple merge - GRIB2 files can be concatenated
                total_size = sum(len(c) for c in content_parts)
                with open(filename, "wb") as f:
                    for content in content_parts:
                        f.write(content)
                print(f"OK ({total_size} bytes, merged from 2 parts)")
            else:
                print(f"FAILED")
        else:
            # No wrap-around - single download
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
            while not success and attempts < 3 and not rate_limited:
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
                    elif r.status_code == 302:
                        # NOMADS rate limiting (Over Rate Limit HTML page)
                        print("Status 302 (Over Rate Limit from NOMADS)")
                        print("Server indicates you are over the allowed download rate.")
                        print("Stopping further downloads for this run. Please wait 10–15 minutes and try again,")
                        print("or reduce the spatial domain / number of hours you request.")
                        rate_limited = True
                        break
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
        
        if rate_limited:
            break

        if not success:
            print(f"FAILED")
        
        # Small delay between forecast hours to avoid rate limiting
        if fhour < forecast_hours - 1:
            time.sleep(1)
    
    print("\nDownload Complete.")
    return OUT_DIR

if __name__ == "__main__":
    download_gfs()

