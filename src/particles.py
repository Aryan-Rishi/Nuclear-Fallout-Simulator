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
        Initializes the mushroom cloud with REALISTIC toroidal (donut) structure.
        Based on observed nuclear test data and scaling laws.
        """
        self.num_particles = num_particles

        # === 1. REALISTIC Cloud Dimensions ===
        # Correct scaling law: h_cap ≈ 12.5 * Y^0.25 km (Y in Mt)
        yield_mt = yield_kt / 1000.0
        h_cap = 12500 * (yield_mt**0.25)  # Cap/top height in meters
        h_stem = h_cap * 0.4               # Stem height (bottom of cap)
        
        # Cloud radius scales as Y^(1/3) - much smaller than before!
        r_cloud = 3000 * (yield_mt**(1.0/3.0))  # Cloud radius in meters
        
        # Toroid (ring) parameters
        r_major = r_cloud * 0.6  # Major radius of the torus (distance from center to tube center)
        r_minor = h_cap - h_stem  # Minor radius (tube thickness)
        
        print(f"Initializing TOROIDAL Cloud:")
        print(f"  Cap height: {h_cap/1000:.1f} km")
        print(f"  Stem height: {h_stem/1000:.1f} km")
        print(f"  Cloud radius: {r_cloud/1000:.1f} km")
        print(f"  Torus major radius: {r_major/1000:.1f} km")
        print(f"  Torus minor radius: {r_minor/1000:.1f} km")

        # === 2. TOROIDAL Distribution (Donut Shape) ===
        # Particles concentrate in a torus around the mushroom cap
        # Use toroidal coordinates (θ, φ) where:
        #   θ = angle around the major circle (0 to 2π)
        #   φ = angle around the minor circle (0 to 2π)
        
        theta_torus = np.random.uniform(0, 2 * np.pi, num_particles)  # Around the ring
        phi_torus = np.random.uniform(0, 2 * np.pi, num_particles)    # Around the tube
        
        # Add some randomness to tube radius (particles aren't exactly on the surface)
        # Most particles near the surface, some scattered inside
        u = np.random.uniform(0, 1, num_particles)
        r_tube = r_minor * np.sqrt(u)  # Square root for uniform volume distribution
        
        # Convert toroidal coordinates to Cartesian
        # x = (R + r*cos(φ)) * cos(θ)
        # y = (R + r*cos(φ)) * sin(θ)
        # z = r * sin(φ)
        
        r_from_center = r_major + r_tube * np.cos(phi_torus)
        x_local = r_from_center * np.cos(theta_torus)
        y_local = r_from_center * np.sin(theta_torus)
        z_local = r_tube * np.sin(phi_torus)
        
        # Altitude: center the torus at the mid-height of the cap
        h_center = (h_cap + h_stem) / 2.0
        self.alts = h_center + z_local
        
        # Radial distance from origin (horizontal)
        r = np.sqrt(x_local**2 + y_local**2)
        theta = np.arctan2(y_local, x_local)

        # 3. Lat/Lon Conversion
        dx = r * np.cos(theta)
        dy = r * np.sin(theta)
        dlat = dy / 111000.0
        dlon = dx / (111000.0 * np.cos(np.radians(origin_lat)))

        self.lats = np.full(num_particles, origin_lat) + dlat
        self.lons = np.full(num_particles, origin_lon) + dlon

        # 4. Particle Sizes (Log-Normal Distribution)
        # Mean diameter ~100 microns (1e-4 m), Sigma ~0.6
        # Most particles are coarse and will fall relatively quickly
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

        # === 5. REALISTIC Initial Velocities ===
        # After the initial shockwave dissipates, particles have modest velocities
        # Scale with yield: larger explosions have more momentum
        # But NOT as extreme as before (253 m/s was absurd)
        
        # Horizontal velocity: scales as Y^(1/6) - much weaker
        speed_radial = 15.0 * (yield_mt**(1.0/6.0))  # ~20-30 m/s for megaton range
        
        # Add toroidal circulation (vortex motion)
        # Particles rotate around the torus tube
        speed_vortex = speed_radial * 0.5
        v_circ_x = -speed_vortex * np.sin(phi_torus)  # Circulation velocity
        
        # Total horizontal velocity = radial expansion + vortex component
        self.vx = (speed_radial * np.cos(theta) + 
                   v_circ_x * np.cos(theta + np.pi/2))
        self.vy = (speed_radial * np.sin(theta) + 
                   v_circ_x * np.sin(theta + np.pi/2))
        
        # Vertical velocity is handled by Stokes' Law in update(), 
        # but we can give an initial upward boost for the blast effect
        self.vz = np.zeros(num_particles) 

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, rain_mmph=0.0, current_time=0.0):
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
            current_time
        )

        # === 3. Horizontal Physics (Momentum Decay → Wind Advection) ===
        # The initial blast momentum decays RAPIDLY (within 1-2 hours)
        # After that, particles are purely advected by wind
        # Use exponential decay: v(t) = v0 * exp(-t/tau)
        # For tau = 1800s (30 min): after 1 hour, momentum is 13% of initial
        
        tau_decay = 1800.0  # Time constant for momentum decay (30 minutes)
        decay_factor = np.exp(-dt / tau_decay)
        
        self.vx[active_indices] *= decay_factor
        self.vy[active_indices] *= decay_factor

        # === STEP 3: Turbulent Diffusion (Random Walk) ===
        # Turbulence adds small-scale randomness but should NOT dominate transport
        # For fallout modeling, we want modest dispersion around the wind trajectory
        
        alts_active = self.alts[active_indices]
        wind_speed = np.sqrt(u_wind**2 + v_wind**2)
        
        # Initialize turbulence arrays
        sigma_h = np.zeros(len(active_indices))  # Horizontal turbulence std dev
        sigma_v = np.zeros(len(active_indices))  # Vertical turbulence std dev
        
        # --- STRATOSPHERE (> 10 km) ---
        # Strong horizontal dispersion but should still be << wind speed
        # Typical: 10-20% of wind speed for realistic spread
        strat_mask = alts_active > 10000
        if np.any(strat_mask):
            # Base + wind-dependent component
            sigma_h[strat_mask] = 0.5 + 0.1 * wind_speed[strat_mask]  # Reduced from 0.3 to 0.1
            
            # Vertical mixing is SUPPRESSED in stratosphere (stable layers)
            sigma_v[strat_mask] = 0.1  # Very weak vertical mixing
        
        # --- TROPOSPHERE (< 10 km) ---
        # More mixing due to convection, but still modest
        trop_mask = alts_active <= 10000
        if np.any(trop_mask):
            sigma_h[trop_mask] = 0.8 + 0.08 * wind_speed[trop_mask]  # ~10% of wind
            sigma_v[trop_mask] = 0.3  # Weak vertical mixing
        
        # Generate random turbulent velocities
        turbulence_u = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_v = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_w = np.random.normal(0, sigma_v, len(active_indices))

        # === STEP 4: Combine Blast Momentum + Wind Advection ===
        # CRITICAL: Don't simply add them!
        # Instead, the particle velocity should TRANSITION from blast to wind
        # Use a weighted blend based on how much momentum has decayed
        
        # Current blast velocity
        v_blast_x = self.vx[active_indices]
        v_blast_y = self.vy[active_indices]
        
        # Calculate blend weight: early time = blast-dominated, late time = wind-dominated
        # After 3*tau (~90 min), blast contribution is < 5%
        time_elapsed_hrs = current_time / 3600.0
        blast_weight = np.exp(-time_elapsed_hrs / 0.5)  # Decay with 30-min time constant
        wind_weight = 1.0 - blast_weight
        
        # Blended velocity (smooth transition from blast to wind)
        u_total = blast_weight * v_blast_x + wind_weight * u_wind + turbulence_u
        v_total = blast_weight * v_blast_y + wind_weight * v_wind + turbulence_v

        # === 4. Vertical Physics (Stokes' Drag with Atmospheric Correction) ===
        # Use actual particle diameters and radii
        diams = self.diameters[active_indices]
        radii = diams / 2.0
        
        # --- 4a. Altitude-Dependent Air Density ---
        # Using barometric formula: rho(z) = rho_0 * exp(-z/H)
        # Scale height H ≈ 8500 m for Earth's atmosphere
        alts_active = self.alts[active_indices]
        scale_height = 8500.0  # meters
        rho_air = AIR_DENSITY * np.exp(-alts_active / scale_height)
        
        # Dynamic viscosity (approximately constant with altitude for our purposes)
        mu = DYNAMIC_VISCOSITY
        
        # --- 4b. Calculate Reynolds Number to Check Flow Regime ---
        # Re = (rho_air * v * d) / mu
        # We need an estimate of v for Re calculation, use previous vz as proxy
        # For first iteration, assume v ~ 1 m/s (typical settling velocity)
        v_estimate = 1.0
        Re = (rho_air * v_estimate * diams) / mu
        
        # --- 4c. Stokes' Law (Valid for Re < 1) ---
        # F_drag = 6 * pi * mu * r * v
        # At terminal velocity: F_drag = F_gravity
        # v_terminal = (2/9) * (rho_p - rho_air) * g * r^2 / mu
        
        v_stokes = (2.0 / 9.0) * ((PARTICLE_DENSITY - rho_air) * GRAVITY * radii**2) / mu
        
        # --- 4d. Cunningham Slip Correction for Small Particles at High Altitude ---
        # At high altitude, air molecules are far apart (mean free path increases)
        # Particles "slip" through air more easily
        # Full formula: C_c = 1 + (λ/r) * [A1 + A2 * exp(-A3 * r/λ)]
        # where A1=2.514, A2=0.8, A3=0.55
        
        # Mean free path scales inversely with air density
        # At sea level: λ ≈ 68 nm
        lambda_0 = 6.8e-8  # meters at sea level
        lambda_mfp = lambda_0 * (AIR_DENSITY / rho_air)  # Increases with altitude
        
        # Knudsen number: Kn = λ/r
        Kn = lambda_mfp / radii
        
        # Cunningham correction factor (Allen & Raabe approximation)
        C_c = 1.0 + Kn * (2.514 + 0.8 * np.exp(-0.55 / Kn))
        
        # Clamp to reasonable range (1 to 10) to avoid numerical instability
        C_c = np.clip(C_c, 1.0, 10.0)
        
        # Apply correction (increases settling velocity for small particles at high altitude)
        v_terminal = v_stokes * C_c
        
        # --- 4e. Drag Correction for Larger Reynolds Numbers ---
        # For Re > 1, Stokes' Law underpredicts drag. Use empirical corrections.
        # Schiller-Naumann correction: C_D = (24/Re) * (1 + 0.15 * Re^0.687)
        # For simplicity, we'll use a conservative correction factor
        
        # Recalculate Re with actual terminal velocity
        Re_actual = (rho_air * v_terminal * diams) / mu
        
        # Apply drag correction for Re > 1
        drag_correction = np.ones_like(Re_actual)
        high_re_mask = Re_actual > 1.0
        if np.any(high_re_mask):
            # Reduce settling velocity for higher Re (more drag)
            drag_correction[high_re_mask] = 1.0 / (1.0 + 0.15 * Re_actual[high_re_mask]**0.687)
        
        v_settling = v_terminal * drag_correction
        
        # --- 4f. Total Vertical Velocity ---
        # No vertical wind component (removed as per user request)
        # Only settling + turbulence
        w_total = -v_settling + turbulence_w  # Negative because downward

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
