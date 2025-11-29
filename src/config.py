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
SCAVENGING_COEFFICIENT_A = 1e-4  # Typical value for aerosol scavenging
SCAVENGING_EXPONENT_B = 0.8

# Simulation Constants
DT = 60.0  # Time step in seconds (1 minute)
MAX_TIME_STEPS = 1440  # 24 hours (realistic fallout timeframe for local deposition)
# Most fallout deposits within 6-24 hours for surface/near-surface bursts
