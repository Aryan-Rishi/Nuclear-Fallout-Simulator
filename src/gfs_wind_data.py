"""
GFS (Global Forecast System) wind data reader from NOAA NOMADS.
Reads GRIB2 files downloaded from NOAA and provides wind vectors at any lat/lon/altitude/time.
"""
import numpy as np
import os
import glob
from typing import Tuple, Optional
from datetime import datetime, timedelta

try:
    import pygrib
    PYGRIB_AVAILABLE = True
except ImportError:
    try:
        import xarray as xr
        import cfgrib
        XARRAY_AVAILABLE = True
        PYGRIB_AVAILABLE = False
    except ImportError:
        PYGRIB_AVAILABLE = False
        XARRAY_AVAILABLE = False


class GFSWindData:
    """
    Reads and interpolates GFS wind data from downloaded GRIB2 files.
    Provides wind vectors (u, v) at any lat/lon/altitude/time.
    
    Source: NOAA NOMADS GFS 0.25 degree resolution
    https://nomads.ncep.noaa.gov/
    """
    
    def __init__(self, origin_lat: float, origin_lon: float, 
                 gfs_data_dir: str = "gfs_data", gfs_date: Optional[str] = None):
        """
        Initialize GFS wind data reader.
        
        Args:
            origin_lat: Origin latitude (for reference)
            origin_lon: Origin longitude (for reference)
            gfs_data_dir: Directory containing downloaded GFS GRIB2 files
            gfs_date: Optional date filter in YYYYMMDD format (e.g., "20251125")
                     If None, loads all available GFS files. If specified, only loads
                     files matching that date.
        """
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.gfs_data_dir = gfs_data_dir
        self.gfs_date = gfs_date  # Date filter in YYYYMMDD format
        
        # Check if GRIB reading libraries are available
        if not PYGRIB_AVAILABLE and not XARRAY_AVAILABLE:
            raise ImportError(
                "GRIB2 reading requires either 'pygrib' or 'xarray' with 'cfgrib'. "
                "Install with: pip install pygrib OR pip install xarray cfgrib"
            )
        
        # Pressure levels in GFS data (mb/hPa)
        # These match the levels downloaded in download_gfs_data.py
        self.pressure_levels = [1000, 925, 850, 700, 600, 500, 400, 300, 250, 200, 
                               150, 100, 70, 50, 30, 20, 10, 7, 5, 3, 2, 1]  # mb
        
        # Approximate altitudes for each pressure level (meters)
        # Using U.S. Standard Atmosphere, 1976 (NOAA/NASA/USAF)
        self.pressure_altitudes = np.array([
            100,      # 1000 mb - surface
            750,      # 925 mb
            1500,     # 850 mb - boundary layer
            3000,     # 700 mb - lower troposphere
            4200,     # 600 mb
            5500,     # 500 mb - mid troposphere
            7000,     # 400 mb
            9000,     # 300 mb - upper troposphere
            10500,    # 250 mb - tropopause
            12000,    # 200 mb - lower stratosphere
            14000,    # 150 mb
            16000,    # 100 mb
            18000,    # 70 mb
            20000,    # 50 mb
            24000,    # 30 mb
            26000,    # 20 mb
            31000,    # 10 mb
            33000,    # 7 mb
            36000,    # 5 mb
            40000,    # 3 mb
            43000,    # 2 mb
            48000     # 1 mb - upper stratosphere
        ])
        
        # Data storage
        self.wind_u_data = {}  # {forecast_hour: {pressure_level: 2D array}}
        self.wind_v_data = {}  # {forecast_hour: {pressure_level: 2D array}}
        self.lat_grid = None
        self.lon_grid = None
        self.loaded_forecast_hours = []
        
        # Load GFS data
        self._load_gfs_data()
    
    def _load_gfs_data(self):
        """Load GFS GRIB2 files, optionally filtered by date."""
        if not os.path.exists(self.gfs_data_dir):
            raise FileNotFoundError(
                f"GFS data directory not found: {self.gfs_data_dir}\n"
                f"Please run download_gfs_data.py first to download GFS data."
            )
        
        # Find all GRIB2 files
        grib_files = sorted(glob.glob(os.path.join(self.gfs_data_dir, "*.grib2")))
        
        if not grib_files:
            raise FileNotFoundError(
                f"No GRIB2 files found in {self.gfs_data_dir}\n"
                f"Please run download_gfs_data.py first to download GFS data."
            )
        
        # Filter by date if specified
        if self.gfs_date is not None:
            filtered_files = []
            for fname in grib_files:
                # Filename format: gfs_YYYYMMDD_HH_fHHH.grib2
                parts = os.path.basename(fname).split('_')
                if len(parts) >= 2:
                    file_date = parts[1]  # Extract date from filename
                    if file_date == self.gfs_date:
                        filtered_files.append(fname)
            grib_files = filtered_files
            
            if not grib_files:
                raise FileNotFoundError(
                    f"No GFS files found for date {self.gfs_date} in {self.gfs_data_dir}\n"
                    f"Available dates can be checked by listing files in the directory."
                )
            print(f"Loading GFS wind data for date {self.gfs_date} from {len(grib_files)} files...")
        else:
            print(f"Loading GFS wind data from {len(grib_files)} files (all dates)...")
        
        # Extract forecast hours from filenames
        forecast_hours = []
        for fname in grib_files:
            # Filename format: gfs_YYYYMMDD_HH_fHHH.grib2
            parts = os.path.basename(fname).split('_')
            if len(parts) >= 4:
                fhour_str = parts[3].split('.')[0]  # Remove .grib2
                try:
                    fhour = int(fhour_str)
                    forecast_hours.append((fhour, fname))
                except ValueError:
                    continue
        
        forecast_hours.sort(key=lambda x: x[0])
        
        if not forecast_hours:
            raise ValueError("Could not parse forecast hours from GRIB2 filenames")
        
        # Load data from first file to get grid structure
        first_file = forecast_hours[0][1]
        self._load_single_file(first_file, forecast_hours[0][0])
        
        # Load remaining files
        for fhour, fname in forecast_hours[1:]:
            self._load_single_file(fname, fhour)
        
        self.loaded_forecast_hours = [fh for fh, _ in forecast_hours]
        print(f"  Loaded {len(self.loaded_forecast_hours)} forecast hours")
        print(f"  Grid: {len(self.lat_grid)} x {len(self.lon_grid)} points")
        print(f"  Pressure levels: {len(self.pressure_levels)}")
    
    def _load_single_file(self, filename: str, forecast_hour: int):
        """Load a single GRIB2 file."""
        if PYGRIB_AVAILABLE:
            self._load_with_pygrib(filename, forecast_hour)
        elif XARRAY_AVAILABLE:
            self._load_with_xarray(filename, forecast_hour)
    
    def _load_with_pygrib(self, filename: str, forecast_hour: int):
        """Load GRIB2 file using pygrib."""
        try:
            grbs = pygrib.open(filename)
        except Exception as e:
            raise IOError(f"Failed to open GRIB2 file {filename}: {e}")
        
        self.wind_u_data[forecast_hour] = {}
        self.wind_v_data[forecast_hour] = {}
        
        u_count = 0
        v_count = 0
        
        # Read all messages
        try:
            for grb in grbs:
                # Get variable name and pressure level
                param = grb.parameterName
                level_type = grb.typeOfLevel
                
                if level_type == "isobaricInhPa":
                    level = int(grb.level)
                    
                    # Get lat/lon grid (only need to do this once)
                    if self.lat_grid is None:
                        lats, lons = grb.latlons()
                        self.lat_grid = lats[:, 0]  # Extract unique latitudes
                        self.lon_grid = lons[0, :]  # Extract unique longitudes
                    
                    # Get data values
                    values = grb.values
                    
                    # Check for U and V components (various possible names)
                    # GFS uses: "u-component of wind" and "v-component of wind" (lowercase)
                    param_lower = param.lower()
                    if "u-component" in param_lower or param in ["u", "UGRD", "U component of wind", "U-component of wind"]:
                        self.wind_u_data[forecast_hour][level] = values
                        u_count += 1
                    elif "v-component" in param_lower or param in ["v", "VGRD", "V component of wind", "V-component of wind"]:
                        self.wind_v_data[forecast_hour][level] = values
                        v_count += 1
            
            if u_count == 0 or v_count == 0:
                raise ValueError(f"No wind data found in {filename}. Found {u_count} U and {v_count} V components.")
        except Exception as e:
            grbs.close()
            raise IOError(f"Error reading GRIB2 data from {filename}: {e}")
        
        grbs.close()
    
    def _load_with_xarray(self, filename: str, forecast_hour: int):
        """Load GRIB2 file using xarray/cfgrib."""
        try:
            # Open dataset
            ds = xr.open_dataset(filename, engine='cfgrib', 
                                backend_kwargs={'filter_by_keys': {'typeOfLevel': 'isobaricInhPa'}})
        except Exception as e:
            raise IOError(f"Failed to open GRIB2 file {filename} with xarray: {e}")
        
        self.wind_u_data[forecast_hour] = {}
        self.wind_v_data[forecast_hour] = {}
        
        try:
            # Get lat/lon grid
            if self.lat_grid is None:
                if 'latitude' in ds.coords:
                    self.lat_grid = ds.latitude.values
                elif 'lat' in ds.coords:
                    self.lat_grid = ds.lat.values
                else:
                    raise ValueError("No latitude coordinate found in GRIB2 file")
                
                if 'longitude' in ds.coords:
                    self.lon_grid = ds.longitude.values
                elif 'lon' in ds.coords:
                    self.lon_grid = ds.lon.values
                else:
                    raise ValueError("No longitude coordinate found in GRIB2 file")
            
            # Extract pressure levels
            if 'isobaricInhPa' in ds.dims:
                pressure_levels_in_file = ds.isobaricInhPa.values
                
                for level in pressure_levels_in_file:
                    level_int = int(level)
                    
                    # Extract u and v components (try different variable names)
                    # GFS uses: "u-component of wind" and "v-component of wind"
                    u_var = None
                    v_var = None
                    
                    # Try various possible names
                    for var_name in ds.data_vars:
                        var_lower = var_name.lower()
                        if "u-component" in var_lower or var_name in ['u', 'UGRD', 'U component of wind', 'U-component of wind']:
                            u_var = var_name
                            break
                    
                    for var_name in ds.data_vars:
                        var_lower = var_name.lower()
                        if "v-component" in var_lower or var_name in ['v', 'VGRD', 'V component of wind', 'V-component of wind']:
                            v_var = var_name
                            break
                    
                    if u_var:
                        u_data = ds[u_var].sel(isobaricInhPa=level).values
                        self.wind_u_data[forecast_hour][level_int] = u_data
                    
                    if v_var:
                        v_data = ds[v_var].sel(isobaricInhPa=level).values
                        self.wind_v_data[forecast_hour][level_int] = v_data
            else:
                raise ValueError("No isobaricInhPa dimension found in GRIB2 file")
        except Exception as e:
            ds.close()
            raise IOError(f"Error reading GRIB2 data from {filename}: {e}")
        
        ds.close()
    
    def get_wind_at(self, lats: np.ndarray, lons: np.ndarray, 
                   alts: np.ndarray, time_seconds: float,
                   particle_indices: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Get wind vectors at specified positions.
        
        Args:
            lats: Array of latitudes (degrees)
            lons: Array of longitudes (degrees)
            alts: Array of altitudes (meters)
            time_seconds: Simulation time in seconds
            particle_indices: Optional array of particle indices for unique variation
        
        Returns:
            Tuple of (u, v, w) wind components in m/s
        """
        # Convert time to forecast hour (assuming simulation starts at forecast hour 0)
        forecast_hour = int(time_seconds / 3600.0)
        
        # Clamp to available forecast hours
        if forecast_hour < 0:
            forecast_hour = 0
        if forecast_hour > max(self.loaded_forecast_hours):
            forecast_hour = max(self.loaded_forecast_hours)
        
        # Find closest forecast hour
        forecast_hour = min(self.loaded_forecast_hours, key=lambda x: abs(x - forecast_hour))
        
        # Initialize output arrays
        u_wind = np.zeros(len(lats))
        v_wind = np.zeros(len(lats))
        w_wind = np.zeros(len(lats))  # Vertical wind (not in GFS data, set to zero)
        
        # Interpolate for each particle
        for i in range(len(lats)):
            lat = lats[i]
            lon = lons[i]
            alt = alts[i]
            
            # Find pressure levels for interpolation/extrapolation
            # Check if altitude is within data range
            if alt < self.pressure_altitudes[0]:
                # Below lowest level: extrapolate downward
                # Use linear extrapolation from lowest two levels
                if forecast_hour in self.wind_u_data:
                    level0 = self.pressure_levels[0]
                    level1 = self.pressure_levels[1] if len(self.pressure_levels) > 1 else level0
                    alt0 = self.pressure_altitudes[0]
                    alt1 = self.pressure_altitudes[1] if len(self.pressure_altitudes) > 1 else alt0
                    
                    if level0 in self.wind_u_data[forecast_hour] and level1 in self.wind_u_data[forecast_hour]:
                        u0 = self._interpolate_2d(self.wind_u_data[forecast_hour][level0], lat, lon)
                        v0 = self._interpolate_2d(self.wind_v_data[forecast_hour][level0], lat, lon)
                        u1 = self._interpolate_2d(self.wind_u_data[forecast_hour][level1], lat, lon)
                        v1 = self._interpolate_2d(self.wind_v_data[forecast_hour][level1], lat, lon)
                        
                        # Linear extrapolation: extend trend downward
                        if alt1 != alt0:
                            alpha = (alt - alt0) / (alt1 - alt0)
                            u_wind[i] = u0 + alpha * (u1 - u0)
                            v_wind[i] = v0 + alpha * (v1 - v0)
                        else:
                            u_wind[i] = u0
                            v_wind[i] = v0
                    else:
                        u_wind[i] = 0.0
                        v_wind[i] = 0.0
                else:
                    u_wind[i] = 0.0
                    v_wind[i] = 0.0
            elif alt > self.pressure_altitudes[-1]:
                # Above highest level: extrapolate upward
                # Use linear extrapolation from highest two levels
                if forecast_hour in self.wind_u_data:
                    level_n1 = self.pressure_levels[-1]
                    level_n2 = self.pressure_levels[-2] if len(self.pressure_levels) > 1 else level_n1
                    alt_n1 = self.pressure_altitudes[-1]
                    alt_n2 = self.pressure_altitudes[-2] if len(self.pressure_altitudes) > 1 else alt_n1
                    
                    if level_n1 in self.wind_u_data[forecast_hour] and level_n2 in self.wind_u_data[forecast_hour]:
                        u_n1 = self._interpolate_2d(self.wind_u_data[forecast_hour][level_n1], lat, lon)
                        v_n1 = self._interpolate_2d(self.wind_v_data[forecast_hour][level_n1], lat, lon)
                        u_n2 = self._interpolate_2d(self.wind_u_data[forecast_hour][level_n2], lat, lon)
                        v_n2 = self._interpolate_2d(self.wind_v_data[forecast_hour][level_n2], lat, lon)
                        
                        # Linear extrapolation: extend trend upward
                        if alt_n1 != alt_n2:
                            alpha = (alt - alt_n1) / (alt_n1 - alt_n2)
                            u_wind[i] = u_n1 + alpha * (u_n1 - u_n2)
                            v_wind[i] = v_n1 + alpha * (v_n1 - v_n2)
                        else:
                            u_wind[i] = u_n1
                            v_wind[i] = v_n1
                    else:
                        u_wind[i] = 0.0
                        v_wind[i] = 0.0
                else:
                    u_wind[i] = 0.0
                    v_wind[i] = 0.0
            else:
                # Within data range: interpolate between pressure levels
                # Find the two pressure levels to interpolate between
                pressure_idx = np.searchsorted(self.pressure_altitudes, alt)
                
                if pressure_idx == 0:
                    # At or below first level
                    pressure_idx = 0
                    level0 = self.pressure_levels[0]
                    alt0 = self.pressure_altitudes[0]
                    
                    if forecast_hour in self.wind_u_data and level0 in self.wind_u_data[forecast_hour]:
                        u_wind[i] = self._interpolate_2d(self.wind_u_data[forecast_hour][level0], lat, lon)
                        v_wind[i] = self._interpolate_2d(self.wind_v_data[forecast_hour][level0], lat, lon)
                    else:
                        u_wind[i] = 0.0
                        v_wind[i] = 0.0
                elif pressure_idx >= len(self.pressure_altitudes):
                    # At or above last level
                    level_n = self.pressure_levels[-1]
                    if forecast_hour in self.wind_u_data and level_n in self.wind_u_data[forecast_hour]:
                        u_wind[i] = self._interpolate_2d(self.wind_u_data[forecast_hour][level_n], lat, lon)
                        v_wind[i] = self._interpolate_2d(self.wind_v_data[forecast_hour][level_n], lat, lon)
                    else:
                        u_wind[i] = 0.0
                        v_wind[i] = 0.0
                else:
                    # Between two levels: interpolate
                    idx0 = pressure_idx - 1
                    idx1 = pressure_idx
                    level0 = self.pressure_levels[idx0]
                    level1 = self.pressure_levels[idx1]
                    alt0 = self.pressure_altitudes[idx0]
                    alt1 = self.pressure_altitudes[idx1]
                    
                    if (forecast_hour in self.wind_u_data and 
                        level0 in self.wind_u_data[forecast_hour] and 
                        level1 in self.wind_u_data[forecast_hour]):
                        
                        u0 = self._interpolate_2d(self.wind_u_data[forecast_hour][level0], lat, lon)
                        v0 = self._interpolate_2d(self.wind_v_data[forecast_hour][level0], lat, lon)
                        u1 = self._interpolate_2d(self.wind_u_data[forecast_hour][level1], lat, lon)
                        v1 = self._interpolate_2d(self.wind_v_data[forecast_hour][level1], lat, lon)
                        
                        # Linear interpolation between levels
                        if alt1 != alt0:
                            alpha = (alt - alt0) / (alt1 - alt0)
                            u_wind[i] = (1.0 - alpha) * u0 + alpha * u1
                            v_wind[i] = (1.0 - alpha) * v0 + alpha * v1
                        else:
                            u_wind[i] = u0
                            v_wind[i] = v0
                    else:
                        u_wind[i] = 0.0
                        v_wind[i] = 0.0
        
        return (u_wind, v_wind, w_wind)
    
    def _interpolate_2d(self, data: np.ndarray, lat: float, lon: float) -> float:
        """
        Bilinear interpolation of 2D grid data to a point.
        Handles longitude wrap-around (grid: 0°E, then 320°E-359.75°E).
        """
        # Normalize longitude to 0-360 range
        lon_normalized = lon % 360.0
        
        # Find latitude indices
        lat_idx = np.searchsorted(self.lat_grid, lat)
        if lat_idx == 0:
            lat_idx0 = 0
            lat_idx1 = 0
        elif lat_idx >= len(self.lat_grid):
            lat_idx0 = len(self.lat_grid) - 1
            lat_idx1 = len(self.lat_grid) - 1
        else:
            lat_idx0 = lat_idx - 1
            lat_idx1 = lat_idx
        
        # Find longitude indices - handle wrap-around grid structure
        # Grid structure: [0°, 320°, 320.25°, ..., 359.75°]
        # So 0° and 359.75° are adjacent in wrap-around space but at opposite ends of array
        
        # Normalize grid longitudes for comparison
        lon_grid_norm = self.lon_grid % 360.0
        
        # Find insertion point
        lon_idx = np.searchsorted(lon_grid_norm, lon_normalized)
        
        # Handle wrap-around boundaries
        if lon_idx == 0:
            # At or before first point (0°)
            # Check if we should wrap to end (359.75°)
            if lon_normalized > 180.0:
                # Closer to end of array (359.75°)
                lon_idx0 = len(self.lon_grid) - 1
                lon_idx1 = 0  # Wrap to beginning
            else:
                lon_idx0 = 0
                lon_idx1 = 0
        elif lon_idx >= len(self.lon_grid):
            # At or after last point (359.75°)
            # Check if we should wrap to beginning (0°)
            if lon_normalized < 180.0:
                # Closer to beginning (0°)
                lon_idx0 = len(self.lon_grid) - 1
                lon_idx1 = 0  # Wrap to beginning
            else:
                lon_idx0 = len(self.lon_grid) - 1
                lon_idx1 = len(self.lon_grid) - 1
        else:
            # Normal case: between two adjacent points
            lon_idx0 = lon_idx - 1
            lon_idx1 = lon_idx
        
        # Get the four corner values
        z00 = float(data[lat_idx0, lon_idx0])
        z01 = float(data[lat_idx0, lon_idx1])
        z10 = float(data[lat_idx1, lon_idx0])
        z11 = float(data[lat_idx1, lon_idx1])
        
        # Get coordinates
        lat0 = self.lat_grid[lat_idx0]
        lat1 = self.lat_grid[lat_idx1] if lat_idx1 < len(self.lat_grid) else lat0
        lon0 = lon_grid_norm[lon_idx0]
        lon1 = lon_grid_norm[lon_idx1]
        
        # Handle longitude wrap-around for interpolation
        # If lon1 < lon0, we've wrapped around (e.g., 359.75° to 0°)
        if lon1 < lon0:
            # Wrap-around: adjust lon1 to be > lon0
            lon1 += 360.0
        
        # Bilinear interpolation
        if lat1 != lat0 and lon1 != lon0:
            # Normal bilinear interpolation
            lat_alpha = (lat - lat0) / (lat1 - lat0) if lat1 != lat0 else 0.0
            
            # Longitude interpolation (handles wrap-around via adjusted lon1)
            lon_alpha = (lon_normalized - lon0) / (lon1 - lon0) if (lon1 - lon0) > 0 else 0.0
            
            # Clamp interpolation weights
            lat_alpha = np.clip(lat_alpha, 0.0, 1.0)
            lon_alpha = np.clip(lon_alpha, 0.0, 1.0)
            
            # Interpolate along latitude first
            z0 = (1.0 - lat_alpha) * z00 + lat_alpha * z10
            z1 = (1.0 - lat_alpha) * z01 + lat_alpha * z11
            
            # Then interpolate along longitude
            result = (1.0 - lon_alpha) * z0 + lon_alpha * z1
        elif lat1 != lat0:
            # Linear interpolation along latitude only
            lat_alpha = (lat - lat0) / (lat1 - lat0) if lat1 != lat0 else 0.0
            lat_alpha = np.clip(lat_alpha, 0.0, 1.0)
            result = (1.0 - lat_alpha) * z00 + lat_alpha * z10
        elif lon1 != lon0:
            # Linear interpolation along longitude only (with wrap-around)
            if lon1 < lon0:
                lon1 += 360.0
            lon_alpha = (lon_normalized - lon0) / (lon1 - lon0) if (lon1 - lon0) > 0 else 0.0
            lon_alpha = np.clip(lon_alpha, 0.0, 1.0)
            result = (1.0 - lon_alpha) * z00 + lon_alpha * z01
        else:
            # Single point
            result = z00
        
        return float(result)

