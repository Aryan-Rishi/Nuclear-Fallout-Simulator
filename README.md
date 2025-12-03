# nuclear fallout simulator

lagrangian particle simulation of radioactive fallout dispersion following a nuclear detonation.

## overview

models the transport and deposition of radioactive particles using:
- **lagrangian tracking:** individual particles with position, velocity, and activity
- **real wind data:** 4d interpolation from open-meteo api
- **stokes' law:** gravitational settling with cunningham slip and drag corrections
- **wet deposition:** stochastic rain scavenging

## features

- toroidal mushroom cloud initialisation (glasstone & dolan scaling)
- altitude-dependent air density and turbulent diffusion
- radioactive decay (configurable half-life)
- 2d/3d visualisation with cartopy support

## file structure

```
.
├── main.py                    # entry point
├── plot_geographical_map.py   # cartopy map generation
├── src/
│   ├── config.py              # physics constants
│   ├── particles.py           # particle manager class
│   ├── wind.py                # wind model (open-meteo api)
│   ├── grid.py                # visualisation
│   └── simulation.py          # main simulation orchestrator
└── docs/
    ├── MATHEMATICAL_MODELS.md # equations reference
    ├── toroidal_physics.md    # cloud initialisation
    ├── wet_deposition.md      # rain scavenging model
    └── presentation.md        # project presentation notes
```

## usage

```bash
# create conda environment
conda create -n fallout_env python=3.11 numpy matplotlib requests cartopy -y

# activate
conda activate fallout_env

# run simulation
python main.py

# generate geographical map (requires cartopy)
python plot_geographical_map.py
```

## configuration

edit parameters in `main.py`:

```python
yield_kt = 50 * 10 ** 3  # yield in kilotons
origin_lat = 51.5074     # explosion latitude
origin_lon = -0.1278     # explosion longitude
is_raining = False       # enable wet deposition
rain_intensity = 5.0     # mm/hr
```

simulation constants in `src/config.py`:
- `DT`: timestep (default 60 seconds)
- `MAX_TIME_STEPS`: simulation duration (default 1440 = 24 hours)
- `DECAY_CONSTANT_LAMBDA`: radioactive decay rate

## outputs

results saved to `simulation_results/`:
- airborne particle count over time
- 2d particle positions
- 3d trajectory evolution
- geographical deposition map

## references

- glasstone, s., & dolan, p. j. (1977). the effects of nuclear weapons.
- seinfeld & pandis (2006). atmospheric chemistry and physics.
