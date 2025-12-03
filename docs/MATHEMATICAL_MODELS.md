# mathematical models

all equations and mathematical formulations used in the simulation.

---

## 1. particle kinematics

### position update (euler integration)

**location:** `particles.py` - `update()`

the particle position evolves according to:

```
dx/dt = v_total
```

discretised (first-order euler):

```
delta_lat = (v_north * dt) / 111000
delta_lon = (u_east * dt) / (111000 * cos(lat))
delta_z = w_total * dt
```

where:

- lat, lon = latitude/longitude in degrees
- 111000 m = approximate metres per degree
- v_north, u_east = total n-s and e-w velocities
- w_total = total vertical velocity

---

## 2. gravitational settling

### stokes' law (terminal velocity)

**location:** `particles.py` - `update()`

for a spherical particle in viscous flow (re << 1):

```
v_stokes = (2/9) * ((rho_p - rho_air) * g * r^2) / mu
```

where:

- rho_p = particle density (2500 kg/m^3)
- rho_air = local air density
- g = 9.81 m/s^2
- r = particle radius
- mu = dynamic viscosity (1.81e-5 pa.s)

### altitude-dependent air density (barometric formula)

```
rho_air(z) = rho_0 * exp(-z / h)
```

where:

- rho_0 = 1.225 kg/m^3 (sea level)
- h = 8500 m (scale height)

### cunningham slip correction

for particles with diameter close to mean free path of air:

```
c_c = 1 + kn * (2.514 + 0.8 * exp(-0.55 / kn))
```

where knudsen number:

```
kn = lambda_mfp / r
lambda_mfp = lambda_0 * (rho_0 / rho_air(z))
```

with lambda_0 = 6.8e-8 m at sea level.

corrected terminal velocity:

```
v_terminal = v_stokes * c_c
```

### schiller-naumann drag correction (re > 1)

for higher reynolds numbers:

```
v_settling = v_terminal / (1 + 0.15 * re^0.687)
```

where:

```
re = (rho_air * v_terminal * d) / mu
```

---

## 3. blast momentum decay

### exponential decay of initial velocity

**location:** `particles.py` - `update()`

initial blast velocities decay exponentially:

```
v_blast(t + dt) = v_blast(t) * exp(-dt / tau)
```

with time constant tau = 1800 seconds (30 minutes).

---

## 4. turbulent diffusion

### langevin equation (random walk)

**location:** `particles.py` - `update()`

stochastic velocity perturbation:

```
v_turb = sigma * xi
```

where xi ~ n(0,1) and sigma depends on altitude and wind speed.

| layer        | altitude | sigma_h        | sigma_v |
| ------------ | -------- | -------------- | ------- |
| stratosphere | > 10 km  | 0.5 + 0.1\*ws  | 0.1     |
| troposphere  | < 10 km  | 0.8 + 0.08\*ws | 0.3     |

---

## 5. wind advection

### 4d interpolation

**location:** `wind.py` - `get_wind_at()`

wind velocity obtained via bilinear spatial interpolation and linear temporal interpolation:

```
u(t) = (1 - alpha) * u(t0) + alpha * u(t1)
alpha = (t - t0) / (t1 - t0)
```

---

## 6. radioactive decay

### first-order decay

**location:** `particles.py` - `update()`

```
a(t) = a_0 * exp(-lambda * t)
```

discretised:

```
a(t + dt) = a(t) * exp(-lambda * dt)
```

where lambda = ln(2) / t_half = 8.02e-6 s^-1 (24-hour half-life).

---

## 7. wet deposition (rain scavenging)

### scavenging coefficient

**location:** `particles.py` - `update()`

power-law scavenging rate:

```
lambda_scav = a * i^b
```

where:

- i = rainfall intensity (mm/hr)
- a = 1e-4 s^-1
- b = 0.8

### stochastic removal probability

```
p_scavenge = 1 - exp(-lambda_scav * dt)
```

particles removed if u(0,1) < p_scavenge.

---

## 8. cloud initialisation

### scaling laws (from glasstone & dolan)

**location:** `particles.py` - `initialise_cloud()`

cap height:

```
h_cap = 12500 * y^0.25   [metres, y in megatons]
```

cloud radius:

```
r_cloud = 3000 * y^(1/3)   [metres]
```

initial radial velocity:

```
v_radial = 15 * y^(1/6)   [m/s]
```

### toroidal distribution

particles distributed in torus coordinates (theta, phi):

```
r_tube = r_minor * sqrt(u(0,1))
x = (r_major + r_tube * cos(phi)) * cos(theta)
y = (r_major + r_tube * cos(phi)) * sin(theta)
z = r_tube * sin(phi)
```

### particle size distribution (log-normal)

```
d ~ lognormal(mu = ln(1e-4), sigma = 0.6)
```

clipped to [1 um, 2 mm].

### size-dependent activity

```
a = a_0 * (d / d_ref)^3
```

activity proportional to volume (d_ref = 100 um).

---

## summary table

| model                 | equation                  | purpose                        |
| --------------------- | ------------------------- | ------------------------------ |
| euler integration     | x(t+dt) = x(t) + v\*dt    | position update                |
| stokes' law           | v = 2*rho*g*r^2 / (9*mu)  | terminal settling velocity     |
| barometric formula    | rho(z) = rho_0\*exp(-z/h) | altitude-dependent air density |
| cunningham correction | c_c = f(kn)               | slip correction                |
| schiller-naumann      | v/(1 + 0.15\*re^0.687)    | drag correction for re > 1     |
| exponential decay     | v(t) = v_0\*exp(-t/tau)   | blast momentum dissipation     |
| langevin equation     | v_turb = sigma \* n(0,1)  | turbulent diffusion            |
| radioactive decay     | a(t) = a_0*exp(-lambda*t) | activity reduction             |
| scavenging            | p = 1 - exp(-lambda\*dt)  | wet deposition probability     |
