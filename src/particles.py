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
    BLAST_TO_WIND_TRANSITION_TIME,
    TURBULENCE_BASE_TROPOSPHERE,
    TURBULENCE_BASE_STRATOSPHERE,
    TURBULENCE_WIND_SCALING,
    CROSS_WIND_ENHANCEMENT,
    SPATIAL_WIND_VARIATION,
    WIND_SPATIAL_SCALE,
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
        # Based on observed nuclear test data:
        # Tsar Bomba (50 Mt): Height ~64 km, Top width ~100 km, Base width ~40 km
        # Scaling laws calibrated to match observed data
        yield_mt = yield_kt / 1000.0
        
        # Height scaling: Calibrated to Tsar Bomba (64 km for 50 Mt)
        # h = 12.7 * Y^0.4 km → 12.7 * 50^0.4 ≈ 64 km
        h_cap = 12700 * (yield_mt**0.4)  # Cap/top height in meters
        h_stem = h_cap * 0.3               # Stem height (bottom of cap) - ~30% of total
        
        # Width scaling: Calibrated to Tsar Bomba observations
        # Top width: 7.87 * Y^0.65 km → 7.87 * 50^0.65 ≈ 100 km
        # Base width: 3.15 * Y^0.65 km → 3.15 * 50^0.65 ≈ 40 km
        width_top = 7870 * (yield_mt**0.65)  # Top width in meters
        width_base = 3150 * (yield_mt**0.65)  # Base width in meters
        
        # Cloud radius (average of top and base)
        r_cloud = (width_top + width_base) / 4.0  # Average radius
        
        # Toroid (ring) parameters
        r_major = r_cloud * 0.6  # Major radius of the torus (distance from center to tube center)
        r_minor = h_cap - h_stem  # Minor radius (tube thickness)
        
        print(f"Initializing TOROIDAL Cloud:")
        print(f"  Cap height: {h_cap/1000:.1f} km")
        print(f"  Stem height: {h_stem/1000:.1f} km")
        print(f"  Top width: {width_top/1000:.1f} km")
        print(f"  Base width: {width_base/1000:.1f} km")
        print(f"  Cloud radius (avg): {r_cloud/1000:.1f} km")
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

    def _get_size_dependent_scavenging_coefficient(self, diameters):
        """
        Calculate particle-size-dependent scavenging coefficient A.
        
        Based on Seinfeld & Pandis (2016) "Atmospheric Chemistry and Physics", Ch. 18.
        Collision efficiency increases with particle size.
        
        Args:
            diameters: Array of particle diameters in meters
        
        Returns:
            Array of scavenging coefficients A (s⁻¹ per (mm/hr)^B)
        """
        # Convert diameters to microns for easier handling
        diameters_um = diameters * 1e6  # Convert m to μm
        
        # Size-dependent scavenging coefficients (Seinfeld & Pandis, 2016, Table 18.1)
        # Base coefficient for 0.1-1 μm particles: 1e-4
        # Very fine (< 0.1 μm): ~1e-5
        # Fine (0.1-1 μm): ~1e-4
        # Coarse (1-10 μm): ~5e-4 to 1e-3
        # Very coarse (> 10 μm): ~1e-3 to 1e-2
        
        # Use piecewise linear interpolation in log space
        # Reference points (diameter in μm, coefficient A)
        ref_diameters_um = np.array([0.01, 0.1, 1.0, 10.0, 100.0])
        ref_coefficients = np.array([5e-6, 1e-5, 1e-4, 5e-4, 1e-3])
        
        # Interpolate in log space for smoother transitions
        log_diameters = np.log10(np.maximum(diameters_um, 0.01))  # Clamp minimum
        log_ref_diameters = np.log10(ref_diameters_um)
        log_ref_coeffs = np.log10(ref_coefficients)
        
        # Linear interpolation in log space
        coefficients = np.power(10.0, np.interp(log_diameters, log_ref_diameters, log_ref_coeffs))
        
        # Clamp to reasonable range
        coefficients = np.clip(coefficients, 1e-6, 1e-2)
        
        return coefficients
    
    def update(self, dt, rain_model=None, wind_model=None, current_time=0.0):
        """
        Main physics step using proper kinematics:
        1. Apply forces to update particle velocities
        2. Apply Wet Deposition (if raining) - NOW WITH SIZE-DEPENDENT SCAVENGING
        3. Apply Wind Advection (if wind model provided)
        4. Update positions
        5. Check ground collision
        6. Apply Radioactive Decay
        
        Args:
            dt: Time step in seconds
            rain_model: RainModel instance (or None for no rain)
            wind_model: WindModel instance (or None for no wind)
            current_time: Current simulation time in seconds
        """
        
        # === STEP -1: Radioactive Decay (Happens to ALL particles, active or deposited) ===
        # A(t) = A(t-dt) * exp(-lambda * dt)
        decay_factor = np.exp(-DECAY_CONSTANT_LAMBDA * dt)
        self.activity *= decay_factor
        
        if not np.any(self.active):
            return

        active_indices = np.where(self.active)[0]

        # === STEP 0: Wet Deposition (Scavenging) - SIZE-DEPENDENT ===
        if rain_model is not None and rain_model.mode != "none":
            # Get rain intensity at particle locations (altitude-dependent)
            active_lats = self.lats[active_indices]
            active_lons = self.lons[active_indices]
            active_alts = self.alts[active_indices]
            active_diameters = self.diameters[active_indices]
            
            rain_intensities = rain_model.get_rain_intensity(
                active_lats, active_lons, active_alts, current_time
            )
            
            # Only process particles where rain > 0 (below cloud base)
            raining_mask = rain_intensities > 0.0
            
            if np.any(raining_mask):
                # Calculate SIZE-DEPENDENT scavenging coefficients
                # Each particle gets its own coefficient based on diameter
                size_dependent_A = self._get_size_dependent_scavenging_coefficient(
                    active_diameters[raining_mask]
                )
                
                # Calculate scavenging coefficient Lambda = A(d) * I^B for each particle
                # Lambda has units s⁻¹
                scavenging_coeffs = size_dependent_A * (
                    rain_intensities[raining_mask]**SCAVENGING_EXPONENT_B
                )
                
                # Probability of being scavenged in time dt: P = 1 - exp(-Lambda * dt)
                prob_scavenge = 1.0 - np.exp(-scavenging_coeffs * dt)
                
                # Random roll for each particle in rain
                random_rolls = np.random.uniform(0, 1, len(prob_scavenge))
                scavenged_local_mask = random_rolls < prob_scavenge
                
                # Map back to active_indices
                scavenged_in_rain = np.zeros(len(active_indices), dtype=bool)
                rain_indices = np.where(raining_mask)[0]
                scavenged_in_rain[rain_indices[scavenged_local_mask]] = True
                
                if np.any(scavenged_in_rain):
                    # Indices within active_indices that get scavenged
                    scavenged_global_indices = active_indices[scavenged_in_rain]
                    
                    # Mark as deposited immediately
                    self.active[scavenged_global_indices] = False
                    self.alts[scavenged_global_indices] = 0.0
                    self.vx[scavenged_global_indices] = 0.0
                    self.vy[scavenged_global_indices] = 0.0
                    self.vz[scavenged_global_indices] = 0.0
                    
                    # Remove scavenged particles from active_indices for subsequent physics steps
                    active_indices = active_indices[~scavenged_in_rain]
                    
                    # If no particles left active after scavenging, return early
                    if len(active_indices) == 0:
                        return

        # === STEP 1: Horizontal Physics (Blast Momentum Decay) ===
        # The initial blast momentum decays over time due to air resistance
        # Use exponential decay: v(t) = v0 * exp(-t/tau)
        
        tau_decay = 1800.0  # Time constant for momentum decay (30 minutes)
        decay_factor = np.exp(-dt / tau_decay)
        
        self.vx[active_indices] *= decay_factor
        self.vy[active_indices] *= decay_factor

        # === STEP 2: Wind Advection (Get wind vectors first for turbulence calculation) ===
        # Get altitude array first (needed for wind and turbulence)
        alts_active = self.alts[active_indices]
        
        # Get wind vectors for active particles (altitude-dependent)
        u_wind = np.zeros(len(active_indices))
        v_wind = np.zeros(len(active_indices))
        w_wind = np.zeros(len(active_indices))
        
        if wind_model is not None:
            current_lats = self.lats[active_indices]
            current_lons = self.lons[active_indices]
            # Pass particle indices to ensure each particle gets unique wind variation
            # This is critical for particles starting close together (e.g., in toroidal cloud)
            # active_indices is already a numpy array, so we can pass it directly
            u_wind, v_wind, w_wind = wind_model.get_wind_at(
                current_lats, current_lons, alts_active, current_time, active_indices
            )
        
        # === STEP 3: Enhanced Turbulent Diffusion with Cross-Wind Enhancement ===
        # Realistic turbulence model that creates elliptical plume patterns
        # Turbulence scales with wind speed and is stronger cross-wind
        
        # Calculate wind speed for turbulence scaling
        wind_speed = np.sqrt(u_wind**2 + v_wind**2)
        # Avoid division by zero - use small epsilon for zero wind
        wind_speed = np.maximum(wind_speed, 0.1)
        
        # Initialize turbulence arrays
        sigma_along = np.zeros(len(active_indices))  # Along-wind turbulence
        sigma_cross = np.zeros(len(active_indices))  # Cross-wind turbulence (stronger)
        sigma_v = np.zeros(len(active_indices))  # Vertical turbulence
        
        # --- STRATOSPHERE (> 10 km) ---
        # Stable layers, minimal mixing
        strat_mask = alts_active > 10000
        if np.any(strat_mask):
            base_turb = TURBULENCE_BASE_STRATOSPHERE
            # Turbulence scales with wind speed
            sigma_along[strat_mask] = base_turb + TURBULENCE_WIND_SCALING * wind_speed[strat_mask]
            sigma_cross[strat_mask] = sigma_along[strat_mask] * CROSS_WIND_ENHANCEMENT
            sigma_v[strat_mask] = base_turb * 0.3  # Weak vertical mixing
        
        # --- TROPOSPHERE (< 10 km) ---
        # More mixing due to convection, stronger near surface
        trop_mask = alts_active <= 10000
        if np.any(trop_mask):
            # Base turbulence increases near surface (boundary layer mixing)
            # Altitude-dependent: stronger turbulence at lower altitudes
            alt_factor = 1.0 + (2000.0 - np.minimum(alts_active[trop_mask], 2000.0)) / 2000.0
            base_turb = TURBULENCE_BASE_TROPOSPHERE * alt_factor
            
            # Turbulence scales with wind speed
            sigma_along[trop_mask] = base_turb + TURBULENCE_WIND_SCALING * wind_speed[trop_mask]
            sigma_cross[trop_mask] = sigma_along[trop_mask] * CROSS_WIND_ENHANCEMENT
            sigma_v[trop_mask] = base_turb * 0.4  # Moderate vertical mixing
        
        # Calculate wind direction for cross-wind decomposition
        # Wind direction (where wind comes FROM, meteorological convention)
        # Handle zero wind case
        u_wind_safe = np.where(wind_speed > 0.1, u_wind, 0.0)
        v_wind_safe = np.where(wind_speed > 0.1, v_wind, 1.0)  # Default to north if no wind
        wind_dir = np.arctan2(-u_wind_safe, -v_wind_safe)  # Angle in radians
        
        # Generate turbulent velocities in along-wind and cross-wind directions
        turbulence_along = np.random.normal(0, sigma_along, len(active_indices))
        turbulence_cross = np.random.normal(0, sigma_cross, len(active_indices))
        turbulence_w = np.random.normal(0, sigma_v, len(active_indices))
        
        # Rotate turbulence from along/cross-wind to u/v components
        # Along-wind: parallel to wind direction
        # Cross-wind: perpendicular to wind direction
        turbulence_u = (turbulence_along * np.sin(wind_dir) + 
                        turbulence_cross * np.cos(wind_dir))
        turbulence_v = (turbulence_along * np.cos(wind_dir) - 
                       turbulence_cross * np.sin(wind_dir))
        
        # === STEP 4: Blast-to-Wind Transition ===
        # NOTE: Spatial wind variation is already applied in real_wind_data.py (with proper randomness)
        # Removing redundant deterministic spatial variation that was causing straight-line patterns
        # The wind_model.get_wind_at() already returns wind with proper spatial variation and randomness
        
        # === STEP 5: Wind Advection ===
        # Wind affects particles directly - use API values as-is, no weighting or transition
        # Blast momentum decays naturally, wind takes over immediately
        
        # Total horizontal velocity = blast (decaying) + wind (direct from API) + turbulence
        # Blast momentum is already in vx, vy (decaying exponentially)
        # Wind values come directly from API/model - use them directly
        u_total = self.vx[active_indices] + u_wind + turbulence_u
        v_total = self.vy[active_indices] + v_wind + turbulence_v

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
        
        # --- 4f. Wind-Induced Turbulent Mixing Effect on Settling ---
        # CRITICAL: Strong winds create turbulent mixing that reduces effective settling velocity
        # This is a key mechanism - particles stay suspended longer in windy conditions
        # Source: Stull (1988) - turbulent mixing in boundary layer reduces particle settling
        # 
        # Turbulent mixing coefficient: stronger winds = more mixing = slower effective settling
        # Typical reduction: 10-50% depending on wind speed and atmospheric stability
        # Reference: Seinfeld & Pandis (2016) - turbulent mixing reduces gravitational settling
        
        # Calculate mixing reduction factor based on wind speed and turbulence
        # Stronger horizontal wind = more turbulent mixing = particles stay suspended longer
        horizontal_wind_speed = np.sqrt(u_wind**2 + v_wind**2)
        
        # Turbulent mixing reduces effective settling velocity
        # Mixing strength scales with wind speed (Stull 1988, Ch. 9)
        # Typical mixing reduction: 0.5-0.9 (50% to 10% reduction in settling velocity)
        # Stronger winds create more mixing, keeping particles suspended longer
        mixing_reduction_factor = np.ones_like(v_settling)
        
        # Apply mixing reduction based on wind speed and altitude
        # Boundary layer (< 2 km): Strong mixing effect
        boundary_layer_mask = alts_active <= 2000.0
        if np.any(boundary_layer_mask):
            # In boundary layer, mixing is strongest
            # Reduction: 0.5 (50% slower settling) at 20 m/s wind, 0.9 (10% slower) at 0 m/s
            wind_factor = np.clip(horizontal_wind_speed[boundary_layer_mask] / 20.0, 0.0, 1.0)
            mixing_reduction_factor[boundary_layer_mask] = 0.9 - 0.4 * wind_factor
        
        # Troposphere (2-10 km): Moderate mixing
        troposphere_mask = (alts_active > 2000.0) & (alts_active <= 10000.0)
        if np.any(troposphere_mask):
            # Less mixing in free troposphere
            wind_factor = np.clip(horizontal_wind_speed[troposphere_mask] / 30.0, 0.0, 1.0)
            mixing_reduction_factor[troposphere_mask] = 0.95 - 0.2 * wind_factor
        
        # Stratosphere (> 10 km): Minimal mixing (stable)
        stratosphere_mask = alts_active > 10000.0
        if np.any(stratosphere_mask):
            # Very stable, minimal mixing effect
            mixing_reduction_factor[stratosphere_mask] = 0.98
        
        # Apply mixing reduction to settling velocity
        # Stronger winds = more mixing = slower effective settling = particles stay airborne longer
        v_settling_effective = v_settling * mixing_reduction_factor
        
        # --- 4g. Total Vertical Velocity ---
        # Settling velocity (downward, reduced by mixing) + vertical wind + turbulence
        # Vertical wind can be updraft (positive) or downdraft (negative)
        # Turbulent mixing reduces effective settling, keeping particles suspended longer
        w_total = -v_settling_effective + w_wind + turbulence_w  # Negative settling because downward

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
