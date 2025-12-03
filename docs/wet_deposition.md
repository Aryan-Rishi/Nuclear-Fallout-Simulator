# wet deposition model

assumptions and scientific basis for the rain scavenging physics.

---

## scavenging formula

standard power-law approximation for the scavenging coefficient (lambda, units: s^-1):

```
lambda = a * i^b
```

where:
- i = rainfall intensity in mm/hr
- a and b are empirical constants

this formula is used in atmospheric dispersion models (e.g. calpuff, hysplit).

---

## parameters

### coefficient a

- **value used:** 1e-4 (0.0001)
- **scientific range:** 1e-5 to 1e-3 depending on particle size
  - 1e-5: very fine particles (hard to catch)
  - 1e-3: large particles (easy to catch)
- **status:** general approximation for sub-micron to micron-sized aerosols

### exponent b

- **value used:** 0.8
- **scientific range:** 0.6 to 1.0
- **status:** standard default value for general particulate matter

---

## removal probability

probability of a particle being scavenged in time dt:

```
p = 1 - exp(-lambda * dt)
```

particles are stochastically removed if a uniform random sample u(0,1) < p.

---

## assumptions and limitations

| aspect              | implementation          | limitation                                  |
| ------------------- | ----------------------- | ------------------------------------------- |
| scavenging type     | washout only            | rainout (in-cloud) not modelled             |
| particle size       | single coefficient      | real scavenging is size-dependent           |
| cloud geometry      | affects all altitudes   | should only affect particles below cloud    |

---

## references

- calpuff modelling system documentation
- hysplit user's guide
- seinfeld & pandis (2006) atmospheric chemistry and physics
