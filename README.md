# HYSPLIT-inspired Nuclear Fallout Simulation

## Overview
This project models the transport and deposition of radioactive particles following a nuclear detonation. It employs a **Hybrid Lagrangian-Eulerian** approach:
1.  **Lagrangian**: Tracks individual particles for trajectory (kinematics, drag, turbulence).
2.  **Eulerian**: Aggregates deposited particles onto a fixed grid for concentration mapping and visualization.

## Physics Model

### 1. Source Term (Mushroom Cloud)
The cloud is initialized based on the yield ($Y$ in kilotons):
- **Dimensions**: Height and radius derived from yield scaling laws (e.g., $H_{top} \approx Y^{0.2}$).
- **Initial Velocity**: Particles are assigned initial radial and vertical velocities to simulate the explosive expansion.

### 2. Transport (The Engine)
Particles are updated every time step $\Delta t$ using Newtonian kinematics:
- **Forces**:
    - **Gravity**: Constant downward acceleration ($g = 9.81 \, m/s^2$).
    - **Drag**: Atmospheric drag proportional to velocity squared ($F_d \propto v^2$), limiting terminal velocity.
    - **Wind**: Particles advect with the local wind vector $\vec{V}_{wind}$.
    - **Turbulence**: A random walk component simulates atmospheric mixing.
- **Integration**:
  $$v_{new} = v_{old} + (a_{gravity} + a_{drag}) \cdot \Delta t$$
  $$x_{new} = x_{old} + v_{new} \cdot \Delta t$$

### 3. Deposition
When a particle's altitude $z \le 0$, it is considered "deposited" on the ground. Its position is frozen, and it contributes to the fallout map.

## Visualizations
The simulation produces high-quality visuals:
- **3D Geographic Maps**: Time-lapse snapshots of the particle cloud over a real-world 3D map with topography (wireframe).
- **2D Fallout Maps**: Heatmaps of particle density on a standard map projection.
- **3D Time Evolution**: A color-coded 3D scatter plot showing the trajectory of particles over time.

## System Design

The system is modular and object-oriented:

### Class Structure
- **`Simulation`**: The central orchestrator. Manages the time loop and coordinates components.
- **`ParticleManager`**: Handles the heavy lifting using `numpy`. Stores particle state (Lat, Lon, Alt, Velocity) and applies physics equations vectorized for performance.
- **`WindModel`**: Abstracted wind provider.
- **`GridMapper`**: Handles all visualization logic, including 3D plotting, map projection, and density estimation.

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
This project requires **Cartopy**, which is best installed via Conda.

1.  Create the environment with dependencies:
    ```bash
    conda create -n fallout_env python=3.11 numpy matplotlib scipy shapely -y
    ```
2.  Activate the environment:
    ```bash
    conda activate fallout_env
    ```
3.  Install Cartopy (from conda-forge):
    ```bash
    conda install -c conda-forge cartopy -y
    ```
4.  Run the simulation:
    ```bash
    python main.py
    ```

### Dependencies
- **Python 3.10+**
- **NumPy**: Vectorized math and physics.
- **Matplotlib**: Plotting and 3D visualization.
- **SciPy**: Kernel Density Estimation (KDE) for smooth heatmaps.
- **Cartopy**: Geographic map projections and features.
- **Shapely**: Geometry manipulation for maps.
