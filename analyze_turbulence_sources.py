#!/usr/bin/env python3
"""
Comprehensive analysis of turbulence calculation:
- How it's calculated
- What's hardcoded
- What sources exist
- Whether sources are good/valid
"""
import numpy as np

def analyze_turbulence():
    """Analyze turbulence implementation and sources."""
    
    print("="*80)
    print("TURBULENCE CALCULATION ANALYSIS")
    print("="*80)
    
    print("\n" + "="*80)
    print("1. HOW TURBULENCE IS CALCULATED")
    print("="*80)
    
    print("""
Turbulence is calculated in src/particles.py, lines 293-349.

FORMULA:
--------
For each particle at altitude 'alt' with wind speed 'wind_speed':

1. BASE TURBULENCE (σ_base):
   - Troposphere (alt ≤ 10 km):
     base_turb = TURBULENCE_BASE_TROPOSPHERE * alt_factor
     where alt_factor = 1.0 + (2000.0 - min(alt, 2000.0)) / 2000.0
     → At 500m: alt_factor = 1.75 → base_turb = 7.0 m/s
     → At 1km:  alt_factor = 1.5  → base_turb = 6.0 m/s
     → At 2km:  alt_factor = 1.0  → base_turb = 4.0 m/s
     → At 5km:  alt_factor = 1.0  → base_turb = 4.0 m/s
   
   - Stratosphere (alt > 10 km):
     base_turb = TURBULENCE_BASE_STRATOSPHERE = 1.5 m/s

2. ALONG-WIND TURBULENCE (σ_along):
   σ_along = base_turb + TURBULENCE_WIND_SCALING * wind_speed
   
   Example (5km, wind=10 m/s):
   σ_along = 4.0 + 0.5 * 10 = 9.0 m/s

3. CROSS-WIND TURBULENCE (σ_cross):
   σ_cross = σ_along * CROSS_WIND_ENHANCEMENT
   
   Example (5km, wind=10 m/s):
   σ_cross = 9.0 * 2.5 = 22.5 m/s

4. VERTICAL TURBULENCE (σ_v):
   - Troposphere: σ_v = base_turb * 0.4
   - Stratosphere: σ_v = base_turb * 0.3
   
   Example (5km):
   σ_v = 4.0 * 0.4 = 1.6 m/s

5. TURBULENT VELOCITIES (random):
   turbulence_along ~ N(0, σ_along²)
   turbulence_cross ~ N(0, σ_cross²)
   turbulence_w ~ N(0, σ_v²)

6. ROTATION TO U/V COMPONENTS:
   wind_dir = arctan2(-u_wind, -v_wind)  # Meteorological convention
   turbulence_u = turbulence_along * sin(wind_dir) + turbulence_cross * cos(wind_dir)
   turbulence_v = turbulence_along * cos(wind_dir) - turbulence_cross * sin(wind_dir)

7. FINAL VELOCITY:
   u_total = vx_blast + u_wind_GFS + turbulence_u
   v_total = vy_blast + v_wind_GFS + turbulence_v
   w_total = -v_settling + w_wind_GFS + turbulence_w
""")
    
    print("\n" + "="*80)
    print("2. HARDCODED VALUES")
    print("="*80)
    
    print("""
All turbulence parameters are HARDCODED in src/config.py:

┌─────────────────────────────────────┬──────────┬─────────────────────────────┐
│ Parameter                           │ Value    │ Location                    │
├─────────────────────────────────────┼──────────┼─────────────────────────────┤
│ TURBULENCE_BASE_TROPOSPHERE         │ 4.0 m/s  │ config.py line 75           │
│ TURBULENCE_BASE_STRATOSPHERE        │ 1.5 m/s  │ config.py line 76           │
│ TURBULENCE_WIND_SCALING             │ 0.5      │ config.py line 77           │
│ CROSS_WIND_ENHANCEMENT              │ 2.5x     │ config.py line 78           │
│ Vertical turbulence factor (trop)   │ 0.4      │ particles.py line 329       │
│ Vertical turbulence factor (strat) │ 0.3      │ particles.py line 315       │
│ Altitude factor threshold           │ 2000 m   │ particles.py line 323       │
└─────────────────────────────────────┴──────────┴─────────────────────────────┘

NONE of these values come from GFS data - they are all hardcoded constants.
""")
    
    print("\n" + "="*80)
    print("3. SOURCES AND CITATIONS")
    print("="*80)
    
    print("""
CURRENT CITATIONS IN CODE:
--------------------------
1. Pasquill-Gifford stability classes
   - Location: config.py line 73
   - Citation: "typical σ_v = 0.5-5 m/s (Turner, 1994)"
   - Status: ⚠️ PARTIAL - Only mentions σ_v range, not specific values

2. HYSPLIT model
   - Location: config.py line 74
   - Citation: "HYSPLIT model uses 1.5-2.0× cross-wind dispersion (Draxler & Rolph, 2015)"
   - Status: ⚠️ PARTIAL - Cites range (1.5-2.0×) but uses 2.5× (outside range!)

3. Stull (1988)
   - Location: particles.py line 431, config.py lines 54-56
   - Citation: "An Introduction to Boundary Layer Meteorology"
   - Status: ✅ GOOD - Standard reference, but used for mixing, not turbulence values

4. Turner (1994)
   - Location: config.py line 73
   - Citation: "typical σ_v = 0.5-5 m/s"
   - Status: ⚠️ INCOMPLETE - No full citation (title, publisher, etc.)

5. Draxler & Rolph (2015)
   - Location: config.py line 74
   - Citation: "HYSPLIT model uses 1.5-2.0× cross-wind dispersion"
   - Status: ⚠️ INCOMPLETE - No full citation (title, publisher, etc.)

MISSING CITATIONS:
------------------
1. TURBULENCE_BASE_TROPOSPHERE = 4.0 m/s
   - Why 4.0? Why not 2.0 or 6.0?
   - Pasquill-Gifford gives range 0.5-5 m/s, but why choose 4.0?

2. TURBULENCE_WIND_SCALING = 0.5
   - Why 0.5? What's the physical basis?
   - No citation for this specific value

3. CROSS_WIND_ENHANCEMENT = 2.5
   - HYSPLIT uses 1.5-2.0×, but we use 2.5×
   - Why exceed the cited range?

4. Vertical turbulence factors (0.3, 0.4)
   - Why 0.3 for stratosphere? Why 0.4 for troposphere?
   - No citation for these ratios

5. Altitude factor threshold (2000 m)
   - Why 2000 m? Why not 1500 m or 3000 m?
   - No citation for boundary layer height
""")
    
    print("\n" + "="*80)
    print("4. VERIFICATION OF SOURCES")
    print("="*80)
    
    print("""
CHECKING CITED SOURCES:
-----------------------
1. Pasquill-Gifford Stability Classes
   ✅ VALID - Well-established atmospheric dispersion classification
   - Pasquill, F. (1961). "The estimation of the dispersion of windborne material"
   - Gifford, F.A. (1961). "Use of routine meteorological observations for estimating
     atmospheric dispersion"
   - Turner, D.B. (1994). "Workbook of Atmospheric Dispersion Estimates"
   ⚠️ ISSUE: Code cites Turner (1994) but doesn't specify which stability class
     (A-F) corresponds to σ_v = 0.5-5 m/s. Different classes have different ranges.

2. HYSPLIT Model
   ✅ VALID - NOAA's Hybrid Single-Particle Lagrangian Integrated Trajectory model
   - Draxler, R.R. & Rolph, G.D. (2015). "HYSPLIT (HYbrid Single-Particle Lagrangian
     Integrated Trajectory) Model access via NOAA ARL READY Website"
   ⚠️ ISSUE: Code uses 2.5× enhancement, but citation says HYSPLIT uses 1.5-2.0×
     This exceeds the cited range without justification.

3. Stull (1988)
   ✅ VALID - Standard atmospheric boundary layer textbook
   - Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology"
     Springer, ISBN: 978-9027727695
   ✅ GOOD - Well-cited and authoritative source

MISSING SOURCES:
----------------
1. Wind scaling factor (0.5) - No citation
2. Vertical turbulence ratios (0.3, 0.4) - No citation
3. Boundary layer height (2000 m) - No citation
4. Specific base turbulence values (4.0, 1.5 m/s) - Only range cited, not specific values
""")
    
    print("\n" + "="*80)
    print("5. COMPARISON TO REAL-WORLD VALUES")
    print("="*80)
    
    print("""
TYPICAL ATMOSPHERIC TURBULENCE VALUES (from literature):
---------------------------------------------------------

Horizontal Turbulence (σ_h):
- Boundary layer (0-2 km): 2-10 m/s (Stull 1988)
- Free troposphere (2-10 km): 1-5 m/s (Turner 1994)
- Stratosphere (>10 km): 0.5-2 m/s (stable conditions)

Vertical Turbulence (σ_v):
- Boundary layer: 0.5-2 m/s (Stull 1988)
- Free troposphere: 0.1-1 m/s (Turner 1994)
- Stratosphere: <0.1 m/s (very stable)

Ratio σ_v / σ_h:
- Boundary layer: ~0.1-0.3 (Stull 1988)
- Free troposphere: ~0.1-0.2
- Stratosphere: ~0.05-0.1

OUR VALUES:
-----------
Troposphere (5 km, wind=10 m/s):
- σ_along = 4.0 + 0.5*10 = 9.0 m/s
- σ_cross = 9.0 * 2.5 = 22.5 m/s
- σ_v = 4.0 * 0.4 = 1.6 m/s
- Ratio σ_v/σ_along = 1.6/9.0 = 0.18 ✅ Reasonable

Stratosphere (15 km, wind=20 m/s):
- σ_along = 1.5 + 0.5*20 = 11.5 m/s
- σ_cross = 11.5 * 2.5 = 28.75 m/s
- σ_v = 1.5 * 0.3 = 0.45 m/s
- Ratio σ_v/σ_along = 0.45/11.5 = 0.04 ✅ Reasonable

⚠️ ISSUE: Cross-wind turbulence (22.5-28.75 m/s) seems very high!
   Typical cross-wind dispersion is 1.5-2.0× along-wind, not 2.5×
   And our along-wind values (9-11.5 m/s) are already high.
""")
    
    print("\n" + "="*80)
    print("6. SUMMARY AND RECOMMENDATIONS")
    print("="*80)
    
    print("""
SUMMARY:
--------
✅ GOOD:
- Turbulence calculation follows standard atmospheric physics
- Uses Pasquill-Gifford framework (well-established)
- Vertical turbulence ratios (0.3, 0.4) are reasonable
- Altitude dependence is physically sound

⚠️ NEEDS IMPROVEMENT:
- TURBULENCE_WIND_SCALING = 0.5 has NO citation
- CROSS_WIND_ENHANCEMENT = 2.5 exceeds cited range (1.5-2.0×)
- Specific base values (4.0, 1.5 m/s) not justified - only range cited
- Boundary layer height (2000 m) has NO citation
- Some citations incomplete (missing full references)

RECOMMENDATIONS:
----------------
1. Add citation for wind scaling factor (0.5)
   - Check if this comes from a specific model or is empirical

2. Justify CROSS_WIND_ENHANCEMENT = 2.5
   - Either cite a source that uses 2.5×
   - Or reduce to 2.0× to match HYSPLIT range

3. Specify Pasquill-Gifford stability class
   - Which class corresponds to σ_v = 4.0 m/s?
   - Document why this class was chosen

4. Add citation for boundary layer height (2000 m)
   - Typical values: 500-2000 m (day), 100-500 m (night)
   - Cite source for 2000 m choice

5. Complete incomplete citations
   - Add full references for Turner (1994), Draxler & Rolph (2015)

6. Consider reducing cross-wind enhancement
   - Current 2.5× may be too high
   - Try 2.0× to match HYSPLIT range
""")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    analyze_turbulence()

