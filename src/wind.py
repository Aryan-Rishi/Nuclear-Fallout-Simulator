import numpy as np

class WindModel:
    """
    Handles retrieval of wind vectors.
    Future-proofed to eventually load GFS/ECMWF data via xarray.
    """
    def __init__(self):
        pass

    def get_wind_at(self, lats, lons, alts):
        """
        Returns wind vectors (u, v, w) for given coordinates.
        
        Args:
            lats, lons, alts: numpy arrays of particle positions.
            
        Returns:
            tuple: (u, v, w) arrays in m/s.
        """
        # Mock Data: Constant wind blowing East (u > 0)
        # u = Zonal (West-East), v = Meridional (South-North), w = Vertical
        
        count = len(lats)
        u = np.full(count, 5.0)   # 5 m/s East
        v = np.full(count, 2.0)   # 2 m/s North
        w = np.zeros(count)       # No vertical wind component for now
        
        return u, v, w
