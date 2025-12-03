import numpy as np
from src.config import (
    GRAVITY,
    AIR_DENSITY,
    DYNAMIC_VISCOSITY,
    PARTICLE_DENSITY,
    SCAVENGING_COEFFICIENT_A,
    SCAVENGING_EXPONENT_B,
    DECAY_CONSTANT_LAMBDA,
    INITIAL_ACTIVITY_BQ,
)


class ParticleManager:
    """manages lagrangian particles: storage, initialisation, and physics updates."""

    def __init__(self):
        self.num_particles = 0
        self.lats = np.array([])
        self.lons = np.array([])
        self.alts = np.array([])
        self.vx = np.array([])
        self.vy = np.array([])
        self.vz = np.array([])
        self.diameters = np.array([])
        self.activity = np.array([])
        self.active = np.array([], dtype=bool)

    def initialise_cloud(self, yield_kt, origin_lat, origin_lon, num_particles=1000):
        """initialise mushroom cloud with toroidal structure based on glasstone & dolan scaling."""
        self.num_particles = num_particles

        # cloud dimensions from scaling laws (glasstone & dolan 1977)
        # h_cap = 12500 * y^0.25 metres, r_cloud = 3000 * y^(1/3) metres
        yield_mt = yield_kt / 1000.0
        h_cap = 12500 * (yield_mt ** 0.25)
        h_stem = h_cap * 0.4
        r_cloud = 3000 * (yield_mt ** (1.0 / 3.0))

        r_major = r_cloud * 0.6
        r_minor = h_cap - h_stem

        print(f"initialising toroidal cloud:")
        print(f"  cap height: {h_cap / 1000:.1f} km")
        print(f"  cloud radius: {r_cloud / 1000:.1f} km")

        # toroidal distribution using parametric coordinates (theta, phi)
        theta_torus = np.random.uniform(0, 2 * np.pi, num_particles)
        phi_torus = np.random.uniform(0, 2 * np.pi, num_particles)

        # uniform volume distribution within tube
        u = np.random.uniform(0, 1, num_particles)
        r_tube = r_minor * np.sqrt(u)

        # convert toroidal to cartesian coordinates
        r_from_center = r_major + r_tube * np.cos(phi_torus)
        x_local = r_from_center * np.cos(theta_torus)
        y_local = r_from_center * np.sin(theta_torus)
        z_local = r_tube * np.sin(phi_torus)

        h_center = (h_cap + h_stem) / 2.0
        self.alts = h_center + z_local

        r = np.sqrt(x_local ** 2 + y_local ** 2)
        theta = np.arctan2(y_local, x_local)

        # convert to lat/lon (111000 m per degree)
        dx = r * np.cos(theta)
        dy = r * np.sin(theta)
        dlat = dy / 111000.0
        dlon = dx / (111000.0 * np.cos(np.radians(origin_lat)))

        self.lats = np.full(num_particles, origin_lat) + dlat
        self.lons = np.full(num_particles, origin_lon) + dlon

        # particle sizes: log-normal distribution, mean 100 microns
        mean_log = np.log(1e-4)
        sigma_log = 0.6
        self.diameters = np.random.lognormal(mean_log, sigma_log, num_particles)
        self.diameters = np.clip(self.diameters, 1e-6, 2e-3)

        # initial activity proportional to volume (d^3)
        ref_diameter = 1e-4
        vol_ratio = (self.diameters / ref_diameter) ** 3
        self.activity = INITIAL_ACTIVITY_BQ * vol_ratio

        # initial velocities: radial expansion + vortex circulation
        # v_radial = 15 * y^(1/6) m/s from scaling laws
        speed_radial = 15.0 * (yield_mt ** (1.0 / 6.0))
        speed_vortex = speed_radial * 0.5
        v_circ_x = -speed_vortex * np.sin(phi_torus)

        self.vx = speed_radial * np.cos(theta) + v_circ_x * np.cos(theta + np.pi / 2)
        self.vy = speed_radial * np.sin(theta) + v_circ_x * np.sin(theta + np.pi / 2)
        self.vz = np.zeros(num_particles)

        self.active = np.ones(num_particles, dtype=bool)

    def update(self, dt, wind_model, rain_mmph=0.0, current_time=0.0):
        """main physics step: forces, advection, deposition, decay."""

        # radioactive decay: a(t) = a(t-dt) * exp(-lambda * dt)
        decay_factor = np.exp(-DECAY_CONSTANT_LAMBDA * dt)
        self.activity *= decay_factor

        if not np.any(self.active):
            return

        active_indices = np.where(self.active)[0]

        # wet deposition (rain scavenging)
        # scavenging coefficient: lambda = a * i^b
        # removal probability: p = 1 - exp(-lambda * dt)
        if rain_mmph > 0:
            scavenging_coeff = SCAVENGING_COEFFICIENT_A * (rain_mmph ** SCAVENGING_EXPONENT_B)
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

        # get wind at particle positions
        u_wind, v_wind, w_wind = wind_model.get_wind_at(
            self.lats[active_indices],
            self.lons[active_indices],
            self.alts[active_indices],
            current_time,
        )

        # blast momentum decay: v(t) = v0 * exp(-dt/tau), tau = 30 min
        tau_decay = 1800.0
        decay_factor = np.exp(-dt / tau_decay)
        self.vx[active_indices] *= decay_factor
        self.vy[active_indices] *= decay_factor

        # turbulent diffusion using langevin equation
        # sigma = sqrt(2 * k / dt) where k is eddy diffusivity
        alts_active = self.alts[active_indices]
        wind_speed = np.sqrt(u_wind ** 2 + v_wind ** 2)

        sigma_h = np.zeros(len(active_indices))
        sigma_v = np.zeros(len(active_indices))

        # stratosphere (> 10 km): weak vertical mixing
        strat_mask = alts_active > 10000
        if np.any(strat_mask):
            sigma_h[strat_mask] = 0.5 + 0.1 * wind_speed[strat_mask]
            sigma_v[strat_mask] = 0.1

        # troposphere (< 10 km): more convective mixing
        trop_mask = alts_active <= 10000
        if np.any(trop_mask):
            sigma_h[trop_mask] = 0.8 + 0.08 * wind_speed[trop_mask]
            sigma_v[trop_mask] = 0.3

        turbulence_u = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_v = np.random.normal(0, sigma_h, len(active_indices))
        turbulence_w = np.random.normal(0, sigma_v, len(active_indices))

        # combine blast momentum and wind advection
        # weighted blend: early = blast-dominated, late = wind-dominated
        v_blast_x = self.vx[active_indices]
        v_blast_y = self.vy[active_indices]

        time_elapsed_hrs = current_time / 3600.0
        blast_weight = np.exp(-time_elapsed_hrs / 0.5)
        wind_weight = 1.0 - blast_weight

        u_total = blast_weight * v_blast_x + wind_weight * u_wind + turbulence_u
        v_total = blast_weight * v_blast_y + wind_weight * v_wind + turbulence_v

        # gravitational settling using stokes' law with corrections
        diams = self.diameters[active_indices]
        radii = diams / 2.0

        # altitude-dependent air density: rho(z) = rho0 * exp(-z/h)
        scale_height = 8500.0
        rho_air = AIR_DENSITY * np.exp(-alts_active / scale_height)
        mu = DYNAMIC_VISCOSITY

        # stokes' law: v = (2/9) * (rho_p - rho_air) * g * r^2 / mu
        v_stokes = (2.0 / 9.0) * ((PARTICLE_DENSITY - rho_air) * GRAVITY * radii ** 2) / mu

        # cunningham slip correction for small particles at high altitude
        # c_c = 1 + kn * (2.514 + 0.8 * exp(-0.55/kn))
        lambda_0 = 6.8e-8  # mean free path at sea level
        lambda_mfp = lambda_0 * (AIR_DENSITY / rho_air)
        kn = lambda_mfp / radii
        c_c = 1.0 + kn * (2.514 + 0.8 * np.exp(-0.55 / kn))
        c_c = np.clip(c_c, 1.0, 10.0)
        v_terminal = v_stokes * c_c

        # schiller-naumann drag correction for re > 1
        re_actual = (rho_air * v_terminal * diams) / mu
        drag_correction = np.ones_like(re_actual)
        high_re_mask = re_actual > 1.0
        if np.any(high_re_mask):
            drag_correction[high_re_mask] = 1.0 / (1.0 + 0.15 * re_actual[high_re_mask] ** 0.687)
        v_settling = v_terminal * drag_correction

        w_total = -v_settling + turbulence_w

        # euler integration for position update
        current_lats = self.lats[active_indices]
        dlat = (v_total * dt) / 111000.0
        dlon = (u_total * dt) / (111000.0 * np.cos(np.radians(current_lats)))
        dalt = w_total * dt

        self.lats[active_indices] += dlat
        self.lons[active_indices] += dlon
        self.alts[active_indices] += dalt

        # ground deposition
        ground_hits = self.alts[active_indices] <= 0
        if np.any(ground_hits):
            hit_local = np.where(ground_hits)[0]
            hit_global = active_indices[hit_local]
            self.active[hit_global] = False
            self.alts[hit_global] = 0.0
