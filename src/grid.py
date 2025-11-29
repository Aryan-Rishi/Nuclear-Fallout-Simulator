import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import os
import time


class GridMapper:
    """
    Handles the Eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_deposition(self, particle_manager, filename="fallout_map.png"):
        """
        Plots a scatter map of deposited particles.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        
        # Get timestamp for title
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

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

        plt.title(f"Nuclear Fallout Deposition Map\nGenerated: {timestamp}")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend()
        plt.grid(True)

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
        ax.set_title(f"3D Particle Time Evolution\n(Color: Blue→Purple→Orange→Red = Time Progression)\nGenerated: {timestamp}", 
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
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"3D time evolution plot saved to {filename}\n")
        plt.close()
