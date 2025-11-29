# Physics Constants
R_EARTH = 6371000.0  # Meters
AIR_DENSITY = 1.225  # kg/m^3 (Sea level approx)
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) (Air at 15C)
PARTICLE_DENSITY = 2500.0  # kg/m^3 (Typical for soil/ash)
GRAVITY = 9.81  # m/s^2
DRAG_COEFFICIENT = 0.002 # Atmospheric drag coefficient (1/s) - Legacy/Simplified Physics
DEFAULT_YIELD_KT = 10.0  # Kilotons

# Wet Deposition (Rain) Constants
# Lambda = A * I^B (I in mm/hr)
SCAVENGING_COEFFICIENT_A = 1e-4  # Typical value for aerosol scavenging
SCAVENGING_EXPONENT_B = 0.8

# Simulation Constants
DT = 60.0  # Time step in seconds
MAX_TIME_STEPS = 100  # Increase to allow more snapshots before completion
# NOTE: Set to 1000 for complete deposition simulation
