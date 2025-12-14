import requests
import os
import time
import datetime

# configuration
# default to yesterday to ensure data availability
YESTERDAY = datetime.datetime.now() - datetime.timedelta(days=1)
DATE = YESTERDAY.strftime("%Y%m%d")
CYCLE = "00"
OUT_DIR = "gfs_data"

# bounding box: london (51.5n, 0w) +/- 1000km approx
LAT_TOP = 65
LAT_BOTTOM = 35
LON_LEFT = 0
LON_RIGHT = 360

# full atmospheric column
LEVELS = [
    # upper stratosphere
    "lev_1_mb=on",
    "lev_2_mb=on",
    "lev_3_mb=on",
    "lev_5_mb=on",
    "lev_7_mb=on",
    "lev_10_mb=on",
    # lower stratosphere
    "lev_20_mb=on",
    "lev_30_mb=on",
    "lev_50_mb=on",
    "lev_70_mb=on",
    # tropopause & jet stream
    "lev_100_mb=on",
    "lev_150_mb=on",
    "lev_200_mb=on",
    "lev_250_mb=on",
    "lev_300_mb=on",
    # mid-troposphere
    "lev_400_mb=on",
    "lev_500_mb=on",
    "lev_600_mb=on",
    "lev_700_mb=on",
    # boundary layer
    "lev_850_mb=on",
    "lev_925_mb=on",
    "lev_1000_mb=on",
]

# variables for fallout modeling
VARIABLES = ["var_UGRD=on", "var_VGRD=on", "var_TMP=on", "var_HGT=on"]


def download_gfs(target_date=None):
    # Determine date to download
    if target_date is None:
        yesterday = datetime.datetime.now() - datetime.timedelta(days=1)
        date_str = yesterday.strftime("%Y%m%d")
    else:
        date_str = target_date

    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"--- downloading full atmospheric profile for {date_str} (cycle {CYCLE}) ---")
    print(f"targeting: surface (1000 mb) to stratopause (1 mb)")
    print(f"region: lat {LAT_BOTTOM}-{LAT_TOP}, lon {LON_LEFT}-{LON_RIGHT}")

    # download 24 hours of forecast data
    for fhour in range(0, 25, 1):
        fhour_str = f"{fhour:03d}"
        filename = f"{OUT_DIR}/gfs_{date_str}_{CYCLE}_{fhour_str}.grib2"

        if os.path.exists(filename):
            print(f"hour +{fhour_str}: exists, skipping.")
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

        full_url = f"{base_url}?{'&'.join(LEVELS)}&{'&'.join(VARIABLES)}&{'&'.join(query_params)}"

        print(f"downloading hour +{fhour_str} ...", end=" ", flush=True)

        success = False
        attempts = 0
        while not success and attempts < 3:
            try:
                r = requests.get(full_url, timeout=60)
                if r.status_code == 200:
                    if len(r.content) == 0:
                        print(f"failed (empty response)")
                    else:
                        with open(filename, "wb") as f:
                            f.write(r.content)
                        print(f"ok ({len(r.content)} bytes)")
                        success = True
                else:
                    print(f"status {r.status_code}")
                    print(r.text[:200])
                    attempts += 1
                    print(
                        f"retry {attempts} (status {r.status_code})...",
                        end=" ",
                        flush=True,
                    )
                    time.sleep(2)
            except Exception as e:
                attempts += 1
                print(f"retry {attempts} (error: {e})...", end=" ", flush=True)
                time.sleep(2)

        if not success:
            print(f"failed")

    print("\ndownload complete.")


if __name__ == "__main__":
    download_gfs()
