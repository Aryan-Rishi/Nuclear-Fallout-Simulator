# Vertical Wind Component (w) - Explanation

## Yes, Wind is a 3D Vector!

Wind is indeed a **3D vector** with three components:
- **u**: Eastward component (m/s)
- **v**: Northward component (m/s)
- **w**: Vertical/upward component (m/s)

## Current Implementation

### What We Have:

1. **Horizontal Wind (u, v)**: ✅ **From GFS data**
   - Directly from GFS GRIB2 files
   - UGRD (u-component) and VGRD (v-component)
   - Full 3D spatial and temporal coverage

2. **Vertical Wind (w)**: ⚠️ **Set to 0.0 m/s**
   - Location: `src/gfs_wind_data.py`, line 304
   - Code: `w_wind = np.zeros(len(lats))  # Vertical wind (not in GFS data, set to zero)`

3. **Vertical Turbulence**: ✅ **Simulated**
   - Location: `src/particles.py`, lines 361, 373
   - Creates updrafts and downdrafts
   - Added to vertical velocity: `w_total = -v_settling + w_wind + turbulence_w`

## Why Vertical Wind is Set to Zero

### 1. **GFS Data Limitation**
- GFS pressure level data **does not include vertical wind (w)**
- GFS provides only horizontal wind components (u, v) at standard pressure levels
- Vertical wind is a 3D model output, not typically included in pressure level datasets

### 2. **Typical Magnitudes**
- Vertical winds are typically **very small** at these altitudes:
  - **Free troposphere (2-10 km)**: 0.01-0.1 m/s (updrafts/downdrafts)
  - **Stratosphere (>10 km)**: < 0.01 m/s (very stable)
  - **Boundary layer (<2 km)**: 0.1-1 m/s (convection, thermals)
  - **Thunderstorms**: Can reach 10-50 m/s (but localized)

### 3. **Comparison to Horizontal Wind**
- Horizontal wind: **5-50 m/s** (typical)
- Vertical wind: **0.01-1 m/s** (typical)
- Ratio: Vertical wind is **10-1000× smaller** than horizontal wind

## What We're Using Instead

### Vertical Turbulence (Simulated)

Even though we set `w_wind = 0`, we **DO simulate vertical motion** through turbulence:

```python
# Vertical turbulence (from particles.py)
sigma_v[trop_mask] = base_turb * 0.4  # Moderate vertical mixing
turbulence_w = np.random.normal(0, sigma_v, len(active_indices))

# Total vertical velocity
w_total = -v_settling_effective + w_wind + turbulence_w
```

**Values:**
- Boundary layer (500m): σ_v = 2.8 m/s
- Free troposphere (5km): σ_v = 1.6 m/s
- Stratosphere (15km): σ_v = 0.45 m/s

This creates **updrafts and downdrafts** that:
- Keep particles suspended longer
- Create vertical mixing
- Affect particle deposition

## Could We Add Real Vertical Wind?

### Option 1: **GFS Model-Level Data**
- GFS **does** have vertical wind in model-level data (not pressure levels)
- Would require downloading different GFS products
- More complex data structure
- **Status**: Not currently implemented

### Option 2: **ERA5 or Other Reanalysis**
- Some reanalysis products include vertical wind
- Would require different data source
- **Status**: Not currently implemented

### Option 3: **Calculate from Horizontal Wind Divergence**
- Vertical wind can be estimated from horizontal wind convergence/divergence
- Requires: `w = -∫(∂u/∂x + ∂v/∂y) dz`
- More complex calculation
- **Status**: Not currently implemented

### Option 4: **Parameterized Vertical Motion**
- Estimate from weather patterns (convection, fronts, etc.)
- Based on horizontal wind patterns
- **Status**: Not currently implemented

## Current Approach: Vertical Turbulence

**What we're doing:**
- Using **vertical turbulence** to simulate vertical mixing
- Turbulence creates random updrafts/downdrafts
- Magnitude: 0.45-2.8 m/s (depending on altitude)
- This is **standard practice** in dispersion models

**Why this works:**
1. Vertical wind is typically small (< 0.1 m/s) except in localized areas
2. Turbulence dominates vertical mixing in most cases
3. Our turbulence values (0.45-2.8 m/s) are **larger** than typical vertical wind
4. This captures the **net effect** of vertical motion on particles

## Impact on Simulation

### What We're Capturing:
- ✅ Vertical mixing (through turbulence)
- ✅ Updrafts and downdrafts (through turbulence)
- ✅ Particle suspension (through turbulence)
- ✅ Altitude-dependent mixing (stronger near surface)

### What We're Missing:
- ⚠️ Large-scale vertical motion (weather systems, fronts)
- ⚠️ Convective updrafts (thunderstorms, thermals)
- ⚠️ Orographic lifting (mountain effects)
- ⚠️ Synoptic-scale vertical motion (high/low pressure systems)

**Note**: For most fallout scenarios, **turbulence dominates** vertical mixing, so this is a reasonable approximation.

## Summary

| Component | Source | Value | Status |
|-----------|--------|-------|--------|
| **u (eastward)** | GFS data | Real values | ✅ |
| **v (northward)** | GFS data | Real values | ✅ |
| **w (vertical)** | Hardcoded | 0.0 m/s | ⚠️ (not in GFS) |
| **Vertical turbulence** | Calculated | 0.45-2.8 m/s | ✅ (simulates vertical motion) |

**Conclusion:**
- Yes, wind is a 3D vector
- Yes, vertical wind exists in the atmosphere
- We're currently setting w = 0 because GFS doesn't provide it
- We're using vertical turbulence to simulate vertical motion
- This is a reasonable approximation for most scenarios
- Could be enhanced in the future with model-level data or parameterizations

