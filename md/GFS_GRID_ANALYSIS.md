# GFS Grid Coverage and Wind Variation Analysis

## Summary

**YES - GFS has different wind for each area of the world!** The grid covers a large region with 174,240 grid points, each with unique wind values.

---

## Grid Coverage

### **Spatial Extent:**
- **Latitude**: 35°N to 65°N (30° range)
- **Longitude**: 0° to 359.75° (almost full globe - 360°)
- **Total Coverage**: Europe, North Atlantic, parts of North America, Asia

### **Grid Resolution:**
- **Latitude spacing**: 0.25° (~27.8 km)
- **Longitude spacing**: 0.25° (~17.8 km at mid-latitudes)
- **Grid dimensions**: 121 rows × 1440 columns = **174,240 grid points**

### **Geographic Coverage:**
```
Latitude: 35°N ──────────────────────────────── 65°N
          │                                      │
          │  Covers:                             │
          │  - Southern Europe (Spain, Italy)    │
          │  - Central Europe (France, Germany)  │
          │  - Northern Europe (UK, Scandinavia) │
          │  - North Atlantic                    │
          │  - Parts of North America            │
          │  - Parts of Asia                     │
          │                                      │
Longitude: 0° ──────────────────────────────── 360°
          (Prime Meridian)              (Full circle)
```

---

## Wind Variation Across Grid

### **Wind Statistics (First Pressure Level):**

| Component | Min | Max | Mean | Std Dev |
|-----------|-----|-----|------|---------|
| **U (eastward)** | -29.87 m/s | 132.03 m/s | 35.91 m/s | 39.06 m/s |
| **V (northward)** | -58.55 m/s | 52.95 m/s | -0.32 m/s | 20.51 m/s |
| **Wind Speed** | 0.16 m/s | 132.13 m/s | 48.01 m/s | 30.52 m/s |

### **Key Findings:**

✅ **YES - Different wind for each grid cell!**
- Wind speed ranges from **0.16 m/s to 132.13 m/s**
- Standard deviation: **30.52 m/s** (high variation!)
- Each of the **174,240 grid points** has unique wind values

✅ **Wind varies significantly:**
- **U-component**: Varies by 161.9 m/s across grid
- **V-component**: Varies by 111.5 m/s across grid
- **Wind speed**: Varies by 131.97 m/s across grid

---

## The Problem: Sub-Grid Scale

### **What This Means:**

1. **Between Grid Cells**: ✅ **Different wind**
   - Grid cells are ~25 km apart
   - Each cell has unique wind value
   - Wind varies smoothly across large distances

2. **Within Same Grid Cell**: ⚠️ **Same wind**
   - Particles within same ~25 km × 25 km cell get **identical wind**
   - This is the problem preventing plume spreading!

### **Example:**

```
Grid Cell A (51.0°N, 0.0°E):  Wind = 10 m/s, 270°
Grid Cell B (51.25°N, 0.25°E): Wind = 12 m/s, 275°
Grid Cell C (51.5°N, 0.5°E):  Wind = 8 m/s, 265°

✓ Different wind for each cell (GOOD)

But:
Particle 1 at (51.1°N, 0.1°E): Gets interpolated wind
Particle 2 at (51.1°N, 0.1°E): Gets SAME interpolated wind
Particle 3 at (51.1°N, 0.1°E): Gets SAME interpolated wind

✗ All particles at same location get identical wind (PROBLEM)
```

---

## How Interpolation Works

### **Bilinear Interpolation:**

When a particle is at location (lat, lon), we:
1. Find the 4 surrounding grid points
2. Interpolate wind value based on distance
3. Return interpolated wind

**Problem**: Two particles at the **exact same location** get the **exact same interpolated wind**.

### **Current Behavior:**

```python
# Particle 1 at (51.5°N, 0.0°E, 5000m)
u1, v1, w1 = get_wind_at([51.5], [0.0], [5000], time=0)
# Result: u1 = 18.1005 m/s, v1 = 1.0759 m/s

# Particle 2 at (51.5°N, 0.0°E, 5000m) - SAME LOCATION
u2, v2, w2 = get_wind_at([51.5], [0.0], [5000], time=0)
# Result: u2 = 18.1005 m/s, v2 = 1.0759 m/s (IDENTICAL!)

# Standard deviation = 0.0000 m/s (no variation!)
```

---

## Solution: Add Sub-Grid Scale Variation

### **What We Need:**

Even particles at the same location should experience slightly different wind due to:
- Sub-grid scale turbulence (~1-10 km)
- Mesoscale eddies
- Local variations

### **Implementation:**

Add small random variation (1-5% of wind speed) to simulate sub-grid scale effects:

```python
# After interpolation, add sub-grid variation
subgrid_sigma = 0.02 * wind_speed  # 2% of wind speed
u_wind += np.random.normal(0, subgrid_sigma, len(lats))
v_wind += np.random.normal(0, subgrid_sigma, len(lats))
```

This simulates the sub-grid scale variations that GFS doesn't resolve.

---

## Summary

| Aspect | Status | Details |
|--------|--------|---------|
| **Grid Coverage** | ✅ Large | 35-65°N, 0-360°E (174,240 points) |
| **Grid Resolution** | ✅ Good | 0.25° (~25 km spacing) |
| **Wind Variation (Between Cells)** | ✅ High | 0.16-132 m/s, std=30.5 m/s |
| **Wind Variation (Within Cell)** | ❌ None | Same location = same wind |
| **Different Wind Per Area** | ✅ YES | Each grid cell has unique wind |

**Conclusion**: GFS provides excellent spatial wind variation **between** grid cells, but particles at the **same location** get identical wind. Adding sub-grid scale variation will fix the plume spreading issue.



