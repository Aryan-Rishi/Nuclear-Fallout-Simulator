import numpy as np
from src.config import (
    R_EARTH,
    GRAVITY,
    AIR_DENSITY,
    DYNAMIC_VISCOSITY,
    PARTICLE_DENSITY,
)


class ParticleManager:
    """
    Manages the Lagrangian particles: storage, initialisation, and physics updates.
    """

    def __init__(self):
        self.num_particles = 0

        # State arrays
        self.lats = np.array([])
        self.lons = np.array([])
        self.alts = np.array([])

        # Velocity arrays (m/s)
        self.vx = np.array([])
        self.vy = np.array([])
        self.vz = np.array([])

        # Properties
        self.diameters = np.array([])  # Particle diameters in meters

        # Status
        self.active = np.array([], dtype=bool)

    def initialise_cloud(self, yield_kt, origin_lat, origin_lon, num_particles=1000):
        """
        initialises the mushroom cloud based on yield.
        """
        self.num_particles = num_particles

        # 1. Cloud Dimensions
        h_top = 20000 * (yield_kt**0.2)
        h_bottom = h_top * 0.6
        r_max = 1000 * (yield_kt**0.3)

        print(f"initialising Cloud: H_top={h_top:.1f}m, Radius={r_max:.1f}m")

        # 2. Random Distribution
        self.alts = np.random.uniform(h_bottom, h_top, num_particles)
        r = r_max * np.sqrt(np.random.uniform(0, 1, num_particles))
        theta = np.random.uniform(0, 2 * np.pi, num_particles)

        # 3. Lat/Lon Conversion
        dx = r * np.cos(theta)
        dy = r * np.sin(theta)
        dlat = dy / 111000.0
        dlon = dx / (111000.0 * np.cos(np.radians(origin_lat)))

        self.lats = np.full(num_particles, origin_lat) + dlat
        self.lons = np.full(num_particles, origin_lon) + dlon

        # 4. Particle Sizes (Log-Normal Distribution)
        # Mean diameter ~100 microns (1e-4 m), Sigma ~0.6
        mean_log = np.log(1e-4)
        sigma_log = 0.6
        self.diameters = np.random.lognormal(mean_log, sigma_log, num_particles)
        
        # Clip to reasonable range (1 micron to 2mm)
        self.diameters = np.clip(self.diameters, 1e-6, 2e-3)

        # 5. Initial Velocities (Radial Blast)
        speed_radial = 50.0 * (yield_kt**0.15)
        self.vx = speed_radial * np.cos(theta)
        self.vy = speed_radial * np.sin(theta)
        
        # Vertical velocity is handled by Stokes' Law in update(), 
        # but we can give an initial upward boost for the blast effect
        self.vz = np.zeros(num_particles) 

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model):
        """
        Physics Update:
        - Horizontal: Blast momentum decays + Wind Advection
        - Vertical: Stokes' Law Settling + Vertical Wind (Kinematic)
        """
        if not np.any(self.active):
            return

        active_indices = np.where(self.active)[0]

        # === 1. Calculate Stokes' Settling Velocity ===
        # v_s = (2/9) * (rho_p - rho_air) * g * R^2 / mu
        # R = diameter / 2
        radii = self.diameters[active_indices] / 2.0
        
        v_settling = (
            (2.0 / 9.0)
            * (PARTICLE_DENSITY - AIR_DENSITY)
            * GRAVITY
            * (radii**2)
            / DYNAMIC_VISCOSITY
        )

        # === 2. Get Wind ===
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
        )

        # === 3. Horizontal Physics (Momentum Decay + Advection) ===
        # Decay the initial blast momentum
        drag_decay = np.exp(-0.01 * dt) # Slower decay for horizontal
        self.vx[active_indices] *= drag_decay
        self.vy[active_indices] *= drag_decay
        
        # Add Turbulence
        turb_strength = 0.5
        u_turb = np.random.normal(0, turb_strength, len(active_indices))
        v_turb = np.random.normal(0, turb_strength, len(active_indices))

        # Total Horizontal Velocity
        u_total = self.vx[active_indices] + u_wind + u_turb
        v_total = self.vy[active_indices] + v_wind + v_turb

        # === 4. Vertical Physics (Kinematic Stokes) ===
        # We override vz completely with the terminal velocity relative to wind
        # vz = w_wind - v_settling
        w_total = w_wind - v_settling

        # === 5. Integration ===
        current_lats = self.lats[active_indices]
        dlat = (v_total * dt) / 111000.0
        dlon = (u_total * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w_total * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # === 6. Deposition ===
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            hit_local = np.where(ground_hits)[0]
            hit_global = active_indices[hit_local]
            
            self.active[hit_global] = False
            self.alts[hit_global] = 0.0
