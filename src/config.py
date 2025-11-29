# Physics Constants
R_EARTH = 6371000.0  # Meters
AIR_DENSITY = 1.225  # kg/m^3 (Sea level approx)
DYNAMIC_VISCOSITY = 1.81e-5  # kg/(m*s) (Air at 15C)
PARTICLE_DENSITY = 2600.0 # kg/m^3 (approx for fallout ash)

# Gravity
GRAVITY = 9.81  # m/s^2
DEFAULT_YIELD_KT = 10.0  # Kilotons

# Simulation Constants
DT = 60.0  # Time step in seconds
MAX_TIME_STEPS = 2880  # 48 hours (2880 * 60s)

# Radioactive Decay (Iodine-131)
HALF_LIFE = 8.02 * 24 * 3600  # 8.02 days in seconds
DECAY_CONSTANT = 0.69314718056 / HALF_LIFE  # lambda = ln(2) / T_1/2
