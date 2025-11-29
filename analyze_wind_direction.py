"""
Analyze how particles move relative to wind direction.
"""
import numpy as np
from src.simulation import FalloutSimulation

def analyze_wind_vs_displacement():
    """
    Run simulation and analyze particle displacement relative to wind direction.
    """
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    print("\n" + "="*70)
    print("WIND DIRECTION vs PARTICLE DISPLACEMENT ANALYSIS")
    print("="*70)
    
    # Run simulation
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=2000,
        rain_mmph=0.0
    )
    sim.run(snapshot_interval=5)
    
    # Get deposited particles (not active)
    deposited_mask = ~sim.particles.active
    deposited_lats = sim.particles.lats[deposited_mask]
    deposited_lons = sim.particles.lons[deposited_mask]
    
    # Calculate displacement from origin
    dlat = deposited_lats - ORIGIN_LAT
    dlon = deposited_lons - ORIGIN_LON
    
    # Convert to approximate meters (at London's latitude)
    dlat_m = dlat * 111000  # 1 degree lat ≈ 111 km
    dlon_m = dlon * 111000 * np.cos(np.radians(ORIGIN_LAT))  # adjusted for latitude
    
    # Displacement angle (0° = East, 90° = North, 180° = West, 270° = South)
    displacement_angle = np.degrees(np.arctan2(dlat_m, dlon_m))  # -180 to 180
    
    # Get average wind direction at surface (approximate for deposited particles)
    # Sample wind at 100m altitude
    sample_wind_u, sample_wind_v, _ = sim.wind.get_wind_at(
        np.array([ORIGIN_LAT]), 
        np.array([ORIGIN_LON]), 
        np.array([100.0]),  # Near surface
        0.0  # Initial time
    )
    
    # Wind direction (meteorological convention: direction wind is FROM)
    # Convert to direction wind is GOING TO for comparison
    wind_angle = np.degrees(np.arctan2(sample_wind_v[0], sample_wind_u[0]))
    
    print(f"\n📍 Origin: ({ORIGIN_LAT:.4f}, {ORIGIN_LON:.4f})")
    print(f"\n🌬️  WIND at Origin (100m altitude):")
    print(f"   U-component (East): {sample_wind_u[0]:.2f} m/s")
    print(f"   V-component (North): {sample_wind_v[0]:.2f} m/s")
    print(f"   Direction (toward): {wind_angle:.1f}°")
    print(f"   Speed: {np.sqrt(sample_wind_u[0]**2 + sample_wind_v[0]**2):.2f} m/s")
    
    print(f"\n📊 PARTICLE DEPOSITION ANALYSIS:")
    print(f"   Total particles: {len(sim.particles.lats)}")
    print(f"   Deposited: {np.sum(deposited_mask)} ({100*np.sum(deposited_mask)/len(sim.particles.lats):.1f}%)")
    print(f"   Still airborne: {np.sum(~deposited_mask)} ({100*np.sum(~deposited_mask)/len(sim.particles.lats):.1f}%)")
    
    # Calculate angular difference between wind and each particle's displacement
    angular_diff = displacement_angle - wind_angle
    # Normalize to -180 to 180
    angular_diff = (angular_diff + 180) % 360 - 180
    
    # Categorize by direction relative to wind
    with_wind = np.abs(angular_diff) < 45  # Within 45° of wind direction
    perpendicular = (np.abs(angular_diff) >= 45) & (np.abs(angular_diff) < 135)
    against_wind = np.abs(angular_diff) >= 135  # More than 135° from wind (opposite)
    
    print(f"\n🎯 DIRECTIONAL DISTRIBUTION:")
    print(f"   With wind (±45°): {np.sum(with_wind)} ({100*np.sum(with_wind)/len(angular_diff):.1f}%)")
    print(f"   Cross-wind (45-135°): {np.sum(perpendicular)} ({100*np.sum(perpendicular)/len(angular_diff):.1f}%)")
    print(f"   Against wind (>135°): {np.sum(against_wind)} ({100*np.sum(against_wind)/len(angular_diff):.1f}%)")
    
    # Calculate distances
    distances = np.sqrt(dlat_m**2 + dlon_m**2) / 1000.0  # km
    
    print(f"\n📏 DISPLACEMENT DISTANCES:")
    print(f"   Mean: {np.mean(distances):.1f} km")
    print(f"   Median: {np.median(distances):.1f} km")
    print(f"   Max: {np.max(distances):.1f} km")
    print(f"   Min: {np.min(distances):.1f} km")
    
    # Distances by direction category
    if np.sum(with_wind) > 0:
        print(f"\n   With wind - Mean distance: {np.mean(distances[with_wind]):.1f} km")
    if np.sum(perpendicular) > 0:
        print(f"   Cross-wind - Mean distance: {np.mean(distances[perpendicular]):.1f} km")
    if np.sum(against_wind) > 0:
        print(f"   Against wind - Mean distance: {np.mean(distances[against_wind]):.1f} km")
    
    print("\n" + "="*70 + "\n")
    
    return sim, wind_angle

if __name__ == "__main__":
    sim, wind_angle = analyze_wind_vs_displacement()

