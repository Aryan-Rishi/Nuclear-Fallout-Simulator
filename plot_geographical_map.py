"""
Create a geographical map of particle deposition.
"""
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from matplotlib.colors import LogNorm
from scipy.stats import gaussian_kde
import os
import time

from src.simulation import FalloutSimulation

def plot_deposition_map():
    """
    Create a 2D geographical map showing particle deposition.
    """
    YIELD_KT = 50 * 10 ** 3
    ORIGIN_LAT = 51.5074  # London
    ORIGIN_LON = -0.1278
    
    print("\n" + "="*70)
    print("GENERATING GEOGRAPHICAL DEPOSITION MAP")
    print("="*70)
    
    # Run simulation
    sim = FalloutSimulation(
        YIELD_KT, 
        ORIGIN_LAT, 
        ORIGIN_LON, 
        num_particles=2000,
        rain_mmph=0.0
    )
    sim.run(snapshot_interval=5)
    
    # Get deposited particles
    deposited_mask = ~sim.particles.active
    deposited_lats = sim.particles.lats[deposited_mask]
    deposited_lons = sim.particles.lons[deposited_mask]
    deposited_activity = sim.particles.activity[deposited_mask]
    
    print(f"\n📊 Total deposited particles: {len(deposited_lats)}")
    
    # Determine map extent - ZOOMED IN ON UK/EUROPE
    # Center on London with a square aspect ratio
    center_lat = ORIGIN_LAT
    center_lon = ORIGIN_LON
    
    # Square extent: ±15 degrees in both directions (~1650 km)
    extent_deg = 15.0
    
    lat_min = center_lat - extent_deg
    lat_max = center_lat + extent_deg
    lon_min = center_lon - extent_deg
    lon_max = center_lon + extent_deg
    
    print(f"📍 Map extent:")
    print(f"   Latitude: {lat_min:.2f}° to {lat_max:.2f}°")
    print(f"   Longitude: {lon_min:.2f}° to {lon_max:.2f}°")
    
    # Create figure with cartopy (square aspect ratio)
    fig = plt.figure(figsize=(14, 14))
    
    # Use PlateCarree projection for simplicity
    ax = plt.axes(projection=ccrs.PlateCarree())
    
    # Set extent
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
    
    # Add map features
    ax.add_feature(cfeature.LAND, facecolor='lightgray', alpha=0.3)
    ax.add_feature(cfeature.OCEAN, facecolor='lightblue', alpha=0.3)
    ax.add_feature(cfeature.COASTLINE, linewidth=0.5, edgecolor='black')
    ax.add_feature(cfeature.BORDERS, linewidth=0.5, edgecolor='gray', linestyle='--')
    ax.add_feature(cfeature.RIVERS, linewidth=0.3, edgecolor='blue', alpha=0.5)
    ax.add_feature(cfeature.LAKES, facecolor='lightblue', alpha=0.5)
    
    # Add gridlines
    gl = ax.gridlines(draw_labels=True, linewidth=0.5, color='gray', alpha=0.5, linestyle='--')
    gl.top_labels = False
    gl.right_labels = False
    
    # Create density heatmap using 2D histogram
    n_bins = 100
    lon_edges = np.linspace(lon_min, lon_max, n_bins)
    lat_edges = np.linspace(lat_min, lat_max, n_bins)
    
    # Weight by activity
    H, lon_edges, lat_edges = np.histogram2d(
        deposited_lons, 
        deposited_lats, 
        bins=[lon_edges, lat_edges],
        weights=deposited_activity
    )
    
    # Mask zero values
    H = np.ma.masked_where(H == 0, H)
    
    # Plot heatmap
    lon_centers = (lon_edges[:-1] + lon_edges[1:]) / 2
    lat_centers = (lat_edges[:-1] + lat_edges[1:]) / 2
    
    contour = ax.contourf(
        lon_centers, 
        lat_centers, 
        H.T,
        levels=20,
        cmap='YlOrRd',
        alpha=0.7,
        transform=ccrs.PlateCarree(),
        norm=LogNorm(vmin=H[H>0].min(), vmax=H.max())
    )
    
    # Add colorbar
    cbar = plt.colorbar(contour, ax=ax, orientation='vertical', pad=0.05, shrink=0.8)
    cbar.set_label('Relative Radioactivity (Arbitrary Units)', fontsize=12, fontweight='bold')
    
    # Plot individual particles as scatter (sample for visibility)
    sample_rate = max(1, len(deposited_lats) // 500)
    ax.scatter(
        deposited_lons[::sample_rate],
        deposited_lats[::sample_rate],
        c='darkred',
        s=5,
        alpha=0.4,
        transform=ccrs.PlateCarree(),
        label='Particle Deposition Points',
        edgecolors='none'
    )
    
    # Mark explosion origin
    ax.scatter(
        ORIGIN_LON,
        ORIGIN_LAT,
        c='yellow',
        s=500,
        marker='*',
        edgecolors='black',
        linewidths=2,
        transform=ccrs.PlateCarree(),
        label='Explosion Origin (London)',
        zorder=1000
    )
    
    # Add wind arrow (approximate direction at surface)
    wind_u, wind_v, _ = sim.wind.get_wind_at(
        np.array([ORIGIN_LAT]), 
        np.array([ORIGIN_LON]), 
        np.array([100.0]),
        0.0
    )
    wind_speed = np.sqrt(wind_u[0]**2 + wind_v[0]**2)
    
    # Scale arrow for visibility (1 degree per 10 m/s of wind)
    arrow_scale = 5.0
    ax.arrow(
        ORIGIN_LON, 
        ORIGIN_LAT,
        wind_u[0] * arrow_scale / 111.0,  # Convert m/s to degrees
        wind_v[0] * arrow_scale / 111.0,
        head_width=1.0,
        head_length=1.5,
        fc='blue',
        ec='darkblue',
        linewidth=2,
        transform=ccrs.PlateCarree(),
        zorder=999,
        alpha=0.8
    )
    
    # Add text for wind
    ax.text(
        0.02, 0.98,
        f'Wind: {wind_speed:.1f} m/s\n({wind_u[0]:.1f} m/s E, {wind_v[0]:.1f} m/s N)',
        transform=ax.transAxes,
        fontsize=10,
        verticalalignment='top',
        bbox=dict(boxstyle='round', facecolor='white', alpha=0.8)
    )
    
    ax.set_title(
        f'Nuclear Fallout Deposition Map\n'
        f'Yield: {YIELD_KT/1000:.0f} Mt | Origin: London ({ORIGIN_LAT:.2f}°, {ORIGIN_LON:.2f}°)',
        fontsize=14,
        fontweight='bold',
        pad=20
    )
    
    ax.legend(loc='upper right', fontsize=10, framealpha=0.9)
    
    # Save
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"d_{timestamp}_04_geographical_map.png")
    
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    print(f"\n✅ Geographical map saved to {filename}\n")
    plt.close()
    
    return filename

if __name__ == "__main__":
    plot_deposition_map()

