import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import time
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D


class GridMapper:
    """
    handles the eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_deposition(self, particle_manager, filename="fallout_map.png"):
        """
        plots a scatter map of deposited particles colored by their radioactivity.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        activity = particle_manager.activity
        
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        deposited_mask = ~active

        if np.sum(deposited_mask) == 0:
            print("no deposition to plot yet.")
            return

        plt.figure(figsize=(12, 10))
        
        activities_plotted = activity[deposited_mask]
        
        scatter = plt.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c=activities_plotted,
            cmap='hot_r',
            s=10,
            alpha=0.7,
            label="fallout (deposited)",
            edgecolors='none'
        )
        
        cbar = plt.colorbar(scatter)
        cbar.set_label('radioactivity (becquerels)', rotation=270, labelpad=15)

        plt.scatter(
            lons[active], lats[active], c="blue", s=1, alpha=0.1, label="airborne"
        )

        plt.title(f"nuclear fallout deposition map (radioactivity)\ngenerated: {timestamp}", fontsize=14)
        plt.xlabel("longitude")
        plt.ylabel("latitude")
        plt.legend(loc='upper right')
        plt.grid(True, alpha=0.3)

        plt.savefig(filename)
        print(f"map saved to {filename}")

    def plot_airborne_over_time(self, time_history, airborne_history, filename="airborne_over_time.png"):
        """
        plots the number of airborne particles over time.
        """
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        plt.figure(figsize=(10, 6))
        plt.plot(time_history, airborne_history, linewidth=2, color='blue')
        plt.fill_between(time_history, airborne_history, alpha=0.3, color='blue')
        
        plt.title(f"airborne particles over time\ngenerated: {timestamp}", fontsize=14, fontweight='bold')
        plt.xlabel("time (seconds)", fontsize=12)
        plt.ylabel("number of airborne particles", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        plt.savefig(filename, dpi=150)
        print(f"airborne time plot saved to {filename}")
        plt.close()

    def plot_particle_positions(self, particle_manager, origin_lat, origin_lon, filename="particle_positions.png"):
        """
        plots the spatial distribution of all particles.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        plt.figure(figsize=(12, 10))
        
        deposited_mask = ~active
        if np.sum(deposited_mask) > 0:
            plt.scatter(
                lons[deposited_mask],
                lats[deposited_mask],
                c="red",
                s=5,
                alpha=0.6,
                label=f"deposited ({np.sum(deposited_mask)})",
                edgecolors='darkred',
                linewidths=0.5
            )
        
        if np.sum(active) > 0:
            plt.scatter(
                lons[active],
                lats[active],
                c="blue",
                s=5,
                alpha=0.6,
                label=f"airborne ({np.sum(active)})",
                edgecolors='darkblue',
                linewidths=0.5
            )
        
        plt.scatter(
            origin_lon,
            origin_lat,
            c="yellow",
            s=200,
            marker="*",
            edgecolors="black",
            linewidths=2,
            label="explosion origin",
            zorder=10
        )
        
        plt.title(f"particle positions\ngenerated: {timestamp}", fontsize=14, fontweight='bold')
        plt.xlabel("longitude", fontsize=12)
        plt.ylabel("latitude", fontsize=12)
        plt.legend(loc='best', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.axis('equal')
        plt.tight_layout()
        
        plt.savefig(filename, dpi=150)
        print(f"particle positions plot saved to {filename}")
        plt.close()

    def plot_3d_time_evolution(self, snapshots, origin_lat, origin_lon, filename="particle_positions_3d_time_evolution.png"):
        """
        plots particle positions over time in 3d.
        """
        if len(snapshots) == 0:
            print("no snapshots available for time evolution plot.")
            return
        
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"\ncreating 3d time evolution ({len(snapshots)} snapshots)")
        
        fig = plt.figure(figsize=(16, 12))
        ax = fig.add_subplot(111, projection='3d')
        
        colors_list = [
            (0.0, '#0000FF'),
            (0.33, '#8B00FF'),
            (0.66, '#FF8C00'),
            (1.0, '#FF0000')
        ]
        n_bins = 256
        cmap_custom = LinearSegmentedColormap.from_list('custom', 
                                                         [c[1] for c in colors_list], 
                                                         N=n_bins)
        colors = [cmap_custom(i/max(len(snapshots)-1, 1)) for i in range(len(snapshots))]
        
        for idx, snapshot in enumerate(snapshots):
            lats = snapshot['lats']
            lons = snapshot['lons']
            alts = snapshot['alts']
            active = snapshot['active']
            
            airborne_mask = active
            
            if np.sum(airborne_mask) > 0:
                airborne_indices = np.where(airborne_mask)[0]
                sample_rate = max(1, len(airborne_indices) // 100)
                sample_indices = airborne_indices[::sample_rate]
                
                alpha = 0.4 + 0.5 * (idx / max(len(snapshots)-1, 1))
                point_size = 20 + 30 * (idx / max(len(snapshots)-1, 1))
                
                ax.scatter(
                    lons[sample_indices],
                    lats[sample_indices],
                    alts[sample_indices],
                    c=[colors[idx]],
                    s=point_size,
                    alpha=alpha,
                    edgecolors='none',
                    linewidths=0
                )

        last_snapshot = snapshots[-1]
        lats_final = last_snapshot['lats']
        lons_final = last_snapshot['lons']
        active_final = last_snapshot['active']
        
        deposited_mask = ~active_final
        
        if np.sum(deposited_mask) > 0:
            deposited_indices = np.where(deposited_mask)[0]
            sample_rate_dep = max(1, len(deposited_indices) // 500) 
            sample_indices_dep = deposited_indices[::sample_rate_dep]
            
            ax.scatter(
                lons_final[sample_indices_dep],
                lats_final[sample_indices_dep],
                np.zeros_like(lons_final[sample_indices_dep]),
                c='red',
                s=15,
                alpha=0.8,
                label=f"final deposition ({np.sum(deposited_mask)} particles)",
                edgecolors='darkred',
                linewidths=0.5,
                marker='x'
            )
            print(f"  added final deposition layer: {np.sum(deposited_mask)} particles")

        custom_lines = []
        
        custom_lines.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=colors[0], markersize=10, label='start (t=0)'))
        
        num_snapshots = len(snapshots)
        if num_snapshots > 2:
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
        
        end_time = snapshots[-1]['time']
        end_label = f"{end_time:.0f}s"
        if end_time >= 60:
            end_label = f"{end_time/60:.1f}m"
        if end_time >= 3600:
            end_label = f"{end_time/3600:.1f}h"
            
        custom_lines.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=colors[-1], markersize=10, label=f'end (t={end_label})'))
        
        custom_lines.append(Line2D([0], [0], marker='x', color='w', markeredgecolor='red', markersize=8, label='deposited (ground)'))
        custom_lines.append(Line2D([0], [0], marker='*', color='w', markerfacecolor='yellow', markeredgecolor='black', markersize=15, label='origin'))
        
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
        
        max_alt_overall = max(np.max(s['alts']) for s in snapshots)
        ax.plot(
            [origin_lon, origin_lon],
            [origin_lat, origin_lat],
            [0, max_alt_overall],
            'k--',
            linewidth=2,
            alpha=0.5,
            label=f"initial cloud ({max_alt_overall/1000:.1f} km)"
        )
        
        ax.set_xlabel("longitude", fontsize=12, labelpad=10)
        ax.set_ylabel("latitude", fontsize=12, labelpad=10)
        ax.set_zlabel("altitude (m)", fontsize=12, labelpad=10)
        ax.set_title(f"3d particle time evolution & final deposition\ngenerated: {timestamp}", 
                     fontsize=14, fontweight='bold', pad=20)
        
        ax.set_facecolor('#f5f5f5')
        ax.xaxis.pane.set_facecolor('#f0f0f0')
        ax.yaxis.pane.set_facecolor('#f0f0f0')
        ax.zaxis.pane.set_facecolor('#f0f0f0')
        
        ax.view_init(elev=20, azim=45)
        
        ax.legend(handles=custom_lines, loc='upper left', fontsize=9, framealpha=0.9)
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(filename, dpi=150, bbox_inches='tight')
        print(f"3d time evolution plot saved to {filename}\n")
        plt.close()
