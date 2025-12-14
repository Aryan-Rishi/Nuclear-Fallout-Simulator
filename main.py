import os
import time
import glob
from src.simulation import FalloutSimulation
from src.grid import GridMapper
from datetime import datetime, timedelta


def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    # GFS Data Date Selection - Automatically use yesterday's data
    yesterday = datetime.now() - timedelta(days=1)
    GFS_DATE = yesterday.strftime("%Y%m%d")
    
    # Check if we have the data
    gfs_data_dir = "gfs_data"
    gfs_pattern = os.path.join(gfs_data_dir, f"gfs_{GFS_DATE}_*.grib2")
    gfs_files = glob.glob(gfs_pattern)
    
    if len(gfs_files) < 24:
        print(f"Insufficient GFS data for {GFS_DATE} ({len(gfs_files)} files found). Downloading...")
        try:
            from src.wind_downloader import download_gfs
            download_gfs(GFS_DATE)
        except Exception as e:
            print(f"Failed to download wind data: {e}")
            # Continue anyway, simulation will likely fail or use partial data
    else:
        print(f"Found {len(gfs_files)} GFS files for {GFS_DATE}.")
    
    # Weather Settings
    # Rain Modes: "none", "constant", "5mm", "10mm", "20mm", "30mm", "50mm"
    # All modes provide constant rain across the globe (same intensity everywhere below cloud base)
    RAIN_MODE = "none"  # Options: "none", "constant", "5mm", "10mm", "20mm", "30mm", "50mm"
    RAIN_INTENSITY_MMPH = 0  # mm/hr (used only for "constant" mode)
    
    # Wind Settings
    # All wind is now "realtime" from GFS
    WIND_SPEED = 10.0  # Unused in realtime mode but kept for compatibility
    WIND_DIRECTION = 270.0  # Unused in realtime mode but kept for compatibility
    WIND_MODE = "realtime"

    print(f"\n{'='*60}")
    print(f"NUCLEAR FALLOUT SIMULATION")
    print(f"{'='*60}")
    print(f"Yield: {YIELD_KT:,} kt ({YIELD_KT/1000:.1f} Mt)")
    print(f"Origin: ({ORIGIN_LAT}, {ORIGIN_LON})")
    if GFS_DATE:
        print(f"GFS Data Date: {GFS_DATE}")
    else:
        print(f"GFS Data Date: All available dates")
    
    # Calculate expected cloud dimensions (matching actual implementation)
    # Based on Glasstone & Dolan (1977) "The Effects of Nuclear Weapons"
    # Formula: h = 12.5 * Y^0.4 km (Y in megatons)
    # Source: Glasstone, S., & Dolan, P. J. (1977). The Effects of Nuclear Weapons (3rd ed.).
    # Note: This formula works well for megaton yields but underestimates kiloton yields.
    yield_mt = YIELD_KT / 1000.0
    
    # Height scaling: Glasstone & Dolan formula
    h_cap = 12500 * (yield_mt**0.4)  # Cap/top height in meters
    h_stem = h_cap * 0.3               # Stem height (bottom of cap) - ~30% of total
    
    # Width scaling: Based on empirical observations
    width_top = 7870 * (yield_mt**0.65)  # Top width in meters
    width_base = 3150 * (yield_mt**0.65)  # Base width in meters
    
    # Cloud radius (average of top and base)
    r_cloud = (width_top + width_base) / 4.0  # Average radius
    
    # Initial velocities (matching actual implementation)
    speed_radial = 15.0 * (yield_mt**(1.0/6.0))  # Horizontal velocity ~20-30 m/s for megaton range
    speed_vertical = 0.0  # Initial vertical velocity is 0 (handled by Stokes' Law)
    
    print(f"\nExpected Cloud Dimensions:")
    print(f"  Top altitude (cap): {h_cap/1000:.1f} km")
    print(f"  Bottom altitude (stem): {h_stem/1000:.1f} km")
    print(f"  Vertical range: {(h_cap-h_stem)/1000:.1f} km")
    print(f"  Top width: {width_top/1000:.1f} km")
    print(f"  Base width: {width_base/1000:.1f} km")
    print(f"  Average cloud radius: {r_cloud/1000:.1f} km")
    print(f"  Initial horizontal velocity: {speed_radial:.1f} m/s")
    print(f"  Initial vertical velocity: {speed_vertical:.1f} m/s (handled by Stokes' Law)")
    print(f"{'='*60}\n")
    
    # 1. Setup
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=2000,
        rain_mode=RAIN_MODE,
        rain_intensity_mmph=RAIN_INTENSITY_MMPH,
        wind_speed=WIND_SPEED,
        wind_direction=WIND_DIRECTION,
        wind_mode="realtime",
        use_real_wind=True,
        use_real_rain=False,  # No longer used - API removed
        gfs_date=GFS_DATE  # Optional date filter for GFS data
    )

    # 2. run
    snapshot_int = 1
    sim.run(snapshot_interval=snapshot_int)

    # 3. visualize
    mapper = GridMapper()
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    
    # Determine prefix: 'r' for rain, 'd' for dry, 'w' for wind
    prefix = "r" if RAIN_MODE != "none" else ("w" if WIND_MODE != "none" else "d")
    
    # Format: PREFIX_TIMESTAMP_INDEX_NAME.png
    f_airborne = os.path.join(output_dir, f"{prefix}_{timestamp}_01_airborne_over_time.png")
    f_world_map = os.path.join(output_dir, f"{prefix}_{timestamp}_02_world_map.png")
    
    # Plot 1: Airborne particles over time
    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history, filename=f_airborne)
    
    # Plot 2: Modern World Map with proper geographic projection
    mapper.plot_world_map_deposition(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename=f_world_map)
    
    # Plot 3: Time-lapse maps showing deposition progression (static images)
    print("\nGenerating time-lapse deposition maps (static images)...")
    
    # Static images at specific time intervals: 2, 6, 12, 24 hours
    time_intervals_hours = [2, 6, 12, 24]
    
    mapper.plot_time_lapse_deposition(
        sim.particle_snapshots, 
        ORIGIN_LAT, 
        ORIGIN_LON,
        time_intervals_hours=time_intervals_hours,
        output_dir=output_dir,
        prefix=prefix,
        use_fixed_extent=False,  # Each frame uses its own extent
        animation_mode=False  # Static images
    )
    
    # Plot 4: Generate animation frames (separate from static images)
    # COMMENTED OUT: Animation frame generation and GIF creation for world map deposition
    # print("\nGenerating animation frames (every 10 minutes, fixed grid)...")
    # 
    # # Generate frames every 10 minutes for smooth 60fps animation
    # # This creates 144 frames (24 hours * 6 frames per hour)
    # max_time_hours = 24.0
    # animation_intervals_10min = [i * 10.0 / 60.0 for i in range(1, int(max_time_hours * 6) + 1)]  # Every 10 minutes
    # # Limit to 24 hours
    # animation_intervals_10min = [t for t in animation_intervals_10min if t <= max_time_hours]
    # 
    # print(f"Generating {len(animation_intervals_10min)} animation frames...")
    # 
    # animation_frame_files = mapper.plot_time_lapse_deposition(
    #     sim.particle_snapshots, 
    #     ORIGIN_LAT, 
    #     ORIGIN_LON,
    #     time_intervals_hours=animation_intervals_10min,
    #     output_dir=output_dir,
    #     prefix=prefix,
    #     use_fixed_extent=True,  # Use fixed map extent for consistent animation
    #     animation_mode=True  # Mark as animation frames
    # )
    # 
    # # Create animation from frames at 60fps
    # if animation_frame_files:
    #     print("\nCreating deposition animation (60fps)...")
    #     animation_file = mapper.create_deposition_animation(
    #         animation_frame_files,
    #         output_dir=output_dir,
    #         prefix=prefix,
    #         timestamp=timestamp,
    #         fps=60,  # 60fps for smooth animation
    #         delete_frames_after_animation=True  # Delete individual frames after GIF creation
    #     )
    #     if animation_file:
    #         print(f"Animation saved: {animation_file}")
    
    # Plot 5: Generate 3D perspective map visualization (DISABLED)
    # Shows particles falling from high altitude to ground, viewed at 35-degree angle
    # print("\nGenerating 3D perspective map visualization (particles falling from altitude)...")
    # mapper.plot_3d_perspective_animation(
    #     sim.particle_snapshots,
    #     ORIGIN_LAT,
    #     ORIGIN_LON,
    #     time_intervals_hours=time_intervals_hours,  # Use same intervals as world map: [2, 6, 12, 24] hours
    #     output_dir=output_dir,
    #     prefix=prefix,
    #     fps=60,
    #     format="gif"
    # )
    
    # Plot 6: New mapping procedures (DISABLED - specific plots removed per user request)
    # print("\n=== Generating New Mapping Visualizations ===")
    
    # Basic deposition map (DISABLED)
    # f_deposition = os.path.join(output_dir, f"{prefix}_{timestamp}_03_deposition.png")
    # mapper.plot_deposition(sim.particles, filename=f_deposition)
    
    # 2D particle positions (DISABLED)
    # f_positions_2d = os.path.join(output_dir, f"{prefix}_{timestamp}_04_particle_positions_2d.png")
    # mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename=f_positions_2d)
    
    # 3D particle positions (DISABLED)
    # f_positions_3d = os.path.join(output_dir, f"{prefix}_{timestamp}_05_particle_positions_3d.png")
    # mapper.plot_3d_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename=f_positions_3d)
    
    # 3D time evolution (DISABLED)
    # f_time_evolution = os.path.join(output_dir, f"{prefix}_{timestamp}_06_particle_positions_3d_time_evolution.png")
    # mapper.plot_3d_time_evolution(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, filename=f_time_evolution)
    
    # 3D geographic snapshots
    print("\nGenerating 3D geographic snapshots...")
    mapper.plot_3d_geographic_snapshots(
        sim.particle_snapshots, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_snapshots=5,
        output_dir=output_dir,
        prefix=f"{prefix}_{timestamp}_geographic_3d"
    )
    
    # 4. Print Deposition Statistics
    sim.print_deposition_statistics()

if __name__ == "__main__":
    main()
