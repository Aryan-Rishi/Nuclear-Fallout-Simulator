from src.particles import ParticleManager
from src.wind import WindModel
from src.config import DT, MAX_TIME_STEPS
import numpy as np


class FalloutSimulation:
    """
    Orchestrator for the simulation.
    """

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000):
        self.particles = ParticleManager()
        self.wind = WindModel()

        # initialise
        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0
        
        # Track simulation history
        self.time_history = []
        self.airborne_history = []
        
        # Store particle snapshots for 3D time-lapse visualization
        self.particle_snapshots = []

    def run(self, snapshot_interval=5):
        """
        Runs the main time loop.
        
        Args:
            snapshot_interval: Save particle positions every N steps for 3D visualization
        """
        print("Starting Simulation...")

        # Save initial snapshot (before any updates)
        snapshot = {
            'step': 0,
            'time': 0.0,
            'lats': self.particles.lats.copy(),
            'lons': self.particles.lons.copy(),
            'alts': self.particles.alts.copy(),
            'active': self.particles.active.copy(),
            'airborne_count': np.sum(self.particles.active)
        }
        self.particle_snapshots.append(snapshot)
        
        for step in range(1, MAX_TIME_STEPS):
            # Update Physics FIRST
            self.particles.update(DT, self.wind, simulation_time=self.time_elapsed)
            self.time_elapsed += DT
            
            # Track current state AFTER update
            active_count = np.sum(self.particles.active)
            self.time_history.append(self.time_elapsed)
            self.airborne_history.append(active_count)
            
            # Save snapshot AFTER physics update (so it shows the state after this step)
            # Use more frequent snapshots in early phase to capture gradual movement
            # After first hour, use normal interval
            early_phase_time = 3600.0  # First hour
            if self.time_elapsed <= early_phase_time:
                # Save every 5 steps (5 minutes) in first hour to capture gradual movement
                early_interval = 5
                if step % early_interval == 0:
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
            elif step % snapshot_interval == 0:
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
            
            # Continue simulation even after particles deposit to show final distribution
            # Only break if we've run for a reasonable time after all particles deposited
            if not np.any(self.particles.active):
                if not hasattr(self, '_all_deposited_step'):
                    self._all_deposited_step = step
                    print(f"All particles deposited at t={self.time_elapsed/3600:.2f}h ({self.time_elapsed:.1f}s), continuing to show final distribution...")
                # Continue for a few more snapshots to show final state, but don't run forever
                elif step - self._all_deposited_step > snapshot_interval * 3:
                    # Save final state as last snapshot if not already saved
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

            if step % 10 == 0:
                if active_count > 0:
                    active_alts = self.particles.alts[self.particles.active]
                    min_alt = active_alts.min() / 1000.0  # km
                    max_alt = active_alts.max() / 1000.0  # km
                    mean_alt = active_alts.mean() / 1000.0  # km
                    print(f"Step {step}: t={self.time_elapsed/3600:.2f}h, Airborne={active_count}, "
                          f"Altitudes: min={min_alt:.1f}km, mean={mean_alt:.1f}km, max={max_alt:.1f}km")
                else:
                    print(f"Step {step}: t={self.time_elapsed/3600:.2f}h, Airborne={active_count} (all deposited)")

        print("Simulation Complete.")
