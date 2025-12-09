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
from matplotlib.collections import LineCollection, PolyCollection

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
                                    prefix="timelapse", timestamp=None, fps=60, format="gif",
                                    delete_frames_after_animation=False):
        """
        Create an animation from deposition frame images.
        
        Args:
            frame_files: List of frame image filenames (should be sorted by time)
            output_dir: Output directory for animation
            prefix: Filename prefix
            timestamp: Timestamp string for filename (if None, generates new one)
            fps: Frames per second for animation (default: 3)
            format: Animation format - "gif" or "mp4" (default: "gif")
            delete_frames_after_animation: If True, delete frame files after successful animation creation
        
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
        animation_file = None
        if format.lower() == "gif":
            if IMAGEIO_AVAILABLE:
                animation_file = self._create_gif_imageio(frame_files_sorted, output_dir, prefix, timestamp, fps)
            elif PILLOW_AVAILABLE:
                animation_file = self._create_gif_pillow(frame_files_sorted, output_dir, prefix, timestamp, fps)
            else:
                print("Cannot create GIF: imageio or Pillow not available.")
                print("Install with: pip install imageio OR pip install Pillow")
                return None
        elif format.lower() == "mp4":
            if IMAGEIO_AVAILABLE:
                animation_file = self._create_mp4_imageio(frame_files_sorted, output_dir, prefix, timestamp, fps)
            else:
                print("Cannot create MP4: imageio not available.")
                print("Install with: pip install imageio[ffmpeg]")
                return None
        else:
            print(f"Unsupported animation format: {format}. Use 'gif' or 'mp4'.")
            return None
        
        # Delete frame files after successful animation creation if requested
        if delete_frames_after_animation and animation_file:
            print(f"\nDeleting {len(frame_files_sorted)} frame files...")
            deleted_count = 0
            for frame_file in frame_files_sorted:
                try:
                    if os.path.exists(frame_file):
                        os.remove(frame_file)
                        deleted_count += 1
                except Exception as e:
                    print(f"  Warning: Could not delete {frame_file}: {e}")
            print(f"  Deleted {deleted_count}/{len(frame_files_sorted)} frame files.")
        
        return animation_file
    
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

    def _create_3d_base_map(self, ax, lon_min, lon_max, lat_min, lat_max):
        """
        Create a world map base layer in 3D space using cartopy.
        Renders cartopy map to image and displays on ground plane.
        
        Args:
            ax: 3D matplotlib axes
            lon_min, lon_max: Longitude bounds
            lat_min, lat_max: Latitude bounds
        """
        if not CARTOPY_AVAILABLE:
            # Fallback: simple grid lines
            self._draw_simple_gridlines(ax, lon_min, lon_max, lat_min, lat_max)
            return
        
        # Render cartopy map to image array
        # Create a temporary figure to render the map
        temp_fig = plt.figure(figsize=(16, 10), facecolor='#1a1a1a', dpi=100)
        temp_ax = plt.axes(projection=ccrs.PlateCarree())
        temp_ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
        temp_ax.set_facecolor('#1a1a1a')
        
        # Add modern map features matching 2D world map style
        temp_ax.add_feature(cfeature.COASTLINE, linewidth=0.8, edgecolor='#4a4a4a', alpha=0.8)
        temp_ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='#6a6a6a', alpha=0.6, linestyle='--')
        temp_ax.add_feature(cfeature.LAND, facecolor='#2d2d2d', alpha=0.7)
        temp_ax.add_feature(cfeature.OCEAN, facecolor='#1a1a2e', alpha=0.8)
        
        # Render to image array
        temp_fig.canvas.draw()
        
        # Get canvas buffer - use compatible method for all backends
        # Note: get_width_height() returns logical size, but buffer may be at different DPI
        logical_width, logical_height = temp_fig.canvas.get_width_height()
        
        buf = None
        width = logical_width
        height = logical_height
        
        try:
            # Try tostring_rgb() first (works on most backends)
            if hasattr(temp_fig.canvas, 'tostring_rgb'):
                buf_raw = np.frombuffer(temp_fig.canvas.tostring_rgb(), dtype=np.uint8)
                # RGB = 3 bytes per pixel
                num_pixels = len(buf_raw) // 3
                expected_size = logical_height * logical_width * 3
                if len(buf_raw) == expected_size:
                    width, height = logical_width, logical_height
                    buf = buf_raw.reshape((height, width, 3))
                else:
                    # Calculate actual dimensions from buffer size
                    # Assume width matches logical width (common case)
                    actual_height = num_pixels // logical_width
                    if actual_height * logical_width == num_pixels:
                        width, height = logical_width, actual_height
                        buf = buf_raw.reshape((height, width, 3))
                    else:
                        raise ValueError(f"Buffer size mismatch: got {len(buf_raw)}, expected {expected_size}")
            else:
                raise AttributeError("tostring_rgb not available")
        except (AttributeError, ValueError):
            try:
                # Fallback: tostring_argb() and convert ARGB to RGB
                if not hasattr(temp_fig.canvas, 'tostring_argb'):
                    raise AttributeError("tostring_argb not available")
                buf_raw = np.frombuffer(temp_fig.canvas.tostring_argb(), dtype=np.uint8)
                # ARGB = 4 bytes per pixel
                num_pixels = len(buf_raw) // 4
                expected_size_argb = logical_height * logical_width * 4
                if len(buf_raw) == expected_size_argb:
                    width, height = logical_width, logical_height
                    buf_argb = buf_raw.reshape((height, width, 4))
                else:
                    # Calculate actual dimensions from buffer size
                    # Assume width matches logical width (common case)
                    actual_height = num_pixels // logical_width
                    if actual_height * logical_width == num_pixels:
                        width, height = logical_width, actual_height
                        buf_argb = buf_raw.reshape((height, width, 4))
                    else:
                        raise ValueError(f"Cannot determine buffer dimensions: {len(buf_raw)} bytes, {num_pixels} pixels")
                # Convert ARGB to RGB: ARGB format is [A, R, G, B], we want RGB
                buf = buf_argb[:, :, 1:4]  # Skip alpha channel (index 0), keep RGB (indices 1-3)
            except (AttributeError, ValueError):
                try:
                    # Final fallback: use buffer_rgba() if available
                    if not hasattr(temp_fig.canvas, 'buffer_rgba'):
                        raise AttributeError("buffer_rgba not available")
                    buf_raw = np.frombuffer(temp_fig.canvas.buffer_rgba(), dtype=np.uint8)
                    # RGBA = 4 bytes per pixel
                    num_pixels = len(buf_raw) // 4
                    expected_size_rgba = logical_height * logical_width * 4
                    if len(buf_raw) == expected_size_rgba:
                        width, height = logical_width, logical_height
                        buf_rgba = buf_raw.reshape((height, width, 4))
                    else:
                        # Calculate actual dimensions from buffer size
                        actual_height = num_pixels // logical_width
                        if actual_height * logical_width == num_pixels:
                            width, height = logical_width, actual_height
                            buf_rgba = buf_raw.reshape((height, width, 4))
                        else:
                            raise ValueError(f"Cannot determine buffer dimensions: {len(buf_raw)} bytes")
                    # Convert RGBA to RGB (remove alpha channel)
                    buf = buf_rgba[:, :, 0:3]  # Keep RGB, skip alpha
                except AttributeError:
                    # If all methods fail, use a simple fallback
                    print("  Warning: Could not extract map image buffer, using simple grid fallback")
                    plt.close(temp_fig)
                    self._draw_simple_gridlines(ax, lon_min, lon_max, lat_min, lat_max)
                    return
        
        # Check if we successfully got a buffer
        if buf is None:
            print("  Warning: Could not extract map image buffer, using simple grid fallback")
            plt.close(temp_fig)
            self._draw_simple_gridlines(ax, lon_min, lon_max, lat_min, lat_max)
            return
        
        plt.close(temp_fig)
        
        # Create meshgrid for displaying the map image on ground plane
        # Use plot_surface with the image as facecolors
        # Match the image dimensions
        lon_grid = np.linspace(lon_min, lon_max, width)
        lat_grid = np.linspace(lat_min, lat_max, height)
        lon_mesh, lat_mesh = np.meshgrid(lon_grid, lat_grid)
        alt_mesh = np.zeros_like(lon_mesh)
        
        # Normalize image colors to [0, 1] range
        # Ensure dimensions match: buf is (height, width, 3)
        img_normalized = buf.astype(float) / 255.0
        
        # Plot the map as a surface with the rendered image as colors
        # facecolors must match meshgrid shape: (height, width, 3)
        ax.plot_surface(lon_mesh, lat_mesh, alt_mesh, 
                       facecolors=img_normalized, 
                       alpha=0.8, 
                       linewidth=0, 
                       antialiased=False, 
                       shade=False,
                       zorder=0)
        
        # Draw gridlines
        self._draw_3d_gridlines(ax, lon_min, lon_max, lat_min, lat_max)
    
    def _draw_3d_gridlines(self, ax, lon_min, lon_max, lat_min, lat_max):
        """
        Draw gridlines on the ground plane in 3D space.
        Matches the style of 2D world map gridlines.
        
        Args:
            ax: 3D matplotlib axes
            lon_min, lon_max: Longitude bounds
            lat_min, lat_max: Latitude bounds
        """
        # Determine grid spacing based on extent
        lon_range = lon_max - lon_min
        lat_range = lat_max - lat_min
        
        # Use appropriate spacing (every 10-20 degrees, or smaller for zoomed views)
        if lon_range > 60:
            lon_spacing = 20
        elif lon_range > 30:
            lon_spacing = 10
        else:
            lon_spacing = 5
        
        if lat_range > 40:
            lat_spacing = 20
        elif lat_range > 20:
            lat_spacing = 10
        else:
            lat_spacing = 5
        
        # Draw latitude lines (horizontal)
        lat_lines = np.arange(np.ceil(lat_min / lat_spacing) * lat_spacing,
                             np.floor(lat_max / lat_spacing) * lat_spacing + lat_spacing,
                             lat_spacing)
        for lat in lat_lines:
            if lat_min <= lat <= lat_max:
                lons_line = np.linspace(lon_min, lon_max, 100)
                lats_line = np.full_like(lons_line, lat)
                ax.plot(lons_line, lats_line, np.zeros_like(lons_line),
                       color='#666666', alpha=0.5, linewidth=0.5, linestyle=':', zorder=1)
        
        # Draw longitude lines (vertical)
        lon_lines = np.arange(np.ceil(lon_min / lon_spacing) * lon_spacing,
                             np.floor(lon_max / lon_spacing) * lon_spacing + lon_spacing,
                             lon_spacing)
        for lon in lon_lines:
            if lon_min <= lon <= lon_max:
                lats_line = np.linspace(lat_min, lat_max, 100)
                lons_line = np.full_like(lats_line, lon)
                ax.plot(lons_line, lats_line, np.zeros_like(lats_line),
                       color='#666666', alpha=0.5, linewidth=0.5, linestyle=':', zorder=1)
    
    def _draw_simple_gridlines(self, ax, lon_min, lon_max, lat_min, lat_max):
        """
        Fallback: Draw simple grid lines when cartopy is not available.
        
        Args:
            ax: 3D matplotlib axes
            lon_min, lon_max: Longitude bounds
            lat_min, lat_max: Latitude bounds
        """
        lon_grid = np.linspace(lon_min, lon_max, 20)
        lat_grid = np.linspace(lat_min, lat_max, 20)
        
        # Draw grid lines at altitude 0
        for lon in lon_grid:
            ax.plot([lon, lon], [lat_min, lat_max], [0, 0], 
                   'k-', alpha=0.1, linewidth=0.5)
        for lat in lat_grid:
            ax.plot([lon_min, lon_max], [lat, lat], [0, 0], 
                   'k-', alpha=0.1, linewidth=0.5)

    def _create_perspective_base_map(self, ax):
        """
        Create a full world map base layer on the ground plane (Z=0) using cartopy.
        Adapted from Basemap boilerplate approach - draws complete world map features
        directly in 3D space with proper scaling.
        
        Args:
            ax: 3D matplotlib axes
        """
        if not CARTOPY_AVAILABLE:
            # Fallback: simple ocean background
            ocean_corners = np.array([
                [-180, -90],
                [180, -90],
                [180, 90],
                [-180, 90]
            ])
            ocean_poly = PolyCollection([ocean_corners],
                                       facecolors='#1a1a2e',
                                       edgecolors='none',
                                       alpha=0.9)
            ax.add_collection3d(ocean_poly, zs=0, zdir='z')
            return
        
        # Create a temporary cartopy figure to extract drawing collections
        # Similar to Basemap's approach: draw features and extract as collections
        temp_fig = plt.figure(figsize=(16, 10), dpi=100, facecolor='#1a1a1a')
        temp_ax = plt.axes(projection=ccrs.PlateCarree())
        temp_ax.set_global()  # Full world map
        temp_ax.set_facecolor('#1a1a1a')
        
        # Draw features to extract collections (similar to Basemap's drawcoastlines/drawcountries)
        # We'll extract geometries and create collections manually
        
        # Get land polygons - full world, use lower resolution for performance
        land_polys = []
        try:
            land_feature = cfeature.NaturalEarthFeature('physical', 'land', '110m')
            geoms = land_feature.geometries()
            
            for geom in geoms:
                try:
                    if geom.geom_type == 'Polygon':
                        coords = list(geom.exterior.coords)
                        land_polys.append(coords)
                    elif geom.geom_type == 'MultiPolygon':
                        for poly in geom.geoms:
                            coords = list(poly.exterior.coords)
                            land_polys.append(coords)
                except Exception:
                    continue
        except Exception as e:
            print(f"  Warning: Could not load land features: {e}")
        
        # Create PolyCollection for land (on Z=0 plane) - similar to Basemap's landpolygons
        if land_polys:
            land_vertices = []
            # Limit polygons for performance but keep full world coverage
            for poly in land_polys[:200]:  # Increased limit for better coverage
                if len(poly) > 2:
                    vertices = np.array(poly)
                    # Ensure valid coordinates
                    vertices = vertices[(vertices[:, 0] >= -180) & (vertices[:, 0] <= 180) &
                                        (vertices[:, 1] >= -90) & (vertices[:, 1] <= 90)]
                    if len(vertices) > 2:
                        land_vertices.append(vertices)
            
            if land_vertices:
                land_collection = PolyCollection(land_vertices, 
                                                facecolors='#2d2d2d', 
                                                edgecolors='#4a4a4a',
                                                linewidths=0.5,
                                                alpha=0.8,
                                                closed=False)
                ax.add_collection3d(land_collection, zs=0, zdir='z')
        
        plt.close(temp_fig)
        
        # Draw coastlines - full world
        coastline_lines = []
        try:
            coast_feature = cfeature.COASTLINE
            geoms = coast_feature.geometries()
            
            for geom in geoms:
                try:
                    if geom.geom_type == 'LineString':
                        coords = list(geom.coords)
                        coastline_lines.append(coords)
                    elif geom.geom_type == 'MultiLineString':
                        for line in geom.geoms:
                            coords = list(line.coords)
                            coastline_lines.append(coords)
                except Exception:
                    continue
        except Exception as e:
            print(f"  Warning: Could not load coastline features: {e}")
        
        # Plot coastlines directly (full world coverage)
        if coastline_lines:
            for line in coastline_lines[:300]:  # Increased limit for better coverage
                if len(line) > 1:
                    vertices = np.array(line)
                    # Ensure valid coordinates
                    vertices = vertices[(vertices[:, 0] >= -180) & (vertices[:, 0] <= 180) &
                                       (vertices[:, 1] >= -90) & (vertices[:, 1] <= 90)]
                    if len(vertices) > 1:
                        ax.plot(vertices[:, 0], vertices[:, 1], np.zeros(len(vertices)),
                               color='#5a5a5a', linewidth=0.8, alpha=0.9, zorder=2)
        
        # Draw borders - full world
        border_lines = []
        try:
            border_feature = cfeature.BORDERS
            geoms = border_feature.geometries()
            
            for geom in geoms:
                try:
                    if geom.geom_type == 'LineString':
                        coords = list(geom.coords)
                        border_lines.append(coords)
                    elif geom.geom_type == 'MultiLineString':
                        for line in geom.geoms:
                            coords = list(line.coords)
                            border_lines.append(coords)
                except Exception:
                    continue
        except Exception as e:
            print(f"  Warning: Could not load border features: {e}")
        
        # Plot borders directly (full world coverage)
        if border_lines:
            for line in border_lines[:300]:  # Increased limit for better coverage
                if len(line) > 1:
                    vertices = np.array(line)
                    # Ensure valid coordinates
                    vertices = vertices[(vertices[:, 0] >= -180) & (vertices[:, 0] <= 180) &
                                       (vertices[:, 1] >= -90) & (vertices[:, 1] <= 90)]
                    if len(vertices) > 1:
                        ax.plot(vertices[:, 0], vertices[:, 1], np.zeros(len(vertices)),
                               color='#6a6a6a', linewidth=0.5, alpha=0.7, linestyle='-', zorder=2)
        
        # Draw ocean background as full world rectangle on Z=0
        ocean_corners = np.array([
            [-180, -90],
            [180, -90],
            [180, 90],
            [-180, 90]
        ])
        ocean_poly = PolyCollection([ocean_corners],
                                   facecolors='#1a1a2e',
                                   edgecolors='none',
                                   alpha=0.9)
        ax.add_collection3d(ocean_poly, zs=0, zdir='z')
    
    def plot_3d_perspective_animation(self, snapshots, origin_lat, origin_lon,
                                     time_intervals_hours=None,
                                     output_dir="simulation_results",
                                     prefix="3d_perspective",
                                     fps=60,
                                     format="gif"):
        """
        Create a modern perspective map visualization showing fallout particles falling
        from high altitude to the Earth's surface. The map is viewed at a 35-degree
        angle from vertical, showing both geographic spread and altitude.
        
        Args:
            snapshots: List of particle snapshots from simulation
            origin_lat: Explosion origin latitude
            origin_lon: Explosion origin longitude
            time_intervals_hours: List of time intervals (hours) for frames
            output_dir: Output directory for frames
            prefix: Filename prefix
            fps: Frames per second (not used, kept for compatibility)
            format: Animation format (not used, kept for compatibility)
        
        Returns:
            None (static frames are generated)
        """
        if not snapshots:
            print("No snapshots available for 3D perspective visualization.")
            return None
        
        print(f"\n{'='*60}")
        print("Creating 3D Perspective Map Fallout Visualization")
        print(f"{'='*60}")
        
        # Determine time intervals
        if time_intervals_hours is None:
            # Default: 2, 6, 12, 24 hours
            time_intervals_hours = [2, 6, 12, 24]
        
        # Calculate map extent from all snapshots
        print("  Calculating map extent from all snapshots...")
        all_lons = []
        all_lats = []
        all_alts = []
        
        for snapshot in snapshots:
            all_lons.extend(snapshot['lons'])
            all_lats.extend(snapshot['lats'])
            all_alts.extend(snapshot['alts'])
        
        if len(all_lons) == 0:
            print("  No particle data found.")
            return None
        
        lon_min = np.min(all_lons)
        lon_max = np.max(all_lons)
        lat_min = np.min(all_lats)
        lat_max = np.max(all_lats)
        alt_max = np.max(all_alts)
        
        # Add padding for better visualization
        lon_range = lon_max - lon_min
        lat_range = lat_max - lat_min
        
        lon_padding = max(lon_range * 0.15, 2.0)
        lat_padding = max(lat_range * 0.15, 2.0)
        
        lon_min = max(-180, lon_min - lon_padding)
        lon_max = min(180, lon_max + lon_padding)
        lat_min = max(-90, lat_min - lat_padding)
        lat_max = min(90, lat_max + lat_padding)
        
        print(f"  Map bounds: lon [{lon_min:.2f}, {lon_max:.2f}], "
              f"lat [{lat_min:.2f}, {lat_max:.2f}], "
              f"alt [0, {alt_max/1000:.1f} km]")
        
        # Create altitude colormap (blue=high altitude, red=low altitude)
        from matplotlib.colors import Normalize
        altitude_norm = Normalize(vmin=0, vmax=alt_max)
        try:
            altitude_cmap = plt.colormaps['viridis']  # Modern colormap: purple=low, yellow=high
        except (AttributeError, KeyError):
            altitude_cmap = plt.cm.get_cmap('viridis')  # Fallback
        
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        frame_files = []
        
        # Generate frames
        print(f"  Generating {len(time_intervals_hours)} perspective map frames...")
        
        for frame_idx, target_hours in enumerate(time_intervals_hours):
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
            
            # Extract particle data
            lats = best_snapshot['lats']
            lons = best_snapshot['lons']
            alts = best_snapshot['alts']
            active = best_snapshot['active']
            
            # Separate airborne and deposited particles
            airborne_mask = active
            deposited_mask = ~active
            
            # Create 3D figure with modern dark theme
            fig = plt.figure(figsize=(18, 12), facecolor='#0a0a0a')
            ax = fig.add_subplot(111, projection='3d')
            
            # Configure 3D axes - completely remove all grids, panes, ticks, and labels
            ax.xaxis.pane.fill = False
            ax.yaxis.pane.fill = False
            ax.zaxis.pane.fill = False
            ax.xaxis.pane.set_visible(False)
            ax.yaxis.pane.set_visible(False)
            ax.zaxis.pane.set_visible(False)
            ax.grid(False)  # No grid lines
            
            # Remove all ticks and tick labels
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_zticks([])
            ax.tick_params(labelbottom=False, labelleft=False, labelright=False)
            
            # Create full world base map on ground plane (Z=0)
            self._create_perspective_base_map(ax)
            
            # Plot deposited particles (on ground, Z=0)
            if np.sum(deposited_mask) > 0:
                deposited_indices = np.where(deposited_mask)[0]
                # More aggressive sampling for performance - limit to 500 particles max
                max_deposited = 500
                sample_rate = max(1, len(deposited_indices) // max_deposited)
                sample_indices = deposited_indices[::sample_rate]
                
                ax.scatter(lons[sample_indices], lats[sample_indices], 
                          np.zeros(len(sample_indices)),
                          c='#ff4444', s=40, alpha=0.85, marker='x',
                          linewidths=1.2,
                          label=f'Deposited ({np.sum(deposited_mask)})',
                          zorder=15)
            
            # Plot airborne particles (above ground, Z=altitude)
            if np.sum(airborne_mask) > 0:
                airborne_indices = np.where(airborne_mask)[0]
                # More aggressive sampling for performance - limit to 500 particles max
                max_airborne = 500
                sample_rate = max(1, len(airborne_indices) // max_airborne)
                sample_indices = airborne_indices[::sample_rate]
                
                sampled_alts = alts[sample_indices]
                sampled_lons = lons[sample_indices]
                sampled_lats = lats[sample_indices]
                
                # Color by altitude (viridis: purple=low, yellow=high)
                colors = altitude_cmap(altitude_norm(sampled_alts))
                
                # Size proportional to altitude (larger = higher)
                sizes = 40 + 120 * (sampled_alts / max(alt_max, 1.0))
                
                ax.scatter(sampled_lons, sampled_lats, sampled_alts,
                          c=colors, s=sizes, alpha=0.75, edgecolors='none',
                          label=f'Airborne ({np.sum(airborne_mask)})',
                          zorder=20)
            
            # Mark origin on ground
            ax.scatter([origin_lon], [origin_lat], [0],
                      c='#ffdd00', s=400, marker='*',
                      edgecolors='#000000', linewidths=2.5,
                      label='Origin', zorder=25)
            
            # Set axis limits
            ax.set_xlim(lon_min, lon_max)
            ax.set_ylim(lat_min, lat_max)
            ax.set_zlim(0, alt_max * 1.1)  # Show space above particles
            
            # Labels with modern styling
            ax.set_xlabel('Longitude (°)', fontsize=12, color='#cccccc', labelpad=12)
            ax.set_ylabel('Latitude (°)', fontsize=12, color='#cccccc', labelpad=12)
            ax.set_zlabel('Altitude (m)', fontsize=12, color='#cccccc', labelpad=12)
            
            # Title
            actual_time_hours = best_snapshot['time'] / 3600.0
            title = f"Nuclear Fallout - Perspective Map View\n"
            title += f"Time: {target_hours:.1f}h | Actual: {actual_time_hours:.1f}h | "
            title += f"Airborne: {np.sum(airborne_mask)} | Deposited: {np.sum(deposited_mask)}"
            ax.set_title(title, fontsize=15, fontweight='bold', color='#ffffff', pad=25)
            
            # Set viewing angle: 35 degrees elevation from horizontal plane
            # Azimuth adjusted to show the map nicely
            ax.view_init(elev=35, azim=-60)
            
            # Add colorbar for altitude
            sm = plt.cm.ScalarMappable(cmap=altitude_cmap, norm=altitude_norm)
            sm.set_array([])
            cbar = fig.colorbar(sm, ax=ax, pad=0.12, shrink=0.65)
            cbar.set_label('Altitude (m) - Airborne Particles', rotation=270, 
                          labelpad=25, color='#cccccc', fontsize=11, fontweight='bold')
            cbar.ax.tick_params(colors='#cccccc', labelsize=10)
            
            # Modern legend styling
            ax.legend(loc='upper right', framealpha=0.95, facecolor='#1a1a1a', 
                     edgecolor='#444444', fontsize=10, labelcolor='#ffffff',
                     markerscale=1.2, frameon=True)
            
            # Save frame - reduced DPI for faster rendering (100 is sufficient)
            frame_filename = os.path.join(output_dir, 
                                         f"{prefix}_{timestamp}_perspective_{frame_idx:04d}.png")
            plt.savefig(frame_filename, dpi=100, facecolor='#0a0a0a', bbox_inches='tight', 
                       edgecolor='none', pad_inches=0.1)
            plt.close()
            
            frame_files.append(frame_filename)
            
            # Progress feedback
            if (frame_idx + 1) % 1 == 0 or (frame_idx + 1) == len(time_intervals_hours):
                print(f"    Generated {frame_idx + 1}/{len(time_intervals_hours)} frames...", end='\r')
        
        print()  # New line after progress
        
        if not frame_files:
            print("  No frames generated.")
            return None
        
        print(f"  Generated {len(frame_files)} static perspective map frames.")
        return None
