#!/usr/bin/env python3
"""
Check GFS grid resolution and verify spatial interpolation is working correctly.
"""
import numpy as np
from src.gfs_wind_data import GFSWindData

def check_gfs_grid():
    """Check GFS grid spacing and wind variation."""
    
    origin_lat = 51.5074
    origin_lon = -0.1278
    
    gfs = GFSWindData(origin_lat, origin_lon, "gfs_data")
    
    print("="*70)
    print("GFS GRID RESOLUTION CHECK")
    print("="*70)
    
    print(f"\nGrid dimensions:")
    print(f"  Latitude points: {len(gfs.lat_grid)}")
    print(f"  Longitude points: {len(gfs.lon_grid)}")
    
    # Check grid spacing
    if len(gfs.lat_grid) > 1:
        lat_spacing = np.diff(gfs.lat_grid)
        avg_lat_spacing = np.mean(lat_spacing)
        print(f"\nLatitude spacing:")
        print(f"  Average: {avg_lat_spacing:.4f} degrees")
        print(f"  In km: {avg_lat_spacing * 111:.2f} km")
        print(f"  Range: {np.min(lat_spacing):.4f} to {np.max(lat_spacing):.4f} degrees")
    
    if len(gfs.lon_grid) > 1:
        lon_spacing = np.diff(gfs.lon_grid)
        avg_lon_spacing = np.mean(lon_spacing)
        print(f"\nLongitude spacing:")
        print(f"  Average: {avg_lon_spacing:.4f} degrees")
        print(f"  In km (at 51°N): {avg_lon_spacing * 111 * np.cos(np.radians(51.5)):.2f} km")
        print(f"  Range: {np.min(lon_spacing):.4f} to {np.max(lon_spacing):.4f} degrees")
    
    # Check actual wind values at grid points near origin
    print("\n" + "="*70)
    print("WIND VALUES AT GRID POINTS NEAR ORIGIN")
    print("="*70)
    
    # Find grid indices near origin
    lat_idx = np.searchsorted(gfs.lat_grid, origin_lat)
    lon_idx = np.searchsorted(gfs.lon_grid, origin_lon)
    
    print(f"\nOrigin: ({origin_lat}, {origin_lon})")
    print(f"Nearest grid indices: lat_idx={lat_idx}, lon_idx={lon_idx}")
    
    # Get a few grid points around origin
    forecast_hour = 0
    level = 300  # ~9 km
    
    if forecast_hour in gfs.wind_u_data and level in gfs.wind_u_data[forecast_hour]:
        u_data = gfs.wind_u_data[forecast_hour][level]
        v_data = gfs.wind_v_data[forecast_hour][level]
        
        print(f"\nWind at grid points (forecast hour {forecast_hour}, level {level} mb):")
        print(f"{'Lat':<10} {'Lon':<10} {'U (m/s)':<12} {'V (m/s)':<12}")
        print("-" * 45)
        
        # Check points around origin
        for i in range(max(0, lat_idx-2), min(len(gfs.lat_grid), lat_idx+3)):
            for j in range(max(0, lon_idx-2), min(len(gfs.lon_grid), lon_idx+3)):
                lat = gfs.lat_grid[i]
                lon = gfs.lon_grid[j]
                u = u_data[i, j]
                v = v_data[i, j]
                
                marker = " <-- ORIGIN" if abs(lat - origin_lat) < 0.1 and abs(lon - origin_lon) < 0.1 else ""
                print(f"{lat:<10.4f} {lon:<10.4f} {u:<12.2f} {v:<12.2f}{marker}")
        
        print("-" * 45)
        
        # Check longitude variation at same latitude
        print(f"\nLongitude variation at latitude {gfs.lat_grid[lat_idx]:.4f}:")
        print(f"{'Lon':<10} {'U (m/s)':<12} {'V (m/s)':<12} {'U diff':<12}")
        print("-" * 50)
        
        base_u = u_data[lat_idx, lon_idx]
        for j in range(max(0, lon_idx-5), min(len(gfs.lon_grid), lon_idx+6)):
            lon = gfs.lon_grid[j]
            u = u_data[lat_idx, j]
            v = v_data[lat_idx, j]
            u_diff = u - base_u
            
            marker = " <-- ORIGIN" if j == lon_idx else ""
            print(f"{lon:<10.4f} {u:<12.2f} {v:<12.2f} {u_diff:<12.2f}{marker}")
        
        print("-" * 50)
        
        # Check latitude variation at same longitude
        print(f"\nLatitude variation at longitude {gfs.lon_grid[lon_idx]:.4f}:")
        print(f"{'Lat':<10} {'U (m/s)':<12} {'V (m/s)':<12} {'U diff':<12}")
        print("-" * 50)
        
        base_u = u_data[lat_idx, lon_idx]
        for i in range(max(0, lat_idx-5), min(len(gfs.lat_grid), lat_idx+6)):
            lat = gfs.lat_grid[i]
            u = u_data[i, lon_idx]
            v = v_data[i, lon_idx]
            u_diff = u - base_u
            
            marker = " <-- ORIGIN" if i == lat_idx else ""
            print(f"{lat:<10.4f} {u:<12.2f} {v:<12.2f} {u_diff:<12.2f}{marker}")
        
        print("-" * 50)
        
        # Summary
        u_range_lon = np.max(u_data[lat_idx, :]) - np.min(u_data[lat_idx, :])
        u_range_lat = np.max(u_data[:, lon_idx]) - np.min(u_data[:, lon_idx])
        
        print(f"\nWind variation:")
        print(f"  U component range (longitude): {u_range_lon:.2f} m/s")
        print(f"  U component range (latitude): {u_range_lat:.2f} m/s")
        
        if u_range_lon < 1.0:
            print(f"\n⚠ CRITICAL: Very little longitude variation in wind!")
            print(f"  U varies by only {u_range_lon:.2f} m/s across longitude")
            print(f"  This means particles spreading east-west get nearly identical wind")
            print(f"  This is why they all move eastward together!")
        else:
            print(f"\n✓ Wind varies with longitude ({u_range_lon:.2f} m/s range)")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    check_gfs_grid()

