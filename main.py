import os
import time
from src.simulation import FalloutSimulation
from src.grid import GridMapper

def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    # Weather Settings
    IS_RAINING = True  # Set to True to enable rain
    RAIN_INTENSITY_MMPH = 15.0  # Heavy rain (mm/hr)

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
    rain_val = RAIN_INTENSITY_MMPH if IS_RAINING else 0.0
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=2000,
        rain_mmph=rain_val
    )
    
    # 2. Run (save snapshots every 1 step to capture all intermediate states)
    sim.run(snapshot_interval=1)
    
    # 3. Visualize
    mapper = GridMapper()
    
    # Generate dynamic filenames
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)
    
    # Get current timestamp format: YYYYMMDD_HHMMSS
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    
    suffix = f"rain_{rain_val}mmph" if IS_RAINING else "dry"
    
    # Combine timestamp and suffix for unique filenames
    f_airborne = os.path.join(output_dir, f"airborne_over_time_{suffix}_{timestamp}.png")
    f_positions = os.path.join(output_dir, f"particle_positions_{suffix}_{timestamp}.png")
    f_3d_time = os.path.join(output_dir, f"particle_positions_3d_time_evolution_{suffix}_{timestamp}.png")
    f_deposition = os.path.join(output_dir, f"fallout_map_{suffix}_{timestamp}.png")
    
    # Plot 1: Airborne particles over time
    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history, filename=f_airborne)
    
    # Plot 2: Spatial distribution of all particles (2D)
    mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON, filename=f_positions)
    
    # Plot 3: 3D time evolution showing particles falling over time
    mapper.plot_3d_time_evolution(sim.particle_snapshots, ORIGIN_LAT, ORIGIN_LON, filename=f_3d_time)
    
    # Plot 4: Deposition Map
    mapper.plot_deposition(sim.particles, filename=f_deposition)

if __name__ == "__main__":
    main()
