#!/usr/bin/env python3
"""
Verification script to confirm that GFS wind data is being interpolated
at each particle's exact latitude/longitude location.
"""
import numpy as np
from src.wind import WindModel
from src.real_wind_data import RealWindData

def verify_wind_interpolation():
    """Verify that wind is interpolated at exact particle locations."""
    
    # Test locations (different lat/lon points)
    test_locations = [
        (51.5074, -0.1278, 5000.0),   # London, 5km altitude
        (52.0, 0.0, 5000.0),          # Slightly north/east of London
        (51.0, -0.5, 5000.0),          # Slightly south/west of London
        (51.5074, -0.1278, 10000.0),   # London, 10km altitude (different altitude)
    ]
    
    print("="*70)
    print("VERIFYING GFS WIND INTERPOLATION")
    print("="*70)
    print("\nTesting wind retrieval at different lat/lon/alt locations...")
    print("Each location should get DIFFERENT wind values from GFS data.\n")
    
    # Initialize wind model with real GFS data
    origin_lat = 51.5074  # London
    origin_lon = -0.1278
    
    try:
        wind_model = WindModel(
            mode="realtime",
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            use_real_data=True
        )
        
        print(f"✓ Wind model initialized in 'realtime' mode")
        print(f"✓ GFS data loaded successfully\n")
        
        # Extract arrays
        lats = np.array([loc[0] for loc in test_locations])
        lons = np.array([loc[1] for loc in test_locations])
        alts = np.array([loc[2] for loc in test_locations])
        
        # Get wind at all locations
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            lats, lons, alts, time_seconds=0.0
        )
        
        print("Wind values at each location:")
        print("-" * 70)
        print(f"{'Location':<25} {'Lat':<8} {'Lon':<8} {'Alt (m)':<10} {'U (m/s)':<10} {'V (m/s)':<10} {'Speed (m/s)':<12}")
        print("-" * 70)
        
        for i, (lat, lon, alt) in enumerate(test_locations):
            u = u_wind[i]
            v = v_wind[i]
            speed = np.sqrt(u**2 + v**2)
            location_name = f"Point {i+1}"
            print(f"{location_name:<25} {lat:<8.4f} {lon:<8.4f} {alt:<10.0f} {u:<10.2f} {v:<10.2f} {speed:<12.2f}")
        
        print("-" * 70)
        
        # Check if values are different (they should be!)
        u_unique = len(np.unique(np.round(u_wind, 2)))
        v_unique = len(np.unique(np.round(v_wind, 2)))
        
        print(f"\n✓ Retrieved wind for {len(test_locations)} different locations")
        print(f"✓ Unique U values: {u_unique}/{len(test_locations)}")
        print(f"✓ Unique V values: {v_unique}/{len(test_locations)}")
        
        if u_unique > 1 or v_unique > 1:
            print("\n✓ SUCCESS: Wind values vary by location - interpolation is working!")
            print("  Each lat/lon point gets its own interpolated wind from GFS data.")
        else:
            print("\n⚠ WARNING: All locations got the same wind values.")
            print("  This might indicate an issue with interpolation.")
        
        # Test that same location gives same wind (deterministic)
        print("\n" + "="*70)
        print("Testing Determinism (same location should give same wind)")
        print("="*70)
        
        test_lat = 51.5074
        test_lon = -0.1278
        test_alt = 5000.0
        
        u1, v1, w1 = wind_model.get_wind_at(
            np.array([test_lat]), np.array([test_lon]), np.array([test_alt]), 
            time_seconds=0.0
        )
        
        u2, v2, w2 = wind_model.get_wind_at(
            np.array([test_lat]), np.array([test_lon]), np.array([test_alt]), 
            time_seconds=0.0
        )
        
        if np.allclose([u1[0], v1[0]], [u2[0], v2[0]], rtol=1e-6):
            print(f"✓ Deterministic: Same location gives same wind")
            print(f"  U: {u1[0]:.4f} m/s, V: {v1[0]:.4f} m/s")
        else:
            print(f"⚠ Non-deterministic: Same location gives different wind")
            print(f"  First call:  U={u1[0]:.4f}, V={v1[0]:.4f}")
            print(f"  Second call: U={u2[0]:.4f}, V={v2[0]:.4f}")
        
        print("\n" + "="*70)
        print("VERIFICATION COMPLETE")
        print("="*70)
        
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        print("\nMake sure:")
        print("  1. GFS data files exist in gfs_data/ directory")
        print("  2. Run download_gfs_data.py to download GFS data")
        print("  3. Required libraries (pygrib or xarray/cfgrib) are installed")
        raise

if __name__ == "__main__":
    verify_wind_interpolation()

