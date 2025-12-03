# toroidal cloud physics

summary of the mushroom cloud initialisation model and corrections applied.

---

## cloud shape

mushroom clouds have a toroidal vortex structure (donut shape) where particles concentrate in a ring, not a solid cylinder.

the toroidal coordinates (theta, phi) are used:
- theta = angle around the major circle (0 to 2*pi)
- phi = angle around the minor circle (0 to 2*pi)

```python
r_from_center = r_major + r_tube * cos(phi)
x = r_from_center * cos(theta)
y = r_from_center * sin(theta)
z = r_tube * sin(phi)
```

---

## scaling laws

based on glasstone & dolan (1977) "the effects of nuclear weapons".

### cap height

```
h_cap = 12500 * y^0.25   [metres]
```

| yield    | calculated height | actual (approx)    |
| -------- | ----------------- | ------------------ |
| 1 mt     | 12.5 km           | ~12 km             |
| 15 mt    | 22.3 km           | ~25 km             |
| 50 mt    | 33.2 km           | ~64 km (airburst)  |

note: lower values for surface bursts vs airbursts.

### cloud radius

```
r_cloud = 3000 * y^(1/3)   [metres]
```

volume scales as y, so radius ~ y^(1/3).

### initial velocity

```
v_radial = 15 * y^(1/6)   [m/s]
```

for 50 mt: ~25 m/s (plus vortex circulation).

---

## torus parameters

- major radius r = r_cloud * 0.6
- minor radius r = h_cap - h_stem
- h_stem = h_cap * 0.4

particles distributed with uniform volume distribution within the tube:

```python
u = uniform(0, 1)
r_tube = r_minor * sqrt(u)
```

---

## validation

the scaling laws are validated against:

1. castle bravo (15 mt, 1954): fallout extended ~500 km downwind
2. nuclear test data: height scaling h ~ y^0.25
3. physics: stokes' drag dominates vertical motion after 1-2 hours

---

## references

glasstone, s., & dolan, p. j. (1977). the effects of nuclear weapons (3rd ed.). chapter 2 and chapter 9.
