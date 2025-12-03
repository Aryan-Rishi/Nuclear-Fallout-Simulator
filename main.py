import os
import time
from src.simulation import FalloutSimulation
from src.grid import GridMapper


def main():
    # simulation parameters
    yield_kt = 50 * 10 ** 3  # 50 megatons
    origin_lat = 51.5074  # london
    origin_lon = -0.1278

    # weather settings
    is_raining = False
    rain_intensity = 5.0  # mm/hr

    print(f"\n{'=' * 60}")
    print("nuclear fallout simulation")
    print(f"{'=' * 60}")
    print(f"yield: {yield_kt:,} kt ({yield_kt / 1000:.1f} mt)")
    print(f"origin: ({origin_lat}, {origin_lon})")
    print(f"{'=' * 60}\n")

    # run simulation
    rain_val = rain_intensity if is_raining else 0.0
    sim = FalloutSimulation(yield_kt, origin_lat, origin_lon, num_particles=2000, rain_mmph=rain_val)
    sim.run(snapshot_interval=5)

    # generate plots
    mapper = GridMapper()

    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    prefix = "r" if is_raining else "d"

    f_airborne = os.path.join(output_dir, f"{prefix}_{timestamp}_01_airborne.png")
    f_positions = os.path.join(output_dir, f"{prefix}_{timestamp}_02_positions.png")
    f_3d = os.path.join(output_dir, f"{prefix}_{timestamp}_03_3d.png")

    mapper.plot_airborne_over_time(sim.time_history, sim.airborne_history, filename=f_airborne)
    mapper.plot_particle_positions(sim.particles, origin_lat, origin_lon, filename=f_positions)
    mapper.plot_3d_time_evolution(sim.particle_snapshots, origin_lat, origin_lon, filename=f_3d)


if __name__ == "__main__":
    main()
