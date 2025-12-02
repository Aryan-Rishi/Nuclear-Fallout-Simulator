import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import os
import time
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_AVAILABLE = True
except ImportError:
    CARTOPY_AVAILABLE = False
    print("Warning: Cartopy not found. Map plotting will be disabled.")


class GridMapper:
    """
    Handles the Eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_deposition(self, particle_manager, filename="fallout_map.png"):
        """
        Plots a scatter map of deposited particles colored by their radioactivity.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        activity = particle_manager.activity
        
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        # Plot only deposited particles (inactive)
        deposited_mask = ~active

        if np.sum(deposited_mask) == 0:
            print("No deposition to plot yet.")
            return

        plt.figure(figsize=(12, 10))
        
        # Use log scale for activity if it spans orders of magnitude
        # Add epsilon to avoid log(0)
        activities_plotted = activity[deposited_mask]
        
        scatter = plt.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c=activities_plotted,
            cmap='hot_r', # Red/Yellow for high activity
            s=10,
            alpha=0.7,
            label="Fallout (Deposited)",
            edgecolors='none'
        )
        
        # Add colorbar
        cbar = plt.colorbar(scatter)
        cbar.set_label('Radioactivity (Becquerels)', rotation=270, labelpad=15)

        # Plot active particles lightly
        plt.scatter(
            lons[active], lats[active], c="blue", s=1, alpha=0.1, label="Airborne"
        )

        plt.title(f"Nuclear Fallout Deposition Map (Radioactivity)\nGenerated: {timestamp}", fontsize=14)
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend(loc='upper right')
        plt.grid(True, alpha=0.3)

        # Save to file instead of showing (better for headless environments)
        plt.savefig(filename)
        print(f"Map saved to {filename}")

    def plot_airborne_over_time(self, time_history, airborne_history, filename="airborne_over_time.png"):
        """
        Plots the number of airborne particles over time.
        
        Args:
            time_history: List of time values (seconds)
            airborne_history: List of airborne particle counts
        """
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        plt.figure(figsize=(10, 6))
        plt.plot(time_history, airborne_history, linewidth=2, color='blue')
        plt.fill_between(time_history, airborne_history, alpha=0.3, color='blue')
        
        plt.title(f"Airborne Particles Over Time\nGenerated: {timestamp}", fontsize=14, fontweight='bold')
        plt.xlabel("Time (seconds)", fontsize=12)
        plt.ylabel("Number of Airborne Particles", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        plt.savefig(filename, dpi=150)
        print(f"Airborne time plot saved to {filename}")
        plt.close()

    def plot_particle_positions(self, particle_manager, origin_lat, origin_lon, filename="particle_positions.png"):
        """
        Plots the spatial distribution of all particles (airborne and deposited).
        
        Args:
            particle_manager: ParticleManager instance
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        plt.figure(figsize=(12, 10))
        
        # Plot deposited particles
        deposited_mask = ~active
        if np.sum(deposited_mask) > 0:
            plt.scatter(
                lons[deposited_mask],
                lats[deposited_mask],
                c="red",
                s=5,
                alpha=0.6,
                label=f"Deposited ({np.sum(deposited_mask)})",
                edgecolors='darkred',
                linewidths=0.5
            )
        
        # Plot airborne particles
        if np.sum(active) > 0:
            plt.scatter(
                lons[active],
                lats[active],
                c="blue",
                s=5,
                alpha=0.6,
                label=f"Airborne ({np.sum(active)})",
                edgecolors='darkblue',
                linewidths=0.5
            )
        
        # Mark explosion origin
        plt.scatter(
            origin_lon,
            origin_lat,
            c="yellow",
            s=200,
            marker="*",
            edgecolors="black",
            linewidths=2,
            label="Explosion Origin",
            zorder=10
        )
        
        plt.title(f"Particle Positions (Relative to Explosion)\nGenerated: {timestamp}", fontsize=14, fontweight='bold')
        plt.xlabel("Longitude", fontsize=12)
        plt.ylabel("Latitude", fontsize=12)
        plt.legend(loc='best', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.axis('equal')
        plt.tight_layout()
        
        plt.savefig(filename, dpi=150)
        print(f"Particle positions plot saved to {filename}")
        plt.close()

    def plot_3d_positions(self, particle_manager, origin_lat, origin_lon, filename="particle_positions_3d.png"):
        """
        Plots particles in 3D space (longitude, latitude, altitude).
        
        Args:
            particle_manager: ParticleManager instance
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        alts = particle_manager.alts
        active = particle_manager.active
        
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Print diagnostic information
        print("\n=== 3D Particle Distribution Statistics ===")
        print(f"Altitude range: {np.min(alts):.1f}m to {np.max(alts):.1f}m")
        print(f"Latitude range: {np.min(lats):.6f}° to {np.max(lats):.6f}°")
        print(f"Longitude range: {np.min(lons):.6f}° to {np.max(lons):.6f}°")
        print(f"Deposited particles: {np.sum(~active)}")
        print(f"Airborne particles: {np.sum(active)}")
        if np.sum(active) > 0:
            print(f"Airborne altitude range: {np.min(alts[active]):.1f}m to {np.max(alts[active]):.1f}m")
        
        fig = plt.figure(figsize=(14, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        # Plot deposited particles (on ground, alt = 0)
        deposited_mask = ~active
        if np.sum(deposited_mask) > 0:
            ax.scatter(
                lons[deposited_mask],
                lats[deposited_mask],
                alts[deposited_mask],
                c="red",
                s=10,
                alpha=0.6,
                label=f"Deposited ({np.sum(deposited_mask)})",
                edgecolors='darkred',
                linewidths=0.5
            )
        
        # Plot airborne particles
        if np.sum(active) > 0:
            ax.scatter(
                lons[active],
                lats[active],
                alts[active],
                c="blue",
                s=10,
                alpha=0.7,
                label=f"Airborne ({np.sum(active)})",
                edgecolors='darkblue',
                linewidths=0.5
            )
        
        # Mark explosion origin (at ground level and at max initial altitude)
        max_alt = np.max(alts) if len(alts) > 0 else 0
        ax.scatter(
            origin_lon,
            origin_lat,
            0,
            c="yellow",
            s=300,
            marker="*",
            edgecolors="black",
            linewidths=2,
            label="Explosion Origin (Ground)",
            zorder=10
        )
        
        # Draw a vertical line from ground to max altitude
        if max_alt > 0:
            ax.plot(
                [origin_lon, origin_lon],
                [origin_lat, origin_lat],
                [0, max_alt],
                'k--',
                linewidth=2,
                alpha=0.5,
                label=f"Max Cloud Height ({max_alt/1000:.1f} km)"
            )
        
        ax.set_xlabel("Longitude", fontsize=11, labelpad=10)
        ax.set_ylabel("Latitude", fontsize=11, labelpad=10)
        ax.set_zlabel("Altitude (m)", fontsize=11, labelpad=10)
        ax.set_title(f"3D Particle Distribution\nGenerated: {timestamp}", fontsize=14, fontweight='bold', pad=20)
        
        # Fix aspect ratio - adjust z-axis scale
        # Get axis ranges
        lat_range = np.max(lats) - np.min(lats)
        lon_range = np.max(lons) - np.min(lons)
        alt_range = np.max(alts) - np.min(alts)
        
        # Convert lat/lon to approximate meters for scaling
        lat_range_m = lat_range * 111000  # 1 degree lat ≈ 111 km
        lon_range_m = lon_range * 111000 * np.cos(np.radians(origin_lat))
        
        # Set aspect ratio to be more realistic
        # Add small epsilon to avoid divide-by-zero
        epsilon = 1e-10
        max_range = max(lat_range_m, lon_range_m, alt_range) + epsilon
        
        # Only set aspect ratio if all dimensions are reasonably sized
        try:
            aspect_x = max(lat_range_m / max_range, 0.01)  # Minimum 1% to avoid singularity
            aspect_y = max(lon_range_m / max_range, 0.01)
            aspect_z = max(alt_range / max_range, 0.01)
            
            # Ensure no dimension is too small compared to others
            if aspect_x > 0 and aspect_y > 0 and aspect_z > 0:
                ax.set_box_aspect([aspect_x, aspect_y, aspect_z])
        except Exception as e:
            print(f"Note: Could not set custom aspect ratio: {e}")
            # Let matplotlib use default aspect ratio
        
        # Set better viewing angle
        ax.view_init(elev=25, azim=45)
        
        ax.legend(loc='upper left', fontsize=9)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"3D particle positions plot saved to {filename}")
        plt.close()

    def plot_3d_time_evolution(self, snapshots, origin_lat, origin_lon, filename="particle_positions_3d_time_evolution.png"):
        """
        Plots particle positions over time in 3D, showing trajectory evolution.
        Includes final deposited particles from the last snapshot to show dispersion.
        
        Args:
            snapshots: List of particle state snapshots from simulation
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
        """
        if len(snapshots) == 0:
            print("No snapshots available for time evolution plot.")
            return
        
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"\n=== Creating 3D Time Evolution ({len(snapshots)} snapshots) ===")
        
        fig = plt.figure(figsize=(16, 12))
        ax = fig.add_subplot(111, projection='3d')
        
        # Create custom colormap for clear color progression: Blue → Purple → Orange → Red
        from matplotlib.colors import LinearSegmentedColormap
        colors_list = [
            (0.0, '#0000FF'),  # Bright Blue (start)
            (0.33, '#8B00FF'), # Bright Purple
            (0.66, '#FF8C00'), # Bright Orange
            (1.0, '#FF0000')   # Bright Red (end/deposited)
        ]
        n_bins = 256
        cmap_custom = LinearSegmentedColormap.from_list('custom', 
                                                         [c[1] for c in colors_list], 
                                                         N=n_bins)
        colors = [cmap_custom(i/max(len(snapshots)-1, 1)) for i in range(len(snapshots))]
        
        # 1. Plot trajectories (airborne particles)
        for idx, snapshot in enumerate(snapshots):
            lats = snapshot['lats']
            lons = snapshot['lons']
            alts = snapshot['alts']
            active = snapshot['active']
            time_elapsed = snapshot['time']
            
            # Only plot airborne particles for trajectory history
            airborne_mask = active
            
            if np.sum(airborne_mask) > 0:
                # Only plot every Nth particle to avoid overcrowding
                airborne_indices = np.where(airborne_mask)[0]
                sample_rate = max(1, len(airborne_indices) // 100)  # Plot ~100 particles per snapshot
                sample_indices = airborne_indices[::sample_rate]
                
                # Calculate alpha (opacity) - fade out older snapshots slightly
                alpha = 0.4 + 0.5 * (idx / max(len(snapshots)-1, 1))
                
                # Calculate size
                point_size = 20 + 30 * (idx / max(len(snapshots)-1, 1))
                
                ax.scatter(
                    lons[sample_indices],
                    lats[sample_indices],
                    alts[sample_indices],
                    c=[colors[idx]],
                    s=point_size,
                    alpha=alpha,
                    # No label for every single snapshot to keep legend clean
                    edgecolors='none',
                    linewidths=0
                )

        # 2. Plot FINAL DEPOSITION (ground state)
        # Use the last snapshot to show where everything landed
        last_snapshot = snapshots[-1]
        lats_final = last_snapshot['lats']
        lons_final = last_snapshot['lons']
        active_final = last_snapshot['active']
        
        # Identify deposited particles (inactive in last snapshot)
        deposited_mask = ~active_final
        
        if np.sum(deposited_mask) > 0:
            deposited_indices = np.where(deposited_mask)[0]
            # Sample rate for deposition (show more than airborne to define the map)
            sample_rate_dep = max(1, len(deposited_indices) // 500) 
            sample_indices_dep = deposited_indices[::sample_rate_dep]
            
            ax.scatter(
                lons_final[sample_indices_dep],
                lats_final[sample_indices_dep],
                np.zeros_like(lons_final[sample_indices_dep]), # Force z=0 visually
                c='red',
                s=15,
                alpha=0.8,
                label=f"Final Deposition ({np.sum(deposited_mask)} particles)",
                edgecolors='darkred',
                linewidths=0.5,
                marker='x' # Different marker for ground impact
            )
            print(f"  Added final deposition layer: {np.sum(deposited_mask)} particles")

        # Add legends manually for clarity: Start, End, Deposited, Origin, and intermediate steps
        from matplotlib.lines import Line2D
        custom_lines = []
        
        # Start
        custom_lines.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=colors[0], markersize=10, label='Start (t=0)'))
        
        # Intermediate steps (sample ~5 evenly spaced steps if possible)
        num_snapshots = len(snapshots)
        if num_snapshots > 2:
            # Select indices for intermediate steps (excluding 0 and last)
            step_count = min(5, num_snapshots - 2)
            indices = np.linspace(1, num_snapshots - 2, step_count, dtype=int)
            
            for idx in indices:
                time_val = snapshots[idx]['time']
                time_label = f"{time_val:.0f}s"
                if time_val >= 60:
                    time_label = f"{time_val/60:.1f}m"
                if time_val >= 3600:
                    time_label = f"{time_val/3600:.1f}h"
                    
                custom_lines.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=colors[idx], markersize=8, label=f't={time_label}'))
        
        # End
        end_time = snapshots[-1]['time']
        end_label = f"{end_time:.0f}s"
        if end_time >= 60:
            end_label = f"{end_time/60:.1f}m"
        if end_time >= 3600:
            end_label = f"{end_time/3600:.1f}h"
            
        custom_lines.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=colors[-1], markersize=10, label=f'End (t={end_label})'))
        
        # Deposited & Origin
        custom_lines.append(Line2D([0], [0], marker='x', color='w', markeredgecolor='red', markersize=8, label='Deposited (Ground)'))
        custom_lines.append(Line2D([0], [0], marker='*', color='w', markerfacecolor='yellow', markeredgecolor='black', markersize=15, label='Origin'))
        
        # Mark explosion origin
        ax.scatter(
            origin_lon,
            origin_lat,
            0,
            c="yellow",
            s=500,
            marker="*",
            edgecolors="black",
            linewidths=3,
            zorder=1000
        )
        
        # Draw vertical reference line to max altitude
        max_alt_overall = max(np.max(s['alts']) for s in snapshots)
        ax.plot(
            [origin_lon, origin_lon],
            [origin_lat, origin_lat],
            [0, max_alt_overall],
            'k--',
            linewidth=2,
            alpha=0.5,
            label=f"Initial Cloud ({max_alt_overall/1000:.1f} km)"
        )
        
        ax.set_xlabel("Longitude", fontsize=12, labelpad=10)
        ax.set_ylabel("Latitude", fontsize=12, labelpad=10)
        ax.set_zlabel("Altitude (m)", fontsize=12, labelpad=10)
        ax.set_title(f"3D Particle Time Evolution & Final Deposition\nGenerated: {timestamp}", 
                     fontsize=14, fontweight='bold', pad=20)
        
        # Set dark background for better color contrast
        ax.set_facecolor('#f5f5f5')
        ax.xaxis.pane.set_facecolor('#f0f0f0')
        ax.yaxis.pane.set_facecolor('#f0f0f0')
        ax.zaxis.pane.set_facecolor('#f0f0f0')
        
        # Set viewing angle
        ax.view_init(elev=20, azim=45)
        
        # Use the custom lines for the legend
        ax.legend(handles=custom_lines, loc='upper left', fontsize=9, framealpha=0.9)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"3D time evolution plot saved to {filename}\n")
        plt.close()

    def plot_trajectories_on_map(self, snapshots, origin_lat, origin_lon, filename="trajectories_map.png"):
        """
        Plots particle trajectories over a map of the UK using Cartopy.
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Skipping map plot.")
            return

        if len(snapshots) == 0:
            print("No snapshots available for map plot.")
            return

        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"Generating map plot: {filename}")

        plt.figure(figsize=(12, 12))
        
        # UK centered projection
        ax = plt.axes(projection=ccrs.TransverseMercator(central_longitude=-2))
        
        # Set extent to cover UK (approx)
        # lon_min, lon_max, lat_min, lat_max
        extent = [-10, 3, 49, 61]
        ax.set_extent(extent, crs=ccrs.PlateCarree())

        # Add map features
        ax.add_feature(cfeature.COASTLINE.with_scale('10m'), linewidth=1)
        ax.add_feature(cfeature.BORDERS, linestyle=':')
        ax.add_feature(cfeature.LAND, facecolor='#f0f0f0')
        ax.add_feature(cfeature.OCEAN, facecolor='#e0f0ff')
        
        # Add gridlines
        gl = ax.gridlines(draw_labels=True, linestyle='--', alpha=0.5)
        gl.top_labels = False
        gl.right_labels = False

        # Plot trajectories
        # We'll plot a subset of particles to avoid clutter
        # Extract all positions for each particle across time
        
        # Get number of particles from first snapshot
        num_particles = len(snapshots[0]['lats'])
        
        # Sample particles (e.g., 100 random particles)
        sample_indices = np.linspace(0, num_particles-1, min(100, num_particles), dtype=int)
        
        # Collect trajectories
        trajectories_lats = {idx: [] for idx in sample_indices}
        trajectories_lons = {idx: [] for idx in sample_indices}
        
        for snap in snapshots:
            lats = snap['lats']
            lons = snap['lons']
            
            for idx in sample_indices:
                trajectories_lats[idx].append(lats[idx])
                trajectories_lons[idx].append(lons[idx])

        # Plot lines and end points
        # We want to distinguish deposited vs airborne in the legend
        # We'll plot them separately to create legend handles
        
        # Identify status of sampled particles at the end
        last_snap = snapshots[-1]
        active_final = last_snap['active']
        
        # Lists to store handles for legend
        plotted_airborne = False
        plotted_deposited = False
        
        for idx in sample_indices:
            lat_path = trajectories_lats[idx]
            lon_path = trajectories_lons[idx]
            is_active = active_final[idx]
            
            # Trajectory line (same color for all to avoid clutter, or maybe faint blue)
            ax.plot(lon_path, lat_path, transform=ccrs.PlateCarree(), 
                    color='blue', alpha=0.2, linewidth=1)
            
            # End point
            if is_active:
                if not plotted_airborne:
                    label = "Airborne"
                    plotted_airborne = True
                else:
                    label = None
                    
                ax.scatter(lon_path[-1], lat_path[-1], transform=ccrs.PlateCarree(),
                           color='blue', s=20, marker='o', alpha=0.8, label=label, zorder=5)
            else:
                if not plotted_deposited:
                    label = "Deposited"
                    plotted_deposited = True
                else:
                    label = None
                    
                ax.scatter(lon_path[-1], lat_path[-1], transform=ccrs.PlateCarree(),
                           color='red', s=20, marker='x', alpha=0.8, label=label, zorder=5)

        # Mark Explosion Origin
        ax.scatter(origin_lon, origin_lat, transform=ccrs.PlateCarree(),
                   color='yellow', s=300, marker='*', edgecolors='black', linewidth=2,
                   label='Explosion Origin', zorder=10)

        ax.set_title(f"Particle Trajectories over UK\nGenerated: {timestamp}", fontsize=14)
        ax.legend(loc='upper left')
        
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"Map saved to {filename}")
        plt.close()

    def plot_trajectories_plain(self, snapshots, origin_lat, origin_lon, filename="trajectories_plain.png"):
        """
        Plots particle trajectories on a plain Lat/Lon grid (no map overlay).
        Scales automatically to the data extent.
        """
        if len(snapshots) == 0:
            print("No snapshots available for plot.")
            return

        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"Generating plain trajectory plot: {filename}")

        plt.figure(figsize=(10, 10))
        ax = plt.gca()

        # Get number of particles from first snapshot
        num_particles = len(snapshots[0]['lats'])
        
        # Sample particles (e.g., 100 random particles)
        sample_indices = np.linspace(0, num_particles-1, min(100, num_particles), dtype=int)
        
        # Collect trajectories
        trajectories_lats = {idx: [] for idx in sample_indices}
        trajectories_lons = {idx: [] for idx in sample_indices}
        
        for snap in snapshots:
            lats = snap['lats']
            lons = snap['lons']
            
            for idx in sample_indices:
                trajectories_lats[idx].append(lats[idx])
                trajectories_lons[idx].append(lons[idx])

        # Identify status of sampled particles at the end
        last_snap = snapshots[-1]
        active_final = last_snap['active']
        
        # Lists to store handles for legend
        plotted_airborne = False
        plotted_deposited = False
        
        for idx in sample_indices:
            lat_path = trajectories_lats[idx]
            lon_path = trajectories_lons[idx]
            is_active = active_final[idx]
            
            # Trajectory line
            ax.plot(lon_path, lat_path, color='blue', alpha=0.2, linewidth=1)
            
            # End point
            if is_active:
                if not plotted_airborne:
                    label = "Airborne"
                    plotted_airborne = True
                else:
                    label = None
                    
                ax.scatter(lon_path[-1], lat_path[-1], color='blue', s=20, marker='o', alpha=0.8, label=label, zorder=5)
            else:
                if not plotted_deposited:
                    label = "Deposited"
                    plotted_deposited = True
                else:
                    label = None
                    
                ax.scatter(lon_path[-1], lat_path[-1], color='red', s=20, marker='x', alpha=0.8, label=label, zorder=5)

        # Mark Explosion Origin
        ax.scatter(origin_lon, origin_lat, color='yellow', s=300, marker='*', edgecolors='black', linewidth=2,
                   label='Explosion Origin', zorder=10)

        ax.set_title(f"Particle Trajectories (Lat/Lon)\nGenerated: {timestamp}", fontsize=14)
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.legend(loc='best')
        ax.grid(True, alpha=0.3)
        
        # Ensure aspect ratio is reasonable (approx equal for small areas)
        ax.axis('equal')
        
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"Plot saved to {filename}")
        plt.close()
