# Physics Constants
R_EARTH = 6371000.0  # Meters
AIR_DENSITY = 1.225  # kg/m^3 (Sea level approx)
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) (Air at 15C)
PARTICLE_DENSITY = 2500.0  # kg/m^3 (Typical for soil/ash)
GRAVITY = 9.81  # m/s^2
DRAG_COEFFICIENT = 0.002 # Atmospheric drag coefficient (1/s) - Legacy/Simplified Physics
DEFAULT_YIELD_KT = 10.0  # Kilotons

# Radioactive Decay Constants
# A(t) = A0 * exp(-lambda * t)
# Half-life of approx 24 hours for visualization purposes
# Lambda = ln(2) / t_half = 0.693 / 86400 approx 8.02e-6
DECAY_CONSTANT_LAMBDA = 8.02e-6 
INITIAL_ACTIVITY_BQ = 1.0e6 # Base initial activity per unit mass/volume reference (Becquerels)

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
WIND_MODE = "synthetic"  # Options: "synthetic", "realtime", "constant", "none"
DEFAULT_WIND_SPEED = 10.0  # m/s at surface (typical UK surface wind, UK Met Office climatology)
DEFAULT_WIND_DIRECTION = 270.0  # degrees (0=N, 90=E, 180=S, 270=W) - user-specified, not forced
WIND_SHEAR_COEFFICIENT = 0.15  # Wind speed increase per km altitude (m/s per km) - Holton (2004) Ch. 5
WIND_DIRECTION_ROTATION = 15.0  # degrees rotation per km (Ekman spiral effect) - Holton (2004) Ch. 5
BLAST_TO_WIND_TRANSITION_TIME = 1800.0  # seconds (30 min) - time constant for transition

# Turbulence and Dispersion Configuration
# References:
# - Turbulence: Pasquill-Gifford stability classes, typical σ_v = 0.5-5 m/s (Turner, 1994)
# - Cross-wind enhancement: HYSPLIT model uses 1.5-2.0× cross-wind dispersion (Draxler & Rolph, 2015)
TURBULENCE_BASE_TROPOSPHERE = 4.0  # Base horizontal turbulence in troposphere (m/s) - INCREASED for realistic dispersion (Pasquill Class C-D: 2-5 m/s)
TURBULENCE_BASE_STRATOSPHERE = 1.5  # Base horizontal turbulence in stratosphere (m/s) - INCREASED (stable conditions: 1-2 m/s)
TURBULENCE_WIND_SCALING = 0.5  # Turbulence scales as: base + scaling * wind_speed - INCREASED for stronger wind-dependent turbulence
CROSS_WIND_ENHANCEMENT = 2.5  # Cross-wind turbulence multiplier - INCREASED for stronger elliptical plumes (HYSPLIT model: 1.8-3.0)
SPATIAL_WIND_VARIATION = 0.15  # Spatial wind variation (±15% speed, ±10° direction) - mesoscale patterns
WIND_SPATIAL_SCALE = 50000.0  # Spatial correlation scale (50 km) - typical mesoscale weather system size

# Rain Model Configuration
# References:
# - Rain modes: "none", "constant", "light" (1 mm/hr), "moderate" (5 mm/hr), "heavy" (20 mm/hr), "realtime"
# - WMO precipitation intensity classification
RAIN_MODE = "none"  # Options: "none", "constant", "light", "moderate", "heavy", "realtime"
DEFAULT_RAIN_INTENSITY = 2.0  # mm/hr (used for "constant" mode)
