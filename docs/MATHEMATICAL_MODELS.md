# Mathematical Models

All equations and mathematical formulations used in the nuclear fallout simulation.

---

## 1. Particle Kinematics

### Euler Integration

The particle position is updated at each timestep using first-order Euler integration:

```
lat(t + dt) = lat(t) + (v_north * dt) / 111000
lon(t + dt) = lon(t) + (u_east * dt) / (111000 * cos(lat))
alt(t + dt) = alt(t) + w_total * dt
```

**Application:** Updates particle latitude, longitude, and altitude each timestep. The factor 111000 converts metres to degrees (approximately 111 km per degree of latitude).

---

## 2. Mushroom Cloud Initialisation

### Cloud Dimension Scaling Laws

Based on Glasstone & Dolan (1977) "The Effects of Nuclear Weapons", Chapter 2:

**Cap height:**

```
h_cap = 12500 * Y^0.4   [metres]
```

Where Y = yield in megatons.

**Source:** Glasstone, S., & Dolan, P. J. (1977). _The Effects of Nuclear Weapons_ (3rd ed.). US Department of Defense/Energy Research and Development Administration, Chapter 2, Table 2.XX (Cloud Rise Scaling Laws).

**Note:** This formula (h = 12.5 km × Y^0.4) works well for megaton yields (e.g., Tsar Bomba: 12.5 × 50^0.4 ≈ 60 km, observed ~64 km) but underestimates kiloton yields (e.g., Little Boy: 12.5 × 0.015^0.4 ≈ 2.3 km, observed ~9.5-13.7 km). This is a known limitation of the scaling law for small yields.

**Top width:**

```
w_top = 7870 * Y^0.65   [metres]
```

**Base width:**

```
w_base = 3150 * Y^0.65   [metres]
```

Where Y = yield in megatons.

**Source:** Derived from empirical observations of nuclear test data (Castle Bravo, Tsar Bomba). The 0.65 exponent is based on volume scaling relationships for buoyant plumes.

**Application:** Determines the physical dimensions of the initial mushroom cloud based on weapon yield. The height formula is from Glasstone & Dolan (1977), while width formulas are based on empirical test data.

### Toroidal Distribution

Particles are distributed in a torus (donut shape) using parametric coordinates:

```
r_tube = r_minor * sqrt(U)
r_from_centre = r_major + r_tube * cos(phi)
x = r_from_centre * cos(theta)
y = r_from_centre * sin(theta)
z = r_tube * sin(phi)
```

Where:

- theta, phi = angles sampled uniformly from [0, 2*pi]
- U = uniform random sample from [0, 1]
- r_major = major radius of torus
- r_minor = minor radius (tube thickness)

**Application:** Creates the characteristic mushroom cloud shape where particles concentrate in a ring rather than a solid cylinder. The sqrt(U) ensures uniform volume distribution within the tube.

### Particle Size Distribution

Particle diameters follow a log-normal distribution:

```
d ~ LogNormal(mu = ln(1e-4), sigma = 0.6)
```

Clipped to [1 micron, 2 mm].

**Application:** Represents the natural variation in fallout particle sizes. Most particles are around 100 microns, with a distribution from fine dust to coarse debris.

### Initial Radial Velocity

```
v_radial = 15 * Y^(1/6)   [m/s]
```

**Application:** Sets the initial outward expansion velocity of the cloud. Larger yields produce faster initial expansion but with weak scaling (1/6 power).

---

## 3. Gravitational Settling

### Stokes' Law

For spherical particles in viscous flow (Re << 1):

```
v_stokes = (2/9) * ((rho_p - rho_air) * g * r^2) / mu
```

Where:

- rho_p = particle density (2500 kg/m^3)
- rho_air = local air density
- g = 9.81 m/s^2
- r = particle radius
- mu = dynamic viscosity (1.81e-5 Pa.s)

**Application:** Calculates the terminal settling velocity for particles falling through air. Larger and denser particles fall faster (r^2 dependence).

### Barometric Formula (Air Density)

Air density decreases exponentially with altitude:

```
rho_air(z) = rho_0 * exp(-z / H)
```

Where:

- rho_0 = 1.225 kg/m^3 (sea level density)
- H = 8500 m (atmospheric scale height)

**Application:** Adjusts settling velocity for altitude. Lower air density at high altitude reduces drag, allowing particles to fall faster initially.

### Cunningham Slip Correction

For small particles where diameter approaches the mean free path of air:

```
C_c = 1 + Kn * (2.514 + 0.8 * exp(-0.55 / Kn))
```

Where Knudsen number:

```
Kn = lambda / r
lambda = lambda_0 * (rho_0 / rho_air)
```

With lambda_0 = 6.8e-8 m (mean free path at sea level).

**Application:** Corrects Stokes' Law for small particles that "slip" between air molecules. The correction increases settling velocity, particularly for fine particles at high altitude where mean free path is larger.

### Schiller-Naumann Drag Correction

For Reynolds numbers Re > 1 where Stokes' Law underpredicts drag:

```
v_settling = v_terminal / (1 + 0.15 * Re^0.687)
```

Where:

```
Re = (rho_air * v_terminal * d) / mu
```

**Application:** Reduces settling velocity for larger particles where flow transitions from Stokes (laminar) to intermediate regime. Prevents overestimation of fall speed for coarse particles.

### Wind-Induced Mixing Reduction

Turbulent mixing in windy conditions reduces effective settling:

```
v_settling_effective = v_settling * f_mix
```

Where mixing factor f_mix depends on altitude layer and wind speed:

- Boundary layer (< 2 km): f_mix = 0.9 - 0.4 \* (wind_speed / 20)
- Troposphere (2-10 km): f_mix = 0.95 - 0.2 \* (wind_speed / 30)
- Stratosphere (> 10 km): f_mix = 0.98

**Application:** Strong horizontal winds create turbulent mixing that keeps particles suspended longer. This is a key mechanism for long-range transport.

---

## 4. Blast Momentum Decay

### Exponential Decay

Initial blast velocities decay exponentially as air resistance dissipates momentum:

```
v_blast(t + dt) = v_blast(t) * exp(-dt / tau)
```

Where time constant depends on yield:

```
tau = 2000 * Y^0.25   [seconds]
```

Clamped to [600, 7200] seconds (10 minutes to 2 hours).

**Application:** Models the transition from blast-dominated to wind-dominated transport. Larger yields maintain blast momentum longer due to greater initial momentum.

---

## 5. Wind Advection

### Total Horizontal Velocity

```
u_total = v_blast_x + u_wind + u_turbulence
v_total = v_blast_y + v_wind + v_turbulence
```

**Application:** Combines decaying blast momentum, wind advection, and turbulent fluctuations to determine total horizontal particle velocity.

### Position Update

```
delta_lat = (v_total * dt) / 111000
delta_lon = (u_total * dt) / (111000 * cos(lat))
```

**Application:** Converts velocity in m/s to change in latitude/longitude, accounting for convergence of meridians at higher latitudes.

---

## 6. Turbulent Diffusion

### Langevin Equation (Random Walk)

Turbulent velocity perturbations modelled as:

```
v_turb = sigma * xi
```

Where xi ~ N(0, 1) is a standard normal random variable.

Turbulence magnitude depends on atmospheric layer and wind speed:

```
sigma_along = base + scaling * wind_speed
sigma_cross = sigma_along * enhancement_factor
```

| Layer        | Base (m/s) | Cross-wind Enhancement |
| ------------ | ---------- | ---------------------- |
| Troposphere  | 4.0        | 2.5                    |
| Stratosphere | 1.5        | 2.5                    |

**Application:** Creates realistic plume dispersion. Cross-wind turbulence is enhanced relative to along-wind turbulence, creating elliptical plume shapes characteristic of atmospheric dispersion.

### Turbulence Rotation

Turbulence is decomposed into along-wind and cross-wind components, then rotated:

```
u_turb = turb_along * sin(wind_dir) + turb_cross * cos(wind_dir)
v_turb = turb_along * cos(wind_dir) - turb_cross * sin(wind_dir)
```

**Application:** Ensures turbulent dispersion is oriented relative to wind direction, with stronger spreading perpendicular to wind flow.

---

## 7. Radioactive Decay

### First-Order Exponential Decay

Activity decreases exponentially with time:

```
A(t + dt) = A(t) * exp(-lambda * dt)
```

Where:

- lambda = ln(2) / t_half = 8.02e-6 s^-1
- t_half = 24 hours (representative half-life)

**Application:** Models the decrease in radioactivity over time. Applied to all particles regardless of whether they are airborne or deposited.

### Size-Dependent Initial Activity

```
A_0 = A_ref * (d / d_ref)^3
```

Where d_ref = 100 microns.

**Application:** Larger particles contain more radioactive material (proportional to volume, hence d^3).

---

## 8. Wet Deposition (Rain Scavenging)

### Scavenging Coefficient

Power-law relationship for scavenging rate:

```
Lambda = A(d) * I^B
```

Where:

- I = rainfall intensity (mm/hr)
- B = 0.8 (standard exponent)
- A(d) = size-dependent coefficient

### Size-Dependent Scavenging

Coefficient A varies with particle diameter:

| Diameter (microns) | A (s^-1 per (mm/hr)^B) |
| ------------------ | ---------------------- |
| 0.01               | 5e-6                   |
| 0.1                | 1e-5                   |
| 1                  | 1e-4                   |
| 10                 | 5e-4                   |
| 100                | 1e-3                   |

Interpolated in log-space for intermediate sizes.

**Application:** Larger particles are more easily captured by raindrops (higher collision efficiency), while very fine particles can follow airflow around drops.

### Removal Probability

Probability of scavenging in timestep dt:

```
P = 1 - exp(-Lambda * dt)
```

**Application:** Stochastic removal—each particle in rain has probability P of being instantly deposited to ground. This represents below-cloud washout.

---

## 9. Summary Table

| Model                 | Equation                              | Purpose                             |
| --------------------- | ------------------------------------- | ----------------------------------- |
| Euler Integration     | x(t+dt) = x(t) + v\*dt                | Position update                     |
| Cloud Height          | h = 12500 \* Y^0.4                    | Initial cloud dimensions (Glasstone & Dolan, 1977) |
| Toroidal Distribution | Parametric torus coordinates          | Mushroom cloud shape                |
| Log-Normal Size       | d ~ LogNormal(ln(1e-4), 0.6)          | Particle size distribution          |
| Stokes' Law           | v = (2/9) _ delta_rho _ g \* r^2 / mu | Terminal settling velocity          |
| Barometric Formula    | rho(z) = rho_0 \* exp(-z/H)           | Altitude-dependent air density      |
| Cunningham Correction | C_c = 1 + Kn \* (...)                 | Slip correction for small particles |
| Schiller-Naumann      | v / (1 + 0.15 \* Re^0.687)            | Drag correction for Re > 1          |
| Blast Decay           | v(t) = v_0 \* exp(-t/tau)             | Momentum dissipation                |
| Langevin Turbulence   | v_turb = sigma \* N(0,1)              | Turbulent diffusion                 |
| Radioactive Decay     | A(t) = A_0 * exp(-lambda*t)           | Activity reduction                  |
| Scavenging            | P = 1 - exp(-Lambda\*dt)              | Wet deposition probability          |

---

## References

- Glasstone, S., & Dolan, P. J. (1977). _The Effects of Nuclear Weapons_ (3rd ed.). US DoD/ERDA.
- Seinfeld, J. H., & Pandis, S. N. (2016). _Atmospheric Chemistry and Physics_ (3rd ed.). Wiley.
- Stull, R. B. (1988). _An Introduction to Boundary Layer Meteorology_. Springer.
- Holton, J. R. (2004). _An Introduction to Dynamic Meteorology_ (4th ed.). Academic Press.
