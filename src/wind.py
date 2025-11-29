import numpy as np
from scipy.interpolate import RegularGridInterpolator

class WindGrid:
    """
    Handles retrieval of wind vectors from a 4D grid (Time, Altitude, Latitude, Longitude).
    """
    def __init__(self, times, alts, lats, lons, u_grid, v_grid, w_grid):
        """
        Initialize the wind grid.
        
        Args:
            times: 1D array of time steps (seconds)
            alts: 1D array of altitudes (meters)
            lats: 1D array of latitudes (degrees)
            lons: 1D array of longitudes (degrees)
            u_grid: 4D array of zonal wind (m/s) with shape (T, Z, Lat, Lon)
            v_grid: 4D array of meridional wind (m/s) with shape (T, Z, Lat, Lon)
            w_grid: 4D array of vertical wind (m/s) with shape (T, Z, Lat, Lon)
        """
        self.current_time = 0.0
        
        # Create interpolators
        # RegularGridInterpolator expects points tuple and values array
        # Points must be strictly ascending
        self.u_interp = RegularGridInterpolator((times, alts, lats, lons), u_grid, bounds_error=False, fill_value=0.0)
        self.v_interp = RegularGridInterpolator((times, alts, lats, lons), v_grid, bounds_error=False, fill_value=0.0)
        self.w_interp = RegularGridInterpolator((times, alts, lats, lons), w_grid, bounds_error=False, fill_value=0.0)

    def update(self, time):
        """
        Update the current simulation time.
        """
        self.current_time = time

    def get_wind_at(self, lats, lons, alts):
        """
        Returns wind vectors (u, v, w) for given coordinates at the current time.
        
        Args:
            lats, lons, alts: numpy arrays of particle positions.
            
        Returns:
            tuple: (u, v, w) arrays in m/s.
        """
        # Create query points (N, 4) -> (t, z, lat, lon)
        # Note: RegularGridInterpolator expects (x1, x2, x3, x4) matching the init order
        # Init order: times, alts, lats, lons
        
        n = len(lats)
        times = np.full(n, self.current_time)
        
        # Stack coordinates
        points = np.column_stack((times, alts, lats, lons))
        
        u = self.u_interp(points)
        v = self.v_interp(points)
        w = self.w_interp(points)
        
        return u, v, w
