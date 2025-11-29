import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D


class GridMapper:
    """
    Handles the Eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_fallout_map(self, particle_manager, filename="fallout_map.png"):
        """
        Plots a scatter map of deposited particles over a World/Europe map.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active

        # Plot only deposited particles (inactive)
        deposited_mask = ~active

        if np.sum(deposited_mask) == 0:
            print("No deposition to plot yet.")
            return

        plt.figure(figsize=(12, 10))
        
        # --- 1. Draw Map Background (World/Europe) ---
        # We need a map that covers the entire plume trajectory (likely reaching Scandinavia).
        # Using a lightweight World GeoJSON.
        geojson_url = "https://raw.githubusercontent.com/python-visualization/folium/master/examples/data/world-countries.json"
        
        try:
            print("Fetching World map...")
            import requests
            import json
            
            response = requests.get(geojson_url, timeout=10)
            if response.status_code == 200:
                geo_data = response.json()
                
                # Plot polygons
                for feature in geo_data['features']:
                    coords = feature['geometry']['coordinates']
                    geom_type = feature['geometry']['type']
                    
                    # Simple color scheme: Grey land, white ocean
                    if geom_type == 'Polygon':
                        for poly in coords:
                            poly_np = np.array(poly)
                            plt.fill(poly_np[:, 0], poly_np[:, 1], color='#E0E0E0', edgecolor='k', linewidth=0.5, zorder=0)
                    elif geom_type == 'MultiPolygon':
                        for multipoly in coords:
                            for poly in multipoly:
                                poly_np = np.array(poly)
                                plt.fill(poly_np[:, 0], poly_np[:, 1], color='#E0E0E0', edgecolor='k', linewidth=0.5, zorder=0)
                print("Map background loaded.")
            else:
                print("Failed to download map background.")
        except Exception as e:
            print(f"Could not load map background: {e}")

        # --- 2. Plot Particles ---
        plt.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c="red",
            s=2,
            alpha=0.6,
            label="Fallout",
            zorder=5
        )

        # Plot active particles lightly
        plt.scatter(
            lons[active], lats[active], c="blue", s=1, alpha=0.2, label="Airborne", zorder=4
        )

        plt.title("Nuclear Fallout Deposition Map")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend()
        plt.grid(True, alpha=0.3)
        
        # Set bounds to focus on the cloud + origin
        all_lats = np.concatenate([lats, [51.5]]) # Include London
        all_lons = np.concatenate([lons, [-0.12]])
        
        # Use nanmin/nanmax to ignore NaNs
        min_lat = np.nanmin(all_lats) - 2.0
        max_lat = np.nanmax(all_lats) + 2.0
        min_lon = np.nanmin(all_lons) - 2.0
        max_lon = np.nanmax(all_lons) + 2.0
        
        # Ensure finite bounds
        if not np.isfinite([min_lat, max_lat, min_lon, max_lon]).all():
             print("[WARNING] Computed bounds are not finite. Using default Europe bounds.")
             min_lat, max_lat = 35.0, 70.0
             min_lon, max_lon = -10.0, 40.0
        
        print(f"DEBUG: Bounds -> Lat: {min_lat:.2f}-{max_lat:.2f}, Lon: {min_lon:.2f}-{max_lon:.2f}")

        plt.xlim(min_lon, max_lon)
        plt.ylim(min_lat, max_lat)
        
        # Enforce correct aspect ratio (1 / cos(lat))
        # Handle NaNs/Infs in lats
        valid_lats = all_lats[np.isfinite(all_lats)]
        
        if len(valid_lats) > 0:
            mean_lat = np.mean(valid_lats)
            # Clamp mean_lat to avoid cos(90)=0
            mean_lat = np.clip(mean_lat, -85, 85)
            
            try:
                aspect_ratio = 1.0 / np.cos(np.radians(mean_lat))
                if not np.isfinite(aspect_ratio) or aspect_ratio <= 0:
                    print(f"[WARNING] Calculated aspect ratio {aspect_ratio} is invalid. Using 1.0.")
                    aspect_ratio = 1.0
                
                print(f"DEBUG: Setting aspect ratio to {aspect_ratio:.4f} (Mean Lat: {mean_lat:.2f})")
                plt.gca().set_aspect(aspect_ratio, adjustable='box')
            except Exception as e:
                print(f"[WARNING] Failed to set aspect ratio: {e}")
        else:
            print("[WARNING] All latitudes are NaN/Inf, cannot set aspect ratio.")

    def aggregate_grid(self, particle_manager, resolution_deg=0.1):
        """
        Aggregates deposited particles into a 2D grid of activity concentration.
        resolution_deg: Grid cell size in degrees (approx 11km at equator).
        Returns: grid_activity, extent (min_lon, max_lon, min_lat, max_lat)
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        activity = particle_manager.activity
        
        # Filter for deposited particles
        deposited_mask = ~active
        if np.sum(deposited_mask) == 0:
            print("No deposition to aggregate.")
            return None, None
            
        dep_lats = lats[deposited_mask]
        dep_lons = lons[deposited_mask]
        dep_activity = activity[deposited_mask]
        
        # Determine bounds
        min_lat, max_lat = np.nanmin(dep_lats), np.nanmax(dep_lats)
        min_lon, max_lon = np.nanmin(dep_lons), np.nanmax(dep_lons)
        
        # Add buffer
        buffer = 1.0
        min_lat -= buffer
        max_lat += buffer
        min_lon -= buffer
        max_lon += buffer
        
        # Create bins
        lat_bins = np.arange(min_lat, max_lat + resolution_deg, resolution_deg)
        lon_bins = np.arange(min_lon, max_lon + resolution_deg, resolution_deg)
        
        # 2D Histogram (weighted by activity)
        grid_activity, _, _ = np.histogram2d(
            dep_lats, dep_lons, bins=[lat_bins, lon_bins], weights=dep_activity
        )
        
        # Normalize by cell area (approximate)
        # Area ~ (R * dlat) * (R * cos(lat) * dlon)
        # For simplicity, we'll just return raw activity per cell for now, 
        # or we could do a simple lat correction.
        # Let's stick to Activity per Cell (Arbitrary Units) for visualization.
        
        extent = [min_lon, max_lon, min_lat, max_lat]
        return grid_activity, extent

    def plot_heatmap(self, grid_activity, extent, filename="fallout_heatmap.png"):
        """
        Plots the aggregated activity grid as a heatmap.
        """
        if grid_activity is None:
            return

        plt.figure(figsize=(12, 10))
        
        # --- 1. Draw Map Background ---
        # (Reuse the World Map logic)
        geojson_url = "https://raw.githubusercontent.com/python-visualization/folium/master/examples/data/world-countries.json"
        try:
            import requests
            import json
            response = requests.get(geojson_url, timeout=10)
            if response.status_code == 200:
                geo_data = response.json()
                for feature in geo_data['features']:
                    coords = feature['geometry']['coordinates']
                    geom_type = feature['geometry']['type']
                    if geom_type == 'Polygon':
                        for poly in coords:
                            poly_np = np.array(poly)
                            plt.fill(poly_np[:, 0], poly_np[:, 1], color='#E0E0E0', edgecolor='k', linewidth=0.5, zorder=0)
                    elif geom_type == 'MultiPolygon':
                        for multipoly in coords:
                            for poly in multipoly:
                                poly_np = np.array(poly)
                                plt.fill(poly_np[:, 0], poly_np[:, 1], color='#E0E0E0', edgecolor='k', linewidth=0.5, zorder=0)
        except Exception as e:
            print(f"Could not load map background: {e}")

        # --- 2. Plot Heatmap ---
        # grid_activity is (n_lats, n_lons). imshow expects origin='lower' for standard cartesian
        # We need to mask zero values to make them transparent
        grid_masked = np.ma.masked_where(grid_activity <= 0, grid_activity)
        
        # Use log scale for better visibility of hotspots
        from matplotlib.colors import LogNorm
        
        plt.imshow(
            grid_masked,
            extent=extent,
            origin='lower',
            cmap='hot_r', # Reverse hot (white/yellow = high, red = low)
            alpha=0.7,
            zorder=5,
            norm=LogNorm(vmin=np.min(grid_masked[grid_masked > 0]), vmax=np.max(grid_masked))
        )
        
        plt.colorbar(label="Activity Concentration (Log Scale)")
        plt.title("Nuclear Fallout Deposition Heatmap")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        
        # Set limits
        plt.xlim(extent[0], extent[1])
        plt.ylim(extent[2], extent[3])
        
        # Aspect ratio
        mean_lat = (extent[2] + extent[3]) / 2.0
        plt.gca().set_aspect(1.0 / np.cos(np.radians(mean_lat)))
        
        plt.savefig(filename, dpi=150)
        print(f"Heatmap saved to {filename}")

    def plot_airborne_over_time(self, time_history, airborne_history):
        """
        Plots the number of airborne particles over time.
        
        Args:
            time_history: List of time values (seconds)
            airborne_history: List of airborne particle counts
        """
        plt.figure(figsize=(10, 6))
        plt.plot(time_history, airborne_history, linewidth=2, color='blue')
        plt.fill_between(time_history, airborne_history, alpha=0.3, color='blue')
        
        plt.title("Airborne Particles Over Time", fontsize=14, fontweight='bold')
        plt.xlabel("Time (seconds)", fontsize=12)
        plt.ylabel("Number of Airborne Particles", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        plt.savefig("airborne_over_time.png", dpi=150)
        print("Airborne time plot saved to airborne_over_time.png")
        plt.close()

    def plot_particle_positions(self, particle_manager, origin_lat, origin_lon, filename="particle_positions.png"):
        """
        Plots the final positions of all particles (2D).
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        
        # Filter invalid points
        valid_mask = np.isfinite(lats) & np.isfinite(lons)
        lats = lats[valid_mask]
        lons = lons[valid_mask]
        
        if len(lats) == 0:
            print("No valid particles to plot.")
            return

        plt.figure(figsize=(10, 8))
        plt.scatter(lons, lats, c="blue", s=1, alpha=0.5)
        plt.plot(origin_lon, origin_lat, 'r*', markersize=10, label="Origin")
        
        plt.title(f"Particle Positions (n={len(lats)})")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend()
        plt.grid(True)
        
        # Ensure aspect ratio is safe
        try:
            mean_lat = np.mean(lats)
            mean_lat = np.clip(mean_lat, -85, 85)
            aspect = 1.0 / np.cos(np.radians(mean_lat))
            if np.isfinite(aspect) and aspect > 0:
                plt.gca().set_aspect(aspect, adjustable='box')
        except:
            pass
            
        plt.tight_layout()
        plt.savefig(filename)
        print(f"Particle positions plot saved to {filename}")
        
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
        
        plt.title("Particle Positions (Relative to Explosion)", fontsize=14, fontweight='bold')
        plt.xlabel("Longitude", fontsize=12)
        plt.ylabel("Latitude", fontsize=12)
        plt.legend(loc='best', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.axis('equal')
        plt.tight_layout()
        
        plt.savefig("particle_positions.png", dpi=150)
        print("Particle positions plot saved to particle_positions.png")
        plt.close()

    def plot_3d_positions(self, particle_manager, origin_lat, origin_lon):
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
        ax.set_title("3D Particle Distribution", fontsize=14, fontweight='bold', pad=20)
        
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
        plt.savefig("particle_positions_3d.png", dpi=150, bbox_inches='tight')
        print("3D particle positions plot saved to particle_positions_3d.png")
        plt.close()

    def plot_3d_time_evolution(self, snapshots, origin_lat, origin_lon):
        """
        Plots particle positions over time in 3D, showing trajectory evolution.
        
        Args:
            snapshots: List of particle state snapshots from simulation
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
        """
        if len(snapshots) == 0:
            print("No snapshots available for time evolution plot.")
            return
        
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
        
        # Plot each snapshot with different color
        for idx, snapshot in enumerate(snapshots):
            lats = snapshot['lats']
            lons = snapshot['lons']
            alts = snapshot['alts']
            active = snapshot['active']
            time_elapsed = snapshot['time']
            
            # ONLY PLOT AIRBORNE PARTICLES (not deposited ones)
            # This prevents accumulation of deposited particles in later snapshots
            airborne_mask = active
            
            if np.sum(airborne_mask) == 0:
                print(f"  Skipping snapshot {idx} (no airborne particles)")
                continue
            
            # Only plot every Nth particle to avoid overcrowding
            airborne_indices = np.where(airborne_mask)[0]
            sample_rate = max(1, len(airborne_indices) // 100)  # Plot ~100 particles per snapshot
            sample_indices = airborne_indices[::sample_rate]
            
            # Calculate alpha (opacity) - keep good visibility throughout
            alpha = 0.7 + 0.2 * (idx / max(len(snapshots)-1, 1))  # 0.7 to 0.9
            
            # Calculate size - larger for later times
            point_size = 35 + 45 * (idx / max(len(snapshots)-1, 1))  # 35 to 80
            
            ax.scatter(
                lons[sample_indices],
                lats[sample_indices],
                alts[sample_indices],
                c=[colors[idx]],
                s=point_size,
                alpha=alpha,
                label=f"t={time_elapsed/60:.1f}min ({snapshot['airborne_count']} airborne)",
                edgecolors='white',  # White edge for better visibility
                linewidths=0.8
            )
            
            print(f"  Snapshot {idx+1}/{len(snapshots)}: t={time_elapsed:.0f}s, "
                  f"Alt range: {np.min(alts):.0f}-{np.max(alts):.0f}m, "
                  f"Airborne: {snapshot['airborne_count']}")
        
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
            label="Explosion Origin",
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
        ax.set_title("3D Particle Time Evolution\n(Color: Blue→Purple→Orange→Red = Time Progression)", 
                     fontsize=14, fontweight='bold', pad=20)
        
        # Set dark background for better color contrast
        ax.set_facecolor('#f5f5f5')
        ax.xaxis.pane.set_facecolor('#f0f0f0')
        ax.yaxis.pane.set_facecolor('#f0f0f0')
        ax.zaxis.pane.set_facecolor('#f0f0f0')
        
        # Set viewing angle
        ax.view_init(elev=20, azim=45)
        
        # Create custom legend (only show first, middle, last + origin)
        handles, labels = ax.get_legend_handles_labels()
        if len(handles) > 6:
            # Show first, a couple middle ones, last, and origin
            indices = [0, len(snapshots)//3, 2*len(snapshots)//3, len(snapshots)-1, -2, -1]
            handles = [handles[i] for i in indices if i < len(handles)]
            labels = [labels[i] for i in indices if i < len(labels)]
        
        ax.legend(handles, labels, loc='upper left', fontsize=9, framealpha=0.9)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig("particle_positions_3d_time_evolution.png", dpi=150, bbox_inches='tight')
        print("3D time evolution plot saved to particle_positions_3d_time_evolution.png\n")
        plt.close()
