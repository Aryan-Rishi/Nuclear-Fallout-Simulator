# Project: Nuclear Fallout Simulator

## Phase 1: Physics & Equations (Core Simulation)
**Goal**: Model the transport and deposition of radioactive particles.
*Status: Largely Implemented in Boilerplate*

- [x] **Source Term Initialization**
    - `ParticleManager.initialise_cloud`: Generate N particles in a cylinder ($H_{top} \propto Yield^{0.2}$).
- [x] **Particle Transport Loop**
    - `FalloutSimulation.run`: Main time-stepping loop.
    - `ParticleManager.update`: Apply physics at each step.
- [x] **Advection (Wind)**
    - `WindModel.get_wind_at`: Retrieve $(u, v, w)$ vectors (Mock initially).
- [x] **Diffusion (Turbulence)**
    - Add random walk component to velocity in `update`.
- [x] **Gravitational Settling**
    - Apply constant descent velocity ($V_{settling}$) to $z$.
- [x] **Deposition Logic**
    - Check if $z \le 0$, freeze position, mark as deposited.
- [x] **Radioactive Decay**
    - `ParticleManager`: Track `activity` for each particle.
    - `Physics`: Apply exponential decay ($A(t) = A_0 e^{-\lambda t}$) for Iodine-131 ($T_{1/2} \approx 8$ days).
- [x] **Variable Particle Size (Stokes' Law)**
    - `ParticleManager`: Assign random diameters and calculate $V_{settling}$ dynamically.

## Phase 2: Data & Visualization (Analysis)
**Goal**: Aggregate data and visualize fallout concentration.
*Status: To Be Implemented*

- [x] **Grid Aggregation (Heatmaps)**
    - `GridMapper`: Bin deposited particles into 2D grid ($Bq/m^2$).
    - `Visualization`: Plot heatmap with log-scale colorbar.
    - `GridMapper.plot_heatmap`: Render the 2D grid using `matplotlib`.
- [x] **Real Wind Data Integration** (Completed - 4D Model)
    - `WindModel`: **4D Interpolation** (Lat, Lon, Alt, Time) using 15-min Open-Meteo data.
    - `ParticleManager`: Enhanced turbulent diffusion ($v_{turb} \propto V_{wind}$).
    - **Refinements**: Removed `WIND_SPEED_SCALE` (restored accuracy).
- [x] **Map Visualization**
    - `GridMapper`: Overlay particle positions on a **World Map** (GeoJSON).
    - **Refinements**: Corrected aspect ratio (`1/cos(lat)`) and expanded bounds.
- [x] **Wind Model Optimization**
    - `WindModel`: Implemented **5x5 Continental Grid** with **Single API Call** (Efficient).
    - **Robustness**: Used **Manual Bilinear Interpolation** with clamping to prevent NaNs/Infs (Stable).
- [x] **High-Resolution Wind Grid**
    - `WindModel`: Increased grid to **10x10 (100 points)** to capture weather systems (swirls).
    - **Chunking**: Implemented API request chunking (batches of 50) to handle large coordinate lists safely.
- [x] **Rain Event Integration** (Future)
    - `RainEvent: Add rain event to `ParticleManager.update`.
- [ ] **Real Elevation Data Integration** (Future)
    - `GridMapper`: Integrate `xarray` for GFS/ECMWF data.