from src.particles import ParticleManager
from src.wind import WindModel
from src.rain import RainModel
from src.config import (
    DT, MAX_TIME_STEPS, WIND_MODE, DEFAULT_WIND_SPEED, DEFAULT_WIND_DIRECTION,
    RAIN_MODE, DEFAULT_RAIN_INTENSITY
)
import numpy as np


class FalloutSimulation:
    """
    Orchestrator for the simulation.
    Manages particle transport with wind advection, gravity, and wet deposition.
    """

    def __init__(self, yield_kt, origin_lat, origin_lon, num_particles=1000, 
                 rain_mode=None, rain_intensity_mmph=None, wind_speed=None, 
                 wind_direction=None, wind_mode=None, use_real_wind=False, use_real_rain=False):
        # Note: use_real_rain parameter kept for backward compatibility but is ignored (API removed)
        self.particles = ParticleManager()
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon

        # Initialize rain model (preset modes only, no API)
        self.rain_model = RainModel(
            mode=rain_mode if rain_mode is not None else RAIN_MODE,
            intensity_mmph=rain_intensity_mmph if rain_intensity_mmph is not None else DEFAULT_RAIN_INTENSITY
        )

        # Initialize wind model (GFS files only, no API)
        self.wind_model = WindModel(
            mode=wind_mode if wind_mode is not None else WIND_MODE,
            wind_speed=wind_speed if wind_speed is not None else DEFAULT_WIND_SPEED,
            wind_direction=wind_direction if wind_direction is not None else DEFAULT_WIND_DIRECTION,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            use_real_data=use_real_wind
        )

        # initialise
        self.particles.initialise_cloud(yield_kt, origin_lat, origin_lon, num_particles)
        self.time_elapsed = 0.0
        
        # Track simulation history
        self.time_history = []
        self.airborne_history = []
        
        # Store particle snapshots for 3D time-lapse visualization
        self.particle_snapshots = []
        
        # Deposition statistics tracking
        self.deposition_stats = {
            'deposition_times': [],  # Time when each particle was deposited
            'deposition_distances': [],  # Distance from origin when deposited
            'deposition_lats': [],
            'deposition_lons': [],
            'deposition_activity': []
        }
        
        # Print weather conditions
        weather_conditions = []
        if self.rain_model.mode != "none":
            if self.rain_model.mode == "realtime":
                weather_conditions.append(f"RAIN (REALTIME)")
            else:
                weather_conditions.append(f"RAIN ({self.rain_model.intensity_mmph:.2f} mm/h, {self.rain_model.mode.upper()})")
        if self.wind_model.mode != "none":
            weather_conditions.append(f"WIND ({self.wind_model.surface_wind_speed:.1f} m/s @ {self.wind_model.surface_wind_direction:.0f}°)")
        if len(weather_conditions) == 0:
            print("Weather Condition: DRY, NO WIND")
        else:
            print(f"Weather Condition: {', '.join(weather_conditions)}")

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
                    'activity': self.particles.activity.copy(),  # Store activity for time-lapse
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
                        'activity': self.particles.activity.copy(),  # Store activity
                        'airborne_count': 0
                    }
                    self.particle_snapshots.append(snapshot)
                break

            # Track particles that were active before update
            was_active = self.particles.active.copy()
            
            # Update Physics (with rain and wind models)
            self.particles.update(DT, self.rain_model, self.wind_model, self.time_elapsed)
            
            # Track newly deposited particles
            newly_deposited = was_active & (~self.particles.active)
            if np.any(newly_deposited):
                deposited_indices = np.where(newly_deposited)[0]
                
                # Calculate distances from origin
                deposited_lats = self.particles.lats[deposited_indices]
                deposited_lons = self.particles.lons[deposited_indices]
                
                # Distance in km
                dlat = (deposited_lats - self.origin_lat) * 111.0
                dlon = (deposited_lons - self.origin_lon) * 111.0 * np.cos(np.radians(self.origin_lat))
                distances = np.sqrt(dlat**2 + dlon**2)
                
                # Store deposition statistics
                self.deposition_stats['deposition_times'].extend([self.time_elapsed] * len(deposited_indices))
                self.deposition_stats['deposition_distances'].extend(distances.tolist())
                self.deposition_stats['deposition_lats'].extend(deposited_lats.tolist())
                self.deposition_stats['deposition_lons'].extend(deposited_lons.tolist())
                self.deposition_stats['deposition_activity'].extend(
                    self.particles.activity[deposited_indices].tolist()
                )
            
            self.time_elapsed += DT

            if step % 10 == 0:
                print(
                    f"Step {step}: t={self.time_elapsed:.1f}s, Airborne={active_count}"
                )

        print("Simulation Complete.")
    
    def get_deposition_statistics(self):
        """
        Calculate deposition statistics: percentage deposited within different areas and times.
        Returns statistics comparable to real-world nuclear fallout data.
        
        Returns:
            dict: Statistics including percentage deposited within various radii and time intervals
        """
        if not self.deposition_stats['deposition_times']:
            return None
        
        stats = {}
        total_particles = len(self.deposition_stats['deposition_times'])
        distances = np.array(self.deposition_stats['deposition_distances'])
        times = np.array(self.deposition_stats['deposition_times'])
        
        # Distance-based statistics (km)
        distance_thresholds = [10, 50, 100, 200, 500, 1000, 2000, 5000]
        stats['by_distance'] = {}
        for threshold in distance_thresholds:
            within = np.sum(distances <= threshold)
            percentage = (within / total_particles) * 100.0
            stats['by_distance'][f'{threshold}_km'] = {
                'count': int(within),
                'percentage': percentage
            }
        
        # Time-based statistics (hours)
        time_hours = times / 3600.0
        time_thresholds = [1, 3, 6, 12, 24, 48, 72]
        stats['by_time'] = {}
        for threshold in time_thresholds:
            within = np.sum(time_hours <= threshold)
            percentage = (within / total_particles) * 100.0
            stats['by_time'][f'{threshold}_hours'] = {
                'count': int(within),
                'percentage': percentage
            }
        
        # Combined statistics (distance AND time)
        stats['combined'] = {}
        for dist_thresh in [50, 100, 200]:
            for time_thresh in [6, 12, 24]:
                within = np.sum((distances <= dist_thresh) & (time_hours <= time_thresh))
                percentage = (within / total_particles) * 100.0
                stats['combined'][f'{dist_thresh}km_{time_thresh}h'] = {
                    'count': int(within),
                    'percentage': percentage
                }
        
        # Summary statistics
        stats['summary'] = {
            'total_deposited': total_particles,
            'mean_distance_km': float(np.mean(distances)),
            'median_distance_km': float(np.median(distances)),
            'max_distance_km': float(np.max(distances)),
            'mean_time_hours': float(np.mean(time_hours)),
            'median_time_hours': float(np.median(time_hours)),
            'max_time_hours': float(np.max(time_hours))
        }
        
        return stats
    
    def print_deposition_statistics(self):
        """Print formatted deposition statistics."""
        stats = self.get_deposition_statistics()
        if stats is None:
            print("No deposition statistics available.")
            return
        
        print("\n" + "="*70)
        print("DEPOSITION STATISTICS")
        print("="*70)
        
        print("\nBy Distance from Origin:")
        print(f"{'Distance (km)':<15} {'Particles':<12} {'Percentage':<12}")
        print("-" * 40)
        for dist_key, data in stats['by_distance'].items():
            dist = dist_key.replace('_km', '')
            print(f"{dist:>15} {data['count']:>12} {data['percentage']:>11.2f}%")
        
        print("\nBy Time Since Explosion:")
        print(f"{'Time (hours)':<15} {'Particles':<12} {'Percentage':<12}")
        print("-" * 40)
        for time_key, data in stats['by_time'].items():
            time_val = time_key.replace('_hours', '')
            print(f"{time_val:>15} {data['count']:>12} {data['percentage']:>11.2f}%")
        
        print("\nSummary:")
        summary = stats['summary']
        print(f"  Total deposited: {summary['total_deposited']}")
        print(f"  Mean distance: {summary['mean_distance_km']:.1f} km")
        print(f"  Median distance: {summary['median_distance_km']:.1f} km")
        print(f"  Max distance: {summary['max_distance_km']:.1f} km")
        print(f"  Mean time: {summary['mean_time_hours']:.2f} hours")
        print(f"  Median time: {summary['median_time_hours']:.2f} hours")
        print(f"  Max time: {summary['max_time_hours']:.2f} hours")
        print("="*70 + "\n")
