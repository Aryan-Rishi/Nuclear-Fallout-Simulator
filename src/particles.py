import numpy as np
from src.config import (R_EARTH, GRAVITY, DRAG_COEFFICIENT, PARTICLE_DENSITY, 
                       AIR_DENSITY_SEA_LEVEL, DRAG_COEFFICIENT_SPHERE,
                       PARTICLE_DIAMETER_MEAN, PARTICLE_DIAMETER_STD)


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

        # Particle properties for drag calculation
        self.diameters = np.array([])  # Particle diameters (meters)
        self.masses = np.array([])  # Particle masses (kg)

        # Status: True = Airborne, False = Deposited
        self.active = np.array([], dtype=bool)
        
        # Store origin for NaN fallback
        self.origin_lat = None
        self.origin_lon = None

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
        
        # Store origin for NaN fallback
        self.origin_lat = origin_lat
        self.origin_lon = origin_lon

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

        # Initialize particle diameters (log-normal distribution for realistic size distribution)
        # Ensure positive values
        self.diameters = np.abs(np.random.normal(PARTICLE_DIAMETER_MEAN, PARTICLE_DIAMETER_STD, num_particles))
        self.diameters = np.clip(self.diameters, PARTICLE_DIAMETER_MEAN * 0.1, PARTICLE_DIAMETER_MEAN * 3.0)
        
        # Calculate particle masses (assuming spherical particles)
        volumes = (4.0 / 3.0) * np.pi * (self.diameters / 2.0) ** 3
        self.masses = volumes * PARTICLE_DENSITY

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, simulation_time=None):
        """
        Main physics step using proper kinematics:
        1. Apply forces to update particle velocities
        2. Add wind advection
        3. Update positions
        4. Check ground collision
        
        Args:
            dt: Time step in seconds
            wind_model: WindModel instance
            simulation_time: Optional simulation time in seconds (for time-dependent wind)
        """
        if not np.any(self.active):
            return

        # Filter only active particles for calculation
        active_indices = np.where(self.active)[0]

        # Clamp velocities before calculations to prevent overflow in drag
        self.vx[active_indices] = np.clip(self.vx[active_indices], -500.0, 500.0)
        self.vy[active_indices] = np.clip(self.vy[active_indices], -500.0, 500.0)
        self.vz[active_indices] = np.clip(self.vz[active_indices], -200.0, 200.0)
        
        # Ensure velocities are finite
        self.vx[active_indices] = np.nan_to_num(self.vx[active_indices], nan=0.0, posinf=500.0, neginf=-500.0)
        self.vy[active_indices] = np.nan_to_num(self.vy[active_indices], nan=0.0, posinf=500.0, neginf=-500.0)
        self.vz[active_indices] = np.nan_to_num(self.vz[active_indices], nan=0.0, posinf=200.0, neginf=-200.0)

        # === STEP 1: Apply Forces to Particle Velocities (Kinematics) ===
        
        # Get particle properties for active particles
        active_diameters = np.nan_to_num(self.diameters[active_indices], nan=PARTICLE_DIAMETER_MEAN)
        active_masses = np.nan_to_num(self.masses[active_indices], nan=1e-12)  # Small non-zero mass
        
        # Calculate air density as function of altitude (exponential decrease)
        # rho = rho_0 * exp(-h/H) where H ≈ 8400m scale height
        scale_height = 8400.0  # meters
        active_alts = np.nan_to_num(self.alts[active_indices], nan=0.0, posinf=200000.0, neginf=0.0)
        air_density = AIR_DENSITY_SEA_LEVEL * np.exp(-active_alts / scale_height)
        air_density = np.clip(air_density, 1e-6, AIR_DENSITY_SEA_LEVEL)  # Prevent division by zero
        air_density = np.nan_to_num(air_density, nan=AIR_DENSITY_SEA_LEVEL)  # Ensure finite
        
        # Calculate cross-sectional area for each particle (assuming spherical)
        areas = np.pi * (active_diameters / 2.0) ** 2
        areas = np.nan_to_num(areas, nan=1e-12)  # Ensure finite and non-zero
        
        # 1a. Gravitational Force
        F_gravity = active_masses * GRAVITY  # Downward force
        
        # 1b. Drag Force (quadratic drag: F_drag = 0.5 * rho * Cd * A * v^2)
        # Drag opposes velocity direction
        
        # Horizontal drag - velocities already clamped above
        v_horizontal = np.sqrt(self.vx[active_indices]**2 + self.vy[active_indices]**2)
        F_drag_horizontal_mag = 0.5 * air_density * DRAG_COEFFICIENT_SPHERE * areas * v_horizontal**2
        a_drag_horizontal = F_drag_horizontal_mag / active_masses
        
        # Apply horizontal drag (opposes velocity direction)
        vx_norm = np.where(v_horizontal > 1e-10, self.vx[active_indices] / v_horizontal, 0)
        vy_norm = np.where(v_horizontal > 1e-10, self.vy[active_indices] / v_horizontal, 0)
        self.vx[active_indices] -= a_drag_horizontal * vx_norm * dt
        self.vy[active_indices] -= a_drag_horizontal * vy_norm * dt
        
        # Vertical drag and gravity
        v_vertical_mag = np.abs(self.vz[active_indices])
        F_drag_vertical_mag = 0.5 * air_density * DRAG_COEFFICIENT_SPHERE * areas * v_vertical_mag**2
        a_drag_vertical = F_drag_vertical_mag / active_masses
        
        # Drag opposes vertical velocity direction
        vz_sign = np.sign(self.vz[active_indices])
        vz_sign = np.where(v_vertical_mag < 1e-10, 0, vz_sign)  # Handle zero velocity
        a_drag_vertical_vector = -a_drag_vertical * vz_sign  # Drag opposes motion
        
        # Net vertical acceleration: gravity (downward) + drag (opposes motion)
        a_vertical = -GRAVITY + a_drag_vertical_vector
        self.vz[active_indices] += a_vertical * dt
        
        # Calculate terminal velocity for falling particles
        # Terminal velocity formula: v_term = sqrt((2 * m * g) / (rho * Cd * A))
        # This is the velocity at which gravitational force equals drag force
        # At equilibrium: m*g = 0.5 * rho * Cd * A * v_term^2
        # Solving for v_term: v_term = sqrt(2 * m * g / (rho * Cd * A))
        
        # Ensure all values are finite and positive
        air_density_safe = np.clip(air_density, 1e-10, np.inf)  # Prevent division by zero
        areas_safe = np.clip(areas, 1e-12, np.inf)  # Ensure non-zero area
        masses_safe = np.clip(active_masses, 1e-15, np.inf)  # Ensure non-zero mass
        
        # Calculate terminal velocity using accurate formula
        # Numerator: 2 * mass * gravity
        numerator = 2.0 * masses_safe * GRAVITY
        
        # Denominator: air_density * drag_coefficient * cross_sectional_area
        denominator = air_density_safe * DRAG_COEFFICIENT_SPHERE * areas_safe
        
        # Terminal velocity
        terminal_velocity = np.sqrt(numerator / denominator)
        
        # Handle edge cases
        terminal_velocity = np.nan_to_num(terminal_velocity, nan=0.1, posinf=50000.0, neginf=0.1)
        
        # Apply realistic limits based on altitude
        # At sea level, small particles (10 um) have terminal velocity ~0.1-1 m/s
        # At high altitude, air density is very low, so terminal velocity can be very high
        # However, we should still apply reasonable physical limits
        
        # For low altitudes (< 10 km): realistic terminal velocity for small particles is 0.1-10 m/s
        # For high altitudes (> 50 km): terminal velocity can be very high due to low air density
        # Use altitude-dependent maximum to prevent unrealistic values while allowing high-altitude behavior
        low_alt_mask = active_alts < 10000.0
        mid_alt_mask = (active_alts >= 10000.0) & (active_alts <= 50000.0)
        high_alt_mask = active_alts > 50000.0
        
        # Set maximum terminal velocity based on altitude
        max_terminal = np.zeros_like(terminal_velocity)
        max_terminal[low_alt_mask] = 10.0  # Low altitude: realistic limit for small particles
        # Mid altitude: linear interpolation from 10 m/s to 10000 m/s
        alt_factor = (active_alts[mid_alt_mask] - 10000.0) / 40000.0  # 0 at 10km, 1 at 50km
        max_terminal[mid_alt_mask] = 10.0 + (10000.0 - 10.0) * alt_factor
        max_terminal[high_alt_mask] = 50000.0  # High altitude: very high but still finite
        
        # Clip terminal velocity to reasonable range
        terminal_velocity = np.clip(terminal_velocity, 0.01, max_terminal)
        
        falling_mask = self.vz[active_indices] < 0
        falling_indices = active_indices[falling_mask]
        if len(falling_indices) > 0:
            falling_local = np.where(falling_mask)[0]
            # Limit downward velocity to terminal velocity (negative, so use maximum)
            self.vz[falling_indices] = np.maximum(self.vz[falling_indices], -terminal_velocity[falling_local])
        
        # Debug: Print altitude and velocity info occasionally
        if not hasattr(self, '_alt_debug_count'):
            self._alt_debug_count = 0
        self._alt_debug_count += 1
        if self._alt_debug_count <= 5 or self._alt_debug_count % 100 == 0:
            if len(active_indices) > 0:
                vz_mean = np.mean(self.vz[active_indices])
                vz_std = np.std(self.vz[active_indices])
                vx_mean = np.mean(self.vx[active_indices])
                vy_mean = np.mean(self.vy[active_indices])
                alt_mean = np.mean(active_alts) / 1000.0
                alt_min = np.min(active_alts) / 1000.0
                alt_max = np.max(active_alts) / 1000.0
                lon_min = np.min(self.lons[active_indices])
                lon_max = np.max(self.lons[active_indices])
                lon_mean = np.mean(self.lons[active_indices])
                v_term_mean = np.mean(terminal_velocity)
                print(f"  Particle update (call {self._alt_debug_count}): "
                      f"alt=[{alt_min:.1f}, {alt_mean:.1f}, {alt_max:.1f}] km, "
                      f"lon=[{lon_min:.2f}, {lon_mean:.2f}, {lon_max:.2f}]°, "
                      f"vx={vx_mean:.1f} m/s, vy={vy_mean:.1f} m/s, vz={vz_mean:.1f}±{vz_std:.1f} m/s, "
                      f"v_term_mean={v_term_mean:.1f} m/s")

        # === STEP 2: Get Wind Advection ===
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
            simulation_time=simulation_time
        )

        # === STEP 3: Turbulent Diffusion (Random Walk) ===
        # Add stochastic component to simulate atmospheric turbulence
        diffusion_strength = 2.0  # m/s standard deviation
        turbulence_u = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_v = np.random.normal(0, diffusion_strength, len(active_indices))
        turbulence_w = np.random.normal(0, diffusion_strength * 0.5, len(active_indices))

        # === STEP 4: Calculate Total Velocity ===
        # Total velocity = particle velocity + wind advection + turbulence
        u_total = self.vx[active_indices] + u_wind + turbulence_u
        v_total = self.vy[active_indices] + v_wind + turbulence_v
        w_total = self.vz[active_indices] + w_wind + turbulence_w
        
        # Validate velocities to prevent NaN/Inf
        # Check for NaN in input velocities first
        if np.any(np.isnan(self.vx[active_indices])) or np.any(np.isnan(self.vy[active_indices])) or np.any(np.isnan(self.vz[active_indices])):
            print(f"Warning: NaN detected in particle velocities, resetting to zero")
            self.vx[active_indices] = np.nan_to_num(self.vx[active_indices], nan=0.0)
            self.vy[active_indices] = np.nan_to_num(self.vy[active_indices], nan=0.0)
            self.vz[active_indices] = np.nan_to_num(self.vz[active_indices], nan=0.0)
        
        u_total = np.nan_to_num(u_total, nan=0.0, posinf=1000.0, neginf=-1000.0)
        v_total = np.nan_to_num(v_total, nan=0.0, posinf=1000.0, neginf=-1000.0)
        w_total = np.nan_to_num(w_total, nan=0.0, posinf=1000.0, neginf=-1000.0)
        
        # Clip velocities to reasonable ranges
        u_total = np.clip(u_total, -500.0, 500.0)  # m/s
        v_total = np.clip(v_total, -500.0, 500.0)
        w_total = np.clip(w_total, -200.0, 200.0)
        
        # Debug: Print wind contribution on first few calls
        if not hasattr(self, '_wind_debug_printed'):
            self._wind_debug_printed = 0
        self._wind_debug_printed += 1
        if self._wind_debug_printed <= 3:
            wind_magnitude = np.sqrt(u_wind**2 + v_wind**2)
            particle_speed = np.sqrt(self.vx[active_indices]**2 + self.vy[active_indices]**2)
            print(f"Wind check (call {self._wind_debug_printed}): "
                  f"u_wind={np.mean(u_wind):.2f}±{np.std(u_wind):.2f} m/s, "
                  f"v_wind={np.mean(v_wind):.2f}±{np.std(v_wind):.2f} m/s, "
                  f"wind_mag={np.mean(wind_magnitude):.2f} m/s, "
                  f"particle_speed={np.mean(particle_speed):.2f} m/s, "
                  f"ratio={np.mean(wind_magnitude)/np.mean(particle_speed)*100:.1f}%")
            print(f"  Sample wind values: u=[{u_wind[:5]}] m/s, v=[{v_wind[:5]}] m/s")
            print(f"  Particle altitudes: [{self.alts[active_indices].min()/1000:.1f}, {self.alts[active_indices].max()/1000:.1f}] km")

        # === STEP 5: Update Positions (Kinematic Integration) ===
        # position(t+dt) = position(t) + velocity * dt

        # Validate current coordinates before update
        current_lats = self.lats[active_indices]
        current_lons = self.lons[active_indices]
        current_alts = self.alts[active_indices]
        
        # Check for NaN in coordinates and fix them
        if np.any(np.isnan(current_lats)) or np.any(np.isnan(current_lons)) or np.any(np.isnan(current_alts)):
            print(f"Warning: NaN detected in particle coordinates before update, fixing...")
            nan_mask_lat = np.isnan(current_lats)
            nan_mask_lon = np.isnan(current_lons)
            nan_mask_alt = np.isnan(current_alts)
            
            if self.origin_lat is not None:
                current_lats[nan_mask_lat] = self.origin_lat
                current_lons[nan_mask_lon] = self.origin_lon
            else:
                current_lats[nan_mask_lat] = 0.0
                current_lons[nan_mask_lon] = 0.0
            current_alts[nan_mask_alt] = 0.0
            
            # Update the arrays
            self.lats[active_indices] = current_lats
            self.lons[active_indices] = current_lons
            self.alts[active_indices] = current_alts

        # Validate current coordinates before update
        fallback_lat = self.origin_lat if self.origin_lat is not None else 0.0
        fallback_lon = self.origin_lon if self.origin_lon is not None else 0.0
        current_lats = np.nan_to_num(current_lats, nan=fallback_lat, posinf=90.0, neginf=-90.0)
        current_lats = np.clip(current_lats, -90.0, 90.0)
        
        # Update positions using spherical geometry (like working code)
        # Use Earth's radius directly: s = r * theta, so theta = s / r
        # Convert velocity (m/s) to position change using spherical geometry
        R = R_EARTH  # Earth's radius in meters
        
        # Calculate position changes in radians (like working code)
        # d_lat = (v_wind + v_particle) * dt / R
        # d_lon = (u_wind + u_particle) * dt / (R * cos(lat))
        dlat_rad = (v_total * dt) / R
        cos_lats = np.cos(np.radians(current_lats))
        # Prevent division by zero or very small values
        cos_lats = np.clip(cos_lats, 0.01, 1.0)  # Clamp to reasonable range
        dlon_rad = (u_total * dt) / (R * cos_lats)
        dalt = w_total * dt

        # Validate changes to prevent NaN/Inf
        dlat_rad = np.nan_to_num(dlat_rad, nan=0.0, posinf=0.1, neginf=-0.1)
        dlon_rad = np.nan_to_num(dlon_rad, nan=0.0, posinf=0.1, neginf=-0.1)
        dalt = np.nan_to_num(dalt, nan=0.0, posinf=100000.0, neginf=-100000.0)
        
        # Convert radians to degrees (like working code)
        dlat = np.rad2deg(dlat_rad)
        dlon = np.rad2deg(dlon_rad)
        
        # Limit changes to reasonable range
        dlat = np.clip(dlat, -10.0, 10.0)  # Limit to reasonable range (±10 degrees)
        dlon = np.clip(dlon, -10.0, 10.0)
        dalt = np.clip(dalt, -100000.0, 100000.0)  # Limit altitude change

        # Update coordinates
        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt
        
        # Validate final coordinates to prevent NaN/Inf
        self.lats[active_indices] = np.nan_to_num(self.lats[active_indices], nan=fallback_lat, posinf=90.0, neginf=-90.0)
        self.lats[active_indices] = np.clip(self.lats[active_indices], -90.0, 90.0)
        
        self.lons[active_indices] = np.nan_to_num(self.lons[active_indices], nan=fallback_lon, posinf=180.0, neginf=-180.0)
        # Wrap longitude to stay within [-180, 180] (like working code)
        # Use modulo operation: ((lon + 180) % 360) - 180
        self.lons[active_indices] = ((self.lons[active_indices] + 180.0) % 360.0) - 180.0
        
        self.alts[active_indices] = np.nan_to_num(self.alts[active_indices], nan=0.0, posinf=200000.0, neginf=-1000.0)
        self.alts[active_indices] = np.clip(self.alts[active_indices], -1000.0, 200000.0)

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
