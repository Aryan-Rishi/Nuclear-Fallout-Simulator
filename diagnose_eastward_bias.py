#!/usr/bin/env python3
"""
Diagnose why particles are moving predominantly eastward despite robust wind formatting.

This script checks:
1. What wind values particles are actually getting from GFS
2. Whether GFS wind has an eastward bias
3. Whether particles at different locations get different wind
4. Whether turbulence is sufficient for dispersion
5. Whether blast momentum is causing eastward bias
"""
import numpy as np
from src.wind import WindModel
from src.particles import ParticleManager

def diagnose_eastward_bias():
    """Diagnose eastward bias in particle movement."""
    
    print("="*70)
    print("DIAGNOSING EASTWARD BIAS IN PARTICLE MOVEMENT")
    print("="*70)
    
    origin_lat = 51.5074  # London
    origin_lon = -0.1278
    
    # Initialize wind model
    wind_model = WindModel(
        mode="realtime",
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        use_real_data=True
    )
    
    # Initialize particles (small number for testing)
    particles = ParticleManager()
    particles.initialise_cloud(
        yield_kt=50 * 1000,  # 50 Mt
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        num_particles=100
    )
    
    print(f"\n✓ Initialized {particles.num_particles} particles")
    print(f"  Origin: ({origin_lat}, {origin_lon})")
    
    # Test 1: Check initial wind values at origin
    print("\n" + "="*70)
    print("TEST 1: Initial Wind Values at Origin")
    print("="*70)
    
    initial_lats = particles.lats[:10]  # First 10 particles
    initial_lons = particles.lons[:10]
    initial_alts = particles.alts[:10]
    
    u_wind, v_wind, w_wind = wind_model.get_wind_at(
        initial_lats, initial_lons, initial_alts, time_seconds=0.0
    )
    
    print(f"\nWind at first 10 particles (near origin):")
    print(f"{'Particle':<12} {'Lat':<10} {'Lon':<10} {'Alt (km)':<12} {'U (m/s)':<12} {'V (m/s)':<12} {'Speed':<12} {'Dir':<12}")
    print("-" * 95)
    
    u_values = []
    v_values = []
    for i in range(10):
        u = u_wind[i]
        v = v_wind[i]
        speed = np.sqrt(u**2 + v**2)
        dir_rad = np.arctan2(-u, -v)
        dir_deg = np.degrees(dir_rad)
        if dir_deg < 0:
            dir_deg += 360
        
        u_values.append(u)
        v_values.append(v)
        
        print(f"{i:<12} {initial_lats[i]:<10.4f} {initial_lons[i]:<10.4f} {initial_alts[i]/1000:<12.2f} {u:<12.2f} {v:<12.2f} {speed:<12.2f} {dir_deg:<12.1f}")
    
    print("-" * 95)
    
    avg_u = np.mean(u_values)
    avg_v = np.mean(v_values)
    avg_speed = np.sqrt(avg_u**2 + avg_v**2)
    
    print(f"\nAverage wind at origin:")
    print(f"  U (eastward): {avg_u:.2f} m/s")
    print(f"  V (northward): {avg_v:.2f} m/s")
    print(f"  Speed: {avg_speed:.2f} m/s")
    
    if avg_u > 5.0:
        print(f"\n⚠ WARNING: Strong eastward bias detected!")
        print(f"  Average U = {avg_u:.2f} m/s (positive = eastward)")
        print(f"  This means GFS wind at origin is predominantly eastward")
    elif avg_u < -5.0:
        print(f"\n⚠ WARNING: Strong westward bias detected!")
        print(f"  Average U = {avg_u:.2f} m/s (negative = westward)")
    else:
        print(f"\n✓ No strong directional bias at origin")
    
    # Test 2: Check wind at different locations (simulating particle spread)
    print("\n" + "="*70)
    print("TEST 2: Wind at Different Locations (Simulating Particle Spread)")
    print("="*70)
    
    # Simulate particles spreading in different directions
    test_locations = [
        ("Origin", origin_lat, origin_lon),
        ("100 km East", origin_lat, origin_lon + 100/111.0),  # ~100 km east
        ("100 km West", origin_lat, origin_lon - 100/111.0),  # ~100 km west
        ("100 km North", origin_lat + 100/111.0, origin_lon),  # ~100 km north
        ("100 km South", origin_lat - 100/111.0, origin_lon),  # ~100 km south
        ("200 km East", origin_lat, origin_lon + 200/111.0),  # ~200 km east
        ("500 km East", origin_lat, origin_lon + 500/111.0),  # ~500 km east
    ]
    
    test_alt = 10000.0  # 10 km altitude
    time_0h = 0.0
    
    print(f"\nWind at different locations (altitude = {test_alt/1000:.1f} km, t=0h):")
    print(f"{'Location':<20} {'Lat':<10} {'Lon':<10} {'U (m/s)':<12} {'V (m/s)':<12} {'Speed':<12} {'Dir':<12}")
    print("-" * 95)
    
    u_at_locations = []
    v_at_locations = []
    
    for name, lat, lon in test_locations:
        u, v, w = wind_model.get_wind_at(
            np.array([lat]), np.array([lon]), np.array([test_alt]), time_0h
        )
        
        u_val = u[0]
        v_val = v[0]
        speed = np.sqrt(u_val**2 + v_val**2)
        dir_rad = np.arctan2(-u_val, -v_val)
        dir_deg = np.degrees(dir_rad)
        if dir_deg < 0:
            dir_deg += 360
        
        u_at_locations.append(u_val)
        v_at_locations.append(v_val)
        
        print(f"{name:<20} {lat:<10.4f} {lon:<10.4f} {u_val:<12.2f} {v_val:<12.2f} {speed:<12.2f} {dir_deg:<12.1f}")
    
    print("-" * 95)
    
    # Check if wind varies spatially
    u_unique = len(np.unique(np.round(u_at_locations, 1)))
    v_unique = len(np.unique(np.round(v_at_locations, 1)))
    
    print(f"\n✓ Wind variation across locations:")
    print(f"  Unique U values: {u_unique}/{len(test_locations)}")
    print(f"  Unique V values: {v_unique}/{len(test_locations)}")
    
    if u_unique == 1 and v_unique == 1:
        print(f"\n⚠ CRITICAL: All locations get the SAME wind!")
        print(f"  This means spatial interpolation is not working correctly.")
        print(f"  Particles at different locations should get different wind.")
    else:
        print(f"\n✓ Wind varies spatially - interpolation is working")
    
    # Test 3: Check wind over time
    print("\n" + "="*70)
    print("TEST 3: Wind at Origin Over Time")
    print("="*70)
    
    times_hours = [0, 6, 12, 18, 24]
    u_over_time = []
    v_over_time = []
    
    print(f"\nWind at origin over time:")
    print(f"{'Time (hrs)':<12} {'U (m/s)':<12} {'V (m/s)':<12} {'Speed':<12} {'Dir':<12}")
    print("-" * 60)
    
    for t_hours in times_hours:
        t_seconds = t_hours * 3600.0
        u, v, w = wind_model.get_wind_at(
            np.array([origin_lat]), np.array([origin_lon]), 
            np.array([test_alt]), t_seconds
        )
        
        u_val = u[0]
        v_val = v[0]
        speed = np.sqrt(u_val**2 + v_val**2)
        dir_rad = np.arctan2(-u_val, -v_val)
        dir_deg = np.degrees(dir_rad)
        if dir_deg < 0:
            dir_deg += 360
        
        u_over_time.append(u_val)
        v_over_time.append(v_val)
        
        print(f"{t_hours:<12} {u_val:<12.2f} {v_val:<12.2f} {speed:<12.2f} {dir_deg:<12.1f}")
    
    print("-" * 60)
    
    avg_u_time = np.mean(u_over_time)
    avg_v_time = np.mean(v_over_time)
    
    print(f"\nAverage wind over 24 hours:")
    print(f"  U (eastward): {avg_u_time:.2f} m/s")
    print(f"  V (northward): {avg_v_time:.2f} m/s")
    
    if avg_u_time > 5.0:
        print(f"\n⚠ STRONG EASTWARD BIAS IN GFS DATA!")
        print(f"  Average U over 24h = {avg_u_time:.2f} m/s")
        print(f"  This is REAL - GFS wind at mid-latitudes is predominantly westerly (eastward)")
        print(f"  This is expected for December in Northern Hemisphere mid-latitudes")
    
    # Test 4: Check blast momentum
    print("\n" + "="*70)
    print("TEST 4: Initial Blast Momentum")
    print("="*70)
    
    initial_vx = particles.vx[:10]
    initial_vy = particles.vy[:10]
    
    print(f"\nInitial blast velocities (first 10 particles):")
    print(f"{'Particle':<12} {'Vx (m/s)':<12} {'Vy (m/s)':<12} {'Speed':<12} {'Dir':<12}")
    print("-" * 60)
    
    for i in range(10):
        vx = initial_vx[i]
        vy = initial_vy[i]
        speed = np.sqrt(vx**2 + vy**2)
        dir_rad = np.arctan2(vy, vx)  # Note: no negative sign for blast direction
        dir_deg = np.degrees(dir_rad)
        if dir_deg < 0:
            dir_deg += 360
        
        print(f"{i:<12} {vx:<12.2f} {vy:<12.2f} {speed:<12.2f} {dir_deg:<12.1f}")
    
    print("-" * 60)
    
    avg_vx = np.mean(initial_vx)
    avg_vy = np.mean(initial_vy)
    
    print(f"\nAverage blast momentum:")
    print(f"  Vx (eastward): {avg_vx:.2f} m/s")
    print(f"  Vy (northward): {avg_vy:.2f} m/s")
    
    if abs(avg_vx) > 5.0 or abs(avg_vy) > 5.0:
        print(f"\n⚠ Blast momentum has directional bias!")
        print(f"  This could contribute to eastward movement")
    
    # Test 5: Check turbulence levels
    print("\n" + "="*70)
    print("TEST 5: Turbulence Levels")
    print("="*70)
    
    from src.config import (
        TURBULENCE_BASE_TROPOSPHERE,
        TURBULENCE_BASE_STRATOSPHERE,
        TURBULENCE_WIND_SCALING,
        CROSS_WIND_ENHANCEMENT
    )
    
    print(f"\nTurbulence configuration:")
    print(f"  Base troposphere: {TURBULENCE_BASE_TROPOSPHERE} m/s")
    print(f"  Base stratosphere: {TURBULENCE_BASE_STRATOSPHERE} m/s")
    print(f"  Wind scaling: {TURBULENCE_WIND_SCALING}")
    print(f"  Cross-wind enhancement: {CROSS_WIND_ENHANCEMENT}x")
    
    # Calculate typical turbulence for a particle
    typical_wind_speed = avg_speed
    typical_turb_along = TURBULENCE_BASE_TROPOSPHERE + TURBULENCE_WIND_SCALING * typical_wind_speed
    typical_turb_cross = typical_turb_along * CROSS_WIND_ENHANCEMENT
    
    print(f"\nTypical turbulence (wind speed = {typical_wind_speed:.1f} m/s):")
    print(f"  Along-wind: {typical_turb_along:.2f} m/s")
    print(f"  Cross-wind: {typical_turb_cross:.2f} m/s")
    print(f"  Cross-wind is {CROSS_WIND_ENHANCEMENT}x stronger for dispersion")
    
    # Compare turbulence to wind
    if typical_turb_cross < typical_wind_speed * 0.1:
        print(f"\n⚠ WARNING: Turbulence may be too weak!")
        print(f"  Cross-wind turbulence ({typical_turb_cross:.2f} m/s) is < 10% of wind speed ({typical_wind_speed:.2f} m/s)")
        print(f"  This may not be enough to create dispersion against strong eastward wind")
    
    # Summary
    print("\n" + "="*70)
    print("DIAGNOSIS SUMMARY")
    print("="*70)
    
    print("\nFindings:")
    print(f"  1. Average GFS wind U component: {avg_u_time:.2f} m/s")
    print(f"  2. Average GFS wind V component: {avg_v_time:.2f} m/s")
    print(f"  3. Cross-wind turbulence: {typical_turb_cross:.2f} m/s")
    print(f"  4. Wind spatial variation: {u_unique} unique U values across locations")
    
    print("\nPossible causes of eastward bias:")
    
    if avg_u_time > 5.0:
        print(f"  ✓ GFS wind itself has eastward bias ({avg_u_time:.2f} m/s)")
        print(f"    This is REAL - mid-latitude westerlies are common in December")
        print(f"    This is NOT a bug - it's the actual wind pattern")
    
    if typical_turb_cross < typical_wind_speed * 0.2:
        print(f"  ⚠ Turbulence may be insufficient to overcome wind bias")
        print(f"    Cross-wind turbulence ({typical_turb_cross:.2f} m/s) is weak compared to wind ({typical_wind_speed:.2f} m/s)")
    
    if u_unique == 1:
        print(f"  ⚠ CRITICAL: Spatial interpolation may not be working")
        print(f"    All locations get the same wind - this would cause clustering")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    diagnose_eastward_bias()

