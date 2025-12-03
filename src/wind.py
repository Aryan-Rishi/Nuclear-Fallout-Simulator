import numpy as np
import os
from src.config import (
    WIND_MODE,
    DEFAULT_WIND_SPEED,
    DEFAULT_WIND_DIRECTION,
    WIND_SHEAR_COEFFICIENT,
    WIND_DIRECTION_ROTATION,
)
try:
    from src.real_wind_data import RealWindData
    REAL_WIND_AVAILABLE = True
except ImportError:
    REAL_WIND_AVAILABLE = False


class WindModel:
    """
    Wind model for particle advection with altitude-dependent wind profiles.
    Modes:
      - "realtime": per-particle wind taken directly from GFS (via RealWindData/GFSWindData)
      - "constant": simple vertical profile based on user-specified surface wind
      - "none": no wind
    """

    def __init__(self, mode=None, wind_speed=None, wind_direction=None, 
                 shear_coefficient=None, direction_rotation=None,
                 origin_lat=None, origin_lon=None, use_real_data=False, gfs_date=None):
        """
        Initialize wind model.
        
        Args:
            mode: Wind mode ("realtime", "constant", "none")
            wind_speed: Surface wind speed in m/s (default from config)
            wind_direction: Wind direction in degrees (0=N, 90=E, 180=S, 270=W)
            shear_coefficient: Wind speed increase per km altitude (m/s per km)
            direction_rotation: Wind direction rotation per km altitude (degrees per km)
            origin_lat: Origin latitude (for real wind data)
            origin_lon: Origin longitude (for real wind data)
            use_real_data: If True, use real GFS wind data only (no synthetic fallback)
            gfs_date: Optional date filter in YYYYMMDD format (e.g., "20251125")
                     If None, loads all available GFS files. If specified, only loads
                     files matching that date.
        """
        self.mode = mode if mode is not None else WIND_MODE
        
        # Use provided values or defaults from config
        self.surface_wind_speed = wind_speed if wind_speed is not None else DEFAULT_WIND_SPEED
        self.surface_wind_direction = wind_direction if wind_direction is not None else DEFAULT_WIND_DIRECTION
        self.shear_coefficient = shear_coefficient if shear_coefficient is not None else WIND_SHEAR_COEFFICIENT
        self.direction_rotation = direction_rotation if direction_rotation is not None else WIND_DIRECTION_ROTATION
        
        # Convert direction to radians for calculations
        self.surface_wind_dir_rad = np.radians(self.surface_wind_direction)
        
        # Store origin coordinates for spatial variation calculations
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon
        
        # Altitude boundaries for different atmospheric layers (meters)
        self.z_surface = 100.0      # Surface layer top
        self.z_boundary = 2000.0   # Boundary layer top
        self.z_troposphere = 10000.0  # Troposphere top
        # Above 10km is stratosphere
        
        # Roughness length for logarithmic profile (meters)
        # Source: Stull (1988) - typical values: 0.1 m for open terrain, 0.03 m for smooth surfaces
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # ISBN: 978-9027727688
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        self.z0 = 0.1  # Typical for open terrain
        
        # Von Karman constant
        # Source: Standard atmospheric constant κ ≈ 0.4 (Stull 1988, Holton 2004)
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
        self.kappa = 0.4
        
        # Real wind data integration - GFS files only
        self.real_wind_data = None
        if (self.mode == "realtime" or use_real_data) and REAL_WIND_AVAILABLE:
            # In robust / real-data mode we REQUIRE GFS data; no silent fallback to synthetic.
            if origin_lat is None or origin_lon is None:
                raise ValueError(
                    "Real GFS wind requires origin_lat and origin_lon. "
                    "Provide these when constructing the WindModel / FalloutSimulation."
                )

            gfs_data_dir = "gfs_data"
            if not (os.path.exists(gfs_data_dir) and os.listdir(gfs_data_dir)):
                raise FileNotFoundError(
                    f"GFS data directory not found or empty: {gfs_data_dir}\n"
                    f"Run download_gfs_data.py first to download GFS GRIB2 files."
                )

            # Use GFS files (only source for real-time data)
            self.real_wind_data = RealWindData(
                origin_lat, origin_lon,
                gfs_data_dir=gfs_data_dir,
                gfs_date=gfs_date
            )
            # Force mode to 'realtime' to make intent explicit
            self.mode = "realtime"
        
        if self.mode == "none":
            print("Wind Model: DISABLED (no wind)")
        elif self.mode == "realtime":
            print("Wind Model: REALTIME (GFS)")
        else:
            # "constant" mode
            print("Wind Model: CONSTANT PROFILE")
            print(f"  Surface wind: {self.surface_wind_speed:.1f} m/s at {self.surface_wind_direction:.1f}°")
            print(f"  Wind shear: {self.shear_coefficient:.2f} m/s per km")
            print(f"  Direction rotation: {self.direction_rotation:.1f}° per km")

    def get_wind_profile(self, altitude):
        """
        Get wind vector (u, v, w) at a specific altitude.
        
        Args:
            altitude: Altitude in meters
            
        Returns:
            tuple: (u, v, w) wind components in m/s
        """
        if self.mode == "none":
            return (0.0, 0.0, 0.0)
        
        # Clamp altitude to reasonable range
        z = max(0.0, altitude)
        
        # Calculate wind speed and direction at this altitude
        if z <= self.z_surface:
            # Surface layer: logarithmic profile
            # u(z) = u* / k * ln(z/z0)
            # Simplified: use linear approximation near surface
            if z < 10.0:
                z = 10.0  # Avoid log(0)
            u_speed = self.surface_wind_speed * (np.log(z / self.z0) / np.log(self.z_surface / self.z0))
            u_dir = self.surface_wind_direction
        elif z <= self.z_boundary:
            # Boundary layer: linear increase with altitude
            # Wind speed increases linearly
            z_km = (z - self.z_surface) / 1000.0
            u_speed = self.surface_wind_speed + self.shear_coefficient * z_km
            # Direction rotates (Ekman spiral effect)
            u_dir = self.surface_wind_direction + self.direction_rotation * z_km
        elif z <= self.z_troposphere:
            # Free troposphere: continued increase, stronger winds
            z_km = z / 1000.0
            # More aggressive increase in troposphere
            u_speed = self.surface_wind_speed + self.shear_coefficient * z_km * 1.5
            # Direction stabilizes (less rotation)
            u_dir = self.surface_wind_direction + self.direction_rotation * (self.z_boundary / 1000.0)
        else:
            # Stratosphere: jet stream winds (50-150 m/s typical)
            z_km = z / 1000.0
            # Jet stream speeds: 50-150 m/s, increasing with altitude
            base_jet_speed = 50.0  # Minimum jet stream speed
            jet_speed = base_jet_speed + (z_km - 10.0) * 5.0  # ~5 m/s per km above 10km
            u_speed = min(jet_speed, 200.0)  # Cap at 200 m/s
            # Direction relatively constant in stratosphere
            u_dir = self.surface_wind_direction + self.direction_rotation * (self.z_boundary / 1000.0)
        
        # Convert speed and direction to u, v components
        # Meteorological convention: direction is where wind comes FROM
        # u = -speed * sin(direction), v = -speed * cos(direction)
        u_dir_rad = np.radians(u_dir)
        u_component = -u_speed * np.sin(u_dir_rad)  # Eastward component
        v_component = -u_speed * np.cos(u_dir_rad)  # Northward component
        
        # Vertical wind component (typically small, 0-2 m/s)
        # For now, use zero vertical wind (can be enhanced later)
        w_component = 0.0
        
        return (u_component, v_component, w_component)

    def get_wind_at(self, lats, lons, alts, time_seconds=0.0, particle_indices=None):
        """
        Get wind vectors at specified positions.
        
        Args:
            lats: Array of latitudes (degrees)
            lons: Array of longitudes (degrees)
            alts: Array of altitudes (meters)
            time_seconds: Simulation time in seconds
            particle_indices: Optional array of particle indices (unused in constant mode)
        """
        # Use real wind data if available and mode is realtime.
        # This path is STRICT: it always returns the GFS-based wind at each particle's lat/lon/alt,
        # with no synthetic spatial or random variation layered on top.
        if self.mode == "realtime" and self.real_wind_data is not None:
            return self.real_wind_data.get_wind_at(lats, lons, alts, time_seconds, particle_indices)

        # "none" mode: no wind anywhere
        if self.mode == "none":
            count = len(alts) if hasattr(alts, '__len__') else 1
            return (np.zeros(count), np.zeros(count), np.zeros(count))

        # "constant" mode: use simple vertical profile based on surface wind only.
        # This ignores lat/lon entirely (no synthetic geographic structure).
        if self.mode == "constant":
            alts = np.asarray(alts)
            count = len(alts)
            u = np.zeros(count)
            v = np.zeros(count)
            w = np.zeros(count)
            for i, z in enumerate(alts):
                ui, vi, wi = self.get_wind_profile(z)
                u[i] = ui
                v[i] = vi
                w[i] = wi
            return (u, v, w)

        # Any other mode is unsupported now that synthetic wind has been removed.
        raise ValueError(f"Unsupported wind mode: {self.mode}. Use 'realtime', 'constant', or 'none'.")

    def set_wind_parameters(self, speed=None, direction=None, shear_coefficient=None, 
                           direction_rotation=None):
        """
        Update wind parameters dynamically.
        
        Args:
            speed: New surface wind speed (m/s)
            direction: New wind direction (degrees)
            shear_coefficient: New shear coefficient (m/s per km)
            direction_rotation: New direction rotation (degrees per km)
        """
        if speed is not None:
            self.surface_wind_speed = speed
        if direction is not None:
            self.surface_wind_direction = direction
            self.surface_wind_dir_rad = np.radians(direction)
        if shear_coefficient is not None:
            self.shear_coefficient = shear_coefficient
        if direction_rotation is not None:
            self.direction_rotation = direction_rotation
