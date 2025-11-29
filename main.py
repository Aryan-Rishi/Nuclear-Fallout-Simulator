from src.simulation import FalloutSimulation
from src.grid import GridMapper

def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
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
    sim = FalloutSimulation(YIELD_KT, ORIGIN_LAT, ORIGIN_LON, num_particles=2000)
    
    # 2. Run (save snapshots every 1 step to capture all intermediate states)
    sim.run(snapshot_interval=1)
    
    # 3. Visualize
    mapper = GridMapper()
    
    # Plot 1: Airborne particles over time
    # mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history)
    
    # # Plot 2: Spatial distribution of all particles (2D)
    # mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON)
    
    # # Plot 3: 3D time evolution showing particles falling over time
    # mapper.plot_3d_time_evolution(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON)
    
    # Plot 4: Geographic maps at 5 different time points (2D maps)
    # mapper.plot_geographic_snapshots(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, num_snapshots=5)
    
    # Plot 5: NEW - 3D geographic maps showing altitude over time
    mapper.plot_3d_geographic_snapshots(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, num_snapshots=5)

if __name__ == "__main__":
    main()
