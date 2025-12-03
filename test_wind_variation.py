"""
Test script to check if particles at same location get different wind values.
This helps diagnose why plume might not be spreading.
"""

import numpy as np
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    from src.wind import WindModel
    from src.real_wind_data import RealWindData
    print("✓ Imports successful")
except ImportError as e:
    print(f"✗ Import error: {e}")
    sys.exit(1)

def test_wind_variation():
    """Test if particles at same location get different wind."""
    
    print("=" * 80)
    print("WIND VARIATION TEST")
    print("=" * 80)
    print()
    
    # Test location (London)
    test_lat = 51.5
    test_lon = 0.0
    test_alt = 5000.0  # 5 km
    
    print(f"Test location: {test_lat}°N, {test_lon}°E, {test_alt/1000:.1f} km altitude")
    print()
    
    # Test 1: Check GFS wind variation
    print("Test 1: GFS Wind Variation (Same Location)")
    print("-" * 80)
    
    try:
        # Try to load GFS data
        gfs_dir = "gfs_data"
        if os.path.exists(gfs_dir) and os.listdir(gfs_dir):
            real_wind = RealWindData(test_lat, test_lon, gfs_data_dir=gfs_dir)
            wind_model = WindModel(mode="realtime", use_real_data=True,
                                   origin_lat=test_lat, origin_lon=test_lon)
            
            # Same location, same altitude - multiple particles
            n_particles = 10
            lats = np.array([test_lat] * n_particles)
            lons = np.array([test_lon] * n_particles)
            alts = np.array([test_alt] * n_particles)
            
            u, v, w = wind_model.get_wind_at(lats, lons, alts, time_seconds=0)
            
            print(f"Number of particles: {n_particles}")
            print(f"U component: mean={np.mean(u):.4f} m/s, std={np.std(u):.4f} m/s")
            print(f"V component: mean={np.mean(v):.4f} m/s, std={np.std(v):.4f} m/s")
            print(f"W component: mean={np.mean(w):.4f} m/s, std={np.std(w):.4f} m/s")
            print()
            
            if np.std(u) < 0.001 and np.std(v) < 0.001:
                print("⚠️  PROBLEM: All particles get IDENTICAL wind!")
                print("   This prevents natural plume spreading.")
                print("   Solution: Add sub-grid scale wind variation")
            else:
                print("✓ Particles get different wind (good)")
            
            print()
            print("Individual particle winds:")
            for i in range(min(5, n_particles)):
                print(f"  Particle {i}: u={u[i]:.4f}, v={v[i]:.4f}, speed={np.sqrt(u[i]**2+v[i]**2):.4f} m/s")
            
        else:
            print("⚠️  GFS data directory not found or empty")
            print(f"   Looking for: {gfs_dir}")
            print("   Skipping GFS test")
    
    except Exception as e:
        print(f"✗ Error testing GFS wind: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("=" * 80)
    print("Test 2: Turbulence Variation")
    print("=" * 80)
    print()
    
    # Test turbulence
    from src.config import (
        TURBULENCE_BASE_TROPOSPHERE,
        TURBULENCE_WIND_SCALING,
        CROSS_WIND_ENHANCEMENT,
    )
    
    # Simulate turbulence for particles
    wind_speed = 10.0  # m/s
    base_turb = TURBULENCE_BASE_TROPOSPHERE
    sigma_along = base_turb + TURBULENCE_WIND_SCALING * wind_speed
    sigma_cross = sigma_along * CROSS_WIND_ENHANCEMENT
    
    print(f"Turbulence parameters:")
    print(f"  Base troposphere: {base_turb} m/s")
    print(f"  Wind scaling: {TURBULENCE_WIND_SCALING}")
    print(f"  Cross-wind enhancement: {CROSS_WIND_ENHANCEMENT}x")
    print()
    print(f"At wind speed {wind_speed} m/s:")
    print(f"  Along-wind σ: {sigma_along:.2f} m/s")
    print(f"  Cross-wind σ: {sigma_cross:.2f} m/s")
    print()
    
    # Generate sample turbulence
    n_samples = 1000
    turbulence_along = np.random.normal(0, sigma_along, n_samples)
    turbulence_cross = np.random.normal(0, sigma_cross, n_samples)
    
    print(f"Turbulence statistics (n={n_samples}):")
    print(f"  Along-wind: mean={np.mean(turbulence_along):.4f}, std={np.std(turbulence_along):.4f} m/s")
    print(f"  Cross-wind: mean={np.mean(turbulence_cross):.4f}, std={np.std(turbulence_cross):.4f} m/s")
    print()
    
    # Calculate expected spread
    dt = 60.0  # 1 minute time step
    time_hours = 6.0
    n_steps = int(time_hours * 3600 / dt)
    
    # For random walk, spread scales as sqrt(n_steps) * sigma * dt
    along_spread_km = sigma_along * np.sqrt(n_steps) * dt / 1000.0
    cross_spread_km = sigma_cross * np.sqrt(n_steps) * dt / 1000.0
    
    print(f"Expected spread after {time_hours} hours ({n_steps} steps):")
    print(f"  Along-wind: {along_spread_km:.2f} km (1-sigma)")
    print(f"  Cross-wind: {cross_spread_km:.2f} km (1-sigma)")
    print(f"  Aspect ratio: {cross_spread_km/along_spread_km:.2f}:1")
    print()
    
    print("=" * 80)
    print("DIAGNOSIS")
    print("=" * 80)
    print()
    
    print("If plume is not spreading enough, likely causes:")
    print()
    print("1. ⚠️  Sub-grid wind variation missing")
    print("   - Particles at same location get identical GFS wind")
    print("   - Solution: Add 1-5% random variation per particle")
    print()
    print("2. ⚠️  Turbulence might not be strong enough")
    print(f"   - Current cross-wind σ: {sigma_cross:.2f} m/s")
    print(f"   - Expected 6h spread: {cross_spread_km:.2f} km")
    print("   - If this seems too small, increase turbulence")
    print()
    print("3. ⚠️  Turbulence correlation time missing")
    print("   - Current: Uncorrelated (white noise)")
    print("   - Real: Correlation time ~5 minutes")
    print("   - Solution: Add autoregressive turbulence")
    print()
    print("4. ⚠️  Distance-dependent dispersion missing")
    print("   - Current: Constant turbulence")
    print("   - Real: Spread increases with distance")
    print("   - Solution: Scale turbulence with travel distance")

if __name__ == "__main__":
    test_wind_variation()



