# Nuclear Fallout Dispersion Simulator

Tracking where radioactive fallout lands, from first-principles physics and real weather data. Numerical modelling coursework at UCL by a three-person team, October–December 2025.

[Project page](https://www.aryanrishi.com/projects/fallout) · [Modelling report (PDF)](https://www.aryanrishi.com/reports/fallout-simulator.pdf)

<p align="center">
  <img src="media/deposition_24h.webp" alt="Map of Europe showing deposited fallout particles 24 hours after a simulated detonation over London, coloured by deposition time" width="800">
  <br>
  <em>Deposited fallout 24 hours after a simulated high-yield detonation over London, using real wind data for 25 November 2025.</em>
</p>

| **10,000** | **1.9%** | **45 km** |
|:---:|:---:|:---:|
| particle clusters tracked over 1,440 time steps through real NOAA GFS wind fields | run-to-run variation in deposited fraction across 20 seeded Monte Carlo runs | centroid-track error (RMSE) over 12 hours, benchmarked against NOAA's HYSPLIT model |

These figures are from the report's runs. `main.py` as committed uses 2,000 particles and the previous day's forecast.

## Overview

A Lagrangian particle dispersion model for simulating the transport and deposition of nuclear fallout.

This repository contains:

- A local particle-based simulator (advection, turbulence, and wet deposition/scavenging).
- An optional comparison workflow against NOAA HYSPLIT (trajectory mode).
- Quantitative metrics and an ensemble runner to estimate stochastic uncertainty.

## Animation

<p align="center">
  <img src="media/fallout_spread.gif" alt="Simulated fallout deposition building up over the first 24 hours after the detonation" width="720">
  <br>
  <em>The first 24 hours: deposited particles building up as the fallout drifts east across Europe.</em>
</p>

| | |
|:---:|:---:|
| <img src="media/deposition_02h.webp" alt="Fallout deposition after 2 hours" width="400"><br>2 hours | <img src="media/deposition_06h.webp" alt="Fallout deposition after 6 hours" width="400"><br>6 hours |
| <img src="media/deposition_12h.webp" alt="Fallout deposition after 12 hours" width="400"><br>12 hours | <img src="media/deposition_24h.webp" alt="Fallout deposition after 24 hours" width="400"><br>24 hours |

## How it works

Each particle cluster is advanced with equations of motion that include:

- **Wind advection** from NOAA GFS forecast data (25 forecast hours, 22 pressure levels, 0.25° global grid, read from GRIB files with PyGrib or cfgrib and interpolated across space and time), plus turbulent diffusion
- **Drag** using Stokes' law with the Cunningham slip correction for very small particles, and **gravitational settling**
- **Buoyancy** and **Coriolis deflection**
- **Radioactive decay**
- **Wet deposition:** rain scavenging particles out of the air, scaled with rainfall rate

A run covers 24 hours in 60 s steps. Particles count as deposited when they reach the ground or are washed out by rain. The initial cloud is sized from the weapon yield, with a log-normal particle-size distribution.

<details>
<summary>Flowchart of the simulation loop</summary>

<p align="center">
  <img src="media/model_flowchart.webp" alt="Flowchart of the simulation loop: initialise, then advect, settle, decay and deposit at every step" width="420">
</p>

</details>

## Results

- **Weather decides who is affected.** With wind data from 25 November 2025 the plume reached France and Italy and spread across central and eastern Europe. On 13 December 2025 it went north, towards Scandinavia.
- **Rain pulls fallout down early.** Heavier rainfall sharply increased scavenging, concentrating deposition closer to the source.
- **Benchmarked against HYSPLIT**, NOAA's standard dispersion model, over 12 hours: the centroid-track RMSE was 45 km and the maximum centroid error 71 km. The model's plume came out about 56% wider than HYSPLIT's, and HYSPLIT's centroid fell outside the model's 95% confidence interval, which points to turbulence tuning and the different wind datasets (GFS vs GDAS) as the next things to fix.
- **Internally consistent.** Across 20 seeded Monte Carlo runs the centroid's 95% confidence interval was about 30 km wide, and the deposited fraction varied by only 1.9%.

| | |
|:---:|:---:|
| <img src="media/deposition_rain_50mm.webp" alt="Fallout deposition with heavy rain" width="400"><br>Heavy rain (50 mm/h): fallout deposited far closer to the source | <img src="media/spread_3d.webp" alt="3D view of deposited and airborne particles" width="400"><br>3D view: deposited (red) and airborne (blue) particles |

<p align="center">
  <img src="media/hysplit_comparison.webp" alt="Comparison with HYSPLIT trajectories over the same period" width="720">
  <br>
  <em>Comparison with HYSPLIT trajectories over the same period.</em>
</p>

## Repository structure

- `src/` Core implementation (particles, wind/rain models, plotting utilities, HYSPLIT integration).
- `main.py` Runs the local simulator and generates plots.
- `compare_models.py` Runs the local simulator + HYSPLIT trajectories and prints a comparison scorecard.

Generated data and plots (meteorological caches, HYSPLIT outputs, ensemble outputs) are excluded from version control.

## Requirements

- Python 3.11/3.10+ recommended.
- A scientific Python environment (NumPy, Matplotlib).

### Conda environment (recommended)

<details>
<summary>Conda commands for the base simulator and for the HYSPLIT comparison</summary>

Two environments are recommended:

1. A minimal environment for running the local simulator.
2. A fuller environment for HYSPLIT comparison and mapping.

#### Minimal environment (base simulator)

This is the smallest set of packages required to run the core simulation and the wind-data pipeline used by this repository.

```bash
conda create -n fallout-sim -c conda-forge python=3.11 \
  numpy scipy pandas matplotlib requests \
  xarray
conda activate fallout-sim
pip install cfgrib eccodes findlibs
```

#### Comparison environment (HYSPLIT + mapping)

This adds the geo/mapping stack and the HYSPLIT helper package used by the comparison workflow.

```bash
conda create -n fallout-compare -c conda-forge python=3.11 \
  numpy scipy pandas matplotlib requests \
  xarray \
  cartopy basemap basemap-data \
  geopandas shapely fiona pyproj pyshp \
  folium
conda activate fallout-compare
pip install cfgrib eccodes findlibs pysplit
```

Notes:

- `cfgrib` relies on ECMWF ecCodes (`eccodes`). If you run into installation issues, prefer installing `eccodes` from `conda-forge`.
- If you want a fully reproducible environment, export it from your machine:

```bash
conda env export -n fallout-compare > environment.yml
```

</details>

### Optional: HYSPLIT

To run HYSPLIT comparisons you need a local HYSPLIT installation.

`compare_models.py` currently assumes:

`C:\hysplit\HYSPLIT`

If yours differs, update `hysplit_root` inside `compare_models.py`.

## Quick start

Create and activate an environment (example using Conda):

```bash
conda create -n fallout-sim python=3.11
conda activate fallout-sim
```

## Run the local simulator

```bash
python main.py
```

Outputs are written under `simulation_results/`.

## Compare against HYSPLIT

Run a multi-start HYSPLIT trajectory ensemble seeded from the initial particle cloud:

```bash
python compare_models.py --hysplit-n 50 --seed 0
```

Common flags:

- `--hysplit-n` Number of HYSPLIT trajectories (sampled start locations).
- `--seed` Seed used to select which particles are used as HYSPLIT starts.
- `--no-download` Use cached meteorological inputs only.

## Ensemble uncertainty (stochastic variability)

To quantify uncertainty from stochastic components (initial sampling, turbulence perturbations, scavenging), run an ensemble of independent simulations:

```bash
python compare_models.py --ensemble-n 20 --ensemble-base-seed 0
```

This adds a “TEST F” block to the printed scorecard and writes per-run outputs to `ensemble_output/`.

## Data and outputs

The following directories are created/used at runtime and are ignored by git:

- `gfs_data/` GFS GRIB2 files for the local model.
- `hysplit_data/` ARL/GDAS files for HYSPLIT.
- `hysplit_output/` HYSPLIT run outputs.
- `ensemble_output/` Ensemble per-run CSV/JSON summaries.

## Team

Harrish Ayyanar, Ethan Hocquellet, Aryan Rishi

## License

GNU GPL v3.0. See `LICENSE`.
