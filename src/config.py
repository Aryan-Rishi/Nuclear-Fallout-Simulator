# physics constants
R_EARTH = 6371000.0  # metres
AIR_DENSITY = 1.225  # kg/m^3 at sea level
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) air at 15c
PARTICLE_DENSITY = 2500.0  # kg/m^3 typical soil/ash
GRAVITY = 9.81  # m/s^2
DRAG_COEFFICIENT = 0.002  # atmospheric drag coefficient (1/s)

# radioactive decay
# a(t) = a0 * exp(-lambda * t)
# half-life ~24 hours: lambda = ln(2) / 86400 = 8.02e-6
DECAY_CONSTANT_LAMBDA = 8.02e-6
INITIAL_ACTIVITY_BQ = 1.0e6  # base activity per reference volume (becquerels)

# wet deposition (rain scavenging)
# lambda = a * i^b where i is intensity in mm/hr
SCAVENGING_COEFFICIENT_A = 1e-4
SCAVENGING_EXPONENT_B = 0.8

# simulation parameters
DT = 60.0  # time step in seconds
MAX_TIME_STEPS = 1440  # 24 hours of simulation
