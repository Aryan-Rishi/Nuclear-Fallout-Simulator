# Wind Modifications Analysis: What We Control vs. GFS Data

## Summary

This document identifies **all wind-related values that are determined/influenced by our code** rather than coming directly from GFS data.

---

## ✅ PURE GFS DATA (No Modifications)

### 1. **Wind Components (u, v) at Pressure Levels**
- **Source**: Directly from GFS GRIB2 files
- **Location**: `src/gfs_wind_data.py`
- **Data**: UGRD (u-component) and VGRD (v-component) at standard pressure levels
- **Status**: ✅ **100% from GFS data** - No modifications

### 2. **Spatial Interpolation (Within GFS Grid)**
- **Method**: Bilinear interpolation between grid points
- **Location**: `src/gfs_wind_data.py`, `_interpolate_2d_bilinear()`
- **Status**: ✅ **Standard interpolation** - No value modifications, just spatial interpolation

### 3. **Temporal Interpolation (Between Forecast Hours)**
- **Method**: Linear interpolation between forecast hours
- **Location**: `src/gfs_wind_data.py`, `get_wind_at()`
- **Status**: ✅ **Standard interpolation** - No value modifications, just temporal interpolation

---

## ⚠️ OUR MODIFICATIONS (Not from GFS Data)

### 1. **Altitude Interpolation/Extrapolation**

#### A. **Within Data Range (Between Pressure Levels)**
- **Method**: Linear interpolation between adjacent pressure levels
- **Location**: `src/gfs_wind_data.py`, lines 398-426
- **Status**: ⚠️ **Our calculation** - GFS provides discrete pressure levels, we interpolate between them
- **Justification**: Standard meteorological practice - GFS data is at discrete levels, interpolation is necessary

#### B. **Below Lowest Pressure Level**
- **Method**: Linear extrapolation downward using lowest two levels
- **Location**: `src/gfs_wind_data.py`, lines 314-342
- **Status**: ⚠️ **Our extrapolation** - GFS doesn't provide data below ~100 m
- **Formula**: `u = u0 + alpha * (u1 - u0)` where `alpha = (alt - alt0) / (alt1 - alt0)`
- **Justification**: Extends GFS trend downward for surface/near-surface particles

#### C. **Above Highest Pressure Level (Above ~16 km)**
- **Method**: Two approaches:
  1. **Linear extrapolation** (if climatological model not available)
  2. **Climatological wind profile** (preferred method)
- **Location**: 
  - Extrapolation: `src/gfs_wind_data.py`, lines 343-371
  - Climatology: `src/climatological_wind.py`
- **Status**: ⚠️ **Our calculation** - GFS data typically ends at ~16 km, we extend upward
- **Justification**: 
  - Climatological model based on CIRA-86, MSIS, U.S. Standard Atmosphere
  - Accounts for latitude, season, tropopause height
  - More accurate than simple linear extrapolation

### 2. **Vertical Wind Component (w)**

- **Value**: Always `0.0 m/s`
- **Location**: `src/gfs_wind_data.py`, line 304
- **Status**: ⚠️ **Hardcoded** - GFS doesn't provide vertical wind at these pressure levels
- **Justification**: Vertical winds are typically small (< 0.1 m/s) at these altitudes and not included in standard GFS pressure level data

### 3. **Turbulence (Added to Wind)**

Turbulence is **NOT from GFS data** - it's calculated by our code based on wind speed.

#### A. **Turbulence Magnitude Calculation**
- **Location**: `src/particles.py`, lines 325-361
- **Formula**: 
  - `σ_along = base_turb + TURBULENCE_WIND_SCALING * wind_speed`
  - `σ_cross = σ_along * CROSS_WIND_ENHANCEMENT`
  - `σ_v = base_turb * 0.4` (troposphere) or `* 0.3` (stratosphere)
- **Parameters** (from `src/config.py`):
  - `TURBULENCE_BASE_TROPOSPHERE = 4.0 m/s`
  - `TURBULENCE_BASE_STRATOSPHERE = 1.5 m/s`
  - `TURBULENCE_WIND_SCALING = 0.5`
  - `CROSS_WIND_ENHANCEMENT = 2.5`
- **Status**: ⚠️ **Our calculation** - Based on Pasquill-Gifford stability classes, not from GFS
- **Justification**: 
  - Turbulence is sub-grid scale - GFS doesn't resolve it
  - Standard approach in dispersion models (HYSPLIT, CALPUFF)
  - Scales with wind speed from GFS data

#### B. **Turbulence Application**
- **Location**: `src/particles.py`, lines 370-381
- **Method**: 
  1. Generate random turbulence in along-wind and cross-wind directions
  2. Rotate to u/v components based on wind direction
  3. Add to GFS wind: `u_total = u_gfs + turbulence_u`
- **Status**: ⚠️ **Our calculation** - Turbulent fluctuations added to mean wind

### 4. **Wind Speed Calculation (for Turbulence)**

- **Location**: `src/particles.py`, line 330
- **Formula**: `wind_speed = sqrt(u_wind^2 + v_wind^2)`
- **Status**: ⚠️ **Our calculation** - Derived from GFS u/v components
- **Note**: This is used to scale turbulence, not modify wind itself

### 5. **Wind Direction Calculation (for Turbulence)**

- **Location**: `src/particles.py`, lines 363-368
- **Formula**: `wind_dir = arctan2(-u_wind, -v_wind)`
- **Status**: ⚠️ **Our calculation** - Derived from GFS u/v components
- **Note**: Used to decompose turbulence into along-wind and cross-wind components

### 6. **Mixing Reduction Factor (Affects Settling, Not Wind)**

- **Location**: `src/particles.py`, lines 476-510
- **Formula**: Reduces effective settling velocity based on horizontal wind speed
- **Status**: ⚠️ **Our calculation** - Not a wind modification, but uses wind speed
- **Note**: This affects particle settling, not wind advection

---

## 📊 Summary Table

| Component | Source | Modification Type | Location |
|-----------|--------|-------------------|----------|
| **u, v at pressure levels** | ✅ GFS | None | `gfs_wind_data.py` |
| **Spatial interpolation** | ✅ GFS | Standard bilinear | `gfs_wind_data.py` |
| **Temporal interpolation** | ✅ GFS | Standard linear | `gfs_wind_data.py` |
| **Altitude interpolation** | ⚠️ Calculated | Linear between levels | `gfs_wind_data.py` |
| **Extrapolation below data** | ⚠️ Calculated | Linear downward | `gfs_wind_data.py` |
| **Extrapolation above 16 km** | ⚠️ Calculated | Climatological model | `climatological_wind.py` |
| **Vertical wind (w)** | ⚠️ Hardcoded | Always 0.0 m/s | `gfs_wind_data.py` |
| **Turbulence magnitude** | ⚠️ Calculated | Based on wind speed | `particles.py` |
| **Turbulence application** | ⚠️ Calculated | Random fluctuations | `particles.py` |
| **Wind speed (derived)** | ⚠️ Calculated | From u/v components | `particles.py` |
| **Wind direction (derived)** | ⚠️ Calculated | From u/v components | `particles.py` |

---

## 🎯 Key Points

### ✅ **What GFS Provides:**
- Wind u/v components at discrete pressure levels
- Spatial grid coverage (lat/lon)
- Temporal forecast data (hourly)

### ⚠️ **What We Add/Modify:**
1. **Interpolation**: Between pressure levels (altitude) and forecast hours (time)
2. **Extrapolation**: Above 16 km (climatological model) and below lowest level
3. **Vertical wind**: Set to zero (not in GFS pressure level data)
4. **Turbulence**: Calculated based on wind speed (sub-grid scale)
5. **Derived quantities**: Wind speed and direction from u/v components

### 📝 **Justification:**
- **Interpolation/Extrapolation**: Standard practice - GFS provides discrete data points, we need continuous fields
- **Vertical wind**: Not available in GFS pressure level data, typically small anyway
- **Turbulence**: Sub-grid scale phenomenon - GFS doesn't resolve it, standard approach in dispersion models
- **Climatological model**: Based on established atmospheric models (CIRA-86, MSIS, U.S. Standard Atmosphere)

---

## 🔍 Verification

To verify what's from GFS vs. our modifications:

1. **Check GFS data directly**: Look at raw GRIB2 files - these contain only u/v at pressure levels
2. **Check interpolation**: All values between pressure levels are our calculations
3. **Check turbulence**: All turbulence values are calculated in `particles.py`, not from GFS
4. **Check climatology**: Above 16 km uses `climatological_wind.py`, not GFS data

---

## Conclusion

**GFS provides**: Wind u/v components at discrete pressure levels, spatial grid, temporal forecasts

**We add**: 
- Interpolation/extrapolation (necessary to get continuous fields)
- Vertical wind = 0 (not in GFS data)
- Turbulence (sub-grid scale, standard in dispersion models)
- Climatological model above 16 km (more accurate than extrapolation)

**All modifications are justified** by:
- Standard meteorological practice (interpolation)
- Physical constraints (vertical wind small)
- Established dispersion modeling approaches (turbulence)
- Published atmospheric models (climatology)

