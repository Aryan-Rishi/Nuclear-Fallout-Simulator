"""
GFS (Global Forecast System) wind data reader from NOAA NOMADS.

Reads GRIB2 files downloaded from NOAA and provides wind vectors at any
latitude, longitude, altitude, and time.
"""

import numpy as np
import os
import glob
import importlib.util
import warnings
from typing import Tuple, Optional, List, Dict

# Attempt to import GRIB reading libraries
try:
    import pygrib

    PYGRIB_AVAILABLE = True
except ImportError:
    PYGRIB_AVAILABLE = False

try:
    import xarray as xr

    XARRAY_AVAILABLE = importlib.util.find_spec("cfgrib") is not None
except ImportError:
    XARRAY_AVAILABLE = False


class GFSWindData:
    """
    Reads and interpolates GFS wind data from downloaded GRIB2 files.

    Provides wind vectors (u, v) at any spatial coordinate and time point
    within the loaded dataset. Handles robust loading of heterogeneous
    GRIB2 files commonly found in NOMADS downloads.

    Source: NOAA NOMADS GFS 0.25 degree resolution.
    https://nomads.ncep.noaa.gov/
    """

    def __init__(
        self,
        origin_lat: float,
        origin_lon: float,
        gfs_data_dir: str = "gfs_data",
        gfs_date: Optional[str] = None,
    ):
        """
        Initialise GFS wind data reader.

        Args:
            origin_lat (float): Origin latitude (for reference).
            origin_lon (float): Origin longitude (for reference).
            gfs_data_dir (str, optional): Directory containing GFS GRIB2 files.
                                          Defaults to "gfs_data".
            gfs_date (str, optional): Date filter in YYYYMMDD format.
                                      If None, loads all available files.

        Raises:
            ImportError: If no suitable GRIB reading library is installed.
        """
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.gfs_data_dir = gfs_data_dir
        self.gfs_date = gfs_date

        # Check if GRIB reading libraries are available
        if not PYGRIB_AVAILABLE and not XARRAY_AVAILABLE:
            raise ImportError(
                "GRIB2 reading requires either 'pygrib' or 'xarray' with 'cfgrib'. "
                "Install with: pip install pygrib OR pip install xarray cfgrib"
            )

        # Pressure levels in GFS data (mb/hPa)
        # These match the levels downloaded in download_gfs_data.py
        self.pressure_levels = [
            1000,
            925,
            850,
            700,
            600,
            500,
            400,
            300,
            250,
            200,
            150,
            100,
            70,
            50,
            30,
            20,
            10,
            7,
            5,
            3,
            2,
            1,
        ]

        # Approximate altitudes for each pressure level (meters)
        # Using U.S. Standard Atmosphere, 1976
        self.pressure_altitudes = np.array(
            [
                100,  # 1000 mb
                750,  # 925 mb
                1500,  # 850 mb
                3000,  # 700 mb
                4200,  # 600 mb
                5500,  # 500 mb
                7000,  # 400 mb
                9000,  # 300 mb
                10500,  # 250 mb
                12000,  # 200 mb
                14000,  # 150 mb
                16000,  # 100 mb
                18000,  # 70 mb
                20000,  # 50 mb
                24000,  # 30 mb
                26000,  # 20 mb
                31000,  # 10 mb
                33000,  # 7 mb
                36000,  # 5 mb
                40000,  # 3 mb
                43000,  # 2 mb
                48000,  # 1 mb
            ]
        )

        # Data storage
        self.wind_u_data: Dict[
            int, Dict[int, np.ndarray]
        ] = {}  # {fhour: {level: 2D array}}
        self.wind_v_data: Dict[int, Dict[int, np.ndarray]] = {}
        self.lat_grid: Optional[np.ndarray] = None
        self.lon_grid: Optional[np.ndarray] = None
        self.loaded_forecast_hours: List[int] = []

        # Load GFS data
        self._load_gfs_data()

    def _load_gfs_data(self):
        """
        Load GFS GRIB2 files, optionally filtered by date.

        Scans the data directory, identifies valid GRIB2 files matching
        the criteria, and populates the wind data structures.
        """
        if not os.path.exists(self.gfs_data_dir):
            raise FileNotFoundError(
                f"GFS data directory not found: {self.gfs_data_dir}\n"
                f"Please run download_gfs_data.py first to download data."
            )

        # Find all GRIB2 files
        grib_files = sorted(glob.glob(os.path.join(self.gfs_data_dir, "*.grib2")))

        if not grib_files:
            raise FileNotFoundError(f"No GRIB2 files found in {self.gfs_data_dir}")

        # Filter by date if specified
        if self.gfs_date is not None:
            filtered_files = []
            for fname in grib_files:
                parts = os.path.basename(fname).split("_")
                if len(parts) >= 2 and parts[1] == self.gfs_date:
                    filtered_files.append(fname)
            grib_files = filtered_files

            if not grib_files:
                raise FileNotFoundError(
                    f"No GFS files found for date {self.gfs_date} in {self.gfs_data_dir}"
                )
            print(
                f"Loading GFS wind data for date {self.gfs_date} from {len(grib_files)} files..."
            )
        else:
            print(f"Loading GFS wind data from {len(grib_files)} files (all dates)...")

        # Extract forecast hours from filenames
        forecast_hours = []
        for fname in grib_files:
            parts = os.path.basename(fname).split("_")
            if len(parts) >= 4:
                # Filename format: gfs_YYYYMMDD_HH_fHHH.grib2
                fhour_str = parts[3].split(".")[0]
                try:
                    fhour = int(fhour_str)
                    forecast_hours.append((fhour, fname))
                except ValueError:
                    continue

        forecast_hours.sort(key=lambda x: x[0])

        if not forecast_hours:
            raise ValueError("Could not parse forecast hours from GRIB2 filenames")

        # Load data from all files
        for fhour, fname in forecast_hours:
            self._load_single_file(fname, fhour)

        self.loaded_forecast_hours = [fh for fh, _ in forecast_hours]
        print(f"  Loaded {len(self.loaded_forecast_hours)} forecast hours")
        if self.lat_grid is not None:
            print(f"  Grid: {len(self.lat_grid)} x {len(self.lon_grid)} points")
        print(f"  Pressure levels: {len(self.pressure_levels)}")

    def _load_single_file(self, filename: str, forecast_hour: int):
        """
        Load a single GRIB2 file using the available backend.
        """
        if PYGRIB_AVAILABLE:
            self._load_with_pygrib(filename, forecast_hour)
        elif XARRAY_AVAILABLE:
            self._load_with_xarray(filename, forecast_hour)

    def _load_with_pygrib(self, filename: str, forecast_hour: int):
        """
        Load GRIB2 file using pygrib (legacy backend).
        """
        try:
            grbs = pygrib.open(filename)
        except Exception as e:
            raise IOError(f"Failed to open GRIB2 file {filename}: {e}")

        self.wind_u_data[forecast_hour] = {}
        self.wind_v_data[forecast_hour] = {}

        u_count = 0
        v_count = 0

        try:
            for grb in grbs:
                param = grb.parameterName
                level_type = grb.typeOfLevel

                if level_type == "isobaricInhPa":
                    level = int(grb.level)

                    # Initialise lat/lon grid once
                    if self.lat_grid is None:
                        lats, lons = grb.latlons()
                        self.lat_grid = lats[:, 0]
                        self.lon_grid = lons[0, :]

                    values = grb.values

                    param_lower = param.lower()
                    if "u-component" in param_lower or param in ["u", "UGRD"]:
                        self.wind_u_data[forecast_hour][level] = values
                        u_count += 1
                    elif "v-component" in param_lower or param in ["v", "VGRD"]:
                        self.wind_v_data[forecast_hour][level] = values
                        v_count += 1

            if u_count == 0 or v_count == 0:
                raise ValueError(f"No wind data found in {filename}.")
        except Exception as e:
            grbs.close()
            raise IOError(f"Error reading GRIB2 data from {filename}: {e}")

        grbs.close()

    def _load_with_xarray(self, filename: str, forecast_hour: int):
        """
        Load GRIB2 file using xarray/cfgrib with robust hypercube handling.
        """
        import cfgrib

        try:
            # Use open_datasets to handle heterogeneous GRIB messages
            # This prevents DatasetBuildError when levels differ between variables
            with warnings.catch_warnings():
                warnings.filterwarnings(
                    "ignore",
                    category=FutureWarning,
                    message=r".*default value for compat will change.*",
                )
                if XARRAY_AVAILABLE:
                    with xr.set_options(use_new_combine_kwarg_defaults=True):
                        datasets = cfgrib.open_datasets(
                            filename,
                            backend_kwargs={
                                "filter_by_keys": {"typeOfLevel": "isobaricInhPa"}
                            },
                        )
                else:
                    datasets = cfgrib.open_datasets(
                        filename,
                        backend_kwargs={
                            "filter_by_keys": {"typeOfLevel": "isobaricInhPa"}
                        },
                    )
        except Exception as e:
            raise IOError(f"Failed to open GRIB2 file {filename} with cfgrib: {e}")

        self.wind_u_data[forecast_hour] = {}
        self.wind_v_data[forecast_hour] = {}

        found_data = False

        for ds in datasets:
            try:
                if "isobaricInhPa" in ds.dims:
                    pressure_levels_in_file = ds.isobaricInhPa.values

                    # Ensure iterable
                    if getattr(pressure_levels_in_file, "ndim", 0) == 0:
                        pressure_levels_in_file = [pressure_levels_in_file]

                    # Initialise lat/lon grid from the first compatible dataset
                    if self.lat_grid is None:
                        if "latitude" in ds.coords:
                            self.lat_grid = ds.latitude.values
                        elif "lat" in ds.coords:
                            self.lat_grid = ds.lat.values

                        if "longitude" in ds.coords:
                            self.lon_grid = ds.longitude.values
                        elif "lon" in ds.coords:
                            self.lon_grid = ds.lon.values

                    for level in pressure_levels_in_file:
                        level_int = int(level)

                        # Identify U/V variables
                        u_var = None
                        v_var = None

                        for var_name in ds.data_vars:
                            var_lower = var_name.lower()
                            if "u-component" in var_lower or var_name in [
                                "u",
                                "UGRD",
                                "u",
                            ]:
                                u_var = var_name
                            if "v-component" in var_lower or var_name in [
                                "v",
                                "VGRD",
                                "v",
                            ]:
                                v_var = var_name

                        if u_var:
                            if "isobaricInhPa" in ds[u_var].dims:
                                u_data = ds[u_var].sel(isobaricInhPa=level).values
                            else:
                                u_data = ds[u_var].values
                            self.wind_u_data[forecast_hour][level_int] = u_data
                            found_data = True

                        if v_var:
                            if "isobaricInhPa" in ds[v_var].dims:
                                v_data = ds[v_var].sel(isobaricInhPa=level).values
                            else:
                                v_data = ds[v_var].values
                            self.wind_v_data[forecast_hour][level_int] = v_data
                            found_data = True

            except Exception as e:
                print(f"Warning: Error processing a GRIB dataset part: {e}")
                continue

        if not found_data:
            print(
                f"Warning: No U/V wind data found in {filename} across {len(datasets)} datasets."
            )

    def get_wind_at(
        self,
        lats: np.ndarray,
        lons: np.ndarray,
        alts: np.ndarray,
        time_seconds: float,
        particle_indices: Optional[np.ndarray] = None,
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Get wind vectors at specified positions and time.

        Args:
            lats (np.ndarray): Array of latitudes (degrees).
            lons (np.ndarray): Array of longitudes (degrees).
            alts (np.ndarray): Array of altitudes (meters).
            time_seconds (float): Simulation time in seconds.
            particle_indices (np.ndarray, optional): For unique wind signature per particle.

        Returns:
            Tuple[np.ndarray, np.ndarray, np.ndarray]: (u, v, w) wind components in m/s.
        """
        # Convert time to forecast hour
        forecast_hour = int(time_seconds / 3600.0)

        # Clamp to available forecast hours
        if forecast_hour < 0:
            forecast_hour = 0
        if len(self.loaded_forecast_hours) > 0:
            if forecast_hour > max(self.loaded_forecast_hours):
                forecast_hour = max(self.loaded_forecast_hours)
            # Find closest available forecast hour
            forecast_hour = min(
                self.loaded_forecast_hours, key=lambda x: abs(x - forecast_hour)
            )
        else:
            # Fallback if no hours loaded
            return (np.zeros(len(lats)), np.zeros(len(lats)), np.zeros(len(lats)))

        # Initialize output
        u_wind = np.zeros(len(lats))
        v_wind = np.zeros(len(lats))
        w_wind = np.zeros(len(lats))  # Vertical wind assumed zero in this simple model

        # Perform interpolation for each particle
        for i in range(len(lats)):
            lat = lats[i]
            lon = lons[i]
            alt = alts[i]

            # 1. Identify pressure levels for interpolation

            # Case A: Below lowest data level
            if alt < self.pressure_altitudes[0]:
                self._extrapolate_downward(
                    forecast_hour, lat, lon, alt, i, u_wind, v_wind
                )

            # Case B: Above highest data level
            elif alt > self.pressure_altitudes[-1]:
                self._extrapolate_upward(
                    forecast_hour, lat, lon, alt, i, u_wind, v_wind
                )

            # Case C: Within range
            else:
                self._interpolate_pressure(
                    forecast_hour, lat, lon, alt, i, u_wind, v_wind
                )

        return (u_wind, v_wind, w_wind)

    def _extrapolate_downward(self, fhour, lat, lon, alt, i, u_arr, v_arr):
        """Helper to extrapolate wind data below the lowest pressure level."""
        level0 = self.pressure_levels[0]
        level1 = self.pressure_levels[1]
        alt0 = self.pressure_altitudes[0]
        alt1 = self.pressure_altitudes[1]

        if fhour in self.wind_u_data and level0 in self.wind_u_data[fhour]:
            u0 = self._interpolate_2d(self.wind_u_data[fhour][level0], lat, lon)
            v0 = self._interpolate_2d(self.wind_v_data[fhour][level0], lat, lon)

            if level1 in self.wind_u_data[fhour]:
                u1 = self._interpolate_2d(self.wind_u_data[fhour][level1], lat, lon)
                v1 = self._interpolate_2d(self.wind_v_data[fhour][level1], lat, lon)

                # Linear extrapolation
                alpha = (alt - alt0) / (alt1 - alt0)
                u_arr[i] = u0 + alpha * (u1 - u0)
                v_arr[i] = v0 + alpha * (v1 - v0)
            else:
                u_arr[i] = u0
                v_arr[i] = v0

    def _extrapolate_upward(self, fhour, lat, lon, alt, i, u_arr, v_arr):
        """Helper to extrapolate wind data above the highest pressure level."""
        level_n = self.pressure_levels[-1]
        if fhour in self.wind_u_data and level_n in self.wind_u_data[fhour]:
            u_arr[i] = self._interpolate_2d(self.wind_u_data[fhour][level_n], lat, lon)
            v_arr[i] = self._interpolate_2d(self.wind_v_data[fhour][level_n], lat, lon)

    def _interpolate_pressure(self, fhour, lat, lon, alt, i, u_arr, v_arr):
        """Helper to interpolate between pressure levels."""
        idx = np.searchsorted(self.pressure_altitudes, alt)
        if idx == 0:
            idx = 1  # Safety, should be handled by check before call

        idx0 = idx - 1
        idx1 = idx
        level0 = self.pressure_levels[idx0]
        level1 = self.pressure_levels[idx1]
        alt0 = self.pressure_altitudes[idx0]
        alt1 = self.pressure_altitudes[idx1]

        if (
            fhour in self.wind_u_data
            and level0 in self.wind_u_data[fhour]
            and level1 in self.wind_u_data[fhour]
        ):
            u0 = self._interpolate_2d(self.wind_u_data[fhour][level0], lat, lon)
            v0 = self._interpolate_2d(self.wind_v_data[fhour][level0], lat, lon)
            u1 = self._interpolate_2d(self.wind_u_data[fhour][level1], lat, lon)
            v1 = self._interpolate_2d(self.wind_v_data[fhour][level1], lat, lon)

            alpha = (alt - alt0) / (alt1 - alt0)
            u_arr[i] = (1.0 - alpha) * u0 + alpha * u1
            v_arr[i] = (1.0 - alpha) * v0 + alpha * v1
        else:
            # Fallback to nearest available or zero
            u_arr[i] = 0.0
            v_arr[i] = 0.0

    def _interpolate_2d(self, data: np.ndarray, lat: float, lon: float) -> float:
        """
        Bilinear interpolation of 2D grid data to a point.
        Handles longitude wrap-around (grid: 0°E, then 320°E-359.75°E).
        """
        lon_normalized = lon % 360.0

        # Latitude indices
        lat_idx = np.searchsorted(self.lat_grid, lat)
        if lat_idx == 0:
            lat_idx0, lat_idx1 = 0, 0
        elif lat_idx >= len(self.lat_grid):
            lat_idx0, lat_idx1 = len(self.lat_grid) - 1, len(self.lat_grid) - 1
        else:
            lat_idx0, lat_idx1 = lat_idx - 1, lat_idx

        # Longitude indices (handling wrap-around)
        lon_grid_norm = self.lon_grid % 360.0
        lon_idx = np.searchsorted(lon_grid_norm, lon_normalized)

        if lon_idx == 0:
            if lon_normalized > 180.0:
                lon_idx0, lon_idx1 = len(self.lon_grid) - 1, 0
            else:
                lon_idx0, lon_idx1 = 0, 0
        elif lon_idx >= len(self.lon_grid):
            if lon_normalized < 180.0:
                lon_idx0, lon_idx1 = len(self.lon_grid) - 1, 0
            else:
                lon_idx0, lon_idx1 = len(self.lon_grid) - 1, len(self.lon_grid) - 1
        else:
            lon_idx0, lon_idx1 = lon_idx - 1, lon_idx

        # Get values
        z00 = float(data[lat_idx0, lon_idx0])
        z01 = float(data[lat_idx0, lon_idx1])
        z10 = float(data[lat_idx1, lon_idx0])
        z11 = float(data[lat_idx1, lon_idx1])

        # Coordinates
        lat0 = self.lat_grid[lat_idx0]
        lat1 = self.lat_grid[lat_idx1] if lat_idx1 < len(self.lat_grid) else lat0
        lon0 = lon_grid_norm[lon_idx0]
        lon1 = lon_grid_norm[lon_idx1]

        if lon1 < lon0:
            lon1 += 360.0

        # Interpolate
        if lat1 != lat0 and lon1 != lon0:
            lat_alpha = (lat - lat0) / (lat1 - lat0)
            lon_alpha = (lon_normalized - lon0) / (lon1 - lon0)

            z0 = (1.0 - lat_alpha) * z00 + lat_alpha * z10
            z1 = (1.0 - lat_alpha) * z01 + lat_alpha * z11
            return (1.0 - lon_alpha) * z0 + lon_alpha * z1
        else:
            return z00
