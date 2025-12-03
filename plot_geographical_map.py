"""geographical map of particle deposition using cartopy."""
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from matplotlib.colors import LogNorm
import os
import time

from src.simulation import FalloutSimulation


def plot_deposition_map():
    """create a 2d geographical map showing particle deposition."""
    yield_kt = 50 * 10 ** 3
    origin_lat = 51.5074  # london
    origin_lon = -0.1278

    print("\n" + "=" * 70)
    print("generating geographical deposition map")
    print("=" * 70)

    # run simulation
    sim = FalloutSimulation(yield_kt, origin_lat, origin_lon, num_particles=2000, rain_mmph=0.0)
    sim.run(snapshot_interval=5)

    # get deposited particles
    deposited_mask = ~sim.particles.active
    deposited_lats = sim.particles.lats[deposited_mask]
    deposited_lons = sim.particles.lons[deposited_mask]
    deposited_activity = sim.particles.activity[deposited_mask]

    print(f"\ntotal deposited particles: {len(deposited_lats)}")

    # map extent centred on origin
    extent_deg = 15.0
    lat_min = origin_lat - extent_deg
    lat_max = origin_lat + extent_deg
    lon_min = origin_lon - extent_deg
    lon_max = origin_lon + extent_deg

    # create figure with cartopy
    fig = plt.figure(figsize=(14, 14))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())

    # add map features
    ax.add_feature(cfeature.LAND, facecolor="lightgray", alpha=0.3)
    ax.add_feature(cfeature.OCEAN, facecolor="lightblue", alpha=0.3)
    ax.add_feature(cfeature.COASTLINE, linewidth=0.5, edgecolor="black")
    ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor="gray", linestyle="--")

    gl = ax.gridlines(draw_labels=True, linewidth=0.5, color="gray", alpha=0.5, linestyle="--")
    gl.top_labels = False
    gl.right_labels = False

    # create density heatmap
    n_bins = 100
    lon_edges = np.linspace(lon_min, lon_max, n_bins)
    lat_edges = np.linspace(lat_min, lat_max, n_bins)

    h, lon_edges, lat_edges = np.histogram2d(
        deposited_lons, deposited_lats, bins=[lon_edges, lat_edges], weights=deposited_activity
    )
    h = np.ma.masked_where(h == 0, h)

    lon_centers = (lon_edges[:-1] + lon_edges[1:]) / 2
    lat_centers = (lat_edges[:-1] + lat_edges[1:]) / 2

    contour = ax.contourf(
        lon_centers,
        lat_centers,
        h.T,
        levels=20,
        cmap="YlOrRd",
        alpha=0.7,
        transform=ccrs.PlateCarree(),
        norm=LogNorm(vmin=h[h > 0].min(), vmax=h.max()),
    )

    cbar = plt.colorbar(contour, ax=ax, orientation="vertical", pad=0.05, shrink=0.8)
    cbar.set_label("relative radioactivity", fontsize=12, fontweight="bold")

    # sample particles for scatter
    sample_rate = max(1, len(deposited_lats) // 500)
    ax.scatter(
        deposited_lons[::sample_rate],
        deposited_lats[::sample_rate],
        c="darkred",
        s=5,
        alpha=0.4,
        transform=ccrs.PlateCarree(),
        label="deposition points",
        edgecolors="none",
    )

    # mark origin
    ax.scatter(
        origin_lon,
        origin_lat,
        c="yellow",
        s=500,
        marker="*",
        edgecolors="black",
        linewidths=2,
        transform=ccrs.PlateCarree(),
        label="explosion origin",
        zorder=1000,
    )

    ax.set_title(
        f"nuclear fallout deposition map\nyield: {yield_kt / 1000:.0f} mt | origin: london",
        fontsize=14,
        fontweight="bold",
        pad=20,
    )

    ax.legend(loc="upper right", fontsize=10, framealpha=0.9)

    # save
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"d_{timestamp}_04_geographical.png")

    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches="tight")
    print(f"\ngeographical map saved to {filename}\n")
    plt.close()

    return filename


if __name__ == "__main__":
    plot_deposition_map()
