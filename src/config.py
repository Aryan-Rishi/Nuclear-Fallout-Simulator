# Physics Constants
R_EARTH = 6371000.0  # Meters
GRAVITY = 9.81  # m/s^2 - Gravitational acceleration
DRAG_COEFFICIENT = 0.002  # Atmospheric drag coefficient (1/s)
DEFAULT_YIELD_KT = 10.0  # Kilotons

# Wet Deposition (Rain) Constants
# Lambda = A * I^B (I in mm/hr)
SCAVENGING_COEFFICIENT_A = 1e-4  # Typical value for aerosol scavenging
SCAVENGING_EXPONENT_B = 0.8

# Simulation Constants
DT = 60.0  # Time step in seconds
MAX_TIME_STEPS = 1000  # Safety limit for the loop
