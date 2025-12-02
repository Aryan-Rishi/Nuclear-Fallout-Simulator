# physics constants
R_EARTH = 6371000.0  # meters
AIR_DENSITY = 1.225  # kg/m^3 (sea level approx)
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) (air at 15c)
PARTICLE_DENSITY = 2500.0  # kg/m^3 (typical for soil/ash)
GRAVITY = 9.81  # m/s^2
DRAG_COEFFICIENT = 0.002  # atmospheric drag coefficient (1/s)
DEFAULT_YIELD_KT = 10.0  # kilotons

# radioactive decay constants
# a(t) = a0 * exp(-lambda * t)
# half-life of approx 24 hours for visualization purposes
# lambda = ln(2) / t_half = 0.693 / 86400 approx 8.02e-6
DECAY_CONSTANT_LAMBDA = 8.02e-6
INITIAL_ACTIVITY_BQ = 1.0e6  # base initial activity per unit mass/volume reference (becquerels)

# wet deposition (rain) constants
# lambda = a * i^b (i in mm/hr)
SCAVENGING_COEFFICIENT_A = 1e-4  # typical value for aerosol scavenging
SCAVENGING_EXPONENT_B = 0.8

# simulation constants
DT = 60.0  # time step in seconds (1 minute)
MAX_TIME_STEPS = 1440  # in minutes (for testing/debugging)
