# Wind Data Implementation Guide

## Overview
The `WindModel` class fetches real-time weather data from Open-Meteo API and performs 4D interpolation (lat, lon, alt, time) to provide wind vectors for each particle.

## Core Implementation

### 1. Class Structure (`src/wind.py`)

```python
import numpy as np
import requests
import json
from src.config import AIR_DENSITY

class WindModel:
    def __init__(self):
        # Grid Configuration
        self.lat_steps = 10
        self.lon_steps = 10
        self.grid_lats = np.linspace(35, 75, self.lat_steps)  # Europe coverage
        self.grid_lons = np.linspace(-15, 45, self.lon_steps)
        
        # Pressure levels (hPa) and approximate altitudes (m)
        self.levels_mb = [1000, 850, 500, 250]
        self.levels_alt = np.array([100.0, 1500.0, 5500.0, 10400.0])
        
        # Data storage: [LatIdx, LonIdx, LevelIdx, TimeIdx]
        self.grid_u = None
        self.grid_v = None
        self.time_steps = None  # Unix timestamps
        
        self.fetch_data()
```

### 2. Data Fetching (`fetch_data` method)

**Key Points:**
- Fetches 15-minute resolution wind data for 2 days
- Uses chunking (50 points per request) to avoid URL length limits
- Converts wind speed/direction to u/v components
- Stores in 4D array: `[lat, lon, level, time]`

**API Variables:**
```python
variables = [
    "windspeed_1000hPa", "winddirection_1000hPa",
    "windspeed_850hPa", "winddirection_850hPa",
    "windspeed_500hPa", "winddirection_500hPa",
    "windspeed_250hPa", "winddirection_250hPa"
]
```

**Wind Component Conversion:**
```python
# For each level:
ws = np.array(min15[f"windspeed_{mb}hPa"]) / 3.6  # km/h to m/s
wd = np.array(min15[f"winddirection_{mb}hPa"])    # degrees

wd_rad = np.radians(wd)
u = -ws * np.sin(wd_rad)  # Eastward component
v = -ws * np.cos(wd_rad)  # Northward component
```

### 3. Interpolation (`get_wind_at` method)

**Function Signature:**
```python
def get_wind_at(self, lats, lons, alts, time_seconds):
    """
    Returns interpolated wind vectors (u, v, w) for arrays of particle positions.
    
    Args:
        lats, lons, alts: numpy arrays of particle positions
        time_seconds: simulation time in seconds
        
    Returns:
        tuple: (u, v, w) arrays in m/s (w is always 0 for now)
    """
```

**Step 1: Temporal Interpolation**
```python
t_max = self.time_steps[-1]
t_clamped = min(time_seconds, t_max)

t_idx_float = t_clamped / 900.0  # 900s = 15 minutes
t0 = int(np.floor(t_idx_float))
t1 = min(t0 + 1, len(self.time_steps) - 1)
alpha_t = t_idx_float - t0

# Interpolate Grid at t0 and t1
u_grid_t = (1 - alpha_t) * self.grid_u[:, :, :, t0] + alpha_t * self.grid_u[:, :, :, t1]
v_grid_t = (1 - alpha_t) * self.grid_v[:, :, :, t0] + alpha_t * self.grid_v[:, :, :, t1]
```

**Step 2: Spatial (Bilinear) Interpolation**
```python
# Calculate grid cell indices
lat_min, lat_max = self.grid_lats[0], self.grid_lats[-1]
lon_min, lon_max = self.grid_lons[0], self.grid_lons[-1]
dlat = self.grid_lats[1] - self.grid_lats[0]
dlon = self.grid_lons[1] - self.grid_lons[0]

lat_idx_float = (lats - lat_min) / dlat
lon_idx_float = (lons - lon_min) / dlon

# Clamp to grid bounds (prevents extrapolation crashes)
lat_idx_float = np.clip(lat_idx_float, 0, self.lat_steps - 1.0001)
lon_idx_float = np.clip(lon_idx_float, 0, self.lon_steps - 1.0001)

# Integer indices for 4 corners
i0 = np.floor(lat_idx_float).astype(int)
j0 = np.floor(lon_idx_float).astype(int)
i1 = i0 + 1
j1 = j0 + 1

# Bilinear weights
alpha_lat = lat_idx_float - i0
alpha_lon = lon_idx_float - j0

w00 = (1 - alpha_lat) * (1 - alpha_lon)
w01 = (1 - alpha_lat) * alpha_lon
w10 = alpha_lat * (1 - alpha_lon)
w11 = alpha_lat * alpha_lon

# Apply weights (vectorized for all levels)
u_levels = (
    w00[:, None] * u_grid_t[i0, j0, :] +
    w01[:, None] * u_grid_t[i0, j1, :] +
    w10[:, None] * u_grid_t[i1, j0, :] +
    w11[:, None] * u_grid_t[i1, j1, :]
)

v_levels = (
    w00[:, None] * v_grid_t[i0, j0, :] +
    w01[:, None] * v_grid_t[i0, j1, :] +
    w10[:, None] * v_grid_t[i1, j0, :] +
    w11[:, None] * v_grid_t[i1, j1, :]
)
```

**Step 3: Vertical (Linear) Interpolation**
```python
u_final = np.zeros(count)
v_final = np.zeros(count)

for k in range(len(self.levels_alt) - 1):
    z0 = self.levels_alt[k]
    z1 = self.levels_alt[k+1]
    
    mask = (alts >= z0) & (alts < z1)
    
    if np.any(mask):
        alpha_z = (alts[mask] - z0) / (z1 - z0)
        u_final[mask] = (1 - alpha_z) * u_levels[mask, k] + alpha_z * u_levels[mask, k+1]
        v_final[mask] = (1 - alpha_z) * v_levels[mask, k] + alpha_z * v_levels[mask, k+1]

# Handle out-of-bounds altitudes
below = alts < self.levels_alt[0]
u_final[below] = u_levels[below, 0]

above = alts >= self.levels_alt[-1]
u_final[above] = u_levels[above, -1]

return u_final, v_final, np.zeros(count)
```

## Integration with Particle Manager

In `src/particles.py`, the `update` method calls wind:
```python
def update(self, dt, wind_model, current_time=0):
    # Get wind vectors for active particles
    u_wind, v_wind, w_wind = wind_model.get_wind_at(
        self.lats[active_indices], 
        self.lons[active_indices], 
        self.alts[active_indices],
        current_time
    )
    
    # Use wind in horizontal velocity calculation
    u_total = self.vx[active_indices] + u_wind + u_turb
    v_total = self.vy[active_indices] + v_wind + v_turb
```

## Testing Without API

For testing/development without API access:
```python
# In __init__, add a fallback:
def __init__(self, use_api=True):
    if not use_api:
        print("Using zero wind (test mode)")
        self.grid_u = None
        return
    # ... rest of init
```

## Key Advantages
1. **No scipy dependency** - Manual bilinear interpolation
2. **Robust boundary handling** - Clamping prevents crashes
3. **Continental scale** - Full European coverage
4. **High temporal resolution** - 15-minute updates
5. **Realistic physics** - 4D interpolation captures wind shear

## Performance
- API fetch: ~10-15 seconds (one-time at simulation start)
- Interpolation: ~0.1ms per particle per timestep (vectorized)

