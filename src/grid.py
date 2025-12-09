import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_AVAILABLE = True
except ImportError:
    CARTOPY_AVAILABLE = False
    print("Warning: cartopy not available. Geographic maps will not work.")
    print("Install with: pip install cartopy")


class GridMapper:
    """
    Handles the Eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_deposition(self, particle_manager):
        """
        Plots a scatter map of deposited particles.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active

        # Plot only deposited particles (inactive)
        deposited_mask = ~active

        if np.sum(deposited_mask) == 0:
            print("No deposition to plot yet.")
            return

        plt.figure(figsize=(10, 8))
        plt.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c="red",
            s=1,
            alpha=0.5,
            label="Fallout",
        )

        # Plot active particles lightly
        plt.scatter(
            lons[active], lats[active], c="blue", s=1, alpha=0.1, label="Airborne"
        )

        plt.title("Nuclear Fallout Deposition Map")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend()
        plt.grid(True)

        # Save to file instead of showing (better for headless environments)
        plt.savefig("fallout_map.png")
        print("Map saved to fallout_map.png")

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

    def plot_particle_positions(self, particle_manager, origin_lat, origin_lon):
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

    def plot_geographic_snapshots(self, snapshots, origin_lat, origin_lon, num_snapshots=5):
        import warnings
        warnings.filterwarnings('ignore', category=RuntimeWarning, module='shapely')
        
        print(f"\n=== Creating {num_snapshots} Geographic Map Snapshots ===")
        
        # Select snapshots to show gradual movement from origin
        # Prioritize early snapshots where movement is most visible
        if len(snapshots) <= num_snapshots:
            indices = list(range(len(snapshots)))
        else:
            # Strategy: Select snapshots from early phase where particles are actively moving
            # Use a weighted selection that favors early times
            times = np.array([snap['time'] for snap in snapshots])
            total_time = times[-1] - times[0]
            
            # Select snapshots across the full simulation time, with more weight on early phase
            # Use a combination: first 3 snapshots from early phase, last 2 from later phase
            # This ensures we see both early movement and later deposition
            
            # Find snapshots in early phase (first 30% of time)
            early_time_end = times[0] + total_time * 0.3
            early_mask = times <= early_time_end
            early_indices = np.where(early_mask)[0]
            
            # Find snapshots in later phase (remaining time)
            late_mask = times > early_time_end
            late_indices = np.where(late_mask)[0]
            
            indices = []
            seen = set()
            
            # Select first 3 snapshots from early phase (logarithmic spacing for gradual movement)
            if len(early_indices) >= 3:
                log_start = np.log(1)
                log_end = np.log(len(early_indices))
                log_spacing = np.linspace(log_start, log_end, 3)
                for log_val in log_spacing:
                    idx = early_indices[int(np.exp(log_val)) - 1]
                    if idx not in seen:
                        indices.append(idx)
                        seen.add(idx)
            else:
                # Not enough early snapshots, use all of them
                for idx in early_indices:
                    if idx not in seen:
                        indices.append(idx)
                        seen.add(idx)
            
            # Select remaining snapshots from later phase (evenly spaced)
            remaining = num_snapshots - len(indices)
            if remaining > 0 and len(late_indices) > 0:
                if len(late_indices) >= remaining:
                    late_selected = np.linspace(0, len(late_indices)-1, remaining, dtype=int)
                    for i in late_selected:
                        idx = late_indices[i]
                        if idx not in seen:
                            indices.append(idx)
                            seen.add(idx)
                else:
                    # Not enough late snapshots, use all of them
                    for idx in late_indices:
                        if idx not in seen:
                            indices.append(idx)
                            seen.add(idx)
            
            # Always ensure we have the first snapshot (t=0) and last snapshot
            if 0 not in indices:
                indices.insert(0, 0)
            if len(snapshots) > 0 and (len(snapshots) - 1) not in indices:
                indices.append(len(snapshots) - 1)
            
            # Remove duplicates and sort, then trim to requested number
            indices = sorted(list(set(indices)))[:num_snapshots]
        
        # Debug: Print which snapshots we're using with position info
        print(f"  Selected {len(indices)} snapshots from {len(snapshots)} total (prioritizing early movement):")
        for i, idx in enumerate(indices):
            if idx < len(snapshots):
                snap = snapshots[idx]
                valid_lons = snap['lons'][np.isfinite(snap['lons'])]
                valid_lats = snap['lats'][np.isfinite(snap['lats'])]
                if len(valid_lons) > 0:
                    lon_center = (valid_lons.min() + valid_lons.max()) / 2
                    lat_center = (valid_lats.min() + valid_lats.max()) / 2
                    print(f"    Snapshot {i+1}: idx={idx}, step={snap['step']}, t={snap['time']/3600:.2f}h, "
                          f"center=({lon_center:.2f}°, {lat_center:.2f}°), active={snap['airborne_count']}")
                else:
                    print(f"    Snapshot {i+1}: idx={idx}, step={snap['step']}, t={snap['time']/3600:.2f}h, active={snap['airborne_count']}")
        
        print("  Calculating global weight scale...")
        weight_maxes = [self._calculate_particle_weights(snapshots[idx]['lons'], snapshots[idx]['lats']).max() if len(snapshots[idx]['lons']) > 0 else 0 for idx in indices]
        global_max_weight = max(weight_maxes) if weight_maxes else 0
        # Set maximum weight to 2.0 for colorbar scaling
        global_max_weight = 2.0
        print(f"  Global max weight: {global_max_weight:.4f} (fixed at 2.0)")
        
        uk_regions = cfeature.NaturalEarthFeature(category='cultural', name='admin_1_states_provinces_lines', scale='50m', facecolor='none')
        
        for plot_num, idx in enumerate(indices):
            if idx >= len(snapshots):
                print(f"  Warning: Snapshot index {idx} out of range (max: {len(snapshots)-1}), skipping...")
                continue
                
            snap = snapshots[idx]
            # Make sure we're using a fresh copy of the snapshot data
            lons = np.array(snap['lons'])  # Create new array to ensure we have the right data
            lats = np.array(snap['lats'])
            time_hours = snap['time'] / 3600
            active = np.array(snap['active'])
            
            # Verify this snapshot is different from the previous one and show progression
            if plot_num > 0:
                prev_idx = indices[plot_num-1]
                if prev_idx < len(snapshots):
                    prev_snap = snapshots[prev_idx]
                    # Check if positions are actually different
                    if len(lons) == len(prev_snap['lons']):
                        lon_diff = np.abs(lons - prev_snap['lons'])
                        lat_diff = np.abs(lats - prev_snap['lats'])
                        max_lon_diff = np.max(lon_diff[np.isfinite(lon_diff)]) if np.any(np.isfinite(lon_diff)) else 0
                        max_lat_diff = np.max(lat_diff[np.isfinite(lat_diff)]) if np.any(np.isfinite(lat_diff)) else 0
                        mean_lon_diff = np.mean(lon_diff[np.isfinite(lon_diff)]) if np.any(np.isfinite(lon_diff)) else 0
                        mean_lat_diff = np.mean(lat_diff[np.isfinite(lat_diff)]) if np.any(np.isfinite(lat_diff)) else 0
                        
                        # Calculate center positions for comparison
                        prev_valid_lons = prev_snap['lons'][np.isfinite(prev_snap['lons'])]
                        prev_valid_lats = prev_snap['lats'][np.isfinite(prev_snap['lats'])]
                        if len(prev_valid_lons) > 0 and len(valid_lons) > 0:
                            prev_lon_center = (prev_valid_lons.min() + prev_valid_lons.max()) / 2
                            prev_lat_center = (prev_valid_lats.min() + prev_valid_lats.max()) / 2
                            lon_center = (valid_lons.min() + valid_lons.max()) / 2
                            lat_center = (valid_lats.min() + valid_lats.max()) / 2
                            center_moved_lon = lon_center - prev_lon_center
                            center_moved_lat = lat_center - prev_lat_center
                            
                            print(f"  Snapshot {plot_num+1} progression: center moved ({center_moved_lon:+.3f}°, {center_moved_lat:+.3f}°), "
                                  f"mean particle movement: ({mean_lon_diff:.3f}°, {mean_lat_diff:.3f}°)")
                        
                        if max_lon_diff < 1e-6 and max_lat_diff < 1e-6:
                            print(f"  WARNING: Snapshot {plot_num+1} has identical positions to previous snapshot!")
                        elif max_lon_diff < 0.01 and max_lat_diff < 0.01:
                            print(f"  WARNING: Snapshot {plot_num+1} shows very little movement (max diff: {max_lon_diff:.6f}°, {max_lat_diff:.6f}°)")
            
            # Debug: Print snapshot info with comparison to previous
            valid_lons = lons[np.isfinite(lons)]
            valid_lats = lats[np.isfinite(lats)]
            if len(valid_lons) > 0 and len(valid_lats) > 0:
                lon_range = f"[{valid_lons.min():.2f}, {valid_lons.max():.2f}]"
                lat_range = f"[{valid_lats.min():.2f}, {valid_lats.max():.2f}]"
                lon_span = valid_lons.max() - valid_lons.min()
                lat_span = valid_lats.max() - valid_lats.min()
                lon_center = (valid_lons.min() + valid_lons.max()) / 2
                lat_center = (valid_lats.min() + valid_lats.max()) / 2
                
                # Compare to previous snapshot if available
                if plot_num > 0 and indices[plot_num-1] < len(snapshots):
                    prev_snap = snapshots[indices[plot_num-1]]
                    prev_valid_lons = prev_snap['lons'][np.isfinite(prev_snap['lons'])]
                    prev_valid_lats = prev_snap['lats'][np.isfinite(prev_snap['lats'])]
                    if len(prev_valid_lons) > 0:
                        prev_lon_center = (prev_valid_lons.min() + prev_valid_lons.max()) / 2
                        prev_lat_center = (prev_valid_lats.min() + prev_valid_lats.max()) / 2
                        lon_moved = lon_center - prev_lon_center
                        lat_moved = lat_center - prev_lat_center
                        print(f"  Snapshot {plot_num+1}/{len(indices)} (idx {idx}, step {snap['step']}): t={time_hours:.2f}h, "
                              f"particles: {len(lons)}, active: {snap['airborne_count']}, "
                              f"center: ({lon_center:.2f}°, {lat_center:.2f}°), "
                              f"moved: ({lon_moved:+.3f}°, {lat_moved:+.3f}°) from previous")
                    else:
                        print(f"  Snapshot {plot_num+1}/{len(indices)} (idx {idx}, step {snap['step']}): t={time_hours:.2f}h, "
                              f"particles: {len(lons)}, active: {snap['airborne_count']}, "
                              f"lon: {lon_range}, lat: {lat_range}")
                else:
                    print(f"  Snapshot {plot_num+1}/{len(indices)} (idx {idx}, step {snap['step']}): t={time_hours:.2f}h, "
                          f"particles: {len(lons)}, active: {snap['airborne_count']}, "
                          f"lon: {lon_range} (span: {lon_span:.2f}°), "
                          f"lat: {lat_range} (span: {lat_span:.2f}°)")
            else:
                print(f"  Snapshot {plot_num+1}/{len(indices)} (idx {idx}, step {snap['step']}): t={time_hours:.2f}h, "
                      f"particles: {len(lons)}, active: {snap['airborne_count']}, "
                      f"WARNING: All coordinates are NaN/Inf!")
            
            # Filter out NaN and Inf values
            valid_mask = np.isfinite(lons) & np.isfinite(lats)
            if np.sum(valid_mask) == 0:
                print(f"  Warning: No valid particles in snapshot {idx}, skipping...")
                continue
            
            # Show all valid particles (both active and deposited) at this snapshot time
            lons_valid = lons[valid_mask]
            lats_valid = lats[valid_mask]
            active_valid = active[valid_mask] if len(active) == len(valid_mask) else np.ones(len(lons_valid), dtype=bool)
            
            # Calculate extent including both particles and origin
            lon_min, lon_max = lons_valid.min(), lons_valid.max()
            lat_min, lat_max = lats_valid.min(), lats_valid.max()
            
            # Always include origin in extent to show movement relative to starting point
            lon_min = min(lon_min, origin_lon)
            lon_max = max(lon_max, origin_lon)
            lat_min = min(lat_min, origin_lat)
            lat_max = max(lat_max, origin_lat)
            
            # Fallback to origin if extent is invalid
            if not (np.isfinite(lon_min) and np.isfinite(lon_max) and 
                    np.isfinite(lat_min) and np.isfinite(lat_max)):
                lon_min, lon_max = origin_lon - 5, origin_lon + 5
                lat_min, lat_max = origin_lat - 5, origin_lat + 5
            
            fig, ax = plt.subplots(figsize=(12, 10), subplot_kw={'projection': ccrs.PlateCarree()})
            padding = 2
            ax.set_extent([lon_min - padding, lon_max + padding, lat_min - padding, lat_max + padding], crs=ccrs.PlateCarree())
            
            ax.add_feature(cfeature.LAND, facecolor='white', alpha=0.5, zorder=0)
            ax.add_feature(cfeature.OCEAN, facecolor='#4A90E2', alpha=0.5, zorder=0)
            ax.add_feature(cfeature.COASTLINE, linewidth=0.8, edgecolor='black', zorder=2)
            ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='gray', linestyle=':', zorder=2)
            ax.add_feature(uk_regions, linewidth=0.3, edgecolor='#888888', linestyle=':', alpha=0.7, zorder=2)
            
            gridlines = ax.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
            gridlines.top_labels = gridlines.right_labels = False
            
            # Plot all particles at this snapshot time
            weights = self._calculate_particle_weights(lons_valid, lats_valid)
            
            # Plot all particles (showing their positions at this specific time)
            scatter = ax.scatter(lons_valid, lats_valid, c=weights, cmap='YlOrRd', 
                               transform=ccrs.PlateCarree(), alpha=0.6, s=20,
                               vmin=0, vmax=global_max_weight, zorder=10,
                               edgecolors='none')
            
            # Add colorbar if we have particles to plot
            if scatter is not None:
                plt.colorbar(scatter, ax=ax, pad=0.05, shrink=0.8, label='Particle Weight')
            ax.set_title(f"Particle Distribution at t={time_hours:.2f} hours\n(Relative to Origin)", fontsize=14, fontweight='bold', pad=15)
            
            # Calculate deposited count from original data (before filtering)
            total_particles = len(snap['lats'])
            deposited_count = total_particles - snap['airborne_count']
            stats = f"Airborne: {snap['airborne_count']}\nDeposited: {deposited_count}"
            ax.text(0.02, 0.98, stats, transform=ax.transAxes, fontsize=11, verticalalignment='top', zorder=11, fontweight='bold', bbox=dict(boxstyle='round', facecolor='white', alpha=0.9, edgecolor='gray', linewidth=1.5))
            
            for patch in [fig.patch, ax.patch]:
                patch.set_facecolor('white')
            ax.set_facecolor('white')
            ax.set_frame_on(True)
            
            filename = f"geographic_map_t{plot_num+1}_of_{num_snapshots}.png"
            plt.savefig(filename, dpi=200, bbox_inches='tight', facecolor='white')
            print(f"  Saved: {filename} (t={time_hours:.2f}h, particles: {len(lons_valid)})")
            plt.close(fig)
        
        print(f"Geographic map snapshots complete!\n")
    
    def _calculate_particle_weights(self, lons, lats):
        """Calculate particle density weights using Gaussian KDE."""
        from scipy.stats import gaussian_kde
        
        if len(lons) <= 1:
            return np.ones(len(lons))
        
        try:
            positions = np.vstack([lons, lats])
            kernel = gaussian_kde(positions)
            return kernel(positions)
        except:
            return np.ones(len(lons))
    
    def plot_3d_geographic_snapshots(self, snapshots, origin_lat, origin_lon, num_snapshots=5):
        """
        Creates 3D geographic visualizations showing altitude along with lat/lon over time.
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Install with: pip install cartopy")
            return
        
        if not snapshots:
            print("No snapshots available for 3D geographic visualization.")
            return
            
        # Suppress shapely warnings
        import warnings
        warnings.filterwarnings('ignore', category=RuntimeWarning, module='shapely')
        
        print(f"\n=== Creating {num_snapshots} 3D Geographic Snapshots ===")
        
        # 1. Select snapshots
        total = len(snapshots)
        indices = list(range(total)) if total <= num_snapshots else np.linspace(0, total-1, num_snapshots, dtype=int)
        
        # 2. Calculate global scales and view bounds
        print("  Calculating global scales and bounds...")
        global_max_weight = 0
        global_max_alt = 0
        all_lons = []
        all_lats = []
        
        for idx in indices:
            snap = snapshots[idx]
            weights = self._calculate_particle_weights(snap['lons'], snap['lats'])
            global_max_weight = max(global_max_weight, weights.max() if len(weights) > 0 else 0)
            global_max_alt = max(global_max_alt, snap['alts'].max() if len(snap['alts']) > 0 else 0)
            all_lons.extend(snap['lons'])
            all_lats.extend(snap['lats'])
        
        # Set maximum weight to 2.0 for colorbar scaling
        global_max_weight = 2.0
            
        # Add padding to view bounds
        padding = 2.0
        lon_min, lon_max = min(all_lons) - padding, max(all_lons) + padding
        lat_min, lat_max = min(all_lats) - padding, max(all_lats) + padding
        
        # 3. Generate plots
        for plot_num, idx in enumerate(indices):
            snap = snapshots[idx]
            lons, lats, alts = snap['lons'], snap['lats'], snap['alts']
            time_hours = snap['time'] / 3600
            
            fig = plt.figure(figsize=(16, 12))
            ax = fig.add_subplot(111, projection='3d')
            
            # Set constant view limits
            ax.set_xlim(lon_min, lon_max)
            ax.set_ylim(lat_min, lat_max)
            if global_max_alt > 0:
                ax.set_zlim(-50, global_max_alt * 1.1)
            
            # Draw map wireframe
            self._draw_3d_map_wireframe(ax, lon_min, lon_max, lat_min, lat_max)
            
            # Plot particles
            weights = self._calculate_particle_weights(lons, lats)
            scatter = ax.scatter(lons, lats, alts, c=weights, cmap='YlOrRd',
                                alpha=0.8, s=40, vmin=0, vmax=global_max_weight,
                                edgecolors='none', zorder=10)
            
            # Configure appearance
            ax.set_xlabel('Longitude', fontsize=12, labelpad=10)
            ax.set_ylabel('Latitude', fontsize=12, labelpad=10)
            ax.set_zlabel('Altitude (m)', fontsize=12, labelpad=10)
            ax.set_title(f'3D Geographic Distribution at t={time_hours:.2f} hours\n'
                        f'Airborne: {snap["airborne_count"]}, Deposited: {len(lats) - snap["airborne_count"]}',
                        fontsize=14, fontweight='bold', pad=20)
            
            # View angle (Side view)
            ax.view_init(elev=20, azim=-60)
            
            # White background styling
            ax.set_facecolor('white')
            for axis in [ax.xaxis, ax.yaxis, ax.zaxis]:
                axis.pane.set_facecolor('white')
                axis._axinfo["grid"]['color'] = "#DDDDDD"
            
            # Colorbar
            cbar = fig.colorbar(scatter, ax=ax, pad=0.1, shrink=0.7)
            cbar.set_label('Particle Density Weight', fontsize=11)
            
            # Save
            filename = f"geographic_3d_map_t{plot_num+1}_of_{num_snapshots}.png"
            plt.savefig(filename, dpi=150, bbox_inches='tight', facecolor='white')
            print(f"  Saved: {filename} (t={time_hours:.2f}h)")
            plt.close(fig)
        
        print(f"3D geographic snapshots complete!\n")

    def _draw_3d_map_wireframe(self, ax, lon_min, lon_max, lat_min, lat_max):
        """Helper to draw clipped map wireframes in 3D."""
        # Use High-Resolution (10m) geometries for crisp detail
        coastlines = list(cfeature.NaturalEarthFeature(
            category='physical', name='coastline', scale='10m').geometries())
            
        borders = list(cfeature.NaturalEarthFeature(
            category='cultural', name='admin_0_boundary_lines_land', scale='10m').geometries())
            
        all_geoms = coastlines + borders
        
        # Z-level for map lines
        map_z = -5
        
        for geom in all_geoms:
            try:
                if geom.geom_type in ['LineString', 'MultiLineString']:
                    # Determine style
                    is_coast = geom in coastlines
                    color = 'black' if is_coast else '#333333'
                    lw = 2.5 if is_coast else 1.0
                    style = '-' if is_coast else ':'
                    
                    if geom.geom_type == 'LineString':
                        parts = [geom]
                    else:
                        parts = geom.geoms
                        
                    for part in parts:
                        coords = np.array(part.coords)
                        # Check intersection with view bounds
                        if (coords[:, 0].max() > lon_min and coords[:, 0].min() < lon_max and
                            coords[:, 1].max() > lat_min and coords[:, 1].min() < lat_max):
                            
                            # Clip to bounds manually by inserting NaNs for points outside
                            mask = (coords[:, 0] >= lon_min) & (coords[:, 0] <= lon_max) & \
                                   (coords[:, 1] >= lat_min) & (coords[:, 1] <= lat_max)
                            
                            if np.any(mask):
                                # Create clipped coordinates
                                clipped_x = coords[:, 0].copy()
                                clipped_y = coords[:, 1].copy()
                                clipped_x[~mask] = np.nan
                                clipped_y[~mask] = np.nan
                                
                                ax.plot(clipped_x, clipped_y, map_z,
                                       color=color, linewidth=lw, linestyle=style, 
                                       alpha=0.9, zorder=2)
            except:
                continue
