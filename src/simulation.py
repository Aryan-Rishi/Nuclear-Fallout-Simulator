from src.particles import ParticleManager
from src.wind import WindModel
from src.config import DT, MAX_TIME_STEPS
import numpy as np


class FalloutSimulation:
    """
    orchestrator for the simulation.
    """

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000, rain_mmph=0.0):
        self.particles = ParticleManager()
        self.wind = WindModel()
        self.rain_mmph = rain_mmph

        # initialise
        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0
        
        # track simulation history
        self.time_history = []
        self.airborne_history = []
        
        # store particle snapshots for 3d time-lapse visualization
        self.particle_snapshots = []
        if self.rain_mmph > 0:
            print(f"weather condition: rain (intensity: {self.rain_mmph} mm/h)")
        else:
            print("weather condition: dry")

    def run(self, snapshot_interval=5, max_steps=MAX_TIME_STEPS):
        """
        runs the main time loop.
        """
        print("starting simulation...")

        for step in range(max_steps):
            # track current state
            active_count = np.sum(self.particles.active)
            self.time_history.append(self.time_elapsed)
            self.airborne_history.append(active_count)
            
            # save snapshot for 3d time-lapse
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
            
            # check if all particles are deposited
            if not np.any(self.particles.active):
                print(f"all particles deposited at t={self.time_elapsed:.1f}s")
                # save final state as last snapshot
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

            # update physics
            self.particles.update(DT, self.wind, self.rain_mmph, self.time_elapsed)
            self.time_elapsed += DT

            if step % 10 == 0:
                print(
                    f"step {step}: t={self.time_elapsed:.1f}s, airborne={active_count}"
                )

        print("simulation complete.")
