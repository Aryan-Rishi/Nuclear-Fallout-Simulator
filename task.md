# Project: Nuclear Fallout Simulator

## Phase 1: Physics & Equations (Core Simulation)

**Goal**: Model the transport and deposition of radioactive particles.
_Status: ✅ Fully Implemented_

- [x] **Source Term Initialization**

  - `ParticleManager.initialise_cloud`: Toroidal (donut-shaped) mushroom cloud distribution
  - Cloud height scales as $H_{cap} \propto Y^{0.25}$ (Glasstone & Dolan, 1977)
  - Lognormal particle size distribution (1 μm – 2 mm)
  - Size-dependent initial radioactivity

- [x] **Particle Transport Loop**

  - `FalloutSimulation.run`: Main time-stepping loop with configurable timestep
  - `ParticleManager.update`: Apply all physics at each step
  - Snapshot storage for time-lapse visualization

- [x] **Advection (Wind)**

  - `WindModel.get_wind_at`: 4D interpolation (lat, lon, altitude, time)
  - Real GFS GRIB2 data from NOAA NOMADS (0.25° resolution)
  - Full atmospheric column: 1 mb (48 km) to 1000 mb (surface)
  - Automatic wind data download via `wind_downloader.py`

- [x] **Diffusion (Turbulence)**

  - Langevin equation: $dx = u \cdot dt + \sqrt{2K \cdot dt} \cdot dW$
  - Altitude-dependent eddy diffusivity $K_h$:
    - Boundary layer (0–2 km): 10,000 m²/s
    - Free troposphere (2–10 km): 5,000 m²/s
    - Stratosphere (>10 km): 1,000 m²/s
  - Separate vertical diffusivity $K_v$ (much smaller)

- [x] **Gravitational Settling (Advanced)**

  - Stokes' Law: $v_t = \frac{2}{9} \frac{(\rho_p - \rho_{air}) g r^2}{\mu}$
  - Altitude-dependent air density: $\rho(z) = \rho_0 e^{-z/H}$
  - Cunningham slip correction for small particles at high altitude
  - Schiller-Naumann drag correction for Re > 1

- [x] **Deposition Logic**

  - Ground collision detection ($z \le 0$)
  - Particle state tracking (active/deposited)

- [x] **Radioactive Decay**

  - Exponential decay: $A(t) = A_0 e^{-\lambda t}$
  - Configurable half-life (default ~24 hours)
  - Applies to all particles (airborne and deposited)

- [x] **Yield-Dependent Blast Dynamics**
  - Initial radial velocity scales with yield
  - Decay time constant: $\tau = 2000 \cdot Y^{0.25}$ seconds
  - Based on Glasstone & Dolan (1977) cloud stabilization physics

---

## Phase 2: Data & Visualization (Analysis)

**Goal**: Aggregate data and visualize fallout concentration.
_Status: ✅ Fully Implemented_

- [x] **Grid Aggregation**

  - `GridMapper`: Multiple visualization methods
  - 2D histogram binning weighted by radioactivity
  - Scatter plots for particle positions

- [x] **Heatmap Visualization**

  - Log-scale deposition intensity contours
  - Custom colormap optimized for dark theme

- [x] **Geographical Map (Cartopy)**

  - `plot_geographical_map.py`: Modern dark theme
  - Dynamic extent (auto-zoom to particle spread)
  - High-resolution coastlines (10m/50m)
  - Airborne/deposited particle markers

- [x] **3D Time Evolution**

  - `GridMapper.plot_3d_time_evolution`: Time-lapse visualization
  - Color-coded by simulation time
  - Final deposition layer overlay

- [x] **Real Wind Data Integration**

  - `WindModel`: Full GFS GRIB2 support via xarray/cfgrib
  - `wind_downloader.py`: Automated download from NOAA NOMADS
  - 4D interpolation with scipy RegularGridInterpolator

- [x] **Wet Deposition (Rain)**
  - Scavenging coefficient model: $\Lambda = A \cdot I^B$
  - Configurable rain intensity (mm/hr)
  - Stochastic particle removal per timestep

---

## Phase 3: Additional Features

_Status: ✅ Implemented_

- [x] **Automatic Data Management**

  - `ensure_wind_data()`: Auto-download GFS if missing
  - Date auto-detection (uses yesterday's data)

- [x] **Configurable Parameters**

  - Weapon yield (kt)
  - Detonation coordinates
  - Rain on/off and intensity
  - Number of particles
  - Simulation duration

- [x] **Output Files**
  - PNG geographical maps (200 DPI)
  - Particle position plots
  - Airborne count over time
  - 3D time evolution

---

## Not Yet Implemented

- [ ] **Real Elevation Data** (terrain effects on deposition)
- [ ] **Multiple Detonation Sources**
- [ ] **Population Exposure Calculation**
- [ ] **Animation/Video Export**
- [ ] **Web Interface**
