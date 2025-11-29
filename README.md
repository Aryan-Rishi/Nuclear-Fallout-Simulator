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

### 2. Transport (The Engine)
Particles are updated every time step $\Delta t$.
- **Advection**: Particles move with the wind vector $\vec{V}_{wind} = (u, v, w)$.
- **Diffusion**: A random walk component simulates atmospheric turbulence.
  $$x_{new} = x_{old} + (u + \text{noise}) \cdot \Delta t$$
- **Gravitational Settling**: Particles fall at a constant velocity ($V_{settling} \approx 0.01$ m/s).
  $$z_{new} = z_{old} + (w - V_{settling}) \cdot \Delta t$$

### 3. Deposition
When a particle's altitude $z \le 0$, it is considered "deposited" and its position is frozen.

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

