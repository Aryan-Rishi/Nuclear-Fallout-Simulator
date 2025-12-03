# Wet Deposition Model: Assumptions and Scientific Basis

This document details the assumptions behind the "wet deposition" (rain) physics implemented in the simulation, specifically the "washout" scavenging model.

## 1. The Scavenging Formula
We use the standard power-law approximation for the **scavenging coefficient** ($\Lambda$, units: $s^{-1}$), which represents the fraction of particles removed from the air per second.

$$ \Lambda = A \cdot I^B $$

Where:
- $I$ is the rainfall intensity in mm/hr.
- $A$ and $B$ are empirical constants.

This formula is widely used in atmospheric dispersion models (e.g., CALPUFF, HYSPLIT) to approximate the complex interaction between raindrops and aerosols.

---

## 2. Variable Assumptions

### Coefficient A (`SCAVENGING_COEFFICIENT_A`)
*   **Value Used**: `1e-4` ($0.0001$)
*   **Scientific Context**: 
    *   This value is a **general approximation** for sub-micron to micron-sized aerosols (typical of stabilized fallout clouds).
    *   **Scientific Range**: Empirical studies show $A$ varies widely between $10^{-5}$ and $10^{-3}$ depending on particle size.
        *   $10^{-5}$: Very fine particles (hard to catch).
        *   $10^{-3}$: Large particles (easy to catch).
    *   **Verdict**: **Scientifically Reasonable but Simplified**. It assumes a "standard" particle size distribution rather than calculating efficiency for each specific particle diameter.

### Exponent B (`SCAVENGING_EXPONENT_B`)
*   **Value Used**: `0.8`
*   **Scientific Context**: 
    *   This exponent models how scavenging efficiency does not scale linearly with rain intensity (diminishing returns).
    *   **Scientific Range**: Literature values typically range from `0.6` to `1.0`.
    *   **Verdict**: **Accurate**. `0.8` is a standard default value in many dispersion models for general particulate matter.

### Washout vs. Rainout
*   **Assumption**: The model currently simulates **Washout** (below-cloud scavenging) only.
*   **Scientific Context**: 
    *   **Rainout**: Particles inside the cloud acting as condensation nuclei.
    *   **Washout**: Falling raindrops hitting particles below the cloud.
*   **Limitation**: We apply the scavenging probability to *all* active particles, essentially treating the entire simulation volume as being "under" or "inside" the rain. We do not currently distinguish between particles above vs. below the cloud base.
*   **Verdict**: **Hardcoded Approximation**. In reality, particles above the cloud tops would not be scavenged until they fell into the rain layer.

---

## 3. Implementation Summary
| Variable | Value | Type | Accuracy |
| :--- | :--- | :--- | :--- |
| `SCAVENGING_COEFFICIENT_A` | `1e-4` | Constant | Standard approximation for generic aerosols. |
| `SCAVENGING_EXPONENT_B` | `0.8` | Constant | Scientifically standard. |
| `RAIN_INTENSITY_MMPH` | User-defined | Variable | Realistic (e.g., 5.0 mm/hr is moderate rain). |
| Particle Size Effect | Ignored | Simplification | **Hardcoded**. Real scavenging is highly size-dependent. |
| Cloud Geometry | Ignored | Simplification | **Hardcoded**. Rain is assumed to affect all altitudes equally. |

---

## 4. Future Improvements (Not Yet Implemented)

### Rain Drag (Physical Down-Draft)
*   **Concept**: Falling raindrops physically drag the surrounding air downwards, creating a downdraft that accelerates particle settling even if they aren't "captured" by the water droplets.
*   **Current Status**: **Commented Out**.
*   **Implementation**: `w_total -= (rain_mmph * 0.05)`
*   **Reasoning**: This requires tuning. If set too high, it artificially forces all particles to the ground instantly, masking the stochastic nature of scavenging. It is preserved in the codebase for future tuning.
