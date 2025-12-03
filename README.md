# HYSPLIT-inspired Nuclear Fallout Simulation

## Overview
This project models the transport and deposition of radioactive particles following a nuclear detonation. It employs a **Hybrid Lagrangian-Eulerian** approach:
1.  **Lagrangian**: Tracks individual particles for trajectory (advection, diffusion, settling).
2.  **Eulerian**: Aggregates deposited particles onto a fixed grid for concentration mapping.

## Implemented Features
-   **Realistic Source Term**: Toroidal mushroom cloud initialization (Cap, Stem, Torus) based on yield-dependent scaling laws.
-   **Advanced Physics Engine**:
    -   **Advection**: 4D wind field interpolation (Lat, Lon, Alt, Time) using NOAA GFS data.
    -   **Turbulent Diffusion**: Altitude-dependent random walk (Boundary Layer, Troposphere, Stratosphere).
    -   **Gravitational Settling**: Stokes' Law with Cunningham slip correction and Reynolds number drag corrections.
    -   **Radioactive Decay**: Exponential decay of particle activity over time.
    -   **Wet Deposition**: Scavenging of particles by rain based on precipitation intensity.
-   **Data Integration**:
    -   Automatic downloading and parsing of GFS GRIB2 weather data.
    -   Robust handling of missing data and domain boundaries.
-   **Visualization**:
    -   **Geographical Maps**: High-quality Cartopy maps with dark theme, showing deposition heatmaps.
    -   **3D Analysis**: Interactive-style 3D plots of particle clouds and trajectories.
    -   **Time Evolution**: Tracking of airborne particle counts and cloud dispersion over time.


## Physics Model

### 1. Source Term (Mushroom Cloud)
The cloud is modeled as a stabilized toroidal cloud based on **Glasstone & Dolan (1977)** and **Norment (1979)** scaling laws.
- **Cloud Top Height ($H_{top}$)**: $12.5 \cdot Y^{0.25}$ km (where $Y$ is yield in Mt).
- **Cloud Radius ($R_{cloud}$)**: $3.0 \cdot Y^{1/3}$ km.
- **Structure**: Toroidal distribution (donut shape) with particles concentrated in the ring and tube.

### 2. Transport Physics
Particles are updated every time step $\Delta t$ using a Lagrangian approach.

#### A. Advection & Momentum
- **Wind Advection**: Particles move with the wind vector $\vec{V}_{wind}$ interpolated from NOAA GFS data.
- **Blast Momentum**: Initial radial expansion decays exponentially with a time constant $\tau \approx 2000 \cdot Y^{0.25}$ seconds (stabilization time).

#### B. Turbulent Diffusion
Atmospheric mixing is modeled using the **Langevin equation** (Random Walk):
$$x_{new} = x_{old} + (u + \text{noise}) \cdot \Delta t$$
Eddy diffusivity ($K$) varies by altitude (based on **HYSPLIT** and **Seinfeld & Pandis**):
- **Boundary Layer (< 2km)**: $K_h \approx 10,000$ m²/s (Strong mixing).
- **Troposphere (2-10km)**: $K_h \approx 5,000$ m²/s.
- **Stratosphere (> 10km)**: $K_h \approx 1,000$ m²/s (Stable).

#### C. Gravitational Settling
Settling velocity is calculated using **Stokes' Law** with advanced corrections:
- **Altitude-Dependent Density**: $\rho_{air}(z) = \rho_0 \exp(-z/H)$.
- **Cunningham Slip Correction**: For small particles at high altitudes (Knudsen number > 0.01).
- **Drag Correction**: For larger particles ($Re > 1$) using Schiller-Naumann approximation.

### 3. Deposition & Decay
- **Radioactive Decay**: Activity decreases exponentially: $A(t) = A_0 e^{-\lambda t}$.
- **Wet Deposition**: Rain scavenging removes particles based on precipitation intensity ($I$):
  $$\Lambda = A \cdot I^B$$
  $$P_{scavenge} = 1 - e^{-\Lambda \Delta t}$$
- **Dry Deposition**: Particles freeze upon hitting the ground ($z \le 0$).

## System Design & Thought Process

The system is designed to be modular and object-oriented to allow for future expansion (e.g., real weather data, complex microphysics).

### Class Structure
- **`Simulation`**: The central orchestrator. Manages the time loop and coordinates components.
- **`ParticleManager`**: Handles the heavy lifting using `numpy`. Stores particle state (Lat, Lon, Alt) and applies physics equations vectorized for performance.
- **`WindModel`**: Abstracted wind provider. Currently mocks constant wind, but designed to be swapped for an `xarray`/NOAA GFS reader later.
- **`GridMapper`**: Handles the Eulerian part—converting particle positions into a 2D density heatmap.

### File Structure
```
.
├── main.py              # Entry point
├── src/
│   ├── config.py        # Physics constants
│   ├── particles.py     # ParticleManager class
│   ├── wind.py          # WindModel class
│   ├── grid.py          # Visualization & Grid logic
│   └── simulation.py    # Main Simulation class
└── README.md
```

## Usage

### Using Conda (Recommended)
1.  Create the environment:
    ```bash
    conda create -n fallout_env python=3.11 numpy matplotlib -y
    ```
2.  Activate the environment:
    ```bash
    conda activate fallout_env
    ```
3.  Run the simulation:
    ```bash
    python main.py
    ```

