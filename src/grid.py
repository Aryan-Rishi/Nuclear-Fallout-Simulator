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

# Try to import scipy for particle weight calculation
try:
    from scipy.stats import gaussian_kde
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False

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
            print("Cartopy not available. Cannot create world map visualization.")
            print("Please install cartopy: pip install cartopy")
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
            format: Animation format - "gif" (default: "gif")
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
        else:
            print(f"Unsupported animation format: {format}. Use 'gif'.")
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
    
    def _calculate_particle_weights(self, lons, lats):
        """Calculate particle density weights using Gaussian KDE."""
        if not SCIPY_AVAILABLE:
            return np.ones(len(lons))
        
        if len(lons) <= 1:
            return np.ones(len(lons))
        
        try:
            positions = np.vstack([lons, lats])
            kernel = gaussian_kde(positions)
            return kernel(positions)
        except:
            return np.ones(len(lons))
    
    def plot_3d_geographic_snapshots(self, snapshots, origin_lat, origin_lon, num_snapshots=5, 
                                      output_dir="simulation_results", prefix="geographic_3d"):
        """
        Creates 3D geographic visualizations showing altitude along with lat/lon over time.
        
        Args:
            snapshots: List of particle state snapshots from simulation
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
            num_snapshots: Number of snapshots to create
            output_dir: Directory to save output files
            prefix: Prefix for output filenames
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
        
        # 2. Calculate global weight scale and altitude range (for consistent scaling across snapshots)
        print("  Calculating global weight scale and altitude range...")
        global_max_weight = 0
        global_max_alt = 0  # Use global max altitude for consistent vertical scaling
        
        for idx in indices:
            snap = snapshots[idx]
            weights = self._calculate_particle_weights(snap['lons'], snap['lats'])
            global_max_weight = max(global_max_weight, weights.max() if len(weights) > 0 else 0)
            # Find max altitude across all snapshots for consistent vertical scale
            valid_alts = snap['alts'][np.isfinite(snap['alts']) & (snap['alts'] >= 0)]
            if len(valid_alts) > 0:
                global_max_alt = max(global_max_alt, np.max(valid_alts))
        
        # Set maximum weight to 2.0 for colorbar scaling
        global_max_weight = 2.0
        
        # Ensure we have a reasonable global max altitude
        if global_max_alt == 0:
            global_max_alt = 10000.0  # Fallback
        
        print(f"  Global max altitude: {global_max_alt:.0f}m (will be used for consistent vertical scaling)")
        
        # 3. Generate plots with dynamic extent per snapshot (like world map time-lapse)
        for plot_num, idx in enumerate(indices):
            snap = snapshots[idx]
            lons, lats, alts = snap['lons'], snap['lats'], snap['alts']
            active = snap['active']  # Boolean array: True = airborne, False = deposited
            time_hours = snap['time'] / 3600
            
            # Calculate extent per snapshot based on DEPOSITED particles only
            # This prevents huge lateral scaling from following far-flung airborne particles
            # Filter valid particles
            valid_mask = np.isfinite(lons) & np.isfinite(lats) & np.isfinite(alts)
            if np.sum(valid_mask) == 0:
                print(f"  Warning: No valid particles in snapshot {idx}, skipping...")
                continue
            
            valid_lons = lons[valid_mask]
            valid_lats = lats[valid_mask]
            valid_alts = alts[valid_mask]
            valid_active = active[valid_mask]
            
            # Calculate bounds from DEPOSITED particles only (to prevent huge lateral scaling)
            deposited_mask = ~valid_active  # Deposited particles are inactive
            if np.sum(deposited_mask) > 0:
                deposited_lons = valid_lons[deposited_mask]
                deposited_lats = valid_lats[deposited_mask]
                lon_min_data, lon_max_data = np.min(deposited_lons), np.max(deposited_lons)
                lat_min_data, lat_max_data = np.min(deposited_lats), np.max(deposited_lats)
            else:
                # If no deposited particles yet, use all particles (early in simulation)
                lon_min_data, lon_max_data = np.min(valid_lons), np.max(valid_lons)
                lat_min_data, lat_max_data = np.min(valid_lats), np.max(valid_lats)
            
            # Always include origin in bounds
            lon_min = min(lon_min_data, origin_lon)
            lon_max = max(lon_max_data, origin_lon)
            lat_min = min(lat_min_data, origin_lat)
            lat_max = max(lat_max_data, origin_lat)
            
            # Add padding (20% or minimum 2 degrees, similar to world map)
            lon_range = lon_max - lon_min
            lat_range = lat_max - lat_min
            lon_padding = max(lon_range * 0.2, 2.0)
            lat_padding = max(lat_range * 0.2, 2.0)
            
            lon_min -= lon_padding
            lon_max += lon_padding
            lat_min -= lat_padding
            lat_max += lat_padding
            
            # Clamp to valid ranges
            lat_min = max(-90, lat_min)
            lat_max = min(90, lat_max)
            lon_min = max(-180, lon_min)
            lon_max = min(180, lon_max)
            
            # Use GLOBAL max altitude for consistent vertical scaling across all snapshots
            # This ensures height differences remain visible even when particles settle
            # Calculate actual max for this snapshot for display purposes
            valid_alts_positive = valid_alts[valid_alts >= 0]
            if len(valid_alts_positive) > 0:
                actual_max_alt = np.max(valid_alts_positive)
            else:
                actual_max_alt = 0
            
            # Use global max altitude for consistent vertical scale (so height differences stay visible)
            # This prevents later snapshots from appearing compressed vertically
            alt_range_m = global_max_alt
            alt_padding = max(global_max_alt * 0.1, 200)  # 10% padding
            
            # Use standard image dimensions (1920x1080) to match photo size, no scaling needed
            # Remove ALL margins to maximize plot area - plot should fill entire image
            fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor='white')  # 1920x1080 at 100 DPI
            ax = fig.add_subplot(111, projection='3d')
            # Force axes to fill entire figure - remove ALL margins and padding
            ax.set_position([0, 0, 1, 1])  # [left, bottom, width, height] - full figure
            # Remove all subplot spacing
            plt.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0, hspace=0)
            # Also set tight layout to false to prevent any automatic spacing
            fig.set_tight_layout(False)
            
            # Set view limits based on this snapshot's extent
            ax.set_xlim(lon_min, lon_max)
            ax.set_ylim(lat_min, lat_max)
            ax.set_zlim(-50, actual_max_alt + alt_padding)
            
            # Fix aspect ratio with SIGNIFICANTLY increased vertical exaggeration
            lon_range_deg = lon_max - lon_min
            lat_range_deg = lat_max - lat_min
            
            # Convert lat/lon to approximate meters for scaling
            lat_center = (lat_min + lat_max) / 2.0
            lon_range_m = lon_range_deg * 111000.0 * np.cos(np.radians(lat_center))
            lat_range_m = lat_range_deg * 111000.0
            
            # Apply vertical exaggeration to EXPAND Z-axis visual scaling (NOT changing actual particle altitudes)
            # This only affects how tall the Z-axis appears relative to X/Y axes - particle data is unchanged
            # Making Z-axis taller makes altitude differences more visible in the plot
            vertical_exaggeration = 10.0
            alt_range_exaggerated = alt_range_m * vertical_exaggeration
            
            # Calculate aspect ratios - normalize horizontal to 1.0, then set altitude proportionally
            max_horizontal_range = max(lon_range_m, lat_range_m)
            if max_horizontal_range > 0 and alt_range_exaggerated > 0:
                # Normalize horizontal dimensions
                aspect_x = lon_range_m / max_horizontal_range
                aspect_y = lat_range_m / max_horizontal_range
                # Set altitude as a fraction of horizontal range (with exaggeration)
                # This EXPANDS the Z-axis view to make altitude differences more visible
                # NOTE: Particle altitudes remain unchanged - only visual scaling is affected
                aspect_z = alt_range_exaggerated / max_horizontal_range
                
                # Ensure minimum values to avoid singularity
                aspect_x = max(aspect_x, 0.01)
                aspect_y = max(aspect_y, 0.01)
                aspect_z = max(aspect_z, 0.01)
                
                try:
                    ax.set_box_aspect([aspect_x, aspect_y, aspect_z])
                except Exception as e:
                    print(f"  Warning: Could not set aspect ratio: {e}")
            
            print(f"  Snapshot {plot_num+1}: extent lon[{lon_min:.2f}, {lon_max:.2f}], "
                  f"lat[{lat_min:.2f}, {lat_max:.2f}], alt[0, {actual_max_alt:.0f}m actual, "
                  f"{global_max_alt:.0f}m global] (exaggeration: {vertical_exaggeration}x)")
            
            # Draw map wireframe
            self._draw_3d_map_wireframe(ax, lon_min, lon_max, lat_min, lat_max)
            
            # Separate airborne and deposited particles for distinct visualization
            airborne_mask = active & np.isfinite(lons) & np.isfinite(lats) & np.isfinite(alts)
            deposited_mask = ~active & np.isfinite(lons) & np.isfinite(lats) & np.isfinite(alts)
            
            scatter_airborne = None
            scatter_deposited = None
            
            # Plot deposited particles first (on ground, larger, red/orange)
            if np.sum(deposited_mask) > 0:
                deposited_lons = lons[deposited_mask]
                deposited_lats = lats[deposited_mask]
                deposited_alts = alts[deposited_mask]
                # Ensure deposited particles are slightly above ground for visibility
                deposited_alts_vis = np.maximum(deposited_alts, 10.0)  # At least 10m above ground
                
                # Calculate weights for deposited particles
                deposited_weights = self._calculate_particle_weights(deposited_lons, deposited_lats)
                
                scatter_deposited = ax.scatter(
                    deposited_lons, deposited_lats, deposited_alts_vis,
                    c=deposited_weights, cmap='Reds',  # Red colormap for deposited
                    alpha=0.9, s=80,  # Larger size for deposited particles
                    vmin=0, vmax=global_max_weight,
                    edgecolors='darkred', linewidths=0.8,  # Dark red edges for contrast
                    zorder=50,  # Higher zorder to render on top
                    label=f'Deposited ({np.sum(deposited_mask)})'
                )
            
            # Plot airborne particles (smaller, blue/cyan, colored by density)
            if np.sum(airborne_mask) > 0:
                airborne_lons = lons[airborne_mask]
                airborne_lats = lats[airborne_mask]
                airborne_alts = alts[airborne_mask]
                
                # Calculate weights for airborne particles
                airborne_weights = self._calculate_particle_weights(airborne_lons, airborne_lats)
                
                scatter_airborne = ax.scatter(
                    airborne_lons, airborne_lats, airborne_alts,
                    c=airborne_weights, cmap='YlOrRd',  # Yellow-Orange-Red for density
                    alpha=0.7, s=60,  # Medium size for airborne particles
                    vmin=0, vmax=global_max_weight,
                    edgecolors='white', linewidths=0.5,  # White edges for visibility
                    zorder=10,  # Lower zorder than deposited
                    label=f'Airborne ({np.sum(airborne_mask)})'
                )
            
            # Configure appearance - minimize label padding to maximize plot area
            # Verify axis mapping: X = longitude, Y = latitude, Z = altitude
            ax.set_xlabel('Longitude', fontsize=9, labelpad=2)
            ax.set_ylabel('Latitude', fontsize=9, labelpad=2)
            ax.set_zlabel('Altitude (m)', fontsize=9, labelpad=2)
            
            # Set better altitude tick marks based on GLOBAL altitude range (for consistency)
            if global_max_alt > 0:
                # Create reasonable tick intervals based on global altitude range
                if global_max_alt <= 5000:
                    alt_tick_interval = 1000  # 1km intervals
                elif global_max_alt <= 20000:
                    alt_tick_interval = 5000  # 5km intervals
                else:
                    alt_tick_interval = 10000  # 10km intervals
                
            # Generate ticks from 0 to global max altitude (consistent across snapshots)
            alt_ticks = np.arange(0, global_max_alt + alt_padding + alt_tick_interval, alt_tick_interval)
            ax.set_zticks(alt_ticks)
            # Remove title to maximize plot area and avoid overlap
            # ax.set_title(f'3D Geographic Distribution at t={time_hours:.2f} hours\n'
            #             f'Airborne: {snap["airborne_count"]}, Deposited: {len(lats) - snap["airborne_count"]}',
            #             fontsize=14, fontweight='bold', pad=20)
            
            # Viewing angle: perpendicular to longitude axis (looking along latitude lines)
            # elev: elevation angle (higher = more overhead view), azim: azimuth angle
            # X-axis = longitude, Y-axis = latitude, Z-axis = altitude
            # To show latitude into/out of screen, we want latitude (Y-axis) going into screen
            # azim=90 rotates so Y (latitude) is horizontal, X (longitude) goes into/out of screen
            # This shows latitude vs altitude profile (longitude into screen)
            # Slightly higher elevation (12-15 degrees) for better overview while still seeing height
            ax.view_init(elev=12, azim=270)
            
            # Camera distance control: ax.dist controls how close/far the camera is from the plot
            # Smaller values = closer camera (more zoomed in)
            # Larger values = farther camera (more zoomed out)
            # Current setting: dist=8 (moderately close for detailed view)
            # You can adjust: dist=6 (very close), dist=10 (medium), dist=12 (farther), dist=15 (very far)
            ax.dist = 4
            
            # White background styling
            ax.set_facecolor('white')
            for axis in [ax.xaxis, ax.yaxis, ax.zaxis]:
                axis.pane.set_facecolor('white')
                # Remove grid completely
                axis._axinfo["grid"]['color'] = "none"
                axis._axinfo["grid"]['linewidth'] = 0
            
            # Disable grid display
            ax.grid(False)
            
            # Add legend - smaller and positioned to not overlap data
            ax.legend(loc='upper left', fontsize=8, framealpha=0.9, markerscale=0.7)
            
            # Save to output directory - use full figure size, NO padding or margins
            os.makedirs(output_dir, exist_ok=True)
            filename = os.path.join(output_dir, f"{prefix}_map_t{plot_num+1}_of_{num_snapshots}.png")
            # Save with no padding, no bbox adjustment - use exact figure size
            plt.savefig(filename, dpi=100, bbox_inches=None, pad_inches=0, facecolor='white', 
                       edgecolor='none', transparent=False)
            print(f"  Saved: {filename} (t={time_hours:.2f}h, max_alt={actual_max_alt:.0f}m)")
            plt.close(fig)
        
        print(f"3D geographic snapshots complete!\n")

    def _draw_3d_map_wireframe(self, ax, lon_min, lon_max, lat_min, lat_max):
        """Helper to draw clipped map wireframes in 3D."""
        if not CARTOPY_AVAILABLE:
            return
        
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
                    # Use consistent styling for all map lines
                    color = 'black'
                    lw = 1.0  # Consistent linewidth for all features
                    style = '-'
                    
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
                                
                                # Map coordinates: clipped_x = longitude (X-axis), clipped_y = latitude (Y-axis)
                                # This correctly maps longitude to X and latitude to Y
                                ax.plot(clipped_x, clipped_y, map_z,
                                       color=color, linewidth=lw, linestyle=style, 
                                       alpha=0.9, zorder=2)
            except:
                continue
