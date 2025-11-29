import numpy as np
from src.config import R_EARTH, SETTLING_VELOCITY


class ParticleManager:
    """
    Manages the Lagrangian particles: storage, initialisation, and physics updates.
    """

    def __init__(self):
        self.num_particles = 0

        # State arrays (using float32 for memory efficiency if N is large)
        self.lats = np.array([])
        self.lons = np.array([])
        self.alts = np.array([])

        # Status: True = Airborne, False = Deposited
        self.active = np.array([], dtype=bool)

    def initialise_cloud(self, yield_kt, origin_lat, origin_lon, num_particles=1000):
        """
        initialises the mushroom cloud based on yield.
        Approximation: Stabilised cloud is a cylinder.
        """
        self.num_particles = num_particles

        # 1. Cloud Dimensions
        # Top Height: H = 20000 * Y^0.2
        h_top = 20000 * (yield_kt**0.2)
        h_bottom = h_top * 0.6  # Arbitrary base of the cloud cap
        r_max = 1000 * (yield_kt**0.3)  # Approx radius in meters

        print(f"initialising Cloud: H_top={h_top:.1f}m, Radius={r_max:.1f}m")

        # 2. Random Distribution in Cylinder
        # Altitude: Uniform between bottom and top
        self.alts = np.random.uniform(h_bottom, h_top, num_particles)

        # Radius: Sqrt(random) for uniform area distribution
        r = r_max * np.sqrt(np.random.uniform(0, 1, num_particles))
        theta = np.random.uniform(0, 2 * np.pi, num_particles)

        # 3. Convert local dx, dy to Lat/Lon
        # 1 degree lat approx 111km
        dx = r * np.cos(theta)
        dy = r * np.sin(theta)

        dlat = dy / 111000.0
        dlon = dx / (111000.0 * np.cos(np.radians(origin_lat)))

        self.lats = np.full(num_particles, origin_lat) + dlat
        self.lons = np.full(num_particles, origin_lon) + dlon

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model):
        """
        Main physics step: Advection + Diffusion + Settling.
        """
        if not np.any(self.active):
            return

        # Filter only active particles for calculation
        active_indices = np.where(self.active)[0]

        # 1. Get Wind
        u, v, w = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
        )

        # 2. Diffusion (Random Walk)
        # Simple parameterisation: random noise added to velocity
        alpha = 0.5  # Diffusion strength
        u += np.random.uniform(-1, 1, len(active_indices)) * alpha
        v += np.random.uniform(-1, 1, len(active_indices)) * alpha

        # 3. Settling (Gravitational Fall)
        w -= SETTLING_VELOCITY

        # 4. Update Positions
        # Convert meters/sec to degrees/sec
        # dlat = v * dt / 111000
        # dlon = u * dt / (111000 * cos(lat))

        current_lats = self.lats[active_indices]

        dlat = (v * dt) / 111000.0
        dlon = (u * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # 5. Check Deposition (Ground Hit)
        # If alt <= 0, mark as inactive
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            # Indices within the active subset that hit ground
            hit_indices_local = np.where(ground_hits)[0]
            # Map back to global indices
            hit_indices_global = active_indices[hit_indices_local]

            self.active[hit_indices_global] = False
            self.alts[hit_indices_global] = 0.0  # Clamp to ground
