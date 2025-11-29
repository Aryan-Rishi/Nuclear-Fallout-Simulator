def plot_3d_geographic_snapshots(self, snapshots, origin_lat, origin_lon, num_snapshots=5):
        """
        Creates 3D geographic visualizations showing altitude along with lat/lon over time.
        
        Args:
            snapshots: List of particle state snapshots from simulation
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
            num_snapshots: Number of time snapshots to generate (default 5)
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Install with: conda install -c conda-forge cartopy")
            return
        
        if not snapshots:
            print("No snapshots available for 3D geographic visualization.")
            return
        
        print(f"\n=== Creating {num_snapshots} 3D Geographic Snapshots ===")
        
        # Select evenly spaced snapshots
        total = len(snapshots)
        indices = list(range(total)) if total <= num_snapshots else np.linspace(0, total-1, num_snapshots, dtype=int)
        
        # Calculate global max weight for consistent coloring
        print("  Calculating global weight scale...")
        global_max_weight = 0
        for idx in indices:
            snap = snapshots[idx]
            weights = self._calculate_particle_weights(snap['lons'], snap['lats'])
            global_max_weight = max(global_max_weight, weights.max() if len(weights) > 0 else 0)
        
        for plot_num, idx in enumerate(indices):
            # Extract snapshot data
            snap = snapshots[idx]
            lons, lats, alts = snap['lons'], snap['lats'], snap['alts']
            time_hours = snap['time'] / 3600
            
            # Create 3D plot
            fig = plt.figure(figsize=(16, 12))
            ax = fig.add_subplot(111, projection='3d')
            
            # Calculate particle weights
            weights = self._calculate_particle_weights(lons, lats)
            
            # Plot particles in 3D space (lon, lat, altitude)
            scatter = ax.scatter(
                lons, lats, alts,
                c=weights, cmap='YlOrRd',
                alpha=0.6, s=30,
                vmin=0, vmax=global_max_weight,
                edgecolors='none'
            )
            
            # Mark explosion origin at ground level
            ax.scatter([origin_lon], [origin_lat], [0], 
                      c='yellow', s=400, marker='*', 
                      edgecolors='black', linewidths=2, zorder=1000)
            
            # Set labels and title
            ax.set_xlabel('Longitude', fontsize=12, labelpad=10)
            ax.set_ylabel('Latitude', fontsize=12, labelpad=10)
            ax.set_zlabel('Altitude (m)', fontsize=12, labelpad=10)
            ax.set_title(f'3D Geographic Distribution at t={time_hours:.2f} hours\n'
                        f'Airborne: {snap["airborne_count"]}, Deposited: {len(lats) - snap["airborne_count"]}',
                        fontsize=14, fontweight='bold', pad=20)
            
            # Set viewing angle
            ax.view_init(elev=25, azim=45)
            
            # Set background color
            ax.set_facecolor('#f5f5f5')
            ax.xaxis.pane.set_facecolor('#f0f0f0')
            ax.yaxis.pane.set_facecolor('#f0f0f0')
            ax.zaxis.pane.set_facecolor('#f0f0f0')
            
            # Add colorbar
            cbar = plt.colorbar(scatter, ax=ax, pad=0.1, shrink=0.7)
            cbar.set_label('Particle Density Weight', fontsize=11)
            
            # Add grid
            ax.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            # Save figure
            filename = f"geographic_3d_map_t{plot_num+1}_of_{num_snapshots}.png"
            plt.savefig(filename, dpi=200, bbox_inches='tight', facecolor='white')
            print(f"  Saved: {filename} (t={time_hours:.2f}h, alt range: {alts.min():.0f}-{alts.max():.0f}m)")
            plt.close(fig)
        
        print(f"3D geographic snapshots complete!\n")
