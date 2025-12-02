import os
import time
import glob
from src.simulation import FalloutSimulation
from src.grid import GridMapper
import plot_geographical_map


def ensure_wind_data(data_dir="gfs_data", min_files=24):
    """
    check if gfs wind data exists, download if not.
    """
    grib_files = glob.glob(os.path.join(data_dir, "*.grib2"))

    if len(grib_files) >= min_files:
        print(f"found {len(grib_files)} gfs data files in {data_dir}/")
        return True

    print(f"insufficient gfs data ({len(grib_files)} files found, need {min_files})")
    print(f"downloading wind data from noaa gfs...")

    try:
        from src.wind_downloader import download_gfs

        download_gfs()

        # verify download succeeded
        grib_files = glob.glob(os.path.join(data_dir, "*.grib2"))
        if len(grib_files) >= min_files:
            print(f"download complete! {len(grib_files)} files available.")
            return True
        else:
            print(f"download incomplete. only {len(grib_files)} files available.")
            return False

    except Exception as e:
        print(f"failed to download gfs data: {e}")
        return False


def main():
    # simulation parameters
    yield_kt = 50 * 10**3
    origin_lat = 51.5074  # london
    origin_lon = -0.1278

    # weather settings
    is_raining = False
    rain_intensity_mmph = 5.0

    print(f"\n{'=' * 60}")
    print(f"nuclear fallout simulation")
    print(f"{'=' * 60}")

    # ensure wind data is available before starting
    if not ensure_wind_data():
        print("\ncannot run simulation without wind data. exiting.")
        return

    print(f"\nyield: {yield_kt:,} kt ({yield_kt / 1000:.1f} mt)")
    print(f"origin: ({origin_lat}, {origin_lon})")

    # 1. setup
    rain_val = rain_intensity_mmph if is_raining else 0.0
    sim = FalloutSimulation(
        yield_kt, origin_lat, origin_lon, num_particles=2000, rain_mmph=rain_val
    )

    # 2. run
    snapshot_int = 1
    sim.run(snapshot_interval=snapshot_int)

    # 3. visualize
    mapper = GridMapper()
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = time.strftime("%Y%m%d_%H%M%S")
    prefix = "r" if is_raining else "d"

    f_airborne = os.path.join(
        output_dir, f"{prefix}_{timestamp}_01_airborne_over_time.png"
    )
    f_positions = os.path.join(
        output_dir, f"{prefix}_{timestamp}_02_particle_positions.png"
    )
    f_3d_time = os.path.join(output_dir, f"{prefix}_{timestamp}_03_3d_evolution.png")

    # plot 1: airborne particles over time
    mapper.plot_airborne_over_time(
        sim.time_history, sim.airborne_history, filename=f_airborne
    )

    # plot 2: spatial distribution of all particles (2d)
    mapper.plot_particle_positions(
        sim.particles, origin_lat, origin_lon, filename=f_positions
    )

    # plot 3: 3d time evolution showing particles falling over time
    mapper.plot_3d_time_evolution(
        sim.particle_snapshots, origin_lat, origin_lon, filename=f_3d_time
    )

    # 4. create geographical map
    try:
        plot_geographical_map.plot_deposition_map(
            sim.particles, sim.wind, origin_lat, origin_lon, yield_kt
        )
    except Exception as e:
        print(f"failed to create geographical map: {e}")

    print("simulation complete.")


if __name__ == "__main__":
    main()
