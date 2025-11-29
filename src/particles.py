import numpy as np
from src.config import (
    R_EARTH,
    GRAVITY,
    AIR_DENSITY,
    DYNAMIC_VISCOSITY,
    PARTICLE_DENSITY,
    DECAY_CONSTANT,
)


class ParticleManager:
    """
    Manages the Lagrangian particles: storage, initialisation, and physics updates.
    """

    def __init__(self, num_particles, origin_lat, origin_lon, yield_kt):
        self.num_particles = num_particles
        
        # Position arrays
        self.lats = np.full(num_particles, origin_lat)
        self.lons = np.full(num_particles, origin_lon)
        self.alts = np.zeros(num_particles)
        
        # Activity array (Bq or arbitrary units)
        # Initialize with 1.0 (normalized activity)
        self.activity = np.ones(num_particles)

        # Velocity arrays (m/s)
        self.vx = np.array([])
        self.vy = np.array([])
        self.vz = np.array([])

        # Properties
        self.diameters = np.array([])  # Particle diameters in meters

        # Status
        self.active = np.array([], dtype=bool)
        self.raining = False

    def initialise_cloud(self, yield_kt, origin_lat, origin_lon):
        """
        initialises the mushroom cloud based on yield.
        """
        # 1. Cloud Dimensions
        h_top = 20000 * (yield_kt**0.2)
        h_bottom = h_top * 0.6
        r_max = 1000 * (yield_kt**0.3)

        print(f"initialising Cloud: H_top={h_top:.1f}m, Radius={r_max:.1f}m")

        # 2. Random Distribution
        self.alts = np.random.uniform(h_bottom, h_top, self.num_particles)
        r = r_max * np.sqrt(np.random.uniform(0, 1, self.num_particles))
        theta = np.random.uniform(0, 2 * np.pi, self.num_particles)

        # 3. Lat/Lon Conversion
        dx = r * np.cos(theta)
        # 4. Particle Sizes (Log-Normal Distribution)
        # Mean diameter ~100 microns (1e-4 m), Sigma ~0.6
        mean_log = np.log(1e-4)
        sigma_log = 0.6
        self.diameters = np.random.lognormal(mean_log, sigma_log, self.num_particles)
        
        # Clip to reasonable range (1 micron to 2mm)
        self.diameters = np.clip(self.diameters, 1e-6, 2e-3)

        # 5. Initial Velocities (Radial Blast)
        speed_radial = 50.0 * (yield_kt**0.15)
        self.vx = speed_radial * np.cos(theta)
        self.vy = speed_radial * np.sin(theta)
        
        # Vertical velocity is handled by Stokes' Law in update(), 
        # but we can give an initial upward boost for the blast effect

        self.active = np.ones(self.num_particles, dtype=bool)

    def update(self, dt, wind_model, current_time=0):
        """
        Physics Update:
        - Horizontal: Blast momentum decays + Wind Advection
        - Vertical: Stokes' Law Settling + Vertical Wind (Kinematic)
        """
        if not np.any(self.active):
            return

        active_indices = np.where(self.active)[0]
        
        # 1. Get Wind at current positions and time
        # wind_model.get_wind_at returns arrays of shape (N,)
        # Each particle gets its own unique wind vector based on its (Lat, Lon, Alt, Time)
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices], 
            self.lons[active_indices], 
            self.alts[active_indices],
            current_time
        )

        # === 2. Calculate Stokes' Settling Velocity ===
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

        # === 3. Horizontal Physics (Momentum Decay + Advection) ===
        # Decay the initial blast momentum
        drag_decay = np.exp(-0.01 * dt) # Slower decay for horizontal
        self.vx[active_indices] *= drag_decay
        self.vy[active_indices] *= drag_decay
        
        # Add Turbulence (Atmospheric Dispersion)
        # Standard random walk is too small. We need effective diffusivity K ~ 1000 m^2/s.
        # D ~ 0.5 * v^2 * dt  => v ~ sqrt(2*K/dt)
        # For K=1000, dt=60 => v ~ sqrt(33) ~ 5.7 m/s
        # We also scale it with wind speed (stronger wind = more mixing)
        
        wind_speed = np.sqrt(u_wind**2 + v_wind**2)
        base_turb = 2.0
        scale_turb = 0.1 * wind_speed # 10% of wind speed
        
        turb_strength = base_turb + scale_turb
        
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

        # === 5. Integration ===
        current_lats = self.lats[active_indices]
        dlat = (v_total * dt) / 111000.0
        dlon = (u_total * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w_total * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # === 6. Radioactive Decay ===
        # Apply decay to ALL particles (airborne and deposited)
        # A(t) = A(t-1) * exp(-lambda * dt)
        decay_factor = np.exp(-DECAY_CONSTANT * dt)
        self.activity *= decay_factor

        # === 7. Deposition ===
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            hit_local = np.where(ground_hits)[0]
            hit_global = active_indices[hit_local]
            
            self.active[hit_global] = False
            self.alts[hit_global] = 0.0

        # === 7. Wet Deposition (Rain Scavenging) ===
        if self.raining:
            # Scavenging Coefficient (Lambda) ~ 1e-4 s^-1
            # Probability of removal: P = 1 - exp(-Lambda * dt)
            scavenging_coeff = 1e-4
            prob_removal = 1.0 - np.exp(-scavenging_coeff * dt)
            
            # Randomly select particles to remove
            # We only check particles that are still active (active_indices)
            # But active_indices was calculated at the start. Some might have deposited in Step 6.
            # So we should re-check or just use the subset.
            # Let's re-filter active_indices to be safe, or just use the mask.
            
            current_active_indices = np.where(self.active)[0]
            if len(current_active_indices) > 0:
                random_vals = np.random.uniform(0, 1, len(current_active_indices))
                washout_local = np.where(random_vals < prob_removal)[0]
                washout_global = current_active_indices[washout_local]
                
                if len(washout_global) > 0:
                    self.active[washout_global] = False
                    self.alts[washout_global] = 0.0
                    self.vx[washout_global] = 0.0
                    self.vy[washout_global] = 0.0
                    self.vz[washout_global] = 0.0
