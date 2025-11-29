from src.simulation import FalloutSimulation
from src.grid import GridMapper

def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    RAIN_ENABLED = False  # Set to True to enable wet deposition
    
    print(f"\n{'='*60}")
    print(f"NUCLEAR FALLOUT SIMULATION")
    print(f"{'='*60}")
    print(f"Yield: {YIELD_KT:,} kt ({YIELD_KT/1000:.1f} Mt)")
    print(f"Origin: ({ORIGIN_LAT}, {ORIGIN_LON})")
    print(f"Rain: {'ENABLED' if RAIN_ENABLED else 'DISABLED'}")
    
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
    sim = FalloutSimulation(YIELD_KT, ORIGIN_LAT, ORIGIN_LON, num_particles=10000, rain_enabled=RAIN_ENABLED) # default 2000 particles
    
    # 2. Run (save snapshots every 1 step to capture all intermediate states)
    sim.run(snapshot_interval=1)
    
    # 4. Visualization
    print("Generating visualizations...")
    mapper = GridMapper()
    
    # Scatter Map
    mapper.plot_fallout_map(sim.particles, filename="fallout_map.png")
    
    # Heatmap (Grid Aggregation)
    grid_activity, extent = mapper.aggregate_grid(sim.particles, resolution_deg=0.1)
    if grid_activity is not None:
        mapper.plot_heatmap(grid_activity, extent, filename="fallout_heatmap.png")
    
    # Time Evolution
    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history)
    
    # 3D Plot
    mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename="particle_positions_3d_final.png")
    
    print("Simulation Complete.")

if __name__ == "__main__":
    main()
