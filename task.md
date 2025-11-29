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

## Phase 2: Data & Visualization (Analysis)
**Goal**: Aggregate data and visualize fallout concentration.
*Status: To Be Implemented*

- [ ] **Grid Aggregation**
    - `GridMapper.aggregate_grid`: Bin deposited particles into a 2D density map.
- [ ] **Heatmap Visualization**
    - `GridMapper.plot_heatmap`: Render the 2D grid using `matplotlib`.
- [ ] **Real Wind Data Integration** (Future)
    - `WindModel`: Integrate `xarray` for GFS/ECMWF data.
