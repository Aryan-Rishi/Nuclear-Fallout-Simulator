# HYSPLIT-inspired Nuclear Fallout Simulation

## Overview
This project models the transport and deposition of radioactive particles following a nuclear detonation. It employs a **Hybrid Lagrangian-Eulerian** approach:
1.  **Lagrangian**: Tracks individual particles for trajectory (advection, diffusion, settling).
2.  **Eulerian**: Aggregates deposited particles onto a fixed grid for concentration mapping.

## Physics Model

### 1. Source Term (Mushroom Cloud)
The cloud is modeled as a stabilized cylinder.
- **Cloud Top Height ($H_{top}$)**: $20,000 \cdot Y^{0.2}$ (meters), where $Y$ is yield in kilotons.
- **Distribution**: Random uniform distribution within the cylinder radius and height.
- **Initial Velocity**: Particles start with a radial velocity component representing the blast expansion.

### 2. Transport (The Engine)
Particles are updated every time step $\Delta t$.
- **Advection**: Particles move with the wind vector $\vec{V}_{wind} = (u, v, w)$ obtained from **Real GFS Data**.
- **Diffusion**: A random walk component simulates atmospheric turbulence.
  $$x_{new} = x_{old} + (u + \text{noise}) \cdot \Delta t$$
- **Gravitational Settling (Stokes' Law)**:
  Settling velocity $v_s$ is calculated dynamically for each particle based on its diameter $D$ (Log-Normal distribution):
  $$v_s = \frac{2}{9} \frac{(\rho_p - \rho_f)}{\mu} g R^2$$
  Large particles fall rapidly; fine dust stays airborne for days.

### 3. Deposition
When a particle's altitude $z \le 0$, it is considered "deposited" and its position is frozen.

## Data Integration
- **Weather Data**: The simulation automatically downloads the latest **GFS (Global Forecast System)** wind data from NOAA.
- **Interpolation**: Wind vectors ($u, v$) are interpolated from the 4D GFS grid (Lat, Lon, Pressure, Time) to the particle's exact position.

## System Design

### Class Structure
- **`Simulation`**: The central orchestrator. Manages the time loop and coordinates components.
- **`ParticleManager`**: Handles the heavy lifting using `numpy`. Stores particle state (Lat, Lon, Alt, Velocity) and applies Stokes' Law.
-   **`WindModel`**: Fetches vertical wind profile from **Open-Meteo API** (JSON).
- **`GridMapper`**: Handles visualization (3D plots, Heatmaps).

### File Structure
```
.
├── main.py              # Entry point
├── src/
│   ├── config.py        # Physics constants (Air density, Viscosity, etc.)
│   ├── particles.py     # ParticleManager class (Stokes' Law logic)
│   ├── wind.py          # WindModel class (GFS integration)
│   ├── grid.py          # Visualization & Grid logic
│   └── simulation.py    # Main Simulation class
└── README.md
```

## Usage

### Requirements

-   Python 3.8+
-   `numpy`
-   `matplotlib` (for visualization)
-   `requests` (for fetching wind data and map backgrounds)

### Installation
1.  Create the environment:
    ```bash
    conda create -n fallout_env python=3.11 numpy matplotlib requests -y
    ```
2.  Activate the environment:
    ```bash
    conda activate fallout_env
    ```
3.  Run the simulation:
    ```bash
    python main.py
    ```
