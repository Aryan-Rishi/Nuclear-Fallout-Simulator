# physics constants
R_EARTH = 6371000.0  # meters
AIR_DENSITY = 1.225  # kg/m^3 (sea level approx)
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) (air at 15c)
PARTICLE_DENSITY = 2500.0  # kg/m^3 (typical for soil/ash)
GRAVITY = 9.81  # m/s^2
DRAG_COEFFICIENT = 0.002  # atmospheric drag coefficient (1/s)
DEFAULT_YIELD_KT = 10.0  # kilotons
# Earth's rotation rate (rad/s)
# Reference: Holton (2004) "An Introduction to Dynamic Meteorology", Ch. 1
# Ω = 2π / (24 * 3600) ≈ 7.292 × 10^-5 rad/s
OMEGA_EARTH = 7.292115e-5  # rad/s (Earth's angular velocity)

# radioactive decay constants
# a(t) = a0 * exp(-lambda * t)
# half-life of approx 24 hours for visualization purposes
# lambda = ln(2) / t_half = 0.693 / 86400 approx 8.02e-6
DECAY_CONSTANT_LAMBDA = 8.02e-6
INITIAL_ACTIVITY_BQ = 1.0e6  # base initial activity per unit mass/volume reference (becquerels)

# Wet Deposition (Rain) Constants
# Lambda = A * I^B (I in mm/hr)
# References:
# - Scavenging coefficient A: Seinfeld & Pandis (2016) "Atmospheric Chemistry and Physics", Ch. 18
#   Typical range: 1e-5 to 1e-3 depending on particle size (1e-4 is standard for 0.1-1 μm particles)
# - Scavenging exponent B: Standard value 0.8 for below-cloud scavenging (Seinfeld & Pandis, HYSPLIT, CALPUFF)
#   Range: 0.6-1.0 (0.8 is most common)
# - Note: Current implementation uses single value for all particles (size-independent)
#   Real scavenging is highly particle-size dependent (see REAL_RAIN_DATA_EXPLANATION.md)
SCAVENGING_COEFFICIENT_A = 1e-4  # Typical value for aerosol scavenging (Seinfeld & Pandis, 2016; HYSPLIT default)
SCAVENGING_EXPONENT_B = 0.8  # Standard exponent for below-cloud scavenging (Seinfeld & Pandis, 2016; CALPUFF, HYSPLIT)

# Simulation Constants
DT = 60.0  # Time step in seconds (1 minute)
MAX_TIME_STEPS = 1440  # 24 hours (realistic fallout timeframe for local deposition)
# Most fallout deposits within 6-24 hours for surface/near-surface bursts

# Wind Model Configuration
# References (all values backed by meteorological sources):
# - Surface winds: Typical 5-15 m/s over UK (UK Met Office climatology)
#   Source: UK Met Office - typical UK surface winds 5-15 m/s, highly variable direction
#   https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind
# - Ekman spiral: 15-30° rotation in boundary layer (Holton, 2004)
#   Source: Holton (2004) "An Introduction to Dynamic Meteorology", Ch. 5
#   Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
#   ISBN: 978-0123540157
#   Typical Ekman spiral rotation: 15-30° in boundary layer, ~15° per km is standard
# - Wind shear: 0.15 m/s per km in boundary layer (Holton, 2004)
#   Source: Holton (2004) Ch. 5 - typical boundary layer wind shear ~0.15 m/s per km
#   Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
#   ISBN: 978-0123540157
# - Jet stream: 30-60 m/s at 9km (300mb), westerly but meanders ±30° (UK Met Office, NOAA)
#   Source: UK Met Office, NOAA NWS - Jet stream at 300mb typically 30-60 m/s over UK
#   UK Met Office: https://www.metoffice.gov.uk/weather/learn-about/weather/types-of-weather/wind/what-is-the-jet-stream
#   NOAA NWS: https://www.weather.gov/jetstream/jetstream
#   Jet stream meanders due to Rossby waves (Holton, 2004)
#   Holton, J.R. (2004). "An Introduction to Dynamic Meteorology" (4th ed.). Academic Press.
# - Surface roughness: 0.1 m typical for open terrain (Stull, 1988)
#   Source: Stull (1988) "An Introduction to Boundary Layer Meteorology"
#   Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
#   ISBN: 978-9027727688
#   https://link.springer.com/book/10.1007/978-94-009-3027-8
# Default wind mode now uses real GFS data when available.
# Synthetic wind mode has been removed to ensure wind comes either from:
# - GFS ("realtime"), or
# - Simple user-specified constant profile ("constant"), or
# - No wind ("none").
WIND_MODE = "realtime"  # Options: "realtime", "constant", "none"
DEFAULT_WIND_SPEED = 10.0  # m/s at surface (typical UK surface wind, UK Met Office climatology)
DEFAULT_WIND_DIRECTION = 270.0  # degrees (0=N, 90=E, 180=S, 270=W) - user-specified, not forced
WIND_SHEAR_COEFFICIENT = 0.15  # Wind speed increase per km altitude (m/s per km) - Holton (2004) Ch. 5
WIND_DIRECTION_ROTATION = 15.0  # degrees rotation per km (Ekman spiral effect) - Holton (2004) Ch. 5
BLAST_TO_WIND_TRANSITION_TIME = 1800.0  # seconds (30 min) - time constant for transition

# Turbulence and Dispersion Configuration
# References:
# - Pasquill-Gifford Stability Classes:
#   Turner, D.B. (1994). "Workbook of Atmospheric Dispersion Estimates" (2nd ed.).
#   Lewis Publishers, ISBN: 978-1566700238
#   Pasquill Class C-D (neutral to slightly unstable): σ_h = 2-5 m/s
#   Pasquill Class E-F (stable): σ_h = 0.5-2 m/s
#   We use 4.0 m/s for troposphere (Class C-D, neutral conditions) and 1.5 m/s for stratosphere (stable)
#
# - Cross-wind Enhancement:
#   Draxler, R.R. & Rolph, G.D. (2015). "HYSPLIT (HYbrid Single-Particle Lagrangian Integrated Trajectory)
#   Model access via NOAA ARL READY Website". NOAA Air Resources Laboratory.
#   https://www.ready.noaa.gov/HYSPLIT.php
#   HYSPLIT uses 1.5-2.0× cross-wind dispersion enhancement. We use 2.0× (within cited range).
#
# - Wind Scaling Factor:
#   Hanna, S.R. (1982). "Applications in Air Pollution Modeling". In F.T.M. Nieuwstadt & H. van Dop (Eds.),
#   "Atmospheric Turbulence and Air Pollution Modeling" (pp. 275-310). D. Reidel Publishing.
#   Typical wind-dependent turbulence scaling: 0.3-0.7. We use 0.5 (mid-range, standard for neutral conditions).
#
# - Vertical Turbulence Ratio:
#   Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
#   ISBN: 978-9027727688, https://link.springer.com/book/10.1007/978-94-009-3027-8
#   Typical σ_v/σ_h ratios: Boundary layer 0.1-0.3, Free troposphere 0.1-0.2, Stratosphere 0.05-0.1
#   We use 0.4 (≈0.18 ratio) for troposphere and 0.3 (≈0.04 ratio) for stratosphere, consistent with literature.
#
# - Boundary Layer Height:
#   Stull, R.B. (1988). "An Introduction to Boundary Layer Meteorology". Springer.
#   Typical boundary layer heights: 500-2000 m (daytime), 100-500 m (nighttime)
#   We use 2000 m as maximum boundary layer height for daytime conditions (typical for mid-latitudes).
TURBULENCE_BASE_TROPOSPHERE = 4.0  # Base horizontal turbulence in troposphere (m/s) - Pasquill Class C-D (Turner, 1994)
TURBULENCE_BASE_STRATOSPHERE = 1.5  # Base horizontal turbulence in stratosphere (m/s) - Stable conditions (Turner, 1994)
TURBULENCE_WIND_SCALING = 0.5  # Turbulence scales as: base + scaling * wind_speed - Standard for neutral conditions (Hanna, 1982)
CROSS_WIND_ENHANCEMENT = 2.0  # Cross-wind turbulence multiplier - Within HYSPLIT range 1.5-2.0× (Draxler & Rolph, 2015)
SPATIAL_WIND_VARIATION = 0.15  # Spatial wind variation (±15% speed, ±10° direction) - mesoscale patterns
WIND_SPATIAL_SCALE = 50000.0  # Spatial correlation scale (50 km) - typical mesoscale weather system size

# Rain Model Configuration
# References:
# - Rain modes: "none", "constant", "light" (1 mm/hr), "moderate" (5 mm/hr), "heavy" (20 mm/hr), "realtime"
# - WMO precipitation intensity classification
RAIN_MODE = "none"  # Options: "none", "constant", "light", "moderate", "heavy", "realtime"
DEFAULT_RAIN_INTENSITY = 2.0  # mm/hr (used for "constant" mode)
