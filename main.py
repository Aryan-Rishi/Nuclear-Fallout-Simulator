import os
import time
from src.simulation import FalloutSimulation
from src.grid import GridMapper
from src.wind import WindGrid
import numpy as np

def generate_wind_data():
    """
    Generates synthetic 4D wind data for the UK region.
    """
    # Grid dimensions
    lat_min, lat_max = 49.0, 61.0
    lon_min, lon_max = -10.0, 3.0
    alt_max = 20000.0
    time_max = 3600 * 5  # 5 hours
    
    # Create coordinate arrays
    lats = np.linspace(lat_min, lat_max, 20)
    lons = np.linspace(lon_min, lon_max, 20)
    alts = np.linspace(0, alt_max, 10)
    times = np.linspace(0, time_max, 6) # Every hour
    
    # Create meshgrid for broadcasting (T, Z, Y, X)
    # Note: We'll construct the data manually to have control
    
    shape = (len(times), len(alts), len(lats), len(lons))
    
    u_grid = np.zeros(shape)
    v_grid = np.zeros(shape)
    w_grid = np.zeros(shape)
    
    # Fill with some realistic pattern
    # Westerly winds (positive u) increasing with altitude
    # Some variation with time and latitude
    
    for t_idx, t in enumerate(times):
        for z_idx, z in enumerate(alts):
            # Wind speed increases with altitude (log profile approx)
            speed = 5.0 + 20.0 * (z / alt_max)
            
            # Direction changes slightly with altitude (Ekman spiral effect)
            # Surface: 270 deg (West), High: 250 deg
            angle_rad = np.radians(270 - 20 * (z / alt_max))
            
            # Add some time variation (rotation)
            angle_rad += np.radians(10 * np.sin(t / time_max * 2 * np.pi))
            
            u_comp = speed * np.cos(angle_rad) # Note: meteorological wind direction is "from", but we want vector components
            # Actually, standard math angle 0 is East, 90 is North.
            # Westerly wind comes FROM West, blows TO East. So angle 0.
            # Let's just set components directly.
            
            # Base Westerly flow (blowing East)
            u_base = 5.0 + 30.0 * (z / alt_max)**0.5
            v_base = 2.0 * np.sin(lats[:, None] * 0.1) # Slight meridional wave
            
            # Add to grid (broadcasting over lat/lon)
            # We need to be careful with shapes.
            # u_grid[t, z, :, :] is (Lat, Lon)
            
            # Create 2D fields for this level
            u_field = np.full((len(lats), len(lons)), u_base)
            v_field = np.full((len(lats), len(lons)), 0.0)
            
            # Add a "storm" or variation
            # Vortex centered at some moving location
            center_lat = 55.0 + np.sin(t/3600)*2
            center_lon = -4.0 + t/3600
            
            Y, X = np.meshgrid(lats, lons, indexing='ij')
            dist = np.sqrt((X - center_lon)**2 + (Y - center_lat)**2)
            
            # Vortex velocity
            vortex_speed = 10.0 * np.exp(-dist**2 / 4.0)
            angle = np.arctan2(Y - center_lat, X - center_lon)
            
            u_vortex = -vortex_speed * np.sin(angle)
            v_vortex = vortex_speed * np.cos(angle)
            
            u_grid[t_idx, z_idx, :, :] = u_field + u_vortex
            v_grid[t_idx, z_idx, :, :] = v_field + v_vortex + v_base
            
            # Small vertical wind
            w_grid[t_idx, z_idx, :, :] = 0.1 * np.sin(X) * np.cos(Y)

    return WindGrid(times, alts, lats, lons, u_grid, v_grid, w_grid)

def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    # Weather Settings
    IS_RAINING = True  # Set to True to enable rain
    RAIN_INTENSITY_MMPH = 5.0  # Heavy rain (mm/hr)

    print(f"\n{'='*60}")
    print(f"NUCLEAR FALLOUT SIMULATION")
    print(f"{'='*60}")
    print(f"Yield: {YIELD_KT:,} kt ({YIELD_KT/1000:.1f} Mt)")
    print(f"Origin: ({ORIGIN_LAT}, {ORIGIN_LON})")
    
    # Calculate expected cloud dimensions
    h_top = 20000 * (YIELD_KT**0.2)
    h_bottom = h_top * 0.6
    r_max = 1000 * (YIELD_KT**0.3)
    speed_radial = 50.0 * (YIELD_KT**0.15)
    speed_vertical = 30.0 * (YIELD_KT**0.12)
    
    print(f"\nExpected Cloud Dimensions:")
    print(f"  Top altitude: {h_top/1000:.1f} km")
    print(f"  Bottom altitude: {h_bottom/1000:.1f} km")
    print(f"  Vertical range: {(h_top-h_bottom)/1000:.1f} km")
    print(f"  Initial radius: {r_max/1000:.1f} km")
    print(f"  Initial horizontal velocity: {speed_radial:.1f} m/s")
    print(f"  Initial vertical velocity: {speed_vertical:.1f} m/s")
    print(f"{'='*60}\n")
    
    # 1. Setup
    print("Loading Wind Data (Real GFS if available, else synthetic)...")
    from src.data_loader import load_wind_data
    wind_model = load_wind_data()
    
    rain_val = RAIN_INTENSITY_MMPH if IS_RAINING else 0.0
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=5000,
        rain_mmph=rain_val,
        wind_model=wind_model
    )
    
    # 2. Run (save snapshots every 1 step to capture all intermediate states)
    # Increase snapshot_interval to avoid too many snapshots for long runs (e.g. 5000 steps)
    # Aim for ~100 snapshots total
    snapshot_int = 5  
    sim.run(snapshot_interval=snapshot_int)
    
    # 3. Visualize
    mapper = GridMapper()
    
    # Generate dynamic filenames
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)
    
    # Get current timestamp format: YYYYMMDD_HHMMSS
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    
    # Determine prefix: 'r' for rain, 'd' for dry
    prefix = "r" if IS_RAINING else "d"
    
    # Format: PREFIX_TIMESTAMP_INDEX_NAME.png
    f_airborne = os.path.join(output_dir, f"{prefix}_{timestamp}_01_airborne_over_time.png")
    f_positions = os.path.join(output_dir, f"{prefix}_{timestamp}_02_particle_positions.png")
    f_3d_time = os.path.join(output_dir, f"{prefix}_{timestamp}_03_3d_evolution.png")
    f_deposition = os.path.join(output_dir, f"{prefix}_{timestamp}_04_fallout_map.png")
    f_map = os.path.join(output_dir, f"{prefix}_{timestamp}_05_trajectories_map.png")
    
    # Plot 1: Airborne particles over time
    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history, filename=f_airborne)
    
    # Plot 2: Spatial distribution of all particles (2D)
    mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename=f_positions)
    
    # Plot 3: 3D time evolution showing particles falling over time
    mapper.plot_3d_time_evolution(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, filename=f_3d_time)
    
    # Plot 4: Deposition Map
    mapper.plot_deposition(sim.particles, filename=f_deposition)
    
    # Plot 5: Trajectories (Plain Lat/Lon)
    mapper.plot_trajectories_plain(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, filename=f_map)

if __name__ == "__main__":
    main()
