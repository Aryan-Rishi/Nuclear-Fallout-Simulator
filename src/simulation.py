from src.particles import ParticleManager
from src.config import DT, MAX_TIME_STEPS
import numpy as np


class FalloutSimulation:
    """
    Orchestrator for the simulation.
    """

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000, rain_mmph=0.0, wind_model=None):
        self.particles = ParticleManager()
        self.wind = wind_model
        self.rain_mmph = rain_mmph

        # initialise
        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0
        
        # Track simulation history
        self.time_history = []
        self.airborne_history = []
        
        # Store particle snapshots for 3D time-lapse visualization
        self.particle_snapshots = []
        if self.rain_mmph > 0:
            print(f"Weather Condition: RAIN (Intensity: {self.rain_mmph} mm/h)")
        else:
            print("Weather Condition: DRY")

    def run(self, snapshot_interval=5):
        """
        Runs the main time loop.
        
        Args:
            snapshot_interval: Save particle positions every N steps for 3D visualization
        """
        print("Starting Simulation...")

        for step in range(MAX_TIME_STEPS):
            # Track current state
            active_count = np.sum(self.particles.active)
            self.time_history.append(self.time_elapsed)
            self.airborne_history.append(active_count)
            
            # Save snapshot for 3D time-lapse
            if step % snapshot_interval == 0:
                snapshot = {
                    'step': step,
                    'time': self.time_elapsed,
                    'lats': self.particles.lats.copy(),
                    'lons': self.particles.lons.copy(),
                    'alts': self.particles.alts.copy(),
                    'active': self.particles.active.copy(),
                    'airborne_count': active_count
                }
                self.particle_snapshots.append(snapshot)
            
            # Check if all particles are deposited
            if not np.any(self.particles.active):
                print(f"All particles deposited at t={self.time_elapsed:.1f}s")
                # Save final state as last snapshot
                if len(self.particle_snapshots) == 0 or self.particle_snapshots[-1]['step'] != step:
                    snapshot = {
                        'step': step,
                        'time': self.time_elapsed,
                        'lats': self.particles.lats.copy(),
                        'lons': self.particles.lons.copy(),
                        'alts': self.particles.alts.copy(),
                        'active': self.particles.active.copy(),
                        'airborne_count': 0
                    }
                    self.particle_snapshots.append(snapshot)
                break

            # Update Physics
            if self.wind:
                self.wind.update(self.time_elapsed)
            self.particles.update(DT, self.wind, self.rain_mmph)
            self.time_elapsed += DT

            if step % 10 == 0:
                print(
                    f"Step {step}: t={self.time_elapsed:.1f}s, Airborne={active_count}"
                )

        print("Simulation Complete.")
