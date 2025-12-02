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
    manages the lagrangian particles: storage, initialisation, and physics updates.
    """

    def __init__(self):
        self.num_particles = 0
        self.yield_kt = 0.0

        # state arrays
        self.lats = np.array([])
        self.lons = np.array([])
        self.alts = np.array([])

        # velocity arrays (m/s)
        self.vx = np.array([])
        self.vy = np.array([])
        self.vz = np.array([])

        # properties
        self.diameters = np.array([])
        self.activity = np.array([])

        # status
        self.active = np.array([], dtype=bool)

    def initialise_cloud(self, yield_kt, origin_lat, origin_lon, num_particles=1000):
        """
        initialises the mushroom cloud with toroidal structure.
        """
        self.num_particles = num_particles
        self.yield_kt = yield_kt

        # 1. cloud dimensions
        yield_mt = yield_kt / 1000.0
        h_cap = 12500 * (yield_mt**0.25)
        h_stem = h_cap * 0.4
        r_cloud = 3000 * (yield_mt ** (1.0 / 3.0))

        r_major = r_cloud * 0.6
        r_minor = h_cap - h_stem

        print(f"initialising toroidal cloud:")
        print(f"  cap height: {h_cap / 1000:.1f} km")
        print(f"  stem height: {h_stem / 1000:.1f} km")
        print(f"  cloud radius: {r_cloud / 1000:.1f} km")

        # 2. toroidal distribution
        theta_torus = np.random.uniform(0, 2 * np.pi, num_particles)
        phi_torus = np.random.uniform(0, 2 * np.pi, num_particles)

        u = np.random.uniform(0, 1, num_particles)
        r_tube = r_minor * np.sqrt(u)

        r_from_center = r_major + r_tube * np.cos(phi_torus)
        x_local = r_from_center * np.cos(theta_torus)
        y_local = r_from_center * np.sin(theta_torus)
        z_local = r_tube * np.sin(phi_torus)

        h_center = (h_cap + h_stem) / 2.0
        self.alts = h_center + z_local

        r = np.sqrt(x_local**2 + y_local**2)
        theta = np.arctan2(y_local, x_local)

        # 3. lat/lon conversion
        dx = r * np.cos(theta)
        dy = r * np.sin(theta)
        dlat = dy / 111000.0
        dlon = dx / (111000.0 * np.cos(np.radians(origin_lat)))

        self.lats = np.full(num_particles, origin_lat) + dlat
        self.lons = np.full(num_particles, origin_lon) + dlon

        # 4. particle sizes (log-normal)
        mean_log = np.log(1e-4)
        sigma_log = 0.6
        self.diameters = np.random.lognormal(mean_log, sigma_log, num_particles)
        self.diameters = np.clip(self.diameters, 1e-6, 2e-3)

        # 5. initial activity
        ref_diameter = 1e-4
        vol_ratio = (self.diameters / ref_diameter) ** 3
        self.activity = INITIAL_ACTIVITY_BQ * vol_ratio

        # 6. initial velocities
        speed_radial = 15.0 * (yield_mt ** (1.0 / 6.0))
        speed_vortex = speed_radial * 0.5
        v_circ_x = -speed_vortex * np.sin(phi_torus)

        self.vx = speed_radial * np.cos(theta) + v_circ_x * np.cos(theta + np.pi / 2)
        self.vy = speed_radial * np.sin(theta) + v_circ_x * np.sin(theta + np.pi / 2)
        self.vz = np.zeros(num_particles)

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, rain_mmph=0.0, current_time=0.0):
        """
        main physics step: forces, advection, deposition, decay.
        """
        # radioactive decay
        decay_factor = np.exp(-DECAY_CONSTANT_LAMBDA * dt)
        self.activity *= decay_factor

        if not np.any(self.active):
            return

        active_indices = np.where(self.active)[0]

        # wet deposition
        if rain_mmph > 0:
            scavenging_coeff = SCAVENGING_COEFFICIENT_A * (
                rain_mmph**SCAVENGING_EXPONENT_B
            )
            prob_scavenge = 1.0 - np.exp(-scavenging_coeff * dt)
            random_rolls = np.random.uniform(0, 1, len(active_indices))
            scavenged_mask = random_rolls < prob_scavenge

            if np.any(scavenged_mask):
                scavenged_indices = active_indices[scavenged_mask]
                self.active[scavenged_indices] = False
                self.alts[scavenged_indices] = 0.0
                self.vx[scavenged_indices] = 0.0
                self.vy[scavenged_indices] = 0.0
                self.vz[scavenged_indices] = 0.0
                
                active_indices = active_indices[~scavenged_mask]
                if len(active_indices) == 0:
                    return

        # get wind
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
            current_time,
        )

        # momentum decay
        yield_mt = max(self.yield_kt / 1000.0, 0.001)
        tau_decay = 2000.0 * (yield_mt**0.25)
        tau_decay = np.clip(tau_decay, 600.0, 7200.0)
        
        decay_factor = np.exp(-dt / tau_decay)
        self.vx[active_indices] *= decay_factor
        self.vy[active_indices] *= decay_factor

        # turbulent diffusion
        alts_active = self.alts[active_indices]
        sigma_h = np.zeros(len(active_indices))
        sigma_v = np.zeros(len(active_indices))

        # boundary layer (< 2 km)
        bl_mask = alts_active < 2000
        if np.any(bl_mask):
            kh_bl = 10000.0
            kv_bl = 10.0
            sigma_h[bl_mask] = np.sqrt(2 * kh_bl / dt)
            sigma_v[bl_mask] = np.sqrt(2 * kv_bl / dt)

        # troposphere (2-10 km)
        trop_mask = (alts_active >= 2000) & (alts_active <= 10000)
        if np.any(trop_mask):
            kh_trop = 5000.0
            kv_trop = 5.0
            sigma_h[trop_mask] = np.sqrt(2 * kh_trop / dt)
            sigma_v[trop_mask] = np.sqrt(2 * kv_trop / dt)

        # stratosphere (> 10 km)
        strat_mask = alts_active > 10000
        if np.any(strat_mask):
            kh_strat = 1000.0
            kv_strat = 0.5
            sigma_h[strat_mask] = np.sqrt(2 * kh_strat / dt)
            sigma_v[strat_mask] = np.sqrt(2 * kv_strat / dt)

        turbulence_u = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_v = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_w = np.random.normal(0, sigma_v, len(active_indices))

        # total horizontal velocity
        u_total = self.vx[active_indices] + u_wind + turbulence_u
        v_total = self.vy[active_indices] + v_wind + turbulence_v

        # vertical physics (stokes' law)
        diams = self.diameters[active_indices]
        radii = diams / 2.0
        
        scale_height = 8500.0
        rho_air = AIR_DENSITY * np.exp(-alts_active / scale_height)
        mu = DYNAMIC_VISCOSITY

        # stokes' law
        v_stokes = (
            (2.0 / 9.0) * ((PARTICLE_DENSITY - rho_air) * GRAVITY * radii**2) / mu
        )

        # cunningham slip correction
        lambda_0 = 6.8e-8
        lambda_mfp = lambda_0 * (AIR_DENSITY / rho_air)
        kn = lambda_mfp / radii
        c_c = 1.0 + kn * (2.514 + 0.8 * np.exp(-0.55 / kn))
        c_c = np.clip(c_c, 1.0, 10.0)
        v_terminal = v_stokes * c_c

        # drag correction for re > 1
        re_actual = (rho_air * v_terminal * diams) / mu
        drag_correction = np.ones_like(re_actual)
        high_re_mask = re_actual > 1.0
        if np.any(high_re_mask):
            drag_correction[high_re_mask] = 1.0 / (
                1.0 + 0.15 * re_actual[high_re_mask] ** 0.687
            )
        v_settling = v_terminal * drag_correction

        w_total = -v_settling + turbulence_w

        # integration
        current_lats = self.lats[active_indices]
        dlat = (v_total * dt) / 111000.0
        dlon = (u_total * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w_total * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # ground collision
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            hit_local = np.where(ground_hits)[0]
            hit_global = active_indices[hit_local]

            self.active[hit_global] = False
            self.alts[hit_global] = 0.0
