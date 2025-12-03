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
    Supports synthetic wind profiles with realistic atmospheric structure.
    """

    def __init__(self, mode=None, wind_speed=None, wind_direction=None, 
                 shear_coefficient=None, direction_rotation=None,
                 origin_lat=None, origin_lon=None, use_real_data=False):
        """
        Initialize wind model.
        
        Args:
            mode: Wind mode ("synthetic", "realtime", "constant", "none")
            wind_speed: Surface wind speed in m/s (default from config)
            wind_direction: Wind direction in degrees (0=N, 90=E, 180=S, 270=W)
            shear_coefficient: Wind speed increase per km altitude (m/s per km)
            direction_rotation: Wind direction rotation per km altitude (degrees per km)
            origin_lat: Origin latitude (for real wind data)
            origin_lon: Origin longitude (for real wind data)
            use_real_data: If True, use real wind data from API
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
            if origin_lat is not None and origin_lon is not None:
                # Check if GFS data directory exists
                gfs_data_dir = "gfs_data"
                use_gfs = os.path.exists(gfs_data_dir) and os.listdir(gfs_data_dir)
                
                if use_gfs:
                    try:
                        # Use GFS files (only source for real-time data)
                        self.real_wind_data = RealWindData(
                            origin_lat, origin_lon, 
                            gfs_data_dir=gfs_data_dir
                        )
                        self.mode = "realtime"
                    except Exception as e:
                        print(f"Warning: Could not load GFS wind data: {e}")
                        print("Falling back to synthetic wind model")
                        self.mode = "synthetic"
                        self.real_wind_data = None
                else:
                    print("Warning: GFS data directory not found, using synthetic wind model")
                    print(f"  Expected directory: {gfs_data_dir}")
                    print("  Please run download_gfs_data.py to download GFS data")
                    self.mode = "synthetic"
            else:
                print("Warning: origin_lat/lon required for real wind data, using synthetic")
                self.mode = "synthetic"
        
        if self.mode == "none":
            print("Wind Model: DISABLED (no wind)")
        elif self.mode != "realtime":
            print(f"Wind Model: {self.mode.upper()}")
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
        Get wind vectors at specified positions. Uses real data if available, otherwise synthetic.
        
        Args:
            lats: Array of latitudes (degrees)
            lons: Array of longitudes (degrees)
            alts: Array of altitudes (meters)
            time_seconds: Simulation time in seconds
            particle_indices: Optional array of particle indices for unique wind variation
        """
        # Use real wind data if available and mode is realtime
        if self.mode == "realtime" and self.real_wind_data is not None:
            try:
                u, v, w = self.real_wind_data.get_wind_at(lats, lons, alts, time_seconds, particle_indices)
                # Check if wind data is actually valid (not all zeros)
                wind_speed = np.sqrt(u**2 + v**2)
                if np.any(wind_speed > 0.01):  # If any wind speed > 0.01 m/s, data is valid
                    return (u, v, w)
                else:
                    # All zeros - data not loaded, fall back to synthetic
                    print(f"Warning: Real wind data returned zeros, using synthetic model")
                    return self._get_wind_at_synthetic(lats, lons, alts, time_seconds, particle_indices)
            except Exception as e:
                print(f"Warning: Error getting real wind data: {e}")
                print("Falling back to synthetic wind model for this call")
                return self._get_wind_at_synthetic(lats, lons, alts, time_seconds, particle_indices)
        
        # Otherwise use synthetic model
        return self._get_wind_at_synthetic(lats, lons, alts, time_seconds, particle_indices)
    
    def _get_wind_at_synthetic(self, lats, lons, alts, time_seconds=0.0, particle_indices=None):
        """
        Get wind vectors for arrays of particle positions with realistic lat/lon/altitude variation.
        Uses atmospheric circulation patterns: westerlies at mid-latitudes, trade winds at tropics,
        jet streams at high altitude, etc.
        
        CRITICAL: Includes strong particle-specific randomness to ensure realistic dispersion.
        Each particle gets unique wind variation even at similar locations, preventing clustering.
        
        Args:
            lats: Array of latitudes (degrees)
            lons: Array of longitudes (degrees)
            alts: Array of altitudes (meters)
            time_seconds: Simulation time in seconds (for future time-varying wind)
            particle_indices: Optional array of particle indices for unique wind variation
            
        Returns:
            tuple: (u, v, w) arrays of wind components in m/s
        """
        if self.mode == "none":
            count = len(alts) if hasattr(alts, '__len__') else 1
            return (np.zeros(count), np.zeros(count), np.zeros(count))
        
        # Convert to numpy arrays if needed
        lats = np.asarray(lats)
        lons = np.asarray(lons)
        alts = np.asarray(alts)
        count = len(alts)
        
        # Clamp values to reasonable ranges
        lats = np.clip(lats, -90, 90)
        lons = np.clip(lons, -180, 180)
        z = np.maximum(0.0, alts)
        
        # === REALISTIC WIND PATTERNS BASED ON LATITUDE AND ALTITUDE ===
        # 
        # CRITICAL FIX: UK wind patterns are highly variable, not just westerlies.
        # Surface winds over UK vary significantly by season and weather systems.
        # Jet stream at 9-12 km altitude is westerly but has significant meandering.
        # 
        # Sources:
        # - UK Met Office: Surface winds highly variable, SW-W-NW most common but all directions occur
        #   https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind
        # - Jet stream: 5-7 miles (8-11 km) altitude, typically 30-60 m/s, westerly but meanders ±30°
        #   https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind/what-is-the-jet-stream
        # - Holton (2004): Ekman spiral causes 15-30° rotation in boundary layer
        #   Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
        #   ISBN: 978-0123540157
        # - Stull (1988): Atmospheric turbulence creates high variability
        #   Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        #   ISBN: 978-9027727688
        
        # For "constant" mode, use user-specified wind direction and speed directly
        # For "synthetic" mode, use realistic UK wind patterns with high variability
        if self.mode == "constant":
            # Constant mode: use specified surface wind direction and speed
            base_wind_dir = np.full(count, self.surface_wind_direction)
            lat_factor = np.ones(count)  # No latitude variation
        else:
            # Synthetic mode: UK-specific wind patterns with realistic variability
            # UK is at ~51°N (mid-latitude), but winds are NOT always westerly
            # Surface winds: Highly variable, SW-W-NW most common but all directions occur
            # Reference: UK Met Office climatology shows wind direction varies significantly
            # https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind
            
            # FIXED: Don't force westerlies - UK surface winds are variable
            # CRITICAL: Make base wind direction vary per particle to prevent eastward bias
            # UK winds are highly variable - particles should experience different base directions
            # Use user-specified direction as a guide, but add significant per-particle variation
            # This ensures particles disperse in ALL directions, not just eastward
            
            # Generate per-particle base direction variation: ±90° from user-specified direction
            # This allows particles to move in all directions while respecting user input as a general guide
            if particle_indices is not None:
                # Use particle indices for deterministic but varied base directions
                base_seed = int(time_seconds * 100) % 1000000
                base_dir_variation = np.zeros(count)
                for i in range(count):
                    unique_seed = (base_seed + particle_indices[i] * 7919) % 1000000
                    np.random.seed(unique_seed)
                    base_dir_variation[i] = np.random.uniform(-90.0, 90.0)
            else:
                base_dir_variation = np.random.uniform(-90.0, 90.0, count)
            np.random.seed()  # Reset global seed
            
            # Base direction varies ±90° from user-specified direction
            # This ensures particles can move in all directions, not just eastward
            base_wind_dir = (self.surface_wind_direction + base_dir_variation) % 360
            
            # Wind speed factor: slightly stronger at mid-latitudes due to jet stream influence
            # But variation is small - UK surface winds typically 5-15 m/s regardless of exact latitude
            # Source: UK Met Office climatology
            # https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind
            lat_factor = np.ones(count)  # Minimal latitude variation for UK region
        
        lat_rad = np.radians(lats)
        
        # 2. ALTITUDE-DEPENDENT WIND PROFILES
        # Sources for altitude-dependent wind profiles:
        # - Surface (0-100m): Logarithmic profile (Monin-Obukhov similarity theory)
        #   Source: Stull (1988) "An Introduction to Boundary Layer Meteorology"
        #   Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        #   ISBN: 978-9027727688
        #   https://link.springer.com/book/10.1007/978-94-009-3027-8
        # - Boundary layer (100m-2km): Ekman spiral, wind speed increases ~0.15 m/s per km
        #   Source: Holton (2004) "An Introduction to Dynamic Meteorology", Ch. 5
        #   Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
        #   ISBN: 978-0123540157
        #   Ekman spiral: 15-30° rotation in boundary layer (typically ~15° per km)
        # - Troposphere (2-10km): Wind speed continues increasing, direction stabilizes
        #   Source: Wallace & Hobbs (2006) "Atmospheric Science: An Introductory Survey"
        #   Wallace, J.M. & Hobbs, P.V. (2006). "Atmospheric Science: An Introductory Survey" (2nd ed.).
        #   Academic Press. ISBN: 978-0127329512
        #   Typical wind shear: 0.1-0.2 m/s per km in free troposphere
        # - Stratosphere/Jet stream (9-12km): 30-60 m/s typical, westerly but meanders
        #   Source: UK Met Office, NOAA: Jet stream at 300mb (~9km) typically 30-60 m/s
        #   UK Met Office: https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind/what-is-the-jet-stream
        #   NOAA NWS: https://www.weather.gov/jetstream/jetstream
        #   Jet stream meanders ±30° from westerly direction (Rossby waves)
        
        u_speed = np.zeros(count)
        u_dir = np.zeros(count)
        
        # Surface layer (0-100m): Logarithmic wind profile
        # Source: Stull (1988) - Monin-Obukhov similarity theory
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        # u(z) = (u*/κ) * ln(z/z0) where u* is friction velocity, κ=0.4 (von Karman constant)
        surface_mask = z <= self.z_surface
        if np.any(surface_mask):
            z_surf = np.maximum(10.0, z[surface_mask])  # Avoid log(0)
            base_speed = self.surface_wind_speed * lat_factor[surface_mask]
            # Logarithmic profile: wind increases logarithmically with height
            u_speed[surface_mask] = base_speed * (
                np.log(z_surf / self.z0) / np.log(self.z_surface / self.z0)
            )
            u_dir[surface_mask] = base_wind_dir[surface_mask]
        
        # Boundary layer (100m-2km): Ekman spiral effect
        # Source: Holton (2004) Ch. 5 - Ekman spiral causes wind rotation with altitude
        # Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
        # ISBN: 978-0123540157
        # Wind speed increases linearly: ~0.15 m/s per km (typical for UK)
        # Wind direction rotates: ~15° per km (Ekman spiral, Holton 2004)
        boundary_mask = (z > self.z_surface) & (z <= self.z_boundary)
        if np.any(boundary_mask):
            z_km_boundary = (z[boundary_mask] - self.z_surface) / 1000.0
            base_speed = self.surface_wind_speed * lat_factor[boundary_mask]
            # Linear increase: typical shear ~0.15 m/s per km (Holton 2004)
            u_speed[boundary_mask] = base_speed + self.shear_coefficient * z_km_boundary
            # Ekman spiral rotation: ~15° per km (Holton 2004)
            u_dir[boundary_mask] = base_wind_dir[boundary_mask] + self.direction_rotation * z_km_boundary
        
        # Free troposphere (2-10km): Wind speed continues increasing, direction stabilizes
        # Source: Wallace & Hobbs (2006) - wind shear in free troposphere ~0.1-0.2 m/s per km
        # Wallace, J.M. & Hobbs, P.V. (2006). "Atmospheric Science: An Introductory Survey" (2nd ed.).
        # Academic Press. ISBN: 978-0127329512
        # Direction stabilizes after boundary layer (less rotation above Ekman layer)
        trop_mask = (z > self.z_boundary) & (z <= self.z_troposphere)
        if np.any(trop_mask):
            z_km_trop = z[trop_mask] / 1000.0
            base_speed = self.surface_wind_speed * lat_factor[trop_mask]
            # Continued increase but slower: ~1.5× boundary layer shear (Wallace & Hobbs 2006)
            u_speed[trop_mask] = base_speed + self.shear_coefficient * z_km_trop * 1.5
            # Direction stabilizes: rotation stops after boundary layer
            u_dir[trop_mask] = base_wind_dir[trop_mask] + self.direction_rotation * (self.z_boundary / 1000.0)
        
        # Stratosphere/Jet stream (>10km, typically 9-12km): Fast westerly winds with meandering
        # Source: UK Met Office, NOAA NWS - Jet stream at 300mb (~9km) typically 30-60 m/s
        # UK Met Office: https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind/what-is-the-jet-stream
        # NOAA NWS: https://www.weather.gov/jetstream/jetstream
        # Jet stream meanders ±30° from westerly due to Rossby waves (Holton 2004)
        # Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
        # Jet stream altitude: 5-7 miles = 8-11 km (UK Met Office)
        strat_mask = z > self.z_troposphere
        if np.any(strat_mask):
            z_km_strat = z[strat_mask] / 1000.0
            
            # Jet stream speed: 30-60 m/s typical at 300mb (~9km) over UK
            # Source: UK Met Office, NOAA - Jet stream speeds typically 30-60 m/s, can reach 100+ m/s
            # UK Met Office: https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind/what-is-the-jet-stream
            # NOAA: https://www.weather.gov/jetstream/jetstream
            # At mid-latitudes (UK ~51°N), jet stream is typically present
            # Base speed: 30 m/s at 9km, increases with altitude
            base_jet_speed = 30.0  # m/s at 9km (300mb level, UK Met Office typical)
            
            # Speed increases with altitude above 9km: ~2-3 m/s per km
            # Source: Wallace & Hobbs (2006) - jet stream core speeds increase with altitude
            # Wallace, J.M. & Hobbs, P.V. (2006). "Atmospheric Science: An Introductory Survey" (2nd ed.).
            # Academic Press. ISBN: 978-0127329512
            # Handle array properly: calculate speed increase for each altitude
            speed_increase = np.where(z_km_strat > 9.0, (z_km_strat - 9.0) * 2.5, 0.0)
            
            jet_speed = base_jet_speed + speed_increase
            u_speed[strat_mask] = np.minimum(jet_speed, 150.0)  # Cap at 150 m/s (realistic max)
            
            # FIXED: Jet stream direction - westerly but with significant meandering
            # Source: Holton (2004) - Rossby waves cause jet stream to meander ±30° from westerly
            # Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
            # ISBN: 978-0123540157
            # Don't force pure westerly - allow meandering based on base wind direction
            # Jet stream typically westerly (270°) but meanders ±30° due to Rossby waves
            # Use base wind direction as starting point, not hardcoded 270°
            u_dir[strat_mask] = base_wind_dir[strat_mask]
        
        # 3. LONGITUDE-DEPENDENT VARIATION (Mesoscale patterns)
        # Add realistic variation based on longitude (simulates weather systems)
        # Skip for "constant" mode to keep it simpler
        if self.mode != "constant":
            lon_rad = np.radians(lons)
            
            # Longitude variation: ±10% speed, ±15° direction
            lon_speed_variation = 0.1 * np.sin(2.0 * lon_rad) + 0.05 * np.sin(4.0 * lon_rad)
            lon_dir_variation = 15.0 * np.cos(3.0 * lon_rad) * np.cos(lat_rad)  # Stronger at mid-latitudes
            
            u_speed *= (1.0 + lon_speed_variation)
            u_dir += lon_dir_variation
        
        # 4. SPATIAL CORRELATION (Smooth variation, not random)
        # Add correlated spatial variation using distance-based patterns
        # This creates realistic mesoscale wind patterns (10-100 km scale)
        # Use lat/lon as basis for smooth variation
        spatial_phase = 2.0 * np.pi * (lats / 5.0 + lons / 10.0)  # ~5° lat, 10° lon wavelength
        spatial_variation = 0.08 * np.sin(spatial_phase)  # ±8% variation
        u_speed *= (1.0 + spatial_variation)
        u_dir += 8.0 * np.cos(spatial_phase)  # ±8° direction variation
        
        # 5. TIME-DEPENDENT VARIATION (Weather systems move)
        # Add slow time variation to simulate moving weather systems
        time_hours = time_seconds / 3600.0
        time_variation = 0.05 * np.sin(2.0 * np.pi * time_hours / 24.0)  # Daily cycle
        u_speed *= (1.0 + time_variation)
        u_dir += 5.0 * np.cos(2.0 * np.pi * time_hours / 12.0)  # Semi-diurnal variation
        
        # 6. PARTICLE-SPECIFIC RANDOM VARIATION (CRITICAL FOR REALISTIC DISPERSION)
        # This is the key fix: each particle must experience unique wind variation
        # even when at similar locations. This prevents clustering and creates realistic
        # turbulent dispersion patterns.
        # 
        # Research basis: Atmospheric turbulence is primarily stochastic (Stull, 1988).
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # ISBN: 978-9027727688
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        # Real-world observations show particles at similar locations can experience
        # significantly different wind conditions due to eddy structures and turbulence.
        
        # Calculate distance from origin for spatial correlation
        # Use origin coordinates if available, otherwise use first particle location
        ref_lat = self.origin_lat if self.origin_lat is not None else (lats[0] if len(lats) > 0 else 0.0)
        ref_lon = self.origin_lon if self.origin_lon is not None else (lons[0] if len(lons) > 0 else 0.0)
        
        origin_dist_km = np.sqrt(
            ((lats - ref_lat) * 111.0)**2 + 
            ((lons - ref_lon) * 111.0 * np.cos(np.radians(ref_lat)))**2
        )
        
        # Spatial patterns: multiple wavelengths for realistic mesoscale variation
        # Mesoscale patterns: 10-100 km spatial scales (Stull 1988)
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        spatial_pattern1 = np.sin(2.0 * np.pi * origin_dist_km / 100.0)  # ~100 km wavelength
        spatial_pattern2 = np.cos(2.0 * np.pi * origin_dist_km / 50.0)  # ~50 km wavelength
        spatial_pattern3 = np.sin(2.0 * np.pi * (lats - ref_lat) / 2.0)
        spatial_pattern4 = np.cos(2.0 * np.pi * (lons - ref_lon) / 5.0)
        
        # Combine spatial patterns (30% weight)
        combined_pattern = (spatial_pattern1 * 0.25 + spatial_pattern2 * 0.25 + 
                           spatial_pattern3 * 0.25 + spatial_pattern4 * 0.25)
        
        # CRITICAL: Strong random component for each particle (70% weight)
        # Use particle indices to ensure each particle gets unique random value
        # This breaks the straight-line pattern when particles start close together
        if particle_indices is not None:
            # Generate unique random values for each particle using indices
            # Use a combination of time and particle index for seed
            base_seed = int(time_seconds * 100) % 1000000
            random_component = np.zeros(len(lats))
            for i in range(len(lats)):
                # Unique seed for each particle
                unique_seed = (base_seed + particle_indices[i] * 7919) % 1000000
                np.random.seed(unique_seed)
                random_component[i] = np.random.uniform(-1, 1)
        else:
            # Fallback: generate random for each particle
            random_component = np.random.uniform(-1, 1, len(lats))
        np.random.seed()  # Reset global seed
        
        # STRONG variation: 70% random component, 30% spatial pattern
        # This ensures particles get different wind even when at same location
        # Research: Stull (1988) shows turbulence is primarily stochastic
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        variation_factor = combined_pattern * 0.3 + random_component * 0.7
        
        # Altitude-dependent variation strength
        # Higher altitudes (stratosphere): less variation (more stable)
        # Lower altitudes (troposphere): more variation (more turbulent)
        alt_factor = np.ones(count)
        alt_factor[z > 10000] = 0.6  # Stratosphere: 60% variation strength
        alt_factor[z <= 10000] = 1.0  # Troposphere: 100% variation strength
        alt_factor[z <= 2000] = 1.2   # Boundary layer: 120% variation (most turbulent)
        
        variation_factor *= alt_factor
        
        # Direction variation: ±60° for strong dispersion
        # Source: Stull (1988) - typical mesoscale variation is 20-50°, but turbulence can cause larger variations
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # ISBN: 978-9027727688
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        # Increased to ±60° to ensure particles disperse in all directions, not just eastward
        # This is critical to prevent clustering in one direction
        dir_variation_deg = 60.0 * variation_factor
        dir_variation_deg = np.clip(dir_variation_deg, -90.0, 90.0)  # Allow full 180° range for dispersion
        dir_variation_rad = np.radians(dir_variation_deg)
        
        # Speed variation: ±50% for strong dispersion
        # Source: Stull (1988) - typical mesoscale variation is ±20-40%, but turbulence increases this
        # Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
        # ISBN: 978-9027727688
        # https://link.springer.com/book/10.1007/978-94-009-3027-8
        # Increased to ±50% to ensure particles experience different wind speeds
        # This creates realistic dispersion patterns
        speed_variation = 0.5 * variation_factor
        speed_variation = np.clip(speed_variation, -0.6, 0.6)  # Clamp to realistic range
        
        # Apply particle-specific variation to wind speed and direction
        u_speed_varied = u_speed * (1.0 + speed_variation)
        u_dir_varied = u_dir + dir_variation_deg
        
        # Convert speed and direction to u, v components (vectorized)
        u_dir_rad = np.radians(u_dir_varied)
        u_wind = -u_speed_varied * np.sin(u_dir_rad)  # Eastward component
        v_wind = -u_speed_varied * np.cos(u_dir_rad)  # Northward component
        w_wind = np.zeros(count)  # Vertical wind (zero for now)
        
        return (u_wind, v_wind, w_wind)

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

