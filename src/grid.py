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
        plt.close()

    def plot_world_map_deposition(self, particle_manager, origin_lat, origin_lon, 
                                   filename="fallout_world_map.png"):
        """
        Plots a modern world map showing fallout deposition with proper geographic projection.
        Uses cartopy for beautiful world map visualization with coastlines and borders.
        
        Args:
            particle_manager: ParticleManager instance
            origin_lat: Explosion origin latitude
            origin_lon: Explosion origin longitude
            filename: Output filename
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Falling back to standard plot_deposition.")
            self.plot_deposition(particle_manager, filename)
            return
        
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
        
        # Determine map extent based on particle locations
        # Handle longitude wrapping (e.g., particles from -179 to 179)
        lons_deposited = lons[deposited_mask]
        lon_min, lon_max = np.min(lons_deposited), np.max(lons_deposited)
        lon_range = lon_max - lon_min
        
        # If longitude range is large, might need to handle wrapping
        # For now, use the actual range (cartopy handles wrapping)
        lat_min, lat_max = np.min(lats[deposited_mask]), np.max(lats[deposited_mask])
        
        # Add padding (20% on each side, minimum 5 degrees)
        lat_range = lat_max - lat_min
        lat_padding = max(lat_range * 0.2, 5.0)
        lon_padding = max(lon_range * 0.2, 5.0)
        
        # Clamp to valid ranges
        lat_min = max(-90, lat_min - lat_padding)
        lat_max = min(90, lat_max + lat_padding)
        lon_min = max(-180, lon_min - lon_padding)
        lon_max = min(180, lon_max + lon_padding)
        
        # If particles span very large area, use global view
        if lon_range > 120 or lat_range > 80:
            lat_min, lat_max = -90, 90
            lon_min, lon_max = -180, 180
        # If particles span moderate area but cross date line, use global view
        elif lon_range > 180:
            lat_min, lat_max = -90, 90
            lon_min, lon_max = -180, 180
        
        # Create figure with PlateCarree projection (standard lat/lon)
        fig = plt.figure(figsize=(16, 10), facecolor='#1a1a1a')
        ax = plt.axes(projection=ccrs.PlateCarree())
        
        # Set map extent
        ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
        
        # Add modern map features
        ax.add_feature(cfeature.COASTLINE, linewidth=0.8, edgecolor='#4a4a4a', alpha=0.8)
        ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='#6a6a6a', alpha=0.6, linestyle='--')
        ax.add_feature(cfeature.LAND, facecolor='#2d2d2d', alpha=0.7)
        ax.add_feature(cfeature.OCEAN, facecolor='#1a1a2e', alpha=0.8)
        
        # Add gridlines with modern styling
        gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True,
                         linewidth=0.5, color='#666666', alpha=0.5, linestyle=':')
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {'size': 10, 'color': '#cccccc'}
        gl.ylabel_style = {'size': 10, 'color': '#cccccc'}
        
        # Prepare activity data for coloring
        activities_plotted = activity[deposited_mask]
        
        # Use log scale for better visualization of wide activity range
        # Add small epsilon to avoid log(0)
        epsilon = 1e-10
        log_activities = np.log10(activities_plotted + epsilon)
        
        # Create modern colormap (plasma or inferno for radioactive theme)
        # Using 'plasma' for modern look: dark purple -> pink -> yellow
        scatter = ax.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c=log_activities,
            cmap='plasma',  # Modern colormap: purple -> pink -> yellow
            s=15,
            alpha=0.75,
            edgecolors='white',
            linewidths=0.3,
            transform=ccrs.PlateCarree(),
            zorder=10
        )
        
        # Plot active (airborne) particles with subtle styling
        if np.sum(active) > 0:
            ax.scatter(
                lons[active],
                lats[active],
                c='#00a8ff',  # Modern blue
                s=3,
                alpha=0.3,
                edgecolors='none',
                transform=ccrs.PlateCarree(),
                zorder=5,
                label='Airborne'
            )
        
        # Add colorbar with modern styling
        cbar = plt.colorbar(scatter, ax=ax, orientation='vertical', 
                           pad=0.02, shrink=0.6, aspect=20)
        cbar.set_label('Log₁₀ Radioactivity (Becquerels)', 
                      rotation=270, labelpad=20, color='#cccccc', fontsize=11, fontweight='bold')
        cbar.ax.tick_params(colors='#cccccc', labelsize=9)
        cbar.ax.set_facecolor('#1a1a1a')
        
        # Modern title styling
        title = f"Nuclear Fallout Deposition - World Map\nGenerated: {timestamp}"
        ax.set_title(title, fontsize=16, fontweight='bold', color='#ffffff', pad=20)
        
        # Add legend with modern styling
        legend = ax.legend(loc='upper left', framealpha=0.9, 
                          facecolor='#2d2d2d', edgecolor='#666666',
                          fontsize=10, labelcolor='#cccccc')
        legend.get_frame().set_linewidth(1)
        
        # Set figure background
        fig.patch.set_facecolor('#1a1a1a')
        
        # Save with high DPI for quality
        plt.savefig(filename, dpi=300, facecolor='#1a1a1a', bbox_inches='tight', 
                   edgecolor='none')
        print(f"World map saved to {filename}")
        plt.close()

    def plot_time_lapse_deposition(self, snapshots, origin_lat, origin_lon, 
                                   time_intervals_hours=[2, 6, 12, 24, 48],
                                   output_dir="simulation_results", prefix="timelapse"):
        """
        Creates time-lapse maps showing deposition progression at different time intervals.
        
        Args:
            snapshots: List of particle snapshots from simulation
            origin_lat: Explosion origin latitude
            origin_lon: Explosion origin longitude
            time_intervals_hours: List of time intervals (hours) to create maps for
            output_dir: Output directory for maps
            prefix: Filename prefix
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Cannot create time-lapse maps.")
            return
        
        if not snapshots:
            print("No snapshots available for time-lapse.")
            return
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # Find snapshots closest to each time interval
        for target_hours in time_intervals_hours:
            target_seconds = target_hours * 3600.0
            
            # Find closest snapshot
            best_snapshot = None
            best_diff = float('inf')
            
            for snapshot in snapshots:
                diff = abs(snapshot['time'] - target_seconds)
                if diff < best_diff:
                    best_diff = diff
                    best_snapshot = snapshot
            
            if best_snapshot is None:
                continue
            
            # Create map for this time interval
            lats = best_snapshot['lats']
            lons = best_snapshot['lons']
            active = best_snapshot['active']
            
            deposited_mask = ~active
            
            if np.sum(deposited_mask) == 0:
                print(f"No deposition at {target_hours}h mark, skipping...")
                continue
            
            # Get activity if available in snapshot
            if 'activity' in best_snapshot:
                activity = best_snapshot['activity']
                activities_plotted = activity[deposited_mask]
                epsilon = 1e-10
                log_activities = np.log10(activities_plotted + epsilon)
                color_data = log_activities
                color_label = 'Log₁₀ Radioactivity (Becquerels)'
            else:
                # Fallback: use distance-based coloring
                lats_deposited = lats[deposited_mask]
                lons_deposited = lons[deposited_mask]
                dlat = (lats_deposited - origin_lat) * 111.0
                dlon = (lons_deposited - origin_lon) * 111.0 * np.cos(np.radians(origin_lat))
                distances = np.sqrt(dlat**2 + dlon**2)
                max_dist = np.max(distances) if len(distances) > 0 else 1000.0
                color_data = 1.0 - (distances / max_dist) if max_dist > 0 else np.ones_like(distances)
                color_label = 'Deposition Intensity (Normalized)'
            
            # Determine map extent
            lons_deposited = lons[deposited_mask]
            lats_deposited = lats[deposited_mask]
            
            lon_min, lon_max = np.min(lons_deposited), np.max(lons_deposited)
            lat_min, lat_max = np.min(lats_deposited), np.max(lats_deposited)
            
            lon_range = lon_max - lon_min
            lat_range = lat_max - lat_min
            
            # Add padding
            lat_padding = max(lat_range * 0.2, 5.0)
            lon_padding = max(lon_range * 0.2, 5.0)
            
            lat_min = max(-90, lat_min - lat_padding)
            lat_max = min(90, lat_max + lat_padding)
            lon_min = max(-180, lon_min - lon_padding)
            lon_max = min(180, lon_max + lon_padding)
            
            # Use global view if spread is large
            if lon_range > 120 or lat_range > 80:
                lat_min, lat_max = -90, 90
                lon_min, lon_max = -180, 180
            
            # Create figure
            fig = plt.figure(figsize=(16, 10), facecolor='#1a1a1a')
            ax = plt.axes(projection=ccrs.PlateCarree())
            ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
            
            # Add map features
            ax.add_feature(cfeature.COASTLINE, linewidth=0.8, edgecolor='#4a4a4a', alpha=0.8)
            ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='#6a6a6a', alpha=0.6, linestyle='--')
            ax.add_feature(cfeature.LAND, facecolor='#2d2d2d', alpha=0.7)
            ax.add_feature(cfeature.OCEAN, facecolor='#1a1a2e', alpha=0.8)
            
            # Gridlines
            gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True,
                             linewidth=0.5, color='#666666', alpha=0.5, linestyle=':')
            gl.top_labels = False
            gl.right_labels = False
            gl.xlabel_style = {'size': 10, 'color': '#cccccc'}
            gl.ylabel_style = {'size': 10, 'color': '#cccccc'}
            
            # Plot deposited particles
            scatter = ax.scatter(
                lons_deposited,
                lats_deposited,
                c=color_data,
                cmap='plasma',
                s=20,
                alpha=0.8,
                edgecolors='white',
                linewidths=0.3,
                transform=ccrs.PlateCarree(),
                zorder=10
            )
            
            # Plot airborne particles
            if np.sum(active) > 0:
                ax.scatter(
                    lons[active],
                    lats[active],
                    c='#00a8ff',
                    s=5,
                    alpha=0.4,
                    edgecolors='none',
                    transform=ccrs.PlateCarree(),
                    zorder=5,
                    label='Airborne'
                )
            
            # Colorbar
            cbar = plt.colorbar(scatter, ax=ax, orientation='vertical',
                               pad=0.02, shrink=0.6, aspect=20)
            cbar.set_label(color_label, 
                          rotation=270, labelpad=20, color='#cccccc', fontsize=11, fontweight='bold')
            cbar.ax.tick_params(colors='#cccccc', labelsize=9)
            cbar.ax.set_facecolor('#1a1a1a')
            
            # Title with time information
            actual_time_hours = best_snapshot['time'] / 3600.0
            title = f"Nuclear Fallout Deposition - {target_hours}h Mark\n"
            title += f"Actual Time: {actual_time_hours:.1f}h | Deposited: {np.sum(deposited_mask)} particles"
            ax.set_title(title, fontsize=16, fontweight='bold', color='#ffffff', pad=20)
            
            # Legend
            legend = ax.legend(loc='upper left', framealpha=0.9,
                              facecolor='#2d2d2d', edgecolor='#666666',
                              fontsize=10, labelcolor='#cccccc')
            legend.get_frame().set_linewidth(1)
            
            fig.patch.set_facecolor('#1a1a1a')
            
            # Save
            filename = os.path.join(output_dir, f"{prefix}_{timestamp}_{target_hours}h_deposition.png")
            plt.savefig(filename, dpi=300, facecolor='#1a1a1a', bbox_inches='tight', edgecolor='none')
            print(f"Time-lapse map saved: {filename}")
            plt.close()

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
        
        # Draw a vertical line from ground to max altitude at explosion origin
        max_alt = np.max(alts) if len(alts) > 0 else 0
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
        custom_lines.append(Line2D([0], [0], marker='*', color='w', markerfacecolor='yellow', markeredgecolor='black', markersize=10, label='Origin'))  # Reduced from 15
        
        # Mark explosion origin
        ax.scatter(
            origin_lon,
            origin_lat,
            0,
            c="yellow",
            s=100,  # Reduced from 500
            marker="*",
            edgecolors="black",
            linewidths=1.5,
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
