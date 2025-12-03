import os
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
import time
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_AVAILABLE = True
except ImportError:
    CARTOPY_AVAILABLE = False
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

# Try to import imageio for animation creation
try:
    import imageio
    IMAGEIO_AVAILABLE = True
except ImportError:
    try:
        from PIL import Image
        PILLOW_AVAILABLE = True
        IMAGEIO_AVAILABLE = False
    except ImportError:
        IMAGEIO_AVAILABLE = False
        PILLOW_AVAILABLE = False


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
                                   output_dir="simulation_results", prefix="timelapse",
                                   use_fixed_extent=False, animation_mode=False):
        """
        Creates time-lapse maps showing deposition progression at different time intervals.
        
        Args:
            snapshots: List of particle snapshots from simulation
            origin_lat: Explosion origin latitude
            origin_lon: Explosion origin longitude
            time_intervals_hours: List of time intervals (hours) to create maps for
            output_dir: Output directory for maps
            prefix: Filename prefix
            use_fixed_extent: If True, calculate fixed map extent from all snapshots (for animation)
            animation_mode: If True, use "anim" in filename and generate frames for animation
        
        Returns:
            List of frame filenames created (for animation generation)
        """
        if not CARTOPY_AVAILABLE:
            print("Cartopy not available. Cannot create time-lapse maps.")
            return []
        
        if not snapshots:
            print("No snapshots available for time-lapse.")
            return []
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        frame_files = []
        
        # Calculate fixed extent from all snapshots if requested (for animation)
        fixed_extent = None
        if use_fixed_extent:
            print("  Calculating fixed map extent from all snapshots...")
            all_lons = []
            all_lats = []
            for snapshot in snapshots:
                lats = snapshot['lats']
                lons = snapshot['lons']
                active = snapshot['active']
                deposited_mask = ~active
                if np.sum(deposited_mask) > 0:
                    all_lons.extend(lons[deposited_mask])
                    all_lats.extend(lats[deposited_mask])
            
            if len(all_lons) > 0:
                lon_min_fixed = np.min(all_lons)
                lon_max_fixed = np.max(all_lons)
                lat_min_fixed = np.min(all_lats)
                lat_max_fixed = np.max(all_lats)
                
                lon_range = lon_max_fixed - lon_min_fixed
                lat_range = lat_max_fixed - lat_min_fixed
                
                # Add padding
                lat_padding = max(lat_range * 0.2, 5.0)
                lon_padding = max(lon_range * 0.2, 5.0)
                
                lat_min_fixed = max(-90, lat_min_fixed - lat_padding)
                lat_max_fixed = min(90, lat_max_fixed + lat_padding)
                lon_min_fixed = max(-180, lon_min_fixed - lon_padding)
                lon_max_fixed = min(180, lon_max_fixed + lon_padding)
                
                # Use global view if spread is large
                if lon_range > 120 or lat_range > 80:
                    fixed_extent = [-180, 180, -90, 90]
                else:
                    fixed_extent = [lon_min_fixed, lon_max_fixed, lat_min_fixed, lat_max_fixed]
                
                print(f"  Fixed extent: lon [{fixed_extent[0]:.2f}, {fixed_extent[1]:.2f}], lat [{fixed_extent[2]:.2f}, {fixed_extent[3]:.2f}]")
        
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
            
            # Get deposited particle coordinates (needed for both plotting and extent calculation)
            lons_deposited = lons[deposited_mask]
            lats_deposited = lats[deposited_mask]
            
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
                dlat = (lats_deposited - origin_lat) * 111.0
                dlon = (lons_deposited - origin_lon) * 111.0 * np.cos(np.radians(origin_lat))
                distances = np.sqrt(dlat**2 + dlon**2)
                max_dist = np.max(distances) if len(distances) > 0 else 1000.0
                color_data = 1.0 - (distances / max_dist) if max_dist > 0 else np.ones_like(distances)
                color_label = 'Deposition Intensity (Normalized)'
            
            # Determine map extent (use fixed extent if provided, otherwise calculate per frame)
            if fixed_extent is not None:
                # Use fixed extent for animation (consistent grid)
                lon_min, lon_max, lat_min, lat_max = fixed_extent
            else:
                # Calculate extent per frame (for static images)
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
            title = f"Nuclear Fallout Deposition - {target_hours:.1f}h Mark\n"
            title += f"Actual Time: {actual_time_hours:.1f}h | Deposited: {np.sum(deposited_mask)} particles"
            ax.set_title(title, fontsize=16, fontweight='bold', color='#ffffff', pad=20)
            
            # Legend
            legend = ax.legend(loc='upper left', framealpha=0.9,
                              facecolor='#2d2d2d', edgecolor='#666666',
                              fontsize=10, labelcolor='#cccccc')
            legend.get_frame().set_linewidth(1)
            
            fig.patch.set_facecolor('#1a1a1a')
            
            # Save with filename - different pattern for animation frames
            if animation_mode:
                # Animation frames: use minutes for 10-minute intervals
                time_minutes = int(target_hours * 60)
                filename = os.path.join(output_dir, f"{prefix}_{timestamp}_anim_{time_minutes}m_deposition.png")
            else:
                # Static images: use hours
                filename = os.path.join(output_dir, f"{prefix}_{timestamp}_{target_hours}h_deposition.png")
            
            plt.savefig(filename, dpi=300, facecolor='#1a1a1a', bbox_inches='tight', edgecolor='none')
            if not animation_mode or (len(frame_files) + 1) % 30 == 0 or (len(frame_files) + 1) == len(time_intervals_hours):
                print(f"Time-lapse map saved: {filename} ({len(frame_files) + 1}/{len(time_intervals_hours)})")
            frame_files.append(filename)
            plt.close()

        return frame_files

    def create_deposition_animation(self, frame_files, output_dir="simulation_results", 
                                    prefix="timelapse", timestamp=None, fps=60, format="gif"):
        """
        Create an animation from deposition frame images.
        
        Args:
            frame_files: List of frame image filenames (should be sorted by time)
            output_dir: Output directory for animation
            prefix: Filename prefix
            timestamp: Timestamp string for filename (if None, generates new one)
            fps: Frames per second for animation (default: 3)
            format: Animation format - "gif" or "mp4" (default: "gif")
        
        Returns:
            Animation filename if successful, None otherwise
        """
        if not frame_files:
            print("No frame files provided for animation.")
            return None
        
        # Sort frame files by time (extract time from filename)
        def extract_time(filename):
            # Filename format: prefix_timestamp_XXXh_deposition.png or prefix_timestamp_anim_XXXm_deposition.png
            basename = os.path.basename(filename)
            try:
                # Extract time from filename
                parts = basename.split('_')
                for part in parts:
                    if part.endswith('h') and part[:-1].replace('.', '').isdigit():
                        return float(part[:-1]) * 60  # Convert to minutes for sorting
                    elif part.endswith('m') and part[:-1].isdigit():
                        # Handle minute format (for animation frames)
                        return int(part[:-1])
            except:
                pass
            return 0
        
        frame_files_sorted = sorted(frame_files, key=extract_time)
        
        if len(frame_files_sorted) < 2:
            print(f"Need at least 2 frames for animation, got {len(frame_files_sorted)}")
            return None
        
        if timestamp is None:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
        
        # Create animation based on available libraries
        if format.lower() == "gif":
            if IMAGEIO_AVAILABLE:
                return self._create_gif_imageio(frame_files_sorted, output_dir, prefix, timestamp, fps)
            elif PILLOW_AVAILABLE:
                return self._create_gif_pillow(frame_files_sorted, output_dir, prefix, timestamp, fps)
            else:
                print("Cannot create GIF: imageio or Pillow not available.")
                print("Install with: pip install imageio OR pip install Pillow")
                return None
        elif format.lower() == "mp4":
            if IMAGEIO_AVAILABLE:
                return self._create_mp4_imageio(frame_files_sorted, output_dir, prefix, timestamp, fps)
            else:
                print("Cannot create MP4: imageio not available.")
                print("Install with: pip install imageio[ffmpeg]")
                return None
        else:
            print(f"Unsupported animation format: {format}. Use 'gif' or 'mp4'.")
            return None
    
    def _create_gif_imageio(self, frame_files, output_dir, prefix, timestamp, fps):
        """Create GIF using imageio with optimized settings."""
        try:
            animation_file = os.path.join(output_dir, "deposition_animation.gif")
            
            # Use imageio writer for better memory efficiency and control
            # Duration per frame in seconds for accurate fps
            duration = 1.0 / float(fps)  # For 60fps: 1/60 = 0.01667 seconds per frame
            
            print(f"Creating GIF from {len(frame_files)} frames...")
            
            # Use writer API for better memory management and quality
            with imageio.get_writer(
                animation_file,
                mode='I',
                duration=duration,
                loop=0,
                quantizer='wu',  # Wu quantization for better color quality
                palettesize=256  # Standard GIF palette size
            ) as writer:
                for i, frame_file in enumerate(frame_files):
                    if not os.path.exists(frame_file):
                        continue
                    
                    # Read and append frame
                    frame = imageio.imread(frame_file)
                    writer.append_data(frame)
                    
                    # Progress feedback for large animations
                    if (i + 1) % 10 == 0 or (i + 1) == len(frame_files):
                        print(f"  Processed {i + 1}/{len(frame_files)} frames...", end='\r')
            
            print()  # New line after progress
            file_size_mb = os.path.getsize(animation_file) / (1024 * 1024)
            print(f"GIF animation created: {animation_file}")
            print(f"  Frames: {len(frame_files)}, FPS: {fps}, Size: {file_size_mb:.1f} MB")
            return animation_file
        except Exception as e:
            print(f"Error creating GIF with imageio: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_gif_pillow(self, frame_files, output_dir, prefix, timestamp, fps):
        """Create GIF using Pillow with optimized settings."""
        try:
            from PIL import Image
            
            animation_file = os.path.join(output_dir, "deposition_animation.gif")
            
            print(f"Creating GIF from {len(frame_files)} frames...")
            
            # Read first frame to get dimensions and create palette
            if not frame_files or not os.path.exists(frame_files[0]):
                print("No valid frame images found.")
                return None
            
            first_frame = Image.open(frame_files[0])
            
            # Convert to RGB if needed (GIF requires RGB or palette mode)
            if first_frame.mode != 'RGB':
                first_frame = first_frame.convert('RGB')
            
            # Process all frames with consistent quantization
            # Use same quantization method for all frames to ensure color consistency
            frames = []
            for i, frame_file in enumerate(frame_files):
                if not os.path.exists(frame_file):
                    continue
                
                frame = Image.open(frame_file)
                
                # Convert to RGB if needed
                if frame.mode != 'RGB':
                    frame = frame.convert('RGB')
                
                # Quantize frame to 256 colors for GIF compatibility
                # Use consistent method for all frames
                try:
                    # Try new PIL API (Pillow 10.0+) with dithering
                    try:
                        frame_quantized = frame.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
                    except (AttributeError, TypeError):
                        # Fallback: older API
                        frame_quantized = frame.quantize(colors=256, dither=Image.FLOYDSTEINBERG)
                except (AttributeError, TypeError, ValueError):
                    # Final fallback: simple quantization
                    frame_quantized = frame.quantize(colors=256)
                
                frames.append(frame_quantized)
                
                # Progress feedback
                if (i + 1) % 10 == 0 or (i + 1) == len(frame_files):
                    print(f"  Processed {i + 1}/{len(frame_files)} frames...", end='\r')
            
            if not frames:
                print("No valid frame images found.")
                return None
            
            print()  # New line after progress
            
            # Calculate duration per frame (in milliseconds) for accurate fps
            # For 60fps: 1000/60 = 16.67ms, round to nearest integer
            # GIF format supports integer milliseconds only
            duration_ms = round(1000.0 / float(fps))  # For 60fps: 17ms (closest to 16.67ms)
            
            # Create optimized GIF
            frames[0].save(
                animation_file,
                save_all=True,
                append_images=frames[1:],
                duration=duration_ms,
                loop=0,
                optimize=True,  # Enable optimization
                disposal=2  # Clear to background between frames
            )
            
            file_size_mb = os.path.getsize(animation_file) / (1024 * 1024)
            print(f"GIF animation created: {animation_file}")
            print(f"  Frames: {len(frames)}, FPS: {fps}, Size: {file_size_mb:.1f} MB")
            return animation_file
        except Exception as e:
            print(f"Error creating GIF with Pillow: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_mp4_imageio(self, frame_files, output_dir, prefix, timestamp, fps):
        """Create MP4 using imageio with ffmpeg."""
        try:
            animation_file = os.path.join(output_dir, "deposition_animation.mp4")
            
            # Read all frames
            frames = []
            for frame_file in frame_files:
                if os.path.exists(frame_file):
                    frames.append(imageio.imread(frame_file))
            
            if not frames:
                print("No valid frame images found.")
                return None
            
            # Create MP4 (requires ffmpeg)
            imageio.mimsave(animation_file, frames, fps=fps, codec='libx264', quality=8)
            print(f"MP4 animation created: {animation_file} ({len(frames)} frames, {fps} fps)")
            return animation_file
        except Exception as e:
            print(f"Error creating MP4 with imageio: {e}")
            print("Note: MP4 creation requires ffmpeg. Install with: conda install ffmpeg OR brew install ffmpeg")
            return None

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
        
        # Deposited & Origin
        custom_lines.append(Line2D([0], [0], marker='x', color='w', markeredgecolor='red', markersize=8, label='Deposited (Ground)'))
        custom_lines.append(Line2D([0], [0], marker='*', color='w', markerfacecolor='yellow', markeredgecolor='black', markersize=10, label='Origin'))  # Reduced from 15
        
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
