import numpy as np
from src.config import (
    R_EARTH,
    GRAVITY,
    DRAG_COEFFICIENT,
    SCAVENGING_COEFFICIENT_A,
    SCAVENGING_EXPONENT_B,
)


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

        # Velocity arrays (m/s in local coordinate system)
        self.vx = np.array([])  # East-West velocity
        self.vy = np.array([])  # North-South velocity
        self.vz = np.array([])  # Vertical velocity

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

        # 4. Initial Velocities (Radial Expansion from Explosion)
        # Particles initially move outward and upward from the blast
        speed_radial = 50.0 * (yield_kt**0.15)  # Radial expansion speed (m/s)
        speed_vertical = 30.0 * (yield_kt**0.12)  # Upward velocity component (m/s)

        # Radial velocities (outward from center)
        self.vx = speed_radial * np.cos(theta)
        self.vy = speed_radial * np.sin(theta)

        # Vertical velocities with some randomness for turbulence
        self.vz = np.random.uniform(
            speed_vertical * 0.5, speed_vertical * 1.5, num_particles
        )

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, rain_mmph=0.0):
        """
        Main physics step using proper kinematics:
        1. Apply forces to update particle velocities
        2. Add wind advection
        3. Apply Wet Deposition (if raining)
        4. Update positions
        5. Check ground collision
        """
        if not np.any(self.active):
            return

        # Filter only active particles for calculation
        active_indices = np.where(self.active)[0]

        # === STEP 0: Wet Deposition (Scavenging) ===
        if rain_mmph > 0:
            # Calculate scavenging coefficient Lambda = A * I^B
            scavenging_coeff = SCAVENGING_COEFFICIENT_A * (
                rain_mmph**SCAVENGING_EXPONENT_B
            )
            # Probability of being scavenged in time dt: P = 1 - exp(-Lambda * dt)
            prob_scavenge = 1.0 - np.exp(-scavenging_coeff * dt)

            # Random roll for each active particle
            random_rolls = np.random.uniform(0, 1, len(active_indices))
            scavenged_local_mask = random_rolls < prob_scavenge

            if np.any(scavenged_local_mask):
                # Indices within active_indices that get scavenged
                scavenged_global_indices = active_indices[scavenged_local_mask]

                # Mark as deposited immediately
                self.active[scavenged_global_indices] = False
                self.alts[scavenged_global_indices] = 0.0
                self.vx[scavenged_global_indices] = 0.0
                self.vy[scavenged_global_indices] = 0.0
                self.vz[scavenged_global_indices] = 0.0

                # Remove scavenged particles from active_indices for subsequent physics steps
                # to avoid moving them after they've been deposited in this step
                active_indices = active_indices[~scavenged_local_mask]

                # If no particles left active after scavenging, return early
                if len(active_indices) == 0:
                    return

        # === STEP 1: Apply Forces to Particle Velocities (Kinematics) ===

        # 1a. Gravitational Acceleration
        # F = ma -> a = g (downward)
        # v_z(t+dt) = v_z(t) - g*dt
        self.vz[active_indices] -= GRAVITY * dt

        # 1b. Atmospheric Drag (proportional to velocity)
        # F_drag = -k * v -> a_drag = -k * v
        # This naturally slows down particles in all directions
        drag_factor = np.exp(-DRAG_COEFFICIENT * dt)  # Exponential decay
        self.vx[active_indices] *= drag_factor
        self.vy[active_indices] *= drag_factor
        self.vz[active_indices] *= drag_factor

        # === STEP 2: Get Wind Advection ===
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
        )

        # === STEP 3: Turbulent Diffusion (Random Walk) ===
        # Add stochastic component to simulate atmospheric turbulence
        diffusion_strength = 2.0  # m/s standard deviation
        turbulence_u = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_v = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_w = np.random.normal(
            0, diffusion_strength * 0.5, len(active_indices)
        )

        # === STEP 4: Calculate Total Velocity ===
        # Total velocity = particle velocity + wind advection + turbulence
        u_total = self.vx[active_indices] + u_wind + turbulence_u
        v_total = self.vy[active_indices] + v_wind + turbulence_v
        w_total = self.vz[active_indices] + w_wind + turbulence_w

        # === STEP 5: Update Positions (Kinematic Integration) ===
        # position(t+dt) = position(t) + velocity * dt

        current_lats = self.lats[active_indices]

        # Convert velocity (m/s) to position change (degrees)
        # 1 degree latitude ≈ 111 km
        # 1 degree longitude ≈ 111 km * cos(latitude)
        dlat = (v_total * dt) / 111000.0
        dlon = (u_total * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w_total * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # === STEP 6: Check Ground Collision and Deposition ===
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            # Indices within the active subset that hit ground
            hit_indices_local = np.where(ground_hits)[0]
            # Map back to global indices
            hit_indices_global = active_indices[hit_indices_local]

            # Mark as deposited
            self.active[hit_indices_global] = False
            self.alts[hit_indices_global] = 0.0  # Clamp to ground

            # Stop particle motion (they're now on the ground)
            self.vx[hit_indices_global] = 0.0
            self.vy[hit_indices_global] = 0.0
            self.vz[hit_indices_global] = 0.0
