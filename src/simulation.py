from src.particles import ParticleManager
from src.wind import WindModel
from src.config import DT, MAX_TIME_STEPS
import numpy as np


class FalloutSimulation:
    """orchestrates the fallout simulation."""

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000, rain_mmph=0.0):
        self.particles = ParticleManager()
        self.wind = WindModel()
        self.rain_mmph = rain_mmph

        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0

        self.time_history = []
        self.airborne_history = []
        self.particle_snapshots = []

        if self.rain_mmph > 0:
            print(f"weather: rain ({self.rain_mmph} mm/h)")
        else:
            print("weather: dry")

    def run(self, snapshot_interval=5):
        """run the main time loop."""
        print("starting simulation...")

        for step in range(MAX_TIME_STEPS):
            active_count = np.sum(self.particles.active)
            self.time_history.append(self.time_elapsed)
            self.airborne_history.append(active_count)

            if step % snapshot_interval == 0:
                snapshot = {
                    "step": step,
                    "time": self.time_elapsed,
                    "lats": self.particles.lats.copy(),
                    "lons": self.particles.lons.copy(),
                    "alts": self.particles.alts.copy(),
                    "active": self.particles.active.copy(),
                    "airborne_count": active_count,
                }
                self.particle_snapshots.append(snapshot)

            if not np.any(self.particles.active):
                print(f"all particles deposited at t={self.time_elapsed:.1f}s")
                break

            self.particles.update(DT, self.wind, self.rain_mmph, self.time_elapsed)
            self.time_elapsed += DT

            if step % 60 == 0:
                print(f"step {step}: t={self.time_elapsed/3600:.1f}h, airborne={active_count}")

        print("simulation complete.")
