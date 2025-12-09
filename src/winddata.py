import requests
import os
import time

# --- CONFIGURATION ---
DATE = "20251201"     # Yesterday (Historical)
CYCLE = "00"          # Midnight Run
OUT_DIR = "./london_full_atmosphere_gfs"

# Bounding Box: London (51.5N, 0W) +/- 1000km
LAT_TOP = 61
LAT_BOTTOM = 42
LON_LEFT = 345   # 15 deg West
LON_RIGHT = 375  # 15 deg East

# --- FULL ATMOSPHERIC COLUMN ---
# Covers everything from the "Physics Ceiling" (1 mb) down to the Ground (1000 mb)
LEVELS = [
    # === UPPER STRATOSPHERE (High Altitude Burst / Initial Cloud) ===
    'lev_1_mb=on',    # ~48 km (Model Top)
    'lev_2_mb=on',    # ~43 km
    'lev_3_mb=on',    # ~40 km
    'lev_5_mb=on',    # ~36 km
    'lev_7_mb=on',    # ~33 km
    'lev_10_mb=on',   # ~31 km
    
    # === LOWER STRATOSPHERE (Ozone Layer) ===
    'lev_20_mb=on',   # ~26 km
    'lev_30_mb=on',   # ~24 km
    'lev_50_mb=on',   # ~20 km
    'lev_70_mb=on',   # ~18 km
    
    # === TROPOPAUSE & JET STREAM (Global Transport Highway) ===
    # This is where isotopes travel fastest around the world
    'lev_100_mb=on',  # ~16 km
    'lev_150_mb=on',  # ~14 km
    'lev_200_mb=on',  # ~12 km (Jet Core)
    'lev_250_mb=on',  # ~10.5 km
    'lev_300_mb=on',  # ~9 km (Commercial Air Traffic)

    # === MID-TROPOSPHERE (Weather Systems) ===
    'lev_400_mb=on',  # ~7 km
    'lev_500_mb=on',  # ~5.5 km (Steering flow)
    'lev_600_mb=on',  # ~4.2 km
    'lev_700_mb=on',  # ~3 km

    # === BOUNDARY LAYER (Deposition Zone) ===
    # Where particles actually hit the ground / enter lungs
    'lev_850_mb=on',  # ~1.5 km
    'lev_925_mb=on',  # ~750 m
    'lev_1000_mb=on'  # ~Surface
]

# --- VARIABLES FOR FALLOUT MODELING ---
# UGRD/VGRD: Wind Speed (Horizontal transport)
# TMP: Temperature (Required for Air Density calculation)
# HGT: Geopotential Height (Required to know exact altitude of the pressure layer)
VARIABLES = ['var_UGRD=on', 'var_VGRD=on', 'var_TMP=on', 'var_HGT=on']

os.makedirs(OUT_DIR, exist_ok=True)
print(f"--- Downloading Full Atmospheric Profile for {DATE} ---")
print(f"Targeting: Surface (1000 mb) to Stratopause (1 mb)")

for fhour in range(0, 24):
    fhour_str = f"{fhour:03d}"
    
    base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
    
    query_params = [
        f"file=gfs.t{CYCLE}z.pgrb2.0p25.f{fhour_str}",
        f"subregion=on",
        f"leftlon={LON_LEFT}",
        f"rightlon={LON_RIGHT}",
        f"toplat={LAT_TOP}",
        f"bottomlat={LAT_BOTTOM}",
        f"dir=%2Fgfs.{DATE}%2F{CYCLE}%2Fatmos"
    ]
    
    full_url = f"{base_url}?{'&'.join(LEVELS)}&{'&'.join(VARIABLES)}&{'&'.join(query_params)}"
    
    print(f"Downloading Hour +{fhour_str} ...", end=" ")
    
    try:
        success = False
        attempts = 0
        while not success and attempts < 3:
            r = requests.get(full_url, timeout=45) # Increased timeout for larger files
            if r.status_code == 200:
                filename = f"{OUT_DIR}/london_full_profile_{fhour_str}.grib2"
                with open(filename, 'wb') as f:
                    f.write(r.content)
                print("OK")
                success = True
            else:
                attempts += 1
                print(f"Retry {attempts}...", end=" ")
                time.sleep(2)
                
        if not success:
            print(f"FAILED (Status {r.status_code})")
            
    except Exception as e:
        print(f"ERROR: {e}")

print("\nDownload Complete.")