"""
create a geographical map of particle deposition using cartopy.
modern dark theme visualization.
"""
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from matplotlib.colors import LogNorm, LinearSegmentedColormap
import os
import time

# dark theme color palette
COLORS = {
    'background': '#0d1117',
    'land': '#161b22',
    'ocean': '#0d1117',
    'coastline': '#30363d',
    'borders': '#21262d',
    'grid': '#21262d',
    'text': '#e6edf3',
    'text_secondary': '#8b949e',
    'deposited': '#f97583',
    'airborne': '#58a6ff',
    'ground_zero': '#ffd33d',
    'accent': '#a371f7',
}

def create_deposition_cmap():
    """create a custom colormap that works well on dark backgrounds."""
    colors = [
        (0.0, '#1a1a2e'),
        (0.2, '#4a1942'),
        (0.4, '#c73866'),
        (0.6, '#fe7e6d'),
        (0.8, '#ffce45'),
        (1.0, '#ffffc7'),
    ]
    return LinearSegmentedColormap.from_list('deposition_dark', 
        [(pos, col) for pos, col in colors])


def plot_deposition_map(particle_manager, wind_model, origin_lat, origin_lon, yield_kt):
    """
    create a 2d geographical map showing particle deposition and airborne particles.
    """
    print("\n" + "="*70)
    print("generating geographical deposition map")
    print("="*70)
    
    lats = particle_manager.lats
    lons = particle_manager.lons
    active = particle_manager.active
    activity = particle_manager.activity
    
    deposited_mask = ~active
    deposited_lats = lats[deposited_mask]
    deposited_lons = lons[deposited_mask]
    deposited_activity = activity[deposited_mask]
    
    airborne_lats = lats[active]
    airborne_lons = lons[active]
    
    print(f"\ntotal particles: {len(lats)}")
    print(f"deposited: {len(deposited_lats)}")
    print(f"airborne: {len(airborne_lats)}")
    
    # dynamic extent calculation
    all_lats = np.concatenate([deposited_lats, airborne_lats, [origin_lat]])
    all_lons = np.concatenate([deposited_lons, airborne_lons, [origin_lon]])
    
    lat_min, lat_max = np.min(all_lats), np.max(all_lats)
    lon_min, lon_max = np.min(all_lons), np.max(all_lons)
    
    lat_buffer = max((lat_max - lat_min) * 0.15, 0.5)
    lon_buffer = max((lon_max - lon_min) * 0.15, 0.5)
    
    lat_min -= lat_buffer
    lat_max += lat_buffer
    lon_min -= lon_buffer
    lon_max += lon_buffer
    
    print(f"\nmap extent:")
    print(f"latitude: {lat_min:.2f} to {lat_max:.2f}")
    print(f"longitude: {lon_min:.2f} to {lon_max:.2f}")
    
    # create figure with dark theme
    plt.style.use('dark_background')
    fig = plt.figure(figsize=(14, 12), facecolor=COLORS['background'])
    ax = plt.axes(projection=ccrs.PlateCarree(), facecolor=COLORS['background'])
    fig.patch.set_facecolor(COLORS['background'])
    
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
    
    # map features
    res = '10m' if (lat_max - lat_min) < 10 else '50m'
    
    ax.add_feature(cfeature.OCEAN.with_scale(res), facecolor=COLORS['ocean'])
    ax.add_feature(cfeature.LAND.with_scale(res), facecolor=COLORS['land'])
    ax.add_feature(cfeature.COASTLINE.with_scale(res), linewidth=0.6, edgecolor=COLORS['coastline'])
    ax.add_feature(cfeature.BORDERS.with_scale(res), linewidth=0.3, edgecolor=COLORS['borders'], linestyle='-')
    
    if res == '10m':
        ax.add_feature(cfeature.LAKES.with_scale(res), facecolor=COLORS['ocean'], edgecolor=COLORS['coastline'], linewidth=0.3)
    
    gl = ax.gridlines(draw_labels=True, linewidth=0.3, color=COLORS['grid'], alpha=0.5, linestyle='-')
    gl.top_labels = False
    gl.right_labels = False
    gl.xlabel_style = {'size': 10, 'color': COLORS['text_secondary']}
    gl.ylabel_style = {'size': 10, 'color': COLORS['text_secondary']}
    
    # plot deposition (heatmap)
    deposition_cmap = create_deposition_cmap()
    
    if len(deposited_lats) > 10:
        n_bins = 80
        lon_edges = np.linspace(lon_min, lon_max, n_bins)
        lat_edges = np.linspace(lat_min, lat_max, n_bins)
        
        h, lon_edges, lat_edges = np.histogram2d(
            deposited_lons, 
            deposited_lats, 
            bins=[lon_edges, lat_edges],
            weights=deposited_activity
        )
        
        h = np.ma.masked_where(h == 0, h)
        
        lon_centers = (lon_edges[:-1] + lon_edges[1:]) / 2
        lat_centers = (lat_edges[:-1] + lat_edges[1:]) / 2
        
        if h.max() > 0:
            contour = ax.contourf(
                lon_centers, 
                lat_centers, 
                h.T,
                levels=25,
                cmap=deposition_cmap,
                alpha=0.85,
                transform=ccrs.PlateCarree(),
                norm=LogNorm(vmin=max(h[h>0].min(), 1), vmax=h.max())
            )
            
            cbar = plt.colorbar(contour, ax=ax, orientation='vertical', pad=0.02, shrink=0.7)
            cbar.set_label('deposition intensity (bq)', fontsize=11, color=COLORS['text'], labelpad=10)
            cbar.ax.yaxis.set_tick_params(color=COLORS['text_secondary'])
            cbar.outline.set_edgecolor(COLORS['coastline'])
            plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color=COLORS['text_secondary'])

    # plot particles
    if len(deposited_lats) > 0:
        sample_rate = max(1, len(deposited_lats) // 3000)
        ax.scatter(
            deposited_lons[::sample_rate],
            deposited_lats[::sample_rate],
            c=COLORS['deposited'],
            s=1.5,
            alpha=0.25,
            transform=ccrs.PlateCarree(),
            label='deposited',
            zorder=2,
            edgecolors='none'
        )
        
    if len(airborne_lats) > 0:
        sample_rate = max(1, len(airborne_lats) // 2000)
        ax.scatter(
            airborne_lons[::sample_rate],
            airborne_lats[::sample_rate],
            c=COLORS['airborne'],
            s=4,
            alpha=0.6,
            transform=ccrs.PlateCarree(),
            label='airborne',
            zorder=3,
            edgecolors='none'
        )

    # ground zero marker
    ax.scatter(
        origin_lon, origin_lat,
        c=COLORS['ground_zero'],
        s=400,
        alpha=0.15,
        transform=ccrs.PlateCarree(),
        zorder=9,
        edgecolors='none'
    )
    ax.scatter(
        origin_lon, origin_lat,
        c=COLORS['ground_zero'],
        s=80,
        marker='o',
        edgecolors=COLORS['background'],
        linewidths=1.5,
        transform=ccrs.PlateCarree(),
        label='ground zero',
        zorder=10
    )

    # title & legend
    if yield_kt >= 1000:
        yield_str = f"{yield_kt/1000:.1f} mt"
    else:
        yield_str = f"{yield_kt} kt"
    
    plt.title(
        f"nuclear fallout simulation — {yield_str}\n"
        f"origin: {origin_lat:.4f}n, {origin_lon:.4f}e",
        fontsize=16, 
        fontweight='bold', 
        color=COLORS['text'],
        pad=20,
        fontfamily='sans-serif'
    )
    
    legend = ax.legend(
        loc='upper right', 
        framealpha=0.9,
        facecolor=COLORS['land'],
        edgecolor=COLORS['coastline'],
        fontsize=10,
        labelcolor=COLORS['text']
    )
    legend.get_frame().set_linewidth(0.5)
    
    # save
    output_dir = "simulation_results"
    os.makedirs(output_dir, exist_ok=True)
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(output_dir, f"fallout_{timestamp}.png")
    
    plt.savefig(
        filename, 
        dpi=200, 
        bbox_inches='tight',
        facecolor=COLORS['background'],
        edgecolor='none',
        pad_inches=0.3
    )
    print(f"\nmap saved to {filename}\n")
    plt.close()
    
    plt.style.use('default')
    
    return filename


if __name__ == "__main__":
    print("this module is intended to be imported.")
