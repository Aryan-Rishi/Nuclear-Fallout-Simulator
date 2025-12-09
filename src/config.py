# Physics Constants
R_EARTH = 6371000.0  # Meters
GRAVITY = 9.81  # m/s^2 - Gravitational acceleration
DRAG_COEFFICIENT = 0.002  # Atmospheric drag coefficient (1/s) - legacy, now using proper drag
DEFAULT_YIELD_KT = 10.0  # Kilotons

# Particle Properties (for terminal velocity calculation)
PARTICLE_DENSITY = 2000.0  # kg/m^3 - typical for fallout particles
AIR_DENSITY_SEA_LEVEL = 1.225  # kg/m^3 at sea level
DRAG_COEFFICIENT_SPHERE = 0.47  # Drag coefficient for sphere
PARTICLE_DIAMETER_MEAN = 10e-6  # meters (10 micrometers) - typical fallout particle size
PARTICLE_DIAMETER_STD = 5e-6  # meters - variation in particle size

# Simulation Constants
DT = 60.0  # Time step in seconds
MAX_TIME_STEPS = 5000  # Extended for longer simulation (allows ~83 hours)
# NOTE: Allows particles to fall from high altitudes and deposit
