# nuclear fallout simulator - presentation notes

content for project presentation covering objective, methodology, results, and conclusions.

---

## 1. introduction

**objective:**
to simulate the dispersion and deposition of nuclear fallout particles using a lagrangian particle tracking model with ordinary differential equations for particle kinematics.

**course relevance:**
- odes: particle motion using stokes' law for terminal velocity
- random numbers: stochastic cloud formation, turbulent diffusion, rain scavenging
- statistics: spatial distribution analysis and exponential decay modelling

---

## 2. background

**system description:**
the model simulates a nuclear mushroom cloud releasing radioactive particles that are transported by wind and settled by gravity.

**principles:**
- odes: vertical motion based on gravitational force vs aerodynamic drag
- stochastic modelling: turbulence and wet deposition as random processes
- statistical analysis: fallout footprint to determine contamination patterns

---

## 3. methodology

### ode formulation

**settling velocity (stokes' law):**
```
v_settling = (rho_p * g * d^2) / (18 * mu)
```

**horizontal advection:**
particles move with wind vector plus decaying blast momentum.

**integration:**
euler method:
```
x_new = x_old + v_x * dt
z_new = z_old + (w_wind - v_settling + w_turb) * dt
```

### random number integration

- **initial conditions:** toroidal distribution for mushroom cloud geometry
- **particle sizes:** log-normal distribution
- **wet deposition:** probability p = 1 - exp(-lambda * dt)

### simulation tools

- language: python
- libraries: numpy (vectorised physics), matplotlib (plotting)

---

## 4. results

**simulation parameters:**
- 2000 particles, 10-30 km initial altitude
- 60 second timestep, up to 24 hours
- dry vs wet (rain scavenging) scenarios

**observations:**
- rain drastically reduces airborne time (washout effect)
- larger particles fall faster due to d^2 term in stokes' law
- fallout forms cigar-shaped downwind plume

---

## 5. assumptions

- spherical particles for stokes' law
- wind data from open-meteo api (4d interpolation)
- flat ground (z=0) for deposition

---

## 6. conclusions

successfully demonstrated application of:
- odes for particle kinematics
- stochastic modelling for atmospheric processes
- statistical analysis for contamination patterns

implemented:
- lagrangian particle tracking engine
- wet deposition (washout scavenging)
- 2d/3d visualisation of fallout patterns
