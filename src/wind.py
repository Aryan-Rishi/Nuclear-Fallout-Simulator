import numpy as np
import os
from scipy.interpolate import RegularGridInterpolator

class WindModel:
    """
    Handles retrieval of wind vectors from GFS GRIB2 data.
    Loads wind data from london_full_atmosphere_gfs directory.
    """
    def __init__(self, data_dir="london_full_atmosphere_gfs", forecast_hour=0, time_dependent=False):
        """
        Initialize WindModel with GFS data.
        
        Args:
            data_dir: Directory containing GRIB2 files
            forecast_hour: Which forecast hour to use initially (0-23, default 0)
            time_dependent: If True, update forecast hour based on simulation time (default False)
        """
        self.data_dir = data_dir
        self.forecast_hour = forecast_hour
        self.time_dependent = time_dependent
        self.wind_data_loaded = False
        self.u_interp = None
        self.v_interp = None
        self.lat_grid = None
        self.lon_grid = None
        self.alt_grid = None
        self.loaded_forecast_hour = None
        
        # Try to load GFS data
        try:
            self._load_gfs_data()
        except Exception as e:
            print(f"Warning: Could not load GFS data: {e}")
            print("Falling back to zero wind. Install xarray and cfgrib: pip install xarray cfgrib")
            self.wind_data_loaded = False
    
    def _load_gfs_data(self):
        """Load GFS wind data from GRIB2 files."""
        try:
            import xarray as xr
            import cfgrib
        except ImportError:
            raise ImportError("xarray and cfgrib required. Install with: pip install xarray cfgrib")
        
        # Find the GRIB2 file for the specified forecast hour
        filename = os.path.join(self.data_dir, f"london_full_profile_{self.forecast_hour:03d}.grib2")
        
        if not os.path.exists(filename):
            raise FileNotFoundError(f"GFS data file not found: {filename}")
        
        print(f"Loading GFS wind data from {filename}...")
        
        # Open GRIB2 file - cfgrib will handle multiple variables
        ds = xr.open_dataset(filename, engine='cfgrib', backend_kwargs={'filter_by_keys': {'typeOfLevel': 'isobaricInhPa'}})
        
        # Extract UGRD (u-wind) and VGRD (v-wind)
        # GRIB2 files may have multiple variables, we need to find the right ones
        u_wind = None
        v_wind = None
        hgt = None
        
        # Try to find wind components - they might be in separate datasets
        for var_name in ds.data_vars:
            if 'u' in var_name.lower() or 'ugrd' in var_name.lower():
                u_wind = ds[var_name]
            elif 'v' in var_name.lower() or 'vgrd' in var_name.lower():
                v_wind = ds[var_name]
            elif 'hgt' in var_name.lower() or 'gh' in var_name.lower():
                hgt = ds[var_name]
        
        # If not found, try opening with specific variable filters
        if u_wind is None or v_wind is None:
            try:
                ds_u = xr.open_dataset(filename, engine='cfgrib', backend_kwargs={'filter_by_keys': {'shortName': 'u'}})
                ds_v = xr.open_dataset(filename, engine='cfgrib', backend_kwargs={'filter_by_keys': {'shortName': 'v'}})
                ds_hgt = xr.open_dataset(filename, engine='cfgrib', backend_kwargs={'filter_by_keys': {'shortName': 'gh'}})
                
                # Get the first data variable (should be the wind component)
                u_wind = list(ds_u.data_vars.values())[0]
                v_wind = list(ds_v.data_vars.values())[0]
                if len(ds_hgt.data_vars) > 0:
                    hgt = list(ds_hgt.data_vars.values())[0]
                # Use ds_u for coordinates since it should have the same grid
                ds = ds_u
            except Exception as e1:
                try:
                    # Try alternative approach - open all variables
                    datasets = cfgrib.open_datasets(filename)
                    for d in datasets:
                        for var in d.data_vars:
                            var_lower = var.lower()
                            if ('u' in var_lower or 'ugrd' in var_lower) and u_wind is None:
                                u_wind = d[var]
                                ds = d
                            elif ('v' in var_lower or 'vgrd' in var_lower) and v_wind is None:
                                v_wind = d[var]
                            elif ('hgt' in var_lower or 'gh' in var_lower) and hgt is None:
                                hgt = d[var]
                except Exception as e2:
                    raise ValueError(f"Could not parse GRIB2 file. Tried two methods: {e1}, {e2}")
        
        if u_wind is None or v_wind is None:
            raise ValueError("Could not find UGRD or VGRD in GRIB2 file")
        
        # Get coordinate arrays from the dataset
        # Try common coordinate names
        lat_names = ['latitude', 'lat', 'y']
        lon_names = ['longitude', 'lon', 'x']
        level_names = ['isobaricInhPa', 'level', 'isobaric', 'plev']
        
        lats = None
        lons = None
        pressure_levels = None
        
        for name in lat_names:
            if name in ds.coords:
                lats = ds.coords[name].values
                break
        
        for name in lon_names:
            if name in ds.coords:
                lons = ds.coords[name].values
                # Convert longitude from 0-360 to -180 to 180 if needed
                if lons.max() > 180:
                    lons = np.where(lons > 180, lons - 360, lons)
                break
        
        for name in level_names:
            if name in ds.coords:
                pressure_levels = ds.coords[name].values
                break
        
        if lats is None or lons is None or pressure_levels is None:
            raise ValueError(f"Could not find coordinates. Available: {list(ds.coords.keys())}")
        
        # Convert pressure to altitude using geopotential height if available
        # Otherwise use standard atmosphere approximation
        if hgt is not None:
            # Geopotential height is in meters
            altitudes = hgt.values  # Shape: (pressure_levels, lat, lon)
            # Take mean altitude for each pressure level (or use center point)
            if len(altitudes.shape) == 3:
                # Use center point or mean
                alt_grid = np.mean(altitudes, axis=(1, 2))  # Mean over lat/lon
            else:
                alt_grid = altitudes
        else:
            # Standard atmosphere approximation: h = 44330 * (1 - (P/P0)^0.1903)
            # where P0 = 1013.25 hPa
            P0 = 1013.25
            alt_grid = 44330 * (1 - (pressure_levels / P0) ** 0.1903)
        
        # Convert u_wind and v_wind to numpy arrays
        # GRIB2 data shape can vary: (pressure_levels, lat, lon) or (lat, lon, pressure_levels)
        u_data = u_wind.values
        v_data = v_wind.values
        
        print(f"  Wind data shapes: u={u_data.shape}, v={v_data.shape}")
        print(f"  Coordinate sizes: lats={len(lats)}, lons={len(lons)}, levels={len(pressure_levels)}")
        
        # Determine correct shape and transpose if needed
        # Expected final shape: (pressure_levels, lat, lon)
        expected_shape = (len(pressure_levels), len(lats), len(lons))
        
        if u_data.shape == expected_shape:
            # Already correct shape
            pass
        elif u_data.shape == (len(lats), len(lons), len(pressure_levels)):
            # Shape is (lat, lon, pressure) - need to transpose to (pressure, lat, lon)
            u_data = np.transpose(u_data, (2, 0, 1))
            v_data = np.transpose(v_data, (2, 0, 1))
        elif u_data.shape == (len(lats), len(pressure_levels), len(lons)):
            # Shape is (lat, pressure, lon) - transpose to (pressure, lat, lon)
            u_data = np.transpose(u_data, (1, 0, 2))
            v_data = np.transpose(v_data, (1, 0, 2))
        elif u_data.shape == (len(pressure_levels), len(lons), len(lats)):
            # Shape is (pressure, lon, lat) - transpose to (pressure, lat, lon)
            u_data = np.transpose(u_data, (0, 2, 1))
            v_data = np.transpose(v_data, (0, 2, 1))
        else:
            print(f"  Warning: Unexpected wind data shape {u_data.shape}, expected {expected_shape}")
            # Try to reshape intelligently
            if len(u_data.shape) == 3:
                # Try to match dimensions
                dims = u_data.shape
                if dims[0] == len(pressure_levels):
                    # First dimension is pressure, rearrange others
                    if dims[1] == len(lats) and dims[2] == len(lons):
                        pass  # Already correct
                    elif dims[1] == len(lons) and dims[2] == len(lats):
                        u_data = np.transpose(u_data, (0, 2, 1))
                        v_data = np.transpose(v_data, (0, 2, 1))
        
        print(f"  Final wind data shape: {u_data.shape}")
        print(f"  Wind value ranges: u=[{u_data.min():.2f}, {u_data.max():.2f}] m/s, "
              f"v=[{v_data.min():.2f}, {v_data.max():.2f}] m/s")
        
        # Extend altitude grid to higher altitudes for high-altitude particles
        # Add extrapolation levels up to 200 km using the highest available wind data
        max_alt = alt_grid.max()
        if max_alt < 200000:  # Extend if max altitude is less than 200 km
            # Use the highest level's wind data for extrapolation
            # Add levels at 60, 80, 100, 120, 150, 200 km
            extra_alts = np.array([60000, 80000, 100000, 120000, 150000, 200000])
            extra_alts = extra_alts[extra_alts > max_alt]  # Only add levels above current max
            
            if len(extra_alts) > 0:
                # Get wind data from highest level for extrapolation
                u_top = u_data[-1, :, :]  # Highest pressure level (lowest altitude in data)
                v_top = v_data[-1, :, :]
                
                # Extend arrays
                u_extended = np.zeros((len(alt_grid) + len(extra_alts), len(lats), len(lons)))
                v_extended = np.zeros((len(alt_grid) + len(extra_alts), len(lats), len(lons)))
                
                # Copy existing data
                u_extended[:len(alt_grid), :, :] = u_data
                v_extended[:len(alt_grid), :, :] = v_data
                
                # Extend with highest level data (wind typically decreases with altitude but we'll use constant)
                for i, alt in enumerate(extra_alts):
                    u_extended[len(alt_grid) + i, :, :] = u_top
                    v_extended[len(alt_grid) + i, :, :] = v_top
                
                u_data = u_extended
                v_data = v_extended
                alt_grid = np.concatenate([alt_grid, extra_alts])
                
                print(f"  Extended altitude grid to {alt_grid.max()/1000:.1f} km for high-altitude particles")
        
        # Create interpolation functions
        # Note: GFS wind is in m/s, which is what we need
        self.lat_grid = lats
        self.lon_grid = lons
        self.alt_grid = alt_grid
        
        # Create 3D interpolators
        # RegularGridInterpolator expects (alt, lat, lon) ordering
        # Check that dimensions match
        if u_data.shape != (len(alt_grid), len(lats), len(lons)):
            raise ValueError(f"Wind data shape {u_data.shape} doesn't match grid dimensions "
                           f"({len(alt_grid)}, {len(lats)}, {len(lons)})")
        
        # Sort longitude and corresponding data (like working code)
        # Ensure coordinates are sorted for proper interpolation
        sort_idx = np.argsort(lons)
        lons_sorted = lons[sort_idx]
        
        # Sort wind data along longitude dimension
        u_data_sorted = u_data[:, :, sort_idx] if len(u_data.shape) == 3 else u_data
        v_data_sorted = v_data[:, :, sort_idx] if len(v_data.shape) == 3 else v_data
        
        # Check if latitude needs to be flipped (ERA5/GFS data often has descending latitude)
        # If latitude is descending, flip it for interpolation
        if len(lats) > 1 and lats[0] > lats[-1]:
            lats_flipped = lats[::-1]
            u_data_sorted = u_data_sorted[:, ::-1, :] if len(u_data_sorted.shape) == 3 else u_data_sorted[::-1, :]
            v_data_sorted = v_data_sorted[:, ::-1, :] if len(v_data_sorted.shape) == 3 else v_data_sorted[::-1, :]
        else:
            lats_flipped = lats
        
        # Use fill_value=0.0 for faster interpolation, but still check bounds
        # This allows vectorized operations while maintaining working code logic
        self.u_interp = RegularGridInterpolator(
            (alt_grid, lats_flipped, lons_sorted),
            u_data_sorted,
            method='linear',
            bounds_error=False,
            fill_value=0.0  # Return 0 for out-of-bounds (faster than None + exception)
        )
        
        self.v_interp = RegularGridInterpolator(
            (alt_grid, lats_flipped, lons_sorted),
            v_data_sorted,
            method='linear',
            bounds_error=False,
            fill_value=0.0  # Return 0 for out-of-bounds (faster than None + exception)
        )
        
        # Update stored grids to match sorted/flipped coordinates
        self.lat_grid = lats_flipped
        self.lon_grid = lons_sorted
        
        # Test interpolation at multiple points to verify it works
        # Test at mid-altitude
        test_point_mid = np.array([[alt_grid[len(alt_grid)//2], lats[len(lats)//2], lons[len(lons)//2]]])
        test_u_mid = self.u_interp(test_point_mid)[0]
        test_v_mid = self.v_interp(test_point_mid)[0]
        print(f"  Interpolation test at mid-altitude ({alt_grid[len(alt_grid)//2]/1000:.1f} km): u={test_u_mid:.2f} m/s, v={test_v_mid:.2f} m/s")
        
        # Test at high altitude (where particles start)
        if alt_grid.max() > 100000:
            test_point_high = np.array([[120000, lats[len(lats)//2], lons[len(lons)//2]]])
            test_u_high = self.u_interp(test_point_high)[0]
            test_v_high = self.v_interp(test_point_high)[0]
            print(f"  Interpolation test at high altitude (120 km): u={test_u_high:.2f} m/s, v={test_v_high:.2f} m/s")
        
        self.wind_data_loaded = True
        self.loaded_forecast_hour = self.forecast_hour
        print(f"GFS wind data loaded successfully. Altitude range: {alt_grid.min():.1f}m to {alt_grid.max():.1f}m")
    
    def get_wind_at(self, lats, lons, alts, simulation_time=None):
        """
        Returns wind vectors (u, v, w) for given coordinates.
        Follows the working code's approach: handle each particle individually.
        
        Args:
            lats, lons, alts: numpy arrays of particle positions.
            simulation_time: Optional simulation time in seconds (for time-dependent wind)
            
        Returns:
            tuple: (u, v, w) arrays in m/s.
        """
        count = len(lats)
        
        if not self.wind_data_loaded:
            # Fallback to zero wind
            return np.zeros(count), np.zeros(count), np.zeros(count)
        
        # Update forecast hour based on simulation time if time_dependent is enabled
        if self.time_dependent and simulation_time is not None:
            # Convert simulation time (seconds) to forecast hours
            # Each forecast hour represents 3600 seconds
            new_forecast_hour = int(simulation_time / 3600)
            new_forecast_hour = min(new_forecast_hour, 23)  # Cap at 23
            
            # Reload data if forecast hour changed
            if new_forecast_hour != self.loaded_forecast_hour:
                self.forecast_hour = new_forecast_hour
                try:
                    self._load_gfs_data()
                except Exception as e:
                    print(f"Warning: Could not update to forecast hour {new_forecast_hour}: {e}")
        
        # Wrap longitude for interpolation (like working code, but vectorized for speed)
        lons_wrapped = np.array(lons, dtype=float)
        lons_wrapped = np.where(lons_wrapped < -180, lons_wrapped + 360, lons_wrapped)
        lons_wrapped = np.where(lons_wrapped > 180, lons_wrapped - 360, lons_wrapped)
        
        # Prepare points for vectorized interpolation: (alt, lat, lon)
        points = np.column_stack([alts, lats, lons_wrapped])
        
        # Use vectorized interpolation (much faster than loop)
        # fill_value=0.0 means out-of-bounds particles get zero wind (like working code)
        u = self.u_interp(points)
        v = self.v_interp(points)
        
        # Ensure arrays are float type
        u = np.asarray(u, dtype=float)
        v = np.asarray(v, dtype=float)
        
        # For altitudes above the extended data range, clamp to max altitude
        if self.alt_grid is not None:
            max_data_alt = self.alt_grid.max()
            above_data = alts > max_data_alt
            if np.any(above_data):
                # Use wind from the highest altitude level
                high_alt_indices = np.where(above_data)[0]
                # Interpolate at max altitude for these particles
                high_alt_points = np.column_stack([
                    np.full(len(high_alt_indices), max_data_alt),
                    lats[high_alt_indices],
                    lons_for_interp[high_alt_indices]
                ])
                u[high_alt_indices] = self.u_interp(high_alt_points)
                v[high_alt_indices] = self.v_interp(high_alt_points)
        
        # Vertical wind (w) is typically not available in GFS data, set to zero
        w = np.zeros(count)
        
        # Debug: Print wind statistics on first few calls
        if not hasattr(self, '_call_count'):
            self._call_count = 0
        self._call_count += 1
        if self._call_count <= 5 or self._call_count % 50 == 0:
            print(f"Wind stats (call {self._call_count}): "
                  f"u={np.mean(np.abs(u)):.2f}±{np.std(u):.2f} m/s (range: [{u.min():.2f}, {u.max():.2f}]), "
                  f"v={np.mean(np.abs(v)):.2f}±{np.std(v):.2f} m/s (range: [{v.min():.2f}, {v.max():.2f}]), "
                  f"particle alts: [{alts.min()/1000:.1f}, {alts.max()/1000:.1f}] km")
        
        return u, v, w
