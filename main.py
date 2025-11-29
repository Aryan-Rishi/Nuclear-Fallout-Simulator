from src.simulation import FalloutSimulation
from src.grid import GridMapper

def main():
    # Simulation Parameters
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    # Weather Settings
    IS_RAINING = True  # Set to True to enable rain
    RAIN_INTENSITY_MMPH = 5.0  # Moderate rain (mm/hr)
    
    # 1. Setup
    rain_val = RAIN_INTENSITY_MMPH if IS_RAINING else 0.0
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=2000,
        rain_mmph=rain_val
    )
    
    # 2. Run
    sim.run()
    
    # 3. Visualize
    mapper = GridMapper()
    
    # Plot 1: Airborne particles over time
    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history)
    
    # Plot 2: Spatial distribution of all particles
    mapper.plot_particle_positions(sim.particles, ORIGIN_LAT, ORIGIN_LON)
    
    # Plot 3: Original deposition map
    mapper.plot_deposition(sim.particles)

if __name__ == "__main__":
    main()
