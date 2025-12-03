# Plume Spreading Analysis: What Might Be Missing

## Summary

**Vertical Wind**: ❌ **NOT in GFS files** (confirmed - only UGRD, VGRD, TMP, HGT are downloaded)

**Plume Spreading Issues**: Several potential missing factors identified below.

---

## 1. ✅ What We Have

### A. **Turbulence**
- ✅ Horizontal turbulence: 4.0 m/s base (troposphere)
- ✅ Cross-wind enhancement: 2.5× multiplier
- ✅ Wind speed scaling: `σ = base + 0.5 * wind_speed`
- ✅ Altitude-dependent: Stronger near surface

### B. **GFS Wind Data**
- ✅ Real wind u/v components from GFS
- ✅ Spatial interpolation (bilinear)
- ✅ Temporal interpolation
- ✅ Multiple pressure levels (full atmospheric column)

### C. **Wind Shear**
- ✅ Particles at different altitudes experience different wind
- ✅ GFS provides wind at multiple pressure levels

---

## 2. ⚠️ What Might Be Missing

### A. **Sub-Grid Scale Wind Variation**

**Issue**: GFS has 0.25° resolution (~25 km). Particles within the same grid cell get **identical wind**.

**Impact**: 
- Particles at same location see same wind → no spreading
- Real atmosphere has sub-grid variations (mesoscale, ~1-10 km)

**Current Status**: 
- GFS data: No sub-grid variation (all particles in same grid cell get same wind)
- Synthetic mode: Has spatial variation, but only when using synthetic wind

**Solution Needed**:
```python
# Add sub-grid scale variation to GFS wind
# Each particle should see slightly different wind even at same location
subgrid_variation = random_variation * (1 - correlation_factor)
u_wind += subgrid_variation_u
v_wind += subgrid_variation_v
```

### B. **Turbulence Correlation Time**

**Issue**: Current turbulence is **uncorrelated white noise** - new random value every time step.

**Impact**:
- Turbulence changes too rapidly
- Real turbulence has correlation time (~100-1000 seconds)
- Particles should experience "gusts" that persist

**Current Status**: 
```python
# Current: Uncorrelated (white noise)
turbulence_u = np.random.normal(0, sigma, len(particles))  # New every step
```

**Solution Needed**:
```python
# Add correlation time (autoregressive process)
turbulence_u[t] = alpha * turbulence_u[t-1] + (1-alpha) * new_random
# Where alpha depends on correlation time
```

### C. **Distance-Dependent Dispersion**

**Issue**: Plume should spread more with distance/time, but current dispersion is constant.

**Impact**:
- Near-field: Plume too narrow
- Far-field: Plume doesn't widen enough

**Current Status**: 
- Turbulence magnitude is constant (doesn't increase with distance)
- Real plumes: σ_width ∝ sqrt(time) or sqrt(distance)

**Solution Needed**:
```python
# Increase turbulence with travel distance/time
distance_factor = np.sqrt(travel_distance / 100000.0)  # Normalize to 100 km
sigma_effective = sigma_base * (1.0 + 0.5 * distance_factor)
```

### D. **Wind Direction Shear Effects**

**Issue**: Particles at different altitudes experience different wind directions (wind shear), but this might not be creating enough cross-wind spread.

**Impact**:
- Particles should spread horizontally due to altitude differences
- Current: Wind shear exists in GFS data, but particles might not be experiencing enough altitude variation

**Current Status**: 
- ✅ GFS provides wind at multiple altitudes
- ✅ Particles at different altitudes get different wind
- ⚠️ But: If particles all start at similar altitude, they don't experience much shear

**Solution Needed**:
- Ensure initial particle cloud has sufficient altitude spread
- Or: Add explicit wind shear dispersion term

### E. **Particle-Specific Wind Variation**

**Issue**: Even particles at the same location should experience slightly different wind due to:
- Turbulent eddies
- Sub-grid scale variations
- Random fluctuations

**Current Status**: 
- GFS data: All particles at same lat/lon/alt get **identical wind**
- Only turbulence adds variation (but might not be enough)

**Solution Needed**:
```python
# Add particle-specific wind variation
# Each particle gets unique wind even at same location
particle_wind_variation = np.random.normal(0, sigma_subgrid, len(particles))
u_wind += particle_wind_variation_u
v_wind += particle_wind_variation_v
```

### F. **Vertical Wind (w)**

**Issue**: Vertical wind is set to 0, but real vertical winds (0.01-1 m/s) can affect particle trajectories.

**Impact**:
- Missing updrafts/downdrafts from weather systems
- Particles might settle too quickly
- Less vertical mixing

**Current Status**: 
- ❌ Vertical wind = 0.0 m/s (hardcoded)
- ✅ Vertical turbulence simulates some vertical motion

**Solution Needed**:
- Could download VVEL or OMEGA from GFS (if available in model-level data)
- Or: Parameterize vertical wind from horizontal wind divergence

### G. **Time-Dependent Wind Changes**

**Issue**: Wind changes over time (weather systems move), but particles might not be experiencing enough temporal variation.

**Current Status**: 
- ✅ GFS provides hourly forecasts
- ✅ Temporal interpolation between hours
- ⚠️ But: Wind changes might be too smooth (linear interpolation)

**Solution Needed**:
- Add sub-hourly wind variations
- Or: Use shorter time steps for wind updates

---

## 3. 🔍 Diagnostic: Check Current Behavior

### Test 1: **Are particles at same location getting same wind?**

```python
# Test: Check if particles at same lat/lon/alt get different wind
lats = np.array([51.5, 51.5, 51.5])  # Same location
lons = np.array([0.0, 0.0, 0.0])     # Same location
alts = np.array([5000, 5000, 5000])  # Same altitude

u, v, w = wind_model.get_wind_at(lats, lons, alts, time_seconds=0)
# If u[0] == u[1] == u[2], then no variation!
```

### Test 2: **Is turbulence strong enough?**

```python
# Current turbulence at 5 km, 10 m/s wind:
sigma_along = 4.0 + 0.5 * 10 = 9.0 m/s
sigma_cross = 9.0 * 2.5 = 22.5 m/s

# Over 1 hour (3600 seconds, 60-second steps):
# Expected cross-wind spread: ~22.5 * sqrt(60) * 60 / 1000 = ~10.5 km
# Is this enough?
```

### Test 3: **Is wind shear creating spread?**

```python
# Check wind direction difference between altitudes
wind_1km = get_wind_at(lat, lon, 1000, time)
wind_5km = get_wind_at(lat, lon, 5000, time)
direction_diff = angle_between(wind_1km, wind_5km)
# If direction_diff is small, wind shear is weak
```

---

## 4. 🎯 Recommended Fixes (Priority Order)

### **Priority 1: Add Sub-Grid Scale Wind Variation**

**Why**: This is likely the biggest issue - particles at same location get identical wind from GFS.

**Implementation**:
```python
# In gfs_wind_data.py, after getting wind from GFS:
# Add sub-grid scale variation (1-5% of wind speed)
subgrid_sigma = 0.02 * wind_speed  # 2% variation
u_wind += np.random.normal(0, subgrid_sigma, len(lats))
v_wind += np.random.normal(0, subgrid_sigma, len(lats))
```

### **Priority 2: Add Turbulence Correlation Time**

**Why**: Uncorrelated turbulence changes too rapidly, doesn't create persistent "gusts".

**Implementation**:
```python
# Store previous turbulence values
# Use autoregressive process
correlation_time = 300.0  # 5 minutes
alpha = np.exp(-dt / correlation_time)
turbulence_u = alpha * prev_turbulence_u + (1-alpha) * new_turbulence_u
```

### **Priority 3: Increase Distance-Dependent Dispersion**

**Why**: Plume should spread more with distance.

**Implementation**:
```python
# Calculate travel distance for each particle
travel_distance = calculate_distance_from_origin(particles)
distance_factor = np.sqrt(travel_distance / 100000.0)  # Normalize to 100 km
sigma_effective = sigma_base * (1.0 + 0.3 * distance_factor)
```

### **Priority 4: Add Particle-Specific Wind Variation**

**Why**: Even at same location, particles should see different wind.

**Implementation**:
```python
# Add small random variation per particle
particle_variation = 0.01 * wind_speed  # 1% variation
u_wind += np.random.normal(0, particle_variation, len(particles))
v_wind += np.random.normal(0, particle_variation, len(particles))
```

---

## 5. 📊 Expected Impact

| Fix | Expected Improvement | Difficulty |
|-----|---------------------|------------|
| Sub-grid wind variation | **High** - Immediate spread | Easy |
| Turbulence correlation | Medium - More realistic | Medium |
| Distance-dependent dispersion | Medium - Better far-field | Easy |
| Particle-specific variation | Medium - More randomness | Easy |
| Vertical wind | Low - Minor effect | Hard |

---

## 6. 🔬 Quick Test

Run this to check current wind variation:

```python
# Test if particles at same location get different wind
from src.wind import WindModel

wind_model = WindModel(mode="realtime", use_real_data=True, 
                       origin_lat=51.5, origin_lon=0.0)

# Same location, same altitude
lats = np.array([51.5] * 10)
lons = np.array([0.0] * 10)
alts = np.array([5000.0] * 10)

u, v, w = wind_model.get_wind_at(lats, lons, alts, time_seconds=0)

# Check variation
print(f"U variation: {np.std(u):.4f} m/s")
print(f"V variation: {np.std(v):.4f} m/s")

# If both are ~0, then no variation = problem!
```

---

## Conclusion

**Most Likely Issue**: **Sub-grid scale wind variation** - particles at same location get identical wind from GFS, preventing natural spreading.

**Quick Fix**: Add small random variation (1-5% of wind speed) to each particle's wind, even at same location.

**Long-term**: Implement turbulence correlation time and distance-dependent dispersion for more realistic plume behavior.



