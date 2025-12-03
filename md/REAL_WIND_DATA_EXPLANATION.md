# Real Wind Data Implementation - Detailed Explanation

## Overview

This document explicitly explains what wind data comes from real-world sources, what is calculated from that data, and what is assumed or hardcoded in the simulation.

---

## 🎉 RECENT IMPROVEMENT: Climatological Wind Model (Above 16 km)

*NEW*: Wind speeds above 16 km now use a *robust climatological model* instead of simple linear extrapolation.

### ✅ Improvements:

1. ✅ Latitude-Dependent Jet Streams
   - Different profiles for tropics, subtropics, mid-latitudes, and polar regions
   - Jet stream strength and altitude vary by latitude
   - Location: `src/climatological_wind.py`

2. ✅ Seasonal Corrections
   - Accounts for winter/summer variations
   - Stronger winds in winter (especially mid-latitudes)
   - Tropopause height varies seasonally

3. ✅ Tropopause-Aware
   - Calculates tropopause height based on latitude and season
   - Different profiles above/below tropopause
   - Realistic atmospheric structure

4. ✅ Smooth Blending
   - Blends real GFS data (0-16 km) with climatology (16-70 km)
   - Smooth transition at 16-20 km altitude

5. ✅ Based on Standard Models
   - CIRA-86 (COSPAR International Reference Atmosphere)
   - MSIS (Mass Spectrometer and Incoherent Scatter)
   - U.S. Standard Atmosphere (1976)

*Status*: ✅ FULLY IMPLEMENTED - More accurate than previous linear extrapolation method

---

## 1. REAL DATA (From Open-Meteo API / GFS Model)

### ✅ 100% Real Data - Directly from API

#### Data Source:
- API: Open-Meteo API (`https://api.open-meteo.com/v1/gfs`)
- Model: GFS (Global Forecast System) by NOAA
- Location: Grid of points around explosion origin (lat, lon)
  - Grid coverage: ±8° latitude/longitude (~1800 km radius)
  - Grid spacing: 2° (~220 km resolution)
  - Typical grid: 9×9 = 81 points
- Temporal Coverage: 2 days of hourly forecasts (48 time steps)

#### What is Fetched:

*9 Pressure Levels* (standard meteorological pressure levels):
- **1000 hPa** (~100 m altitude) - Near surface
- **850 hPa** (~1.5 km) - Boundary layer
- **700 hPa** (~3 km) - Lower troposphere
- **500 hPa** (~5.5 km) - Mid troposphere
- **300 hPa** (~9 km) - Upper troposphere
- **250 hPa** (~10.4 km) - Tropopause (varies 8-16 km, typical ~10-11 km)
- **200 hPa** (~11.8 km) - Lower stratosphere
- **150 hPa** (~13.6 km) - Mid stratosphere
- **100 hPa** (~16 km) - Upper stratosphere

*References for Pressure Levels*:
- Standard pressure levels defined by ICAO (International Civil Aviation Organization)
- Altitude conversions based on U.S. Standard Atmosphere, 1976 (NOAA/NASA/USAF)
- Reference: ISO 2533:1975 Standard Atmosphere

*Wind Variables at Each Level*:
- Wind Speed: In km/h (converted to m/s)
- Wind Direction: In degrees (meteorological convention: direction wind comes FROM)

*Temporal Resolution*:
- Hourly forecasts: 48 time steps (2 days)
- Time range: Current time + 48 hours forward

#### What This Means:
- ✅ Wind speed and direction at these 9 altitudes are *100% real data*
- ✅ Time evolution over 48 hours is *100% real forecast data*
- ✅ Data represents actual current/forecasted atmospheric conditions
- ✅ *Multi-point grid*: Fetches data from ~121 geographic points (11×11 grid)
- ✅ *Spatial interpolation*: Bilinear interpolation between grid points for any location
- ⚠️ LIMITATION: Only goes up to ~16 km (100 hPa) - above uses climatological model

---

## 2. CALCULATED FROM REAL DATA (Interpolation & Extrapolation)

### ✅ **Calculated from Real Data - No Assumptions**

#### **A. Temporal Interpolation**
- **What**: Wind values between hourly forecasts
- **Method**: Linear interpolation between consecutive time steps
- **Example**: If particle needs wind at 1.5 hours, interpolate between 1h and 2h data
- **Status**: ✅ **Pure calculation** - uses only real data points

#### **B. Altitude Interpolation (0-16 km)**
- **What**: Wind values between pressure levels
- **Method**: Linear interpolation between adjacent pressure levels
- **Example**: If particle at 4 km, interpolate between 700 hPa (3 km) and 500 hPa (5.5 km)
- **Status**: ✅ **Pure calculation** - uses only real data points

#### **C. Wind Shear Calculation (for extrapolation)**
- **What**: Rate of change of wind with altitude
- **Method**: Linear regression through top 3 pressure levels (200, 150, 100 hPa)
- **Calculates**:
  - **Speed shear**: Change in wind speed per km altitude (m/s per km)
  - **Direction shear**: Change in wind direction per km altitude (radians per km)
- **Formula**: `shear = Σ((z - z_mean) × (wind - wind_mean)) / Σ((z - z_mean)²)`
- **Status**: ✅ **Calculated from real data** - uses actual wind profile trend

---

## 3. EXTRAPOLATED (Above 16 km) - Climatological Model

### ✅ **Climatological Model Based on CIRA/MSIS/U.S. Standard Atmosphere**

#### **A. Climatological Wind Profile Model (NEW - IMPLEMENTED)**
- **Method**: Uses climatological atmospheric models (CIRA-86, MSIS, U.S. Standard Atmosphere)
- **Location**: `src/climatological_wind.py`, `ClimatologicalWindProfile` class
- **Features**:
  - ✅ **Latitude-dependent jet streams**: Different profiles for tropics, subtropics, mid-latitudes, polar
  - ✅ **Seasonal corrections**: Accounts for winter/summer variations
  - ✅ **Tropopause-aware**: Calculates tropopause height based on latitude and season
  - ✅ **Atmospheric structure**: Accounts for jet streams, stratosphere, mesosphere
  - ✅ **Blending**: Smoothly blends with real data at 16 km

#### **B. Altitude Range: 16-20 km (Blending Zone)**
- **Method**: 
  - Blends real data (from GFS) with climatological model
  - Linear blend: 100% real at 16 km → 100% climatology at 20 km
- **Status**: ✅ **Blended** - Combines real data with climatology

#### **C. Altitude Range: 20-50 km (Climatological Model)**
- **Method**: 
  - **Jet Stream Profile** (near tropopause): Gaussian-like profile centered at jet peak
    - Latitude-dependent: Stronger jets at mid-latitudes (30-60°)
    - Seasonal variation: Stronger in winter
    - Peak speeds: 30-120 m/s depending on latitude
  - **Stratospheric Profile** (above tropopause): Gradual decrease
    - Lower stratosphere (0-10 km above tropopause): ~1.5 m/s per km decrease
    - Upper stratosphere (10-30 km above tropopause): ~2.0 m/s per km decrease
    - Polar vortex: Enhanced winds in polar regions, especially winter
- **Real-World Values**: 
  - Jet streams: Peak 50-150 m/s at 10-15 km (mid-latitudes)
  - Stratosphere: Winds decrease above tropopause due to temperature inversion
- **References**: 
  - CIRA-86 (COSPAR International Reference Atmosphere)
  - MSIS (Mass Spectrometer and Incoherent Scatter) models
  - Holton, J.R. (2004) "An Introduction to Dynamic Meteorology", Ch. 3
  - NOAA Jet Stream FAQ, WMO climatology
- **Status**: ✅ **Climatological Model** - Based on long-term atmospheric averages

#### **D. Altitude Range: 50-70 km (Mesosphere)**
- **Method**: 
  - Mesospheric profile: Base 30 m/s at 50 km, decreasing ~0.75 m/s per km
  - Latitude-dependent: Easterly in tropics, westerly at higher latitudes
- **Real-World Values**: 
  - Mesosphere winds: 10-50 m/s, decreasing with altitude
- **References**: 
  - U.S. Standard Atmosphere (1976) - NOAA/NASA/USAF
  - NASA atmospheric models for mesosphere
- **Status**: ✅ **Climatological Model** - Based on standard atmosphere models

#### **Summary for Extrapolation:**
- ✅ **16-20 km**: **Blended** - Real data + climatology
- ✅ **20-50 km**: **Climatological model** - Latitude/season-dependent profiles
- ✅ **50-70 km**: **Climatological model** - Standard atmosphere mesosphere profile
- ✅ **Improvements**: Latitude dependence, seasonal corrections, tropopause-aware

---

## 4. SPATIAL INTERPOLATION & VARIATION

### ✅ **Multi-Point Grid Data + Reduced Simulated Variation**

**NEW**: Wind data is now fetched from a **grid of ~121 points** (11×11 grid, ±10° coverage, 2° spacing).

- ✅ **Real grid data**: Fetches wind from multiple geographic points
- ✅ **Bilinear interpolation**: Interpolates between grid points for any particle location
- ⚠️ **Reduced simulated variation**: When grid data is available, simulated spatial variation is reduced by 50%

#### **A. Latitude-Dependent Variation**
- **What**: Wind patterns change with latitude
- **Method**: 
  - Westerlies at mid-latitudes (30-60°): Strong west-to-east winds (10-20 m/s typical)
  - Trade winds at tropics (0-30°): East-to-west winds (5-10 m/s typical)
  - Uses trigonometric functions: `sin(2×lat) × cos(lat)` based on geostrophic wind theory
- **Variation**: ±60° direction change based on latitude difference from origin
- **Real-World Values**:
  - Westerlies: 10-20 m/s typical at mid-latitudes, direction ~270° (west-to-east)
  - Trade winds: 5-10 m/s typical in tropics, direction ~90° (east-to-west)
  - Typical latitudinal wind direction change: 60-90° between tropics and mid-latitudes
- **References**:
  - Holton, J.R. (2004) "An Introduction to Dynamic Meteorology", Ch. 10 - Atmospheric Circulation
  - Wallace, J.M. & Hobbs, P.V. (2006) "Atmospheric Science: An Introductory Survey", Ch. 7 - Global Circulation
- **Status**: ⚠️ **Simulated** - Based on known atmospheric circulation patterns, not real data

#### **B. Longitude-Dependent Variation**
- **What**: Mesoscale weather patterns
- **Method**: Sinusoidal patterns with ~8° longitude wavelength (~890 km)
- **Variation**: ±40° direction change
- **Real-World Values**:
  - Typical mesoscale wind direction variation: 20-50° over 50-200 km scales
  - Spatial scales: synoptic (~1000 km), mesoscale (~10-100 km), microscale (<10 km)
- **References**:
  - Stull, R.B. (1988) "An Introduction to Boundary Layer Meteorology", Ch. 9 - Mesoscale Circulations
- **Status**: ⚠️ **Simulated** - Represents weather systems, not from real data

#### **C. Distance-Dependent Variation**
- **What**: Wind changes with distance from origin
- **Method**: Sinusoidal pattern with ~150 km wavelength (mesoscale)
- **Variation**: Combined with lat/lon patterns
- **Real-World Values**:
  - Typical mesoscale spatial correlation: 50-200 km scales
  - ~150 km wavelength represents typical mesoscale weather system size
- **References**:
  - Stull, R.B. (1988) "An Introduction to Boundary Layer Meteorology", Ch. 9
- **Status**: ⚠️ **Simulated** - Represents mesoscale patterns, not from real data

#### **D. Wind Speed Variation**
- **What**: Speed changes with position
- **Method**: ±30% variation based on lat/lon/distance patterns
- **Real-World Values**:
  - Typical mesoscale wind speed variation: ±20-40% over 50-200 km scales
- **References**:
  - Stull, R.B. (1988) "An Introduction to Boundary Layer Meteorology", Ch. 9
  - Pasquill, F. (1974) "Atmospheric Diffusion: The Dispersion of Windborne Material"
- **Status**: ⚠️ **Simulated** - Not from real data

#### **Summary for Spatial Variation:**
- ✅ **Grid data**: Fetches real wind data from ~121 geographic points (11×11 grid)
- ✅ **Bilinear interpolation**: Real spatial interpolation between grid points
- ⚠️ **Reduced simulated variation**: When grid data available, simulated variation reduced by 50%
- ✅ **Based on physics** - Simulated variation uses known atmospheric circulation patterns
- 📚 **References**: Values derived from atmospheric science literature (Holton, Wallace & Hobbs, Stull, Pasquill)
- ⚠️ **Note**: Simulated variation still applied for mesoscale patterns and particles outside grid coverage

---

## 5. HARDCODED / ASSUMED VALUES

### ❌ **Hardcoded Constants**

#### **A. Pressure Level Altitudes**
```python
pressure_altitudes = [100, 1500, 3000, 5500, 9000, 10400, 11800, 13600, 16000]  # meters
```
- **Status**: ⚠️ **Standard meteorological values** - Approximate altitudes for pressure levels
- **Note**: Actual altitudes vary with weather, but these are standard approximations

#### **B. Extrapolation Limits**
- **16-30 km**: Cap at 250 m/s
- **30-50 km**: Decrease rate 1.5 m/s per km, minimum 30 m/s
- **50-70 km**: Decrease rate 0.5 m/s per km, minimum 10 m/s
- **Status**: ⚠️ **Assumed** - Based on known atmospheric physics, not from data

#### **C. Spatial Variation Parameters**
- Westerlies strength: `sin(2×lat) × cos(lat)` formula
- Trade winds: `-0.5 × cos(2×lat)` formula
- Mesoscale wavelengths: 3° lat, 8° lon, 150 km distance
- Variation magnitudes: ±60° lat, ±40° mesoscale, ±30% speed
- **Status**: ⚠️ **Hardcoded** - Based on atmospheric science, not from real data

#### **D. Vertical Wind Component**
- **Value**: Always 0 m/s
- **Status**: ⚠️ **Assumed** - Vertical winds are typically small and not included in GFS data for these levels

---

## 6. DATA FLOW SUMMARY

### **Step-by-Step Process:**

1. **Fetch Real Data** (API call)
   - ✅ Real: Wind speed/direction at 9 pressure levels, 48 time steps, 1 location

2. **Temporal Interpolation** (for any time)
   - ✅ Calculated: Linear interpolation between hourly forecasts

3. **Altitude Interpolation** (0-16 km)
   - ✅ Calculated: Linear interpolation between pressure levels

4. **Calculate Wind Shear** (from top 3 levels)
   - ✅ Calculated: Speed and direction shear rates from real data

5. **Extrapolate Above 16 km** (16-70 km)
   - ⚠️ Extrapolated: Uses calculated shear + assumed limits

6. **Add Spatial Variation** (for different lat/lon)
   - ⚠️ Simulated: Latitude/longitude/distance patterns (not from real data)

7. **Return Wind Vectors** (u, v, w)
   - Combined result of all above steps

---

## 7. ACCURACY ASSESSMENT

### **High Accuracy (Real Data):**
- ✅ Wind at origin location, 0-16 km altitude, current to +48 hours
- ✅ Temporal interpolation (uses real data points)
- ✅ Altitude interpolation within data range (uses real data points)

### **Moderate Accuracy (Calculated/Extrapolated):**
- ⚠️ Wind above 16 km (extrapolated using calculated shear)
- ⚠️ Wind at origin location beyond 48 hours (uses last data point)

### **Lower Accuracy (Simulated):**
- ⚠️ Wind at different geographic locations (spatial variation is simulated)
- ⚠️ Wind above 30 km (assumed decrease pattern)

---

## 8. LIMITATIONS & FUTURE IMPROVEMENTS

### **Current Limitations:**

1. **Single Point Data**: Only fetches wind for explosion origin
   - **Impact**: Spatial variation is simulated, not real
   - **Solution**: Fetch grid of points (multiple lat/lon locations)

2. **Altitude Limit**: Real data only to ~16 km
   - **Impact**: Above 16 km is extrapolated/assumed
   - **Solution**: Use higher-altitude data sources or better extrapolation models

3. **Time Limit**: Only 48 hours of forecast
   - **Impact**: Beyond 48 hours uses last data point
   - **Solution**: Fetch longer forecast or use historical data

4. **No Vertical Wind**: Always zero
   - **Impact**: Missing updrafts/downdrafts
   - **Solution**: Add vertical wind component if available

### **What Would Make It More Realistic:**

1. **Grid-Based Data**: Fetch wind at multiple lat/lon points
2. **Higher Altitude Data**: Use data sources that go above 16 km
3. **Longer Forecasts**: Extend beyond 48 hours
4. **Vertical Wind**: Include vertical wind component
5. **Real Spatial Patterns**: Use actual weather model grids instead of simulated patterns

---

## 9. SUMMARY TABLE

| Component | Source | Status | Accuracy |
|-----------|--------|--------|----------|
| **Wind at origin, 0-16 km, 0-48h** | GFS API | ✅ Real | High |
| **Temporal interpolation** | Calculated | ✅ From real data | High |
| **Altitude interpolation (0-16 km)** | Calculated | ✅ From real data | High |
| **Wind shear calculation** | Calculated | ✅ From real data | High |
| **Extrapolation (16-30 km)** | Extrapolated | ⚠️ Uses calculated shear | Moderate |
| **Extrapolation (30-50 km)** | Extrapolated | ⚠️ Assumed pattern | Moderate |
| **Extrapolation (50-70 km)** | Assumed | ❌ Not from data | Lower |
| **Spatial variation (lat/lon)** | Simulated | ❌ Not from data | Lower |
| **Pressure level altitudes** | Standard values | ⚠️ Hardcoded | Moderate |
| **Vertical wind** | Assumed | ❌ Always zero | Lower |

---

## 10. CODE LOCATIONS

- **Real Data Fetching**: `src/real_wind_data.py`, lines 68-154
- **Temporal Interpolation**: `src/real_wind_data.py`, lines 180-213
- **Altitude Interpolation**: `src/real_wind_data.py`, lines 286-300
- **Wind Shear Calculation**: `src/real_wind_data.py`, lines 223-277
- **Extrapolation Above 16 km**: `src/real_wind_data.py`, lines 301-331
- **Spatial Variation**: `src/real_wind_data.py`, lines 333-383

---

## Conclusion

The wind model uses **real GFS forecast data** for the explosion origin location at 9 pressure levels (0-16 km) for 48 hours. Temporal and altitude interpolation within this range uses only real data. Above 16 km, wind is extrapolated using calculated shear rates from the real data, with assumed physical limits. Spatial variation (different lat/lon locations) is simulated based on atmospheric circulation patterns, not from real data, because only one geographic point is fetched.

**Key Point**: The wind at the explosion origin location, within the data range (0-16 km, 0-48 hours), is **100% real forecast data**. Everything else is calculated, extrapolated, or simulated.

