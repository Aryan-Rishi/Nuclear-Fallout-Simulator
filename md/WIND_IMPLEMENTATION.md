# Wind Model Implementation

Technical documentation for the atmospheric wind transport system.

---

## Data Source

**NOAA Global Forecast System (GFS)** — 0.25° resolution GRIB2 files

| Parameter           | Variable | Description                       |
| ------------------- | -------- | --------------------------------- |
| U-wind              | `UGRD`   | Zonal velocity (m/s, +East)       |
| V-wind              | `VGRD`   | Meridional velocity (m/s, +North) |
| Geopotential Height | `HGT`    | Altitude of pressure levels (m)   |

**Vertical coverage:** 22 isobaric levels from 1000 hPa (surface) to 1 hPa (~48 km)

**Temporal coverage:** Hourly forecasts (f000–f024)

---

## 4D Interpolation

Wind vectors are interpolated across four dimensions using `scipy.interpolate.RegularGridInterpolator`.

### Spatial Interpolation (3D)

For a particle at position (lat, lon, alt):

1. **Altitude → Pressure conversion:**

   ```
   p = interp(alt, geopotential_heights, pressure_levels)
   ```

2. **Trilinear interpolation** on (pressure, lat, lon) grid:
   ```
   u = interp_u(p, lat, lon)
   v = interp_v(p, lat, lon)
   ```

### Temporal Interpolation

Linear blend between adjacent forecast hours:

```
α = (t - t₀) / (t₁ - t₀)
u(t) = (1 - α) · u(t₀) + α · u(t₁)
v(t) = (1 - α) · v(t₀) + α · v(t₁)
```

---

## Position Update

Particle positions updated via first-order Euler integration:

```
Δlat = (v_total · dt) / 111320
Δlon = (u_total · dt) / (111320 · cos(lat))
```

Where:

- `u_total = u_wind + u_blast + u_turbulence`
- `v_total = v_wind + v_blast + v_turbulence`
- 111320 m ≈ 1° latitude

---

## Turbulent Diffusion

Modeled via Langevin equation (random walk):

```
dx = u·dt + √(2K·dt) · ξ
```

Where ξ ~ N(0,1) and K is eddy diffusivity.

| Layer          | Altitude | Kₕ (m²/s) | σ (m/s) |
| -------------- | -------- | --------- | ------- |
| Boundary Layer | 0–2 km   | 10,000    | ~18     |
| Troposphere    | 2–10 km  | 5,000     | ~13     |
| Stratosphere   | >10 km   | 1,000     | ~6      |

**References:** Seinfeld & Pandis (2006), Stull (1988)

---

## Vertical Wind

**Not implemented.** Returns `w = 0`.

Vertical motion dominated by:

- Gravitational settling (Stokes' Law)
- Vertical turbulent diffusion (Kᵥ << Kₕ)

GFS vertical velocity (VVEL, Pa/s) available but not downloaded.

---

## Boundary Handling

### Coordinate Clamping

Out-of-domain particles use nearest valid wind:

```python
lat_clamped = clip(lat, lat_min, lat_max)
lon_clamped = clip(lon, lon_min, lon_max)
p_clamped = clip(p, p_min, p_max)
```

### No-Escape Condition

Prevents wind from pushing particles further outside domain:

```python
if lat < lat_min and v < 0: v = 0  # Don't push further south
if lat > lat_max and v > 0: v = 0  # Don't push further north
```

---

## Caching

LRU cache (size=2) for interpolator objects:

- Avoids rebuilding interpolators each timestep
- Keeps current and next forecast hour in memory

---

## File Structure

```
src/wind.py           # WindModel class
src/wind_downloader.py # GFS download utility
gfs_data/             # GRIB2 files (auto-downloaded)
```

---

## Key Functions

| Function                                     | Description                         |
| -------------------------------------------- | ----------------------------------- |
| `WindModel.__init__()`                       | Load GRIB2, build domain bounds     |
| `WindModel.get_wind_at(lats, lons, alts, t)` | Return (u, v, w) arrays             |
| `WindModel._get_interpolator_for_step(idx)`  | Build/cache RegularGridInterpolator |
| `download_gfs()`                             | Fetch GFS data from NOAA NOMADS     |

---

## Configuration

In `wind_downloader.py`:

```python
DATE = "YYYYMMDD"      # Auto-set to yesterday
CYCLE = "00"           # GFS cycle (00/06/12/18 UTC)
LAT_TOP, LAT_BOTTOM = 65, 35
LON_LEFT, LON_RIGHT = 0, 360
LEVELS = [...]         # 22 pressure levels
VARIABLES = ["UGRD", "VGRD", "HGT", "TMP"]
```
