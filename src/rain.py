"""
Rain Model for Fallout Simulation

Provides rain intensity data from preset modes:
- Preset modes (light, moderate, heavy)
- Constant user-defined intensity
- None (no rain)
"""

import numpy as np


class RainModel:
    """
    Manages rain intensity data for the simulation.
    Supports constant rain modes: 5, 10, 20, 30, 50 mm/hr, or custom constant intensity.
    Rain is constant across the globe (same intensity everywhere from surface to cloud top).
    Rain forms within the cloud (between cloud base and cloud top) and falls below the cloud.
    """
    
    # Preset rain intensities (mm/hr)
    PRESET_5MM = 5.0    # 5 mm/hr
    PRESET_10MM = 10.0  # 10 mm/hr
    PRESET_20MM = 20.0  # 20 mm/hr
    PRESET_30MM = 30.0  # 30 mm/hr
    PRESET_50MM = 50.0  # 50 mm/hr
    
    # Cloud base heights (meters) - correlated with rain intensity
    # Sources (authoritative meteorological references):
    # - 5 mm/hr: Nimbostratus - bases typically 600-3,000m, commonly 1,500-2,000m
    #   Source: NWCG (National Wildfire Coordinating Group) - Nimbostratus bases: surface to 6,500 ft (0-2,000m)
    #   https://www.nwcg.gov/publications/pms425-1/9-clouds-and-precipitation
    #   UK Met Office - Nimbostratus bases: surface to 10,000 ft (0-3,000m)
    #   https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/research/library-and-archive/library/publications/weather--climate-guides/cloud_types_for_observers_rev_2014.pdf
    # - 10 mm/hr: Nimbostratus - bases typically 600-2,000m, commonly 1,000-1,500m
    #   Source: NWCG - Nimbostratus bases: 2,000-10,000 ft (600-3,000m)
    #   https://www.nwcg.gov/publications/pms425-1/9-clouds-and-precipitation
    #   UK Met Office - Nimbostratus bases: surface to 10,000 ft (0-3,000m)
    #   https://www.metoffice.gov.uk/binaries/content/assets/metofficegovuk/pdf/research/library-and-archive/library/publications/weather--climate-guides/cloud_types_for_observers_rev_2014.pdf
    # - 20 mm/hr: Cumulonimbus - bases typically 300-1,500m, commonly 500-1,000m
    #   Source: NOAA Weather Service - Cumulonimbus bases: 1,000-5,000 ft (300-1,500m)
    #   https://www.weather.gov/source/zhu/ZHU_Training_Page/clouds/cloud_development/clouds.htm
    #   NWCG - Cumulonimbus bases: 1,000-5,000 ft (300-1,500m)
    #   https://www.nwcg.gov/publications/pms425-1/9-clouds-and-precipitation
    # - 30 mm/hr: Cumulonimbus (intense thunderstorms) - bases typically 300-1,200m, commonly 500-800m
    #   Source: NOAA Weather Service - Cumulonimbus bases: 1,000-5,000 ft (300-1,500m), lower for intense storms
    #   https://www.weather.gov/source/zhu/ZHU_Training_Page/clouds/cloud_development/clouds.htm
    #   NWCG - Cumulonimbus bases: 1,000-5,000 ft (300-1,500m)
    #   https://www.nwcg.gov/publications/pms425-1/9-clouds-and-precipitation
    CLOUD_BASE_5MM = 1800.0   # 1.8 km - Nimbostratus (light to moderate rain)
    CLOUD_BASE_10MM = 1200.0  # 1.2 km - Nimbostratus (moderate rain)
    CLOUD_BASE_20MM = 800.0   # 0.8 km - Cumulonimbus (heavy rain)
    CLOUD_BASE_30MM = 600.0   # 0.6 km - Cumulonimbus (very heavy rain, thunderstorms)
    CLOUD_BASE_50MM = 400.0   # 0.4 km - Cumulonimbus (extreme rain, severe thunderstorms)
    
    # Cloud top heights (meters) - where rain formation occurs within the cloud
    # Sources:
    # - Nimbostratus: Tops typically 3,000-6,000m (10,000-20,000 ft)
    #   Source: UK Met Office - Nimbostratus can extend to middle levels (up to ~6,000m)
    #   https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/clouds/low-level-clouds/nimbostratus
    # - Cumulonimbus: Tops typically 8,000-15,000m (26,000-50,000 ft), can reach tropopause
    #   Source: NOAA Weather Service - Cumulonimbus tops can reach 60,000+ ft (18,000+ m)
    #   https://www.weather.gov/source/zhu/ZHU_Training_Page/clouds/cloud_development/clouds.htm
    #   Wikipedia - Cumulonimbus tops typically 8,000-15,000m, can exceed 20,000m
    #   https://en.wikipedia.org/wiki/Cumulonimbus_cloud
    CLOUD_TOP_5MM = 5000.0   # 5.0 km - Nimbostratus (light to moderate rain)
    CLOUD_TOP_10MM = 5000.0  # 5.0 km - Nimbostratus (moderate rain)
    CLOUD_TOP_20MM = 12000.0 # 12.0 km - Cumulonimbus (heavy rain)
    CLOUD_TOP_30MM = 15000.0 # 15.0 km - Cumulonimbus (very heavy rain, thunderstorms)
    CLOUD_TOP_50MM = 18000.0 # 18.0 km - Cumulonimbus (extreme rain, severe thunderstorms)
    
    # Default cloud base and top (used for "constant" mode with custom intensity)
    # Reference: Holton (2004) "An Introduction to Dynamic Meteorology", Ch. 7
    DEFAULT_CLOUD_BASE = 1500.0  # 1.5 km - typical for stratiform clouds
    DEFAULT_CLOUD_TOP = 5000.0   # 5.0 km - typical for stratiform clouds
    
    def __init__(self, mode="none", intensity_mmph=0.0, cloud_base_m=None, cloud_top_m=None):
        """
        Initialize RainModel.
        
        Args:
            mode: Rain mode - "none", "constant", "5mm", "10mm", "20mm", "30mm", "50mm"
            intensity_mmph: Rain intensity in mm/hr (used for "constant" mode)
            cloud_base_m: Cloud base height in meters (for altitude-dependent scavenging)
            cloud_top_m: Cloud top height in meters (for altitude-dependent scavenging)
        """
        self.mode = mode.lower()
        self.intensity_mmph = intensity_mmph
        self.cloud_base_m = cloud_base_m if cloud_base_m is not None else self.DEFAULT_CLOUD_BASE
        self.cloud_top_m = cloud_top_m if cloud_top_m is not None else self.DEFAULT_CLOUD_TOP
        
        # Set preset intensity and corresponding cloud base/top heights based on mode
        if self.mode == "5mm":
            self.intensity_mmph = self.PRESET_5MM
            self.cloud_base_m = self.CLOUD_BASE_5MM
            self.cloud_top_m = self.CLOUD_TOP_5MM
            self.mode = "constant"  # Treat as constant mode
        elif self.mode == "10mm":
            self.intensity_mmph = self.PRESET_10MM
            self.cloud_base_m = self.CLOUD_BASE_10MM
            self.cloud_top_m = self.CLOUD_TOP_10MM
            self.mode = "constant"
        elif self.mode == "20mm":
            self.intensity_mmph = self.PRESET_20MM
            self.cloud_base_m = self.CLOUD_BASE_20MM
            self.cloud_top_m = self.CLOUD_TOP_20MM
            self.mode = "constant"
        elif self.mode == "30mm":
            self.intensity_mmph = self.PRESET_30MM
            self.cloud_base_m = self.CLOUD_BASE_30MM
            self.cloud_top_m = self.CLOUD_TOP_30MM
            self.mode = "constant"
        elif self.mode == "50mm":
            self.intensity_mmph = self.PRESET_50MM
            self.cloud_base_m = self.CLOUD_BASE_50MM
            self.cloud_top_m = self.CLOUD_TOP_50MM
            self.mode = "constant"
        elif self.mode == "none":
            self.intensity_mmph = 0.0
        elif self.mode == "constant":
            # Use provided intensity_mmph value
            # If cloud_base_m or cloud_top_m not explicitly provided, use defaults
            if cloud_base_m is None:
                self.cloud_base_m = self.DEFAULT_CLOUD_BASE
            if cloud_top_m is None:
                self.cloud_top_m = self.DEFAULT_CLOUD_TOP
        elif self.mode in ["light", "moderate", "heavy"]:
            # Legacy modes - map to closest preset
            if self.mode == "light":
                self.intensity_mmph = self.PRESET_5MM
                self.cloud_base_m = self.CLOUD_BASE_5MM
                self.cloud_top_m = self.CLOUD_TOP_5MM
            elif self.mode == "moderate":
                self.intensity_mmph = self.PRESET_10MM
                self.cloud_base_m = self.CLOUD_BASE_10MM
                self.cloud_top_m = self.CLOUD_TOP_10MM
            elif self.mode == "heavy":
                self.intensity_mmph = self.PRESET_20MM
                self.cloud_base_m = self.CLOUD_BASE_20MM
                self.cloud_top_m = self.CLOUD_TOP_20MM
            self.mode = "constant"
            print(f"Warning: Legacy mode '{mode}' mapped to {self.intensity_mmph} mm/hr")
        elif self.mode == "realtime":
            # "realtime" mode no longer supported, fall back to none
            print("Warning: 'realtime' rain mode is no longer supported. Using 'none'.")
            self.mode = "none"
            self.intensity_mmph = 0.0
        
        print(f"Rain Model: mode={self.mode}, intensity={self.intensity_mmph:.2f} mm/hr (constant across globe)")
        if self.mode != "none":
            print(f"  Cloud base height: {self.cloud_base_m/1000:.2f} km")
            print(f"  Cloud top height: {self.cloud_top_m/1000:.2f} km")
            print(f"  Rain applies from surface to {self.cloud_top_m/1000:.2f} km (within cloud and below)")
    
    def get_rain_intensity(self, lats, lons, alts, time_seconds=0.0):
        """
        Get rain intensity at specified positions and time.
        
        Rain forms within the cloud (between cloud base and cloud top) and falls below the cloud.
        Therefore, rain is applied from the surface (0m) up to the cloud top.
        
        Args:
            lats: Array of latitudes
            lons: Array of longitudes
            alts: Array of altitudes (meters)
            time_seconds: Current simulation time in seconds (not used for preset modes)
        
        Returns:
            Array of rain intensities in mm/hr (same length as input arrays)
        """
        if self.mode == "none":
            return np.zeros(len(lats))
        
        # Use constant or preset intensity
        # Apply altitude filter: rain from surface (0m) up to cloud top
        # Rain forms within the cloud and falls below it, so it affects particles
        # from the ground all the way up to the cloud top
        rain_intensity = np.full(len(lats), self.intensity_mmph)
        rain_intensity[alts > self.cloud_top_m] = 0.0
        
        return rain_intensity

