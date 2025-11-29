from src.simulation import FalloutSimulation
from src.grid import GridMapper

def main():
    # Simulation Parameters
    YIELD_KT = 15.0
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    # 1. Setup
    sim = FalloutSimulation(YIELD_KT, ORIGIN_LAT, ORIGIN_LON, num_particles=2000)
    
    # 2. Run
    sim.run()
    
    # 3. Visualize
    mapper = GridMapper()
    mapper.plot_deposition(sim.particles)

if __name__ == "__main__":
    main()
