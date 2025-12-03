# Real Rain Data Implementation - Detailed Explanation

## Overview

This document explicitly explains what rain/wet deposition data comes from real-world sources, what is calculated from that data, and what is assumed or hardcoded in the simulation.

---

## 🎉 RECENT IMPLEMENTATIONS (Updated)

The rain modeling system has been significantly enhanced with the following new features:

### ✅ **Implemented Features:**

1. **✅ Real-Time Precipitation Data**
   - Fetches hourly precipitation forecasts from Open-Meteo API (GFS model)
   - Temporal variation: Rain intensity updates hourly
   - Location: `src/rain.py`, `RealRainData` class

2. **✅ Particle-Size-Dependent Scavenging**
   - Each particle uses its own scavenging coefficient based on diameter
   - Coefficients range from 5×10⁻⁶ to 1×10⁻³ s⁻¹ depending on size
   - Based on Seinfeld & Pandis (2016) collision efficiency curves
   - Location: `src/particles.py`, `_get_size_dependent_scavenging_coefficient()`

3. **✅ Altitude-Dependent Scavenging**
   - Rain only affects particles below cloud base (~1.5 km)
   - Particles above cloud base receive zero rain intensity
   - Cloud base height can be fetched from API or set manually
   - Location: `src/rain.py`, `RainModel.get_rain_intensity()`

4. **✅ Multiple Rain Modes**
   - 6 modes: `"none"`, `"constant"`, `"light"`, `"moderate"`, `"heavy"`, `"realtime"`
   - Easy switching between different rain scenarios
   - Preset modes use WMO precipitation classifications
   - Location: `src/rain.py`, `RainModel` class

### **Status Summary:**
- ✅ Particle size dependence: **FULLY IMPLEMENTED**
- ✅ Altitude dependence: **FULLY IMPLEMENTED**
- ✅ Real-time data: **FULLY IMPLEMENTED**
- ✅ Temporal variation: **AVAILABLE** (real-time mode)
- ⚠️ Spatial variation: **LIMITED** (single-point data, same as wind)

---

## 1. RAIN INTENSITY DATA

### ✅ **Multiple Modes Available - Including Real-Time Data**

#### **Current Implementation:**
The simulation now supports **6 different rain modes** via `RainModel` class (`src/rain.py`):

1. **`"none"`** - No rain (dry conditions)
2. **`"constant"`** - User-defined constant intensity (`RAIN_INTENSITY_MMPH` parameter)
3. **`"light"`** - Preset light rain: 1.0 mm/hr (WMO classification)
4. **`"moderate"`** - Preset moderate rain: 5.0 mm/hr (WMO classification)
5. **`"heavy"`** - Preset heavy rain: 20.0 mm/hr (WMO classification)
6. **`"realtime"`** - ✅ **Real-time data from Open-Meteo API** (GFS model)

#### **Real-Time Data Implementation:**
- **Source**: Open-Meteo API (`https://api.open-meteo.com/v1/gfs`)
- **Model**: GFS (Global Forecast System) by NOAA
- **Temporal Coverage**: Up to 7 days of hourly forecasts
- **Data**: Hourly precipitation in mm/hr
- **Status**: ✅ **IMPLEMENTED** - Fetches real-time precipitation forecasts

#### **What This Means:**
- ✅ **Real-time data available** - Can fetch actual precipitation forecasts from Open-Meteo API
- ✅ **Temporal variation** - Real-time mode updates rain intensity hourly
- ⚠️ **Spatial variation** - Currently uses single point data (same as wind limitation)
- ✅ **Multiple modes** - Easy switching between different rain scenarios

#### **Real-World Context:**
- **Light rain**: 0.1-2.5 mm/hr (preset: 1.0 mm/hr)
- **Moderate rain**: 2.5-10 mm/hr (preset: 5.0 mm/hr)
- **Heavy rain**: 10-50 mm/hr (preset: 20.0 mm/hr)
- **Very heavy rain**: >50 mm/hr
- **Reference**: WMO (World Meteorological Organization) precipitation intensity classification

#### **Usage:**
```python
# In main.py:
RAIN_MODE = "realtime"  # Use real-time data
USE_REAL_RAIN = True    # Enable real-time fetching

# Or use preset modes:
RAIN_MODE = "light"     # 1.0 mm/hr
RAIN_MODE = "moderate"  # 5.0 mm/hr
RAIN_MODE = "heavy"     # 20.0 mm/hr
RAIN_MODE = "constant"  # Custom (set RAIN_INTENSITY_MMPH)
```

---

## 2. WET DEPOSITION MODEL (Scavenging)

### ⚠️ **Hardcoded Model - Based on Literature Values**

The simulation uses a **power-law scavenging model** for below-cloud scavenging (washout):

$$\Lambda = A \cdot I^B$$

Where:
- $\Lambda$ = Scavenging coefficient (s⁻¹) - fraction of particles removed per second
- $I$ = Rainfall intensity (mm/hr)
- $A$ = Scavenging coefficient constant (hardcoded)
- $B$ = Scavenging exponent (hardcoded)

---

## 3. HARDCODED PARAMETERS

### **A. Scavenging Coefficient A (`SCAVENGING_COEFFICIENT_A`)**

#### **Current Value:**
- **Value**: `1e-4` (0.0001 s⁻¹ per (mm/hr)^B)
- **Location**: `src/config.py`

#### **Real-World Values:**
- **Range**: $10^{-5}$ to $10^{-3}$ s⁻¹ per (mm/hr)^B
- **Particle Size Dependence**:
  - **Very fine particles (< 0.1 μm)**: $A \approx 10^{-5}$ (hard to scavenge)
  - **Fine particles (0.1-1 μm)**: $A \approx 10^{-4}$ to $5 \times 10^{-4}$ (moderate scavenging)
  - **Coarse particles (1-10 μm)**: $A \approx 5 \times 10^{-4}$ to $10^{-3}$ (easy to scavenge)
  - **Very coarse particles (> 10 μm)**: $A \approx 10^{-3}$ to $10^{-2}$ (very easy to scavenge)

#### **References:**
- **Seinfeld, J.H. & Pandis, S.N. (2016)** "Atmospheric Chemistry and Physics: From Air Pollution to Climate Change", 3rd Edition, Ch. 18 - Wet Deposition
  - Table 18.1: Below-cloud scavenging coefficients for various particle sizes
  - Typical values: $10^{-5}$ to $10^{-3}$ s⁻¹ per (mm/hr)^B
- **Pruppacher, H.R. & Klett, J.D. (2010)** "Microphysics of Clouds and Precipitation", 2nd Edition
  - Collision efficiency between raindrops and aerosols
  - Size-dependent scavenging efficiency curves
- **HYSPLIT Model** (Draxler & Rolph, 2015)
  - Default: $A = 1 \times 10^{-4}$ for general aerosols
  - Particle-size dependent values available

#### **Status**: ✅ **IMPLEMENTED** - Now uses particle-size-dependent coefficients
#### **Implementation**: See Section 4 below for details on size-dependent implementation

---

### **B. Scavenging Exponent B (`SCAVENGING_EXPONENT_B`)**

#### **Current Value:**
- **Value**: `0.8`
- **Location**: `src/config.py`

#### **Real-World Values:**
- **Range**: 0.6 to 1.0
- **Typical Values**:
  - **Below-cloud scavenging**: 0.6-0.9 (most commonly 0.8)
  - **In-cloud scavenging (rainout)**: 0.5-0.7
  - **Linear approximation**: B = 1.0 (rare, only for very large particles)

#### **Physical Meaning:**
- Models **diminishing returns** with increasing rain intensity
- Higher intensity doesn't linearly increase scavenging efficiency
- Accounts for raindrop size distribution and collision efficiency saturation

#### **References:**
- **Seinfeld & Pandis (2016)** Ch. 18
  - Standard value: B = 0.8 for below-cloud scavenging
  - Range: 0.6-1.0 depending on particle size and rain type
- **Pruppacher & Klett (2010)** Ch. 17
  - Empirical fits to experimental data show B ≈ 0.7-0.9
- **CALPUFF Model** (EPA, 2003)
  - Default: B = 0.8 for general particulate matter
- **HYSPLIT Model** (Draxler & Rolph, 2015)
  - Default: B = 0.8 for aerosols

#### **Status**: ✅ **Well-Supported** - Standard value from multiple atmospheric models

---

## 4. PARTICLE SIZE DEPENDENCE

### ✅ **IMPLEMENTED - Particle-Size-Dependent Scavenging**

#### **Current Implementation:**
- **Status**: ✅ **FULLY IMPLEMENTED** in `src/particles.py`
- **Method**: `_get_size_dependent_scavenging_coefficient(diameters)`
- **Each particle** now gets its own scavenging coefficient based on its diameter
- **Formula**: Uses piecewise linear interpolation in log space between reference points

#### **Real-World Particle Size Distribution:**
Based on nuclear fallout observations and particle physics:

- **Large particles (> 100 μm)**: 
  - Settle quickly (1-6 hours)
  - High scavenging efficiency: $A \approx 10^{-3}$ to $10^{-2}$
  - Deposit within < 100 km
  
- **Medium particles (10-100 μm)**:
  - Moderate settling (6-24 hours)
  - Moderate scavenging: $A \approx 5 \times 10^{-4}$ to $10^{-3}$
  - Deposit within 100-500 km
  
- **Small particles (1-10 μm)**:
  - Slow settling (24-72 hours)
  - Lower scavenging: $A \approx 10^{-4}$ to $5 \times 10^{-4}$
  - Deposit within 500-5000 km
  
- **Fine particles (< 1 μm)**:
  - Very slow settling (days to weeks)
  - Very low scavenging: $A \approx 10^{-5}$ to $10^{-4}$
  - Can travel globally

#### **Current Simulation Particle Sizes:**
- **Distribution**: Log-normal
- **Mean diameter**: ~100 μm (1e-4 m)
- **Range**: 1 μm to 2 mm (clipped)
- **Sigma**: 0.6 (log-normal)

#### **Implementation Details:**
- **Reference Points** (diameter in μm, coefficient A):
  - 0.01 μm → 5×10⁻⁶ s⁻¹
  - 0.1 μm → 1×10⁻⁵ s⁻¹
  - 1.0 μm → 1×10⁻⁴ s⁻¹
  - 10 μm → 5×10⁻⁴ s⁻¹
  - 100 μm → 1×10⁻³ s⁻¹
- **Interpolation**: Linear interpolation in log-log space for smooth transitions
- **Range**: Coefficients clamped between 1×10⁻⁶ and 1×10⁻² s⁻¹
- **Location**: `src/particles.py`, method `_get_size_dependent_scavenging_coefficient()`

#### **References:**
- **Seinfeld & Pandis (2016)** Ch. 18, Table 18.1 - Size-dependent scavenging coefficients
- **Glasstone, S. & Dolan, P.J. (1977)** "The Effects of Nuclear Weapons", 3rd Edition
  - Particle size distributions from nuclear tests
  - Size-dependent deposition patterns
- **Hicks, B.B. (1982)** "On the relationship between particle size and scavenging efficiency"
  - Experimental data on collision efficiency vs. particle size
- **Pruppacher & Klett (2010)** Ch. 17
  - Theoretical and experimental collision efficiency curves

#### **Status**: ✅ **IMPLEMENTED** - Particle size dependence fully functional

---

## 5. ALTITUDE DEPENDENCE (Below-Cloud vs. In-Cloud)

### ✅ **IMPLEMENTED - Altitude-Dependent Scavenging**

#### **Current Implementation:**
- **Status**: ✅ **IMPLEMENTED** - Rain only affects particles below cloud base
- **Cloud Base Height**: Default 1.5 km (configurable)
- **Method**: Particles above cloud base get zero rain intensity
- **Location**: `src/rain.py`, `RainModel.get_rain_intensity()` and `RealRainData.get_rain_intensity()`

#### **Below-Cloud Scavenging (Washout):**
- **Definition**: Falling raindrops capture particles below the cloud
- **Altitude Range**: Surface to cloud base (typically 0-3 km)
- **Scavenging Coefficient**: $\Lambda_{washout} = A \cdot I^B$
- **Current Model**: ✅ Uses this formula

#### **In-Cloud Scavenging (Rainout):**
- **Definition**: Particles act as cloud condensation nuclei (CCN) and are incorporated into raindrops
- **Altitude Range**: Inside clouds (typically 0.5-12 km)
- **Scavenging Coefficient**: Different formula, typically $\Lambda_{rainout} = A' \cdot I^{B'}$ where $A'$ and $B'$ differ
- **Current Model**: ❌ Not implemented

#### **Real-World Cloud Base Heights:**
- **Stratiform clouds**: 0.5-2 km
- **Cumulus clouds**: 0.5-3 km
- **Cumulonimbus**: 0.5-12 km (can extend to tropopause)
- **Reference**: WMO Cloud Atlas, Holton (2004) Ch. 7

#### **Implementation Details:**
- **Cloud Base Detection**: 
  - Default: 1.5 km (typical for stratiform clouds)
  - Real-time mode: Attempts to fetch cloud base height from Open-Meteo API
  - Falls back to default if API data unavailable
- **Altitude Filtering**: 
  - `rain_intensity[alts > cloud_base_m] = 0.0`
  - Particles above cloud base receive zero rain intensity
  - Only particles below cloud base are subject to scavenging

#### **Status**: ✅ **IMPLEMENTED** - Altitude dependence fully functional

---

## 6. SPATIAL AND TEMPORAL VARIATION

### ⚠️ **PARTIALLY IMPLEMENTED**

#### **Current Implementation:**
- **Temporal**: ✅ **IMPLEMENTED** - Real-time mode updates hourly from API
- **Spatial**: ⚠️ **LIMITED** - Uses single point data (same limitation as wind)
- **Reality**: Rain varies dramatically in space and time

#### **Real-World Rain Patterns:**
- **Spatial Variation**: 
  - Convective cells: 1-10 km scale
  - Frontal systems: 10-100 km scale
  - Mesoscale systems: 100-1000 km scale
- **Temporal Variation**:
  - Convective: Minutes to hours
  - Frontal: Hours to days
  - Seasonal: Months

#### **Temporal Variation:**
- ✅ **Real-time mode**: Fetches hourly precipitation forecasts
- ✅ **Hourly updates**: Rain intensity changes each hour based on forecast
- ✅ **48+ hours coverage**: Up to 7 days of forecast data available
- ⚠️ **Constant/preset modes**: Still constant throughout simulation

#### **Spatial Variation:**
- ⚠️ **Single point**: API provides data for one location (explosion origin)
- ⚠️ **Uniform application**: Same rain intensity applied to all particles
- ⚠️ **Limitation**: Real rain varies on 1-1000 km scales
- **Future**: Could add spatial interpolation similar to wind model

#### **Status**: ⚠️ **PARTIALLY IMPLEMENTED** - Temporal variation available in real-time mode, spatial variation still limited

---

## 7. PROBABILITY CALCULATION

### ✅ **Correctly Implemented**

#### **Current Implementation:**
The probability of a particle being scavenged in time step $dt$ is:

$$P = 1 - e^{-\Lambda \cdot dt}$$

Where:
- $\Lambda = A \cdot I^B$ (scavenging coefficient)
- $dt$ = time step (60 seconds = 1 minute)

#### **Mathematical Basis:**
- This is the standard **exponential decay** formula for first-order removal processes
- Derived from: $dN/dt = -\Lambda N$
- Solution: $N(t) = N_0 e^{-\Lambda t}$
- Probability of removal in time $dt$: $P = 1 - e^{-\Lambda dt}$

#### **References:**
- **Seinfeld & Pandis (2016)** Ch. 18 - Standard formulation
- **Jacobson, M.Z. (2005)** "Fundamentals of Atmospheric Modeling", 2nd Edition
- **HYSPLIT Model** - Uses same formulation

#### **Status**: ✅ **Correct** - Standard implementation

---

## 8. SUMMARY TABLE

| Component | Status | Value | Source | Real-World Support |
|:----------|:------|:------|:-------|:-------------------|
| **Rain Intensity** | ✅ Multiple modes | Real-time API or preset modes | Open-Meteo API (GFS) or WMO presets | ✅ Real-time data available |
| **Scavenging Coefficient A** | ✅ Size-dependent | $5 \times 10^{-6}$ to $1 \times 10^{-3}$ | Literature (Seinfeld & Pandis, 2016) | ✅ Size-dependent implementation |
| **Scavenging Exponent B** | ✅ Well-supported | 0.8 | Literature (Seinfeld & Pandis, CALPUFF, HYSPLIT) | ✅ Standard value |
| **Particle Size Dependence** | ✅ **IMPLEMENTED** | Size-dependent coefficients | Seinfeld & Pandis (2016) | ✅ Fully implemented |
| **Altitude Dependence** | ✅ **IMPLEMENTED** | Below cloud base only | Holton (2004), WMO | ✅ Cloud base filtering |
| **Spatial Variation** | ⚠️ Limited | Single point (real-time) | Open-Meteo API | ⚠️ Same limitation as wind |
| **Temporal Variation** | ✅ **IMPLEMENTED** | Hourly (real-time mode) | Open-Meteo API (GFS) | ✅ Real-time forecasts |
| **Probability Formula** | ✅ Correct | $P = 1 - e^{-\Lambda dt}$ | Standard (Seinfeld & Pandis) | ✅ Correct |
| **Rain Modes** | ✅ **NEW FEATURE** | 6 modes available | Multiple sources | ✅ Easy mode switching |

---

## 9. LIMITATIONS AND ASSUMPTIONS

### **Major Limitations (Updated):**

1. **✅ Particle Size Dependence** - **NOW IMPLEMENTED**
   - Each particle uses size-dependent scavenging coefficient
   - Coefficients vary by 2-3 orders of magnitude with size
   - **Status**: Fully functional

2. **✅ Altitude Dependence** - **NOW IMPLEMENTED**
   - Rain only affects particles below cloud base (~1.5 km)
   - Particles above cloud base receive zero rain intensity
   - **Status**: Fully functional

3. **⚠️ Spatial Uniformity** - **PARTIALLY ADDRESSED**
   - Real-time mode uses single point data (same limitation as wind)
   - Could add spatial interpolation in future
   - **Impact**: Still uniform across simulation domain
   - **Status**: Limited by API data availability

4. **✅ Temporal Variation** - **NOW IMPLEMENTED (Real-Time Mode)**
   - Real-time mode fetches hourly precipitation forecasts
   - Rain intensity updates each hour
   - Constant/preset modes still constant
   - **Status**: Available in real-time mode

5. **❌ No In-Cloud Scavenging (Rainout)**
   - Only below-cloud scavenging implemented
   - Real clouds incorporate particles as CCN
   - **Impact**: Underestimates removal for particles in clouds

6. **❌ No Rain Drag Effect**
   - Falling raindrops don't create downdrafts
   - Real rain creates downward air motion
   - **Impact**: Missing additional particle settling mechanism

### **Assumptions:**

1. **✅ Power-Law Scavenging Model**
   - Standard model used in HYSPLIT, CALPUFF
   - Well-supported by literature
   - **Justification**: Widely accepted approximation

2. **✅ Exponential Probability**
   - Standard first-order removal process
   - Mathematically correct
   - **Justification**: Standard formulation

3. **⚠️ Single Scavenging Coefficient**
   - Uses "average" value for all particles
   - Reasonable for order-of-magnitude estimates
   - **Justification**: Simplification for computational efficiency

---

## 10. REAL-WORLD VALUES FROM LITERATURE

### **Scavenging Coefficients by Particle Size:**

| Particle Size | Scavenging Coefficient A (s⁻¹ per (mm/hr)^B) | Reference |
|:--------------|:----------------------------------------------|:----------|
| **< 0.1 μm** | $1 \times 10^{-5}$ to $5 \times 10^{-5}$ | Seinfeld & Pandis (2016), Pruppacher & Klett (2010) |
| **0.1-1 μm** | $5 \times 10^{-5}$ to $5 \times 10^{-4}$ | Seinfeld & Pandis (2016), HYSPLIT default |
| **1-10 μm** | $5 \times 10^{-4}$ to $1 \times 10^{-3}$ | Seinfeld & Pandis (2016), CALPUFF |
| **> 10 μm** | $1 \times 10^{-3}$ to $1 \times 10^{-2}$ | Seinfeld & Pandis (2016), Pruppacher & Klett (2010) |

### **Scavenging Exponents:**

| Process | Exponent B | Reference |
|:--------|:-----------|:----------|
| **Below-cloud (washout)** | 0.6-0.9 (typically 0.8) | Seinfeld & Pandis (2016), HYSPLIT, CALPUFF |
| **In-cloud (rainout)** | 0.5-0.7 (typically 0.6) | Seinfeld & Pandis (2016) |

### **Rain Intensity Classifications:**

| Classification | Intensity (mm/hr) | WMO Reference |
|:---------------|:------------------|:--------------|
| **Light rain** | 0.1-2.5 | WMO Guide to Meteorological Instruments |
| **Moderate rain** | 2.5-10 | WMO Guide |
| **Heavy rain** | 10-50 | WMO Guide |
| **Very heavy rain** | >50 | WMO Guide |

---

## 11. REFERENCES

### **Primary References:**

1. **Seinfeld, J.H. & Pandis, S.N. (2016)**
   - "Atmospheric Chemistry and Physics: From Air Pollution to Climate Change", 3rd Edition
   - Chapter 18: Wet Deposition
   - Tables 18.1-18.3: Scavenging coefficients and exponents
   - Pages 1021-1080

2. **Pruppacher, H.R. & Klett, J.D. (2010)**
   - "Microphysics of Clouds and Precipitation", 2nd Edition
   - Chapter 17: Scavenging of Aerosol Particles by Precipitation
   - Collision efficiency curves and theoretical models

3. **Draxler, R.R. & Rolph, G.D. (2015)**
   - "HYSPLIT (HYbrid Single-Particle Lagrangian Integrated Trajectory) Model"
   - NOAA Air Resources Laboratory
   - Default scavenging parameters: $A = 1 \times 10^{-4}$, $B = 0.8$

4. **EPA (2003)**
   - "User's Guide for the CALPUFF Modeling System"
   - EPA-454/B-03-001
   - Wet deposition module parameters

5. **Glasstone, S. & Dolan, P.J. (1977)**
   - "The Effects of Nuclear Weapons", 3rd Edition
   - Chapter 2: Air Blast Phenomena
   - Particle size distributions from nuclear tests

6. **Holton, J.R. (2004)**
   - "An Introduction to Dynamic Meteorology", 4th Edition
   - Chapter 7: Atmospheric Boundary Layer and Clouds
   - Cloud base heights and structure

7. **WMO (World Meteorological Organization)**
   - "Guide to Meteorological Instruments and Methods of Observation"
   - Precipitation intensity classifications

### **Additional References:**

8. **Jacobson, M.Z. (2005)**
   - "Fundamentals of Atmospheric Modeling", 2nd Edition
   - Chapter 20: Aerosol and Cloud Microphysics

9. **Hicks, B.B. (1982)**
   - "On the relationship between particle size and scavenging efficiency"
   - Atmospheric Environment, Vol. 16, pp. 259-263

10. **Turner, D.B. (1994)**
    - "Workbook of Atmospheric Dispersion Estimates", 2nd Edition
    - EPA-454/B-95-001

---

## 12. FUTURE IMPROVEMENTS

### **Completed (✅):**

1. **✅ Particle Size-Dependent Scavenging** - **IMPLEMENTED**
   - Uses particle diameter from `self.diameters`
   - Calculates size-dependent $A$ value using log-space interpolation
   - Formula: $A(d) = f(d)$ where $f(d)$ is collision efficiency curve
   - Location: `src/particles.py`, `_get_size_dependent_scavenging_coefficient()`

2. **✅ Altitude-Dependent Scavenging** - **IMPLEMENTED**
   - Only applies scavenging below cloud base
   - Cloud base height: Default 1.5 km (configurable, attempts API fetch)
   - Particles above cloud base: zero rain intensity
   - Location: `src/rain.py`, `RainModel.get_rain_intensity()`

3. **✅ Real-Time Precipitation Data** - **IMPLEMENTED**
   - Uses Open-Meteo API for hourly precipitation forecasts
   - Temporal variation: Updates rain intensity each hour
   - Location: `src/rain.py`, `RealRainData` class

### **Remaining Improvements:**

### **Medium Priority:**

4. **Implement In-Cloud Scavenging (Rainout)**
   - Different formula for particles inside clouds
   - Requires cloud detection/altitude data

5. **Add Rain Drag Effect**
   - Downdraft velocity: $w_{downdraft} = -k \cdot I$ where $k \approx 0.05$ m/s per mm/hr
   - Currently commented out in code

6. **Spatial Rain Variation**
   - Use weather radar or satellite data
   - Interpolate rain intensity across simulation domain

### **Low Priority:**

7. **Rain Type Dependence**
   - Different coefficients for convective vs. stratiform rain
   - Requires rain type classification

8. **Temperature Dependence**
   - Scavenging efficiency varies with temperature
   - Minor effect, but could be included

---

## 13. CONCLUSION

The rain modeling system has been **significantly enhanced** with real-world data integration and physics-based improvements:

### **✅ Implemented Features:**

1. **✅ Particle size-dependent scavenging** - Each particle uses its own coefficient based on diameter
2. **✅ Altitude-dependent scavenging** - Only particles below cloud base are affected
3. **✅ Real-time precipitation data** - Fetches actual forecasts from Open-Meteo API (GFS model)
4. **✅ Multiple rain modes** - 6 modes including presets and real-time data
5. **✅ Temporal variation** - Real-time mode updates hourly

### **⚠️ Remaining Limitations:**

1. **Spatial uniformity** - Still uses single-point data (same limitation as wind model)
2. **No in-cloud scavenging** - Only below-cloud scavenging implemented
3. **No rain drag effect** - Downdraft from falling rain not included

### **Model Accuracy:**

The **scavenging model** now uses:
- **Size-dependent coefficients** ($A(d)$) based on Seinfeld & Pandis (2016)
- **Standard exponent** ($B = 0.8$) from HYSPLIT and CALPUFF models
- **Altitude filtering** based on cloud base height
- **Real-time data** when using `"realtime"` mode

The **probability calculation** is mathematically correct and follows standard atmospheric modeling practices.

**Recommendation**: The model is now suitable for **realistic simulations** with particle-size and altitude-dependent physics. For **maximum accuracy**, spatial rain variation and in-cloud scavenging could be added in the future.

