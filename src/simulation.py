from src.particles import ParticleManager
from src.wind import WindModel
from src.config import DT, MAX_TIME_STEPS
import numpy as np


class FalloutSimulation:
    """
    Orchestrator for the simulation.
    """

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000, rain_mmph=0.0):
        self.particles = ParticleManager()
        self.wind = WindModel()
        self.rain_mmph = rain_mmph

        # initialise
        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0
        
        # Track simulation history
        self.time_history = []
        self.airborne_history = []
        
        if self.rain_mmph > 0:
            print(f"Weather Condition: RAIN (Intensity: {self.rain_mmph} mm/h)")
        else:
            print("Weather Condition: DRY")

    def run(self):
        """
        Runs the main time loop.
        """
        print("Starting Simulation...")

        for step in range(MAX_TIME_STEPS):
            # Track current state
            active_count = np.sum(self.particles.active)
            self.time_history.append(self.time_elapsed)
            self.airborne_history.append(active_count)
            
            # Check if all particles are deposited
            if not np.any(self.particles.active):
                print(f"All particles deposited at t={self.time_elapsed:.1f}s")
                break

            # Update Physics
            self.particles.update(DT, self.wind, self.rain_mmph)
            self.time_elapsed += DT

            if step % 10 == 0:
                print(
                    f"Step {step}: t={self.time_elapsed:.1f}s, Airborne={active_count}"
                )

        print("Simulation Complete.")
