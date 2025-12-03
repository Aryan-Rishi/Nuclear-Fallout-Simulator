#!/usr/bin/env python3
"""
Test GFS URL construction and diagnose empty response issues
"""
import requests

# Test parameters
date = "20251201"
cycle = "00"
fhour = "000"

# Current bounding box (problematic wrap-around)
LAT_TOP = 80
LAT_BOTTOM = 20
LON_LEFT = 320    # 320°E = -40°W
LON_RIGHT = 60    # 60°E

# Test 1: Check if data exists for this date
print("="*70)
print("TEST 1: Check if GFS data exists for December 1st, 2025")
print("="*70)

base_url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"

# Minimal test - just check if the file exists
test_params = [
    "file=gfs.t00z.pgrb2.0p25.f000",
    "lev_500_mb=on",  # Just one level
    "var_UGRD=on",    # Just one variable
    "dir=%2Fgfs.20251201%2F00%2Fatmos",
]

test_url = f"{base_url}?{'&'.join(test_params)}"
print(f"Test URL (no bounding box): {test_url[:100]}...")
try:
    r = requests.get(test_url, timeout=30)
    print(f"Status: {r.status_code}")
    print(f"Content length: {len(r.content)} bytes")
    if len(r.content) > 0:
        print("✓ Data exists for this date!")
    else:
        print("✗ Empty response - data may not exist for this date")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*70)
print("TEST 2: Test with bounding box (no wrap-around)")
print("="*70)

# Test with simpler bounding box (no wrap-around)
LAT_TOP_TEST = 80
LAT_BOTTOM_TEST = 20
LON_LEFT_TEST = 0     # Start at prime meridian
LON_RIGHT_TEST = 60    # Go east

test_params2 = [
    "file=gfs.t00z.pgrb2.0p25.f000",
    "lev_500_mb=on",
    "var_UGRD=on",
    "subregion=on",
    f"leftlon={LON_LEFT_TEST}",
    f"rightlon={LON_RIGHT_TEST}",
    f"toplat={LAT_TOP_TEST}",
    f"bottomlat={LAT_BOTTOM_TEST}",
    "dir=%2Fgfs.20251201%2F00%2Fatmos",
]

test_url2 = f"{base_url}?{'&'.join(test_params2)}"
print(f"Test URL (0°E to 60°E): {test_url2[:150]}...")
try:
    r = requests.get(test_url2, timeout=30)
    print(f"Status: {r.status_code}")
    print(f"Content length: {len(r.content)} bytes")
    if len(r.content) > 0:
        print("✓ Bounding box works (no wrap-around)")
    else:
        print("✗ Empty response with bounding box")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*70)
print("TEST 3: Test with wrap-around bounding box (320°E to 60°E)")
print("="*70)

# Test with wrap-around
test_params3 = [
    "file=gfs.t00z.pgrb2.0p25.f000",
    "lev_500_mb=on",
    "var_UGRD=on",
    "subregion=on",
    f"leftlon={LON_LEFT}",      # 320
    f"rightlon={LON_RIGHT}",    # 60
    f"toplat={LAT_TOP}",
    f"bottomlat={LAT_BOTTOM}",
    "dir=%2Fgfs.20251201%2F00%2Fatmos",
]

test_url3 = f"{base_url}?{'&'.join(test_params3)}"
print(f"Test URL (320°E to 60°E wrap-around): {test_url3[:150]}...")
try:
    r = requests.get(test_url3, timeout=30)
    print(f"Status: {r.status_code}")
    print(f"Content length: {len(r.content)} bytes")
    if len(r.content) > 0:
        print("✓ Wrap-around bounding box works")
    else:
        print("✗ Empty response - wrap-around may not be supported")
        print("  This is likely the issue!")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "="*70)
print("TEST 4: Check actual available dates")
print("="*70)
print("Note: GFS data is typically available for:")
print("  - Past dates (archived)")
print("  - Current date (forecast)")
print("  - Near-future dates (forecast)")
print("\nIf December 1st, 2025 is too far in the future, data won't exist.")
print("Try checking what dates are actually available on NOMADS.")

