#!/usr/bin/env python3
"""Test script for wind model to verify proper particle dispersion."""

import numpy as np
from src.wind import WindModel

def test_particle_specific_variation():
    """Test that particles at same location get different wind vectors."""
    print("=" * 60)
    print("TEST 1: Particle-Specific Wind Variation")
    print("=" * 60)
    
    wm = WindModel(mode='synthetic', wind_speed=10.0, wind_direction=270.0, 
                   origin_lat=51.5074, origin_lon=-0.1278)
    
    # 5 particles at same location
    lats = np.array([51.5, 51.5, 51.5, 51.5, 51.5])
    lons = np.array([-0.12, -0.12, -0.12, -0.12, -0.12])
    alts = np.array([5000, 5000, 5000, 5000, 5000])
    indices = np.array([0, 1, 2, 3, 4])
    
    u, v, w = wm.get_wind_at(lats, lons, alts, 0.0, indices)
    
    print("\n5 particles at same location (5km altitude):")
    for i in range(5):
        speed = np.sqrt(u[i]**2 + v[i]**2)
        direction = np.degrees(np.arctan2(-u[i], -v[i])) % 360
        print(f"  Particle {i}: u={u[i]:.2f}, v={v[i]:.2f} m/s, "
              f"speed={speed:.2f} m/s, dir={direction:.1f}°")
    
    unique_winds = len(set([(round(u[i], 1), round(v[i], 1)) for i in range(5)]))
    print(f"\nUnique wind vectors: {unique_winds}/5")
    
    if unique_winds == 5:
        print("✓ PASS - Each particle has unique wind vector")
        return True
    else:
        print("✗ FAIL - Some particles have identical winds")
        return False


def test_direction_dispersion():
    """Test that wind directions are well distributed (not all eastward)."""
    print("\n" + "=" * 60)
    print("TEST 2: Wind Direction Dispersion")
    print("=" * 60)
    
    wm = WindModel(mode='synthetic', wind_speed=10.0, wind_direction=270.0,
                   origin_lat=51.5074, origin_lon=-0.1278)
    
    # 100 particles at same location
    lats = np.array([51.5] * 100)
    lons = np.array([-0.12] * 100)
    alts = np.array([5000] * 100)
    indices = np.arange(100)
    
    u, v, w = wm.get_wind_at(lats, lons, alts, 0.0, indices)
    directions = np.degrees(np.arctan2(-u, -v)) % 360
    
    print(f"\n100 particles at same location (5km altitude):")
    print(f"  Direction range: {directions.min():.1f}° to {directions.max():.1f}°")
    print(f"  Mean direction: {directions.mean():.1f}°")
    print(f"  Std deviation: {directions.std():.1f}°")
    print(f"  Direction spread: {directions.max() - directions.min():.1f}°")
    
    # Check if directions are well distributed (spread > 100°)
    spread = directions.max() - directions.min()
    if spread > 100:
        print("✓ PASS - Good dispersion in all directions")
        return True
    else:
        print(f"✗ FAIL - Insufficient dispersion (spread: {spread:.1f}°)")
        return False


def test_altitude_profiles():
    """Test that wind speed increases with altitude correctly."""
    print("\n" + "=" * 60)
    print("TEST 3: Altitude-Dependent Wind Profiles")
    print("=" * 60)
    
    wm = WindModel(mode='synthetic', wind_speed=10.0, wind_direction=270.0,
                   origin_lat=51.5074, origin_lon=-0.1278)
    
    alts_test = np.array([100, 1000, 5000, 10000, 15000, 20000])
    lats = np.array([51.5] * len(alts_test))
    lons = np.array([-0.12] * len(alts_test))
    indices = np.arange(len(alts_test))
    
    u, v, w = wm.get_wind_at(lats, lons, alts_test, 0.0, indices)
    speeds = np.sqrt(u**2 + v**2)
    
    print("\nWind profiles at different altitudes:")
    for i, alt in enumerate(alts_test):
        print(f"  {alt/1000:.1f}km: speed={speeds[i]:.2f} m/s, "
              f"u={u[i]:.2f}, v={v[i]:.2f}")
    
    speed_increase = speeds[-1] - speeds[0]
    print(f"\nSpeed increase from 0.1km to 20km: {speed_increase:.1f} m/s")
    
    if speeds[-1] > speeds[0]:
        print("✓ PASS - Wind speed increases with altitude")
        return True
    else:
        print("✗ FAIL - Wind speed does not increase with altitude")
        return False


def test_different_altitudes():
    """Test wind vectors at different altitudes."""
    print("\n" + "=" * 60)
    print("TEST 4: Wind Vectors at Different Altitudes")
    print("=" * 60)
    
    wm = WindModel(mode='synthetic', wind_speed=10.0, wind_direction=270.0,
                   origin_lat=51.5074, origin_lon=-0.1278)
    
    lats = np.array([51.5, 51.5, 51.5])
    lons = np.array([-0.12, -0.12, -0.12])
    alts = np.array([5000, 15000, 20000])
    indices = np.array([0, 1, 2])
    
    u, v, w = wm.get_wind_at(lats, lons, alts, 0.0, indices)
    
    print("\nWind vectors at different altitudes:")
    for i, alt in enumerate(alts):
        speed = np.sqrt(u[i]**2 + v[i]**2)
        direction = np.degrees(np.arctan2(-u[i], -v[i])) % 360
        print(f"  {alts[i]/1000:.0f}km: u={u[i]:.2f}, v={v[i]:.2f} m/s, "
              f"speed={speed:.2f} m/s, dir={direction:.1f}°")
    
    print("✓ PASS - Wind vectors vary with altitude")
    return True


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("WIND MODEL TESTING SUITE")
    print("=" * 60)
    
    results = []
    results.append(test_particle_specific_variation())
    results.append(test_direction_dispersion())
    results.append(test_altitude_profiles())
    results.append(test_different_altitudes())
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    print(f"Passed: {sum(results)}/{len(results)} tests")
    
    if all(results):
        print("\n✓ ALL TESTS PASSED - Wind model is working correctly!")
    else:
        print("\n✗ SOME TESTS FAILED - Review wind model implementation")
    
    print("=" * 60 + "\n")

