import numpy as np
from src.config import (
    R_EARTH,
    GRAVITY,
    AIR_DENSITY,
    DYNAMIC_VISCOSITY,
    PARTICLE_DENSITY,
    DRAG_COEFFICIENT,
    SCAVENGING_COEFFICIENT_A,
    SCAVENGING_EXPONENT_B,
    DECAY_CONSTANT_LAMBDA,
    INITIAL_ACTIVITY_BQ,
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
        self.activity = np.array([])   # Radioactivity in Becquerels (Bq)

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

        # 5. Initial Activity (Proportional to volume ~ d^3)
        # Assume INITIAL_ACTIVITY_BQ is for a reference diameter of 100 microns
        ref_diameter = 1e-4
        vol_ratio = (self.diameters / ref_diameter)**3
        self.activity = INITIAL_ACTIVITY_BQ * vol_ratio

        # 5. Initial Velocities (Radial Blast)
        speed_radial = 50.0 * (yield_kt**0.15)
        self.vx = speed_radial * np.cos(theta)
        self.vy = speed_radial * np.sin(theta)
        
        # Vertical velocity is handled by Stokes' Law in update(), 
        # but we can give an initial upward boost for the blast effect
        self.vz = np.zeros(num_particles) 

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, rain_mmph=0.0):
        """
        Main physics step using proper kinematics:
        1. Apply forces to update particle velocities
        2. Add wind advection
        3. Apply Wet Deposition (if raining)
        4. Update positions
        5. Check ground collision
        6. Apply Radioactive Decay
        """
        
        # === STEP -1: Radioactive Decay (Happens to ALL particles, active or deposited) ===
        # A(t) = A(t-dt) * exp(-lambda * dt)
        decay_factor = np.exp(-DECAY_CONSTANT_LAMBDA * dt)
        self.activity *= decay_factor
        
        if not np.any(self.active):
            return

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
        # === STEP 3: Turbulent Diffusion (Random Walk) ===
        # Add stochastic component to simulate atmospheric turbulence
        diffusion_strength = 2.0  # m/s standard deviation
        turbulence_u = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_v = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_w = np.random.normal(
            0, diffusion_strength * 0.5, len(active_indices)
        )

        # Total Horizontal Velocity
        u_total = self.vx[active_indices] + u_wind + u_turb
        v_total = self.vy[active_indices] + v_wind + v_turb

        # === 4. Vertical Physics (Kinematic Stokes) ===
        # Calculate terminal velocity using Stokes' Law
        # v_settling = (rho_p * g * d^2) / (18 * mu)
        # Note: This is positive downwards
        
        # Use actual particle diameters
        diams = self.diameters[active_indices]
        
        v_settling = (PARTICLE_DENSITY * GRAVITY * diams**2) / (18 * DYNAMIC_VISCOSITY)
        
        # Apply Cunnigham Slip Correction for high altitudes (simplified)
        # Less air resistance at higher altitudes -> fall faster
        # Using a simple exponential scaling for now (rho_0 / rho_z)
        # Ideally we should use the mean free path of air
        
        # We override vz completely with the terminal velocity relative to wind
        # vz = w_wind - v_settling
        w_total = w_wind - v_settling
        
        # Apply extra downward velocity if raining (washout drag)
        # Raindrops push particles down even if they don't capture them
        # if rain_mmph > 0:
        #      # Simple approximation: add small downward velocity proportional to rain intensity
        #      # w_total -= (rain_mmph * 0.05) 
        
        # Add turbulence to vertical motion
        w_total += turbulence_w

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
