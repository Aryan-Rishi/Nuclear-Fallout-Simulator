"""
Real-world wind data integration using GFS GRIB2 files.
Provides global wind data at multiple pressure levels (altitudes).
"""
import numpy as np
from typing import Tuple, Optional
from datetime import datetime
import os
from src.climatological_wind import ClimatologicalWindProfile

# Try to import GFS data reader
try:
    from src.gfs_wind_data import GFSWindData
    GFS_AVAILABLE = True
except ImportError:
    GFS_AVAILABLE = False


class RealWindData:
    """
    Loads and interpolates real-world wind data from GFS GRIB2 files.
    Provides wind vectors (u, v) at any lat/lon/altitude/time.
    """
    
    def __init__(self, origin_lat: float, origin_lon: float, 
                 gfs_data_dir: str = "gfs_data", gfs_date: Optional[str] = None):
        """
        Initialize real wind data loader.
        
        Args:
            origin_lat: Origin latitude (for reference)
            origin_lon: Origin longitude (for reference)
            gfs_data_dir: Directory containing GFS GRIB2 files
            gfs_date: Optional date filter in YYYYMMDD format (e.g., "20251125")
                     If None, loads all available GFS files. If specified, only loads
                     files matching that date.
        """
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        self.gfs_data_dir = gfs_data_dir
        self.gfs_date = gfs_date
        
        # Initialize climatological wind profile model for altitudes above 16 km
        self.clim_wind = ClimatologicalWindProfile()
        
        # Load GFS data
        self.gfs_data = None
        if GFS_AVAILABLE:
            try:
                self.gfs_data = GFSWindData(origin_lat, origin_lon, gfs_data_dir, gfs_date)
                date_str = f" (date: {gfs_date})" if gfs_date else ""
                print(f"Wind Model: GFS DATA (GRIB2 files from {gfs_data_dir}{date_str})")
            except Exception as e:
                raise RuntimeError(
                    f"Could not load GFS data from {gfs_data_dir}: {e}\n"
                    f"Please ensure GFS GRIB2 files are downloaded and available."
                )
        else:
            raise ImportError(
                "GFS data reading requires either 'pygrib' or 'xarray' with 'cfgrib'. "
                "Install with: pip install pygrib OR pip install xarray cfgrib"
            )
    
    def get_wind_at(self, lats: np.ndarray, lons: np.ndarray, 
                   alts: np.ndarray, time_seconds: float, 
                   particle_indices: np.ndarray = None) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Get wind vectors at specified positions and time.
        
        Args:
            lats: Array of latitudes (degrees)
            lons: Array of longitudes (degrees)
            alts: Array of altitudes (meters)
            time_seconds: Simulation time in seconds
            particle_indices: Optional array of particle indices for unique wind variation
            
        Returns:
            Tuple of (u, v, w) wind components in m/s
        """
        # Use GFS data (only source)
        if self.gfs_data is not None:
            return self.gfs_data.get_wind_at(lats, lons, alts, time_seconds, particle_indices)
        else:
            # Should not happen if initialization succeeded, but handle gracefully
            count = len(alts) if hasattr(alts, '__len__') else 1
            return (np.zeros(count), np.zeros(count), np.zeros(count))

