"""
Climatological Wind Profiles for Upper Atmosphere (Above 16 km)

Based on:
- CIRA-86 (COSPAR International Reference Atmosphere)
- MSIS (Mass Spectrometer and Incoherent Scatter) models
- U.S. Standard Atmosphere (1976)
- Jet stream climatology (NOAA, WMO)

Provides latitude and season-dependent wind profiles for altitudes above 16 km.
"""

import numpy as np
from datetime import datetime
from typing import Tuple


class ClimatologicalWindProfile:
    """
    Climatological wind profiles for upper atmosphere.
    Provides realistic wind speed and direction profiles based on latitude and season.
    """
    
    def __init__(self):
        """Initialize climatological wind profile model."""
        pass
    
    def get_season_factor(self, lat: float, date: datetime = None) -> float:
        """
        Get seasonal factor for wind strength.
        
        Args:
            lat: Latitude in degrees
            date: Date for seasonal calculation (defaults to current date)
        
        Returns:
            Seasonal factor (1.0 = average, >1.0 = stronger winds in winter)
        """
        if date is None:
            date = datetime.now()
        
        # Day of year (1-365)
        day_of_year = date.timetuple().tm_yday
        
        # Northern hemisphere: stronger winds in winter (Dec-Feb)
        # Southern hemisphere: stronger winds in their winter (Jun-Aug)
        if lat >= 0:  # Northern hemisphere
            # Winter peak around day 15 (mid-January)
            winter_day = 15
            # Calculate distance from winter peak
            days_from_winter = min(abs(day_of_year - winter_day),
                                  abs(day_of_year - (winter_day + 365)))
            # Seasonal factor: 1.3 in winter, 0.8 in summer
            seasonal_factor = 1.3 - 0.5 * np.cos(2 * np.pi * days_from_winter / 365.0)
        else:  # Southern hemisphere
            # Winter peak around day 200 (mid-July)
            winter_day = 200
            days_from_winter = min(abs(day_of_year - winter_day),
                                  abs(day_of_year - (winter_day - 365)))
            seasonal_factor = 1.3 - 0.5 * np.cos(2 * np.pi * days_from_winter / 365.0)
        
        return seasonal_factor
    
    def get_tropopause_height(self, lat: float, season_factor: float) -> float:
        """
        Get tropopause height based on latitude and season.
        
        Args:
            lat: Latitude in degrees
            season_factor: Seasonal factor from get_season_factor()
        
        Returns:
            Tropopause height in km
        """
        # Tropopause height varies with latitude and season
        # Reference: Holton (2004) Ch. 3, U.S. Standard Atmosphere (1976)
        
        abs_lat = abs(lat)
        
        # Base tropopause height (km)
        if abs_lat < 20:  # Tropics
            base_height = 16.0  # High tropopause in tropics
        elif abs_lat < 40:  # Subtropics
            base_height = 13.0
        elif abs_lat < 60:  # Mid-latitudes
            base_height = 11.0
        else:  # Polar
            base_height = 9.0  # Low tropopause in polar regions
        
        # Seasonal variation: lower in winter (stronger factor = lower tropopause)
        # Winter: lower by ~2 km, Summer: higher by ~1 km
        seasonal_adjustment = -2.0 + 3.0 * (2.0 - season_factor) / 1.0
        
        tropopause_height = base_height + seasonal_adjustment
        
        # Clamp to realistic range (8-17 km)
        return np.clip(tropopause_height, 8.0, 17.0)
    
    def get_jet_stream_profile(self, alt_km: float, lat: float, 
                               tropopause_height: float, season_factor: float) -> Tuple[float, float]:
        """
        Get jet stream wind speed and direction profile.
        
        Args:
            alt_km: Altitude in km
            lat: Latitude in degrees
            tropopause_height: Tropopause height in km
            season_factor: Seasonal factor
        
        Returns:
            (wind_speed_mps, wind_direction_rad)
        """
        abs_lat = abs(lat)
        
        # Jet stream characteristics by latitude
        # Reference: NOAA Jet Stream FAQ, WMO climatology
        
        if abs_lat < 20:  # Tropics
            # Weak, variable jet streams
            jet_peak_altitude = tropopause_height + 2.0  # ~18 km
            jet_peak_speed = 30.0 * season_factor  # Weak jets
            jet_width = 3.0  # km
            # Trade winds: easterly (from east)
            base_direction = np.pi / 2.0  # 90 degrees (east)
        
        elif abs_lat < 40:  # Subtropics
            # Subtropical jet: strong westerlies
            jet_peak_altitude = tropopause_height + 1.0  # ~14 km
            jet_peak_speed = 80.0 * season_factor
            jet_width = 4.0
            # Westerlies: from west
            base_direction = -np.pi / 2.0  # 270 degrees (west)
        
        elif abs_lat < 60:  # Mid-latitudes
            # Polar jet: strongest westerlies
            jet_peak_altitude = tropopause_height + 0.5  # ~11.5 km
            jet_peak_speed = 120.0 * season_factor  # Strongest jets
            jet_width = 5.0
            # Westerlies: from west
            base_direction = -np.pi / 2.0
        
        else:  # Polar (>60°)
            # Polar jet: variable, can be very strong
            jet_peak_altitude = tropopause_height + 0.5  # ~9.5 km
            jet_peak_speed = 100.0 * season_factor
            jet_width = 6.0
            # Westerlies: from west
            base_direction = -np.pi / 2.0
        
        # Calculate wind speed based on distance from jet peak
        # Gaussian-like profile centered at jet peak
        alt_diff = alt_km - jet_peak_altitude
        speed_factor = np.exp(-0.5 * (alt_diff / jet_width)**2)
        
        # Wind speed decreases above and below jet peak
        wind_speed = jet_peak_speed * speed_factor
        
        # Add some variability based on altitude
        # Winds decrease more slowly above jet than below
        if alt_km > jet_peak_altitude:
            # Above jet: gradual decrease
            alt_above_jet = alt_km - jet_peak_altitude
            decay_factor = np.exp(-alt_above_jet / 8.0)  # 8 km scale height
            wind_speed *= decay_factor
        else:
            # Below jet: faster decrease
            alt_below_jet = jet_peak_altitude - alt_km
            decay_factor = np.exp(-alt_below_jet / 3.0)  # 3 km scale height
            wind_speed *= decay_factor
        
        # Wind direction: mostly westerly, with some latitudinal variation
        wind_direction = base_direction
        
        # Add slight rotation with altitude (less than boundary layer)
        alt_rotation = (alt_km - tropopause_height) * 0.02  # 0.02 rad/km = ~1°/km
        wind_direction += alt_rotation
        
        return (wind_speed, wind_direction)
    
    def get_stratospheric_profile(self, alt_km: float, lat: float,
                                  tropopause_height: float, season_factor: float,
                                  wind_at_tropopause: float) -> Tuple[float, float]:
        """
        Get stratospheric wind profile (above tropopause).
        
        Args:
            alt_km: Altitude in km
            lat: Latitude in degrees
            tropopause_height: Tropopause height in km
            season_factor: Seasonal factor
            wind_at_tropopause: Wind speed at tropopause (m/s)
        
        Returns:
            (wind_speed_mps, wind_direction_rad)
        """
        # Stratospheric winds decrease with altitude due to temperature inversion
        # Reference: Holton (2004) Ch. 3, U.S. Standard Atmosphere (1976)
        
        alt_above_tropopause = alt_km - tropopause_height
        
        # Wind speed decrease in stratosphere
        # Typical decrease: ~1-2 m/s per km
        # Lower stratosphere (0-10 km above tropopause): gradual decrease
        # Upper stratosphere (10-30 km above tropopause): faster decrease
        
        if alt_above_tropopause <= 10.0:
            # Lower stratosphere: gradual decrease
            decrease_rate = 1.5  # m/s per km
            wind_speed = wind_at_tropopause - decrease_rate * alt_above_tropopause
            wind_speed = max(wind_speed, 20.0)  # Minimum 20 m/s
        else:
            # Upper stratosphere: faster decrease
            wind_at_10km_above = wind_at_tropopause - 1.5 * 10.0
            alt_above_10km = alt_above_tropopause - 10.0
            decrease_rate = 2.0  # m/s per km
            wind_speed = wind_at_10km_above - decrease_rate * alt_above_10km
            wind_speed = max(wind_speed, 10.0)  # Minimum 10 m/s
        
        # Apply latitude-dependent variation
        # Polar regions: stronger stratospheric winds (polar vortex)
        abs_lat = abs(lat)
        if abs_lat > 60:
            # Polar vortex: stronger winds, especially in winter
            polar_factor = 1.5 if season_factor > 1.1 else 1.2
            wind_speed *= polar_factor
        
        # Wind direction: mostly westerly, can reverse in polar winter
        if abs_lat > 60 and season_factor > 1.2:
            # Polar vortex: easterly winds in winter
            wind_direction = np.pi / 2.0  # Easterly
        else:
            # Westerly winds
            wind_direction = -np.pi / 2.0  # Westerly
        
        # Slight rotation with altitude
        alt_rotation = alt_above_tropopause * 0.01  # 0.01 rad/km
        wind_direction += alt_rotation
        
        return (wind_speed, wind_direction)
    
    def get_mesospheric_profile(self, alt_km: float, lat: float) -> Tuple[float, float]:
        """
        Get mesospheric wind profile (50-70 km).
        
        Args:
            alt_km: Altitude in km
            lat: Latitude in degrees
        
        Returns:
            (wind_speed_mps, wind_direction_rad)
        """
        # Mesospheric winds: typically 10-50 m/s, decreasing with altitude
        # Reference: U.S. Standard Atmosphere (1976), NASA atmospheric models
        
        # Base wind speed at 50 km
        base_speed = 30.0
        
        # Decrease with altitude: ~0.5-1 m/s per km
        alt_above_50km = alt_km - 50.0
        decrease_rate = 0.75  # m/s per km
        
        wind_speed = base_speed - decrease_rate * alt_above_50km
        wind_speed = max(wind_speed, 5.0)  # Minimum 5 m/s
        wind_speed = min(wind_speed, 50.0)  # Maximum 50 m/s
        
        # Wind direction: variable, mostly westerly
        # Add some latitudinal variation
        abs_lat = abs(lat)
        if abs_lat < 30:
            wind_direction = np.pi / 2.0  # Easterly in tropics
        else:
            wind_direction = -np.pi / 2.0  # Westerly at higher latitudes
        
        return (wind_speed, wind_direction)
    
    def get_wind_profile(self, alt_km: float, lat: float, lon: float = 0.0,
                        date: datetime = None, wind_at_16km: Tuple[float, float] = None) -> Tuple[float, float]:
        """
        Get complete climatological wind profile for altitude above 16 km.
        
        Args:
            alt_km: Altitude in km (should be >= 16 km)
            lat: Latitude in degrees
            lon: Longitude in degrees (not used currently, for future expansion)
            date: Date for seasonal calculation
            wind_at_16km: (speed_mps, direction_rad) at 16 km from real data (for blending)
        
        Returns:
            (wind_speed_mps, wind_direction_rad)
        """
        # Get seasonal factor
        season_factor = self.get_season_factor(lat, date)
        
        # Get tropopause height
        tropopause_height = self.get_tropopause_height(lat, season_factor)
        
        # Determine which atmospheric layer
        if alt_km <= tropopause_height + 5.0:
            # Near tropopause: use jet stream profile
            wind_speed, wind_direction = self.get_jet_stream_profile(
                alt_km, lat, tropopause_height, season_factor
            )
            
            # Blend with real data at 16 km if provided
            if wind_at_16km is not None and alt_km <= 20.0:
                real_speed, real_dir = wind_at_16km
                # Blend factor: 1.0 at 16 km (use real), 0.0 at 20 km (use climatology)
                blend_factor = (20.0 - alt_km) / 4.0  # Linear blend over 4 km
                blend_factor = np.clip(blend_factor, 0.0, 1.0)
                
                wind_speed = blend_factor * real_speed + (1.0 - blend_factor) * wind_speed
                
                # Blend direction (handle angle wrapping)
                dir_diff = real_dir - wind_direction
                dir_diff = np.where(dir_diff > np.pi, dir_diff - 2*np.pi, dir_diff)
                dir_diff = np.where(dir_diff < -np.pi, dir_diff + 2*np.pi, dir_diff)
                wind_direction = wind_direction + blend_factor * dir_diff
        
        elif alt_km <= 50.0:
            # Stratosphere: use stratospheric profile
            # Get wind at tropopause from jet stream profile
            trop_wind_speed, trop_wind_dir = self.get_jet_stream_profile(
                tropopause_height + 2.0, lat, tropopause_height, season_factor
            )
            
            wind_speed, wind_direction = self.get_stratospheric_profile(
                alt_km, lat, tropopause_height, season_factor,
                trop_wind_speed
            )
        
        else:
            # Mesosphere: use mesospheric profile
            wind_speed, wind_direction = self.get_mesospheric_profile(alt_km, lat)
        
        return (wind_speed, wind_direction)

