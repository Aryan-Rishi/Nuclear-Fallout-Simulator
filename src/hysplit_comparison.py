import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import pandas as pd
import logging
from src.config import R_EARTH

logger = logging.getLogger(__name__)

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate great circle distance in km.
    """
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    
    a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlambda/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    return R_EARTH * c / 1000.0 # m to km

def calculate_rmse(sim_lats, sim_lons, hys_lats, hys_lons):
    """
    Calculate RMSE between simulation centroid and HYSPLIT trajectory points.
    Assumes arrays are aligned in time (or takes mean distance).
    Since time alignment specific to implementation, we return mean min-distance for now.
    """
    # Simple metric: for each HYSPLIT point, find dist to Sim centroid
    # But Sim is a cloud. We should use Sim Centroid.
    
    # Prerequisite: sim_lats/lons should be Centroid path over time? 
    # Or just final point? 
    # This function expects matched arrays of points.
    
    dists = haversine(sim_lats, sim_lons, hys_lats, hys_lons)
    rmse = np.sqrt(np.mean(dists**2))
    return rmse

def plot_comparison(sim_history, hysplit_df, origin, output_path="comparison_map.png"):
    """
    Plot the comparison map.
    
    Args:
        sim_history: List of dicts {'time', 'lats', 'lons'} from your simulation
        hysplit_df: DataFrame from HYSPLIT tdump having ['lat', 'lon']
        origin: (lat, lon)
    """
    plt.figure(figsize=(12, 10))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.add_feature(cfeature.COASTLINE)
    ax.add_feature(cfeature.BORDERS, linestyle=':')
    
    # Plot Origin
    ax.plot(origin[1], origin[0], 'k*', markersize=15, transform=ccrs.PlateCarree(), label='Origin')
    
    # Plot HYSPLIT
    ax.plot(hysplit_df['lon'], hysplit_df['lat'], 'b-', linewidth=2, transform=ccrs.PlateCarree(), label='HYSPLIT Trajectory')
    
    # Plot Local Sim (Centroid Path)
    # Extract centroids
    sim_t = []
    sim_clat = []
    sim_clon = []
    
    for snap in sim_history:
        # Assuming snap is a snapshot object or dict
        if 'lats' in snap and len(snap['lats']) > 0:
            sim_t.append(snap['time'])
            sim_clat.append(np.mean(snap['lats']))
            sim_clon.append(np.mean(snap['lons']))
            
            # Plot cloud at final step?
            
    ax.plot(sim_clon, sim_clat, 'r--', linewidth=2, transform=ccrs.PlateCarree(), label='Hybrid Model (Centroid)')
    
    # Plot final cloud scatter
    if len(sim_history) > 0:
        last_snap = sim_history[-1]
        ax.scatter(last_snap['lons'], last_snap['lats'], c='r', s=1, alpha=0.3, transform=ccrs.PlateCarree(), label='Hybrid Particles')
    
    ax.legend()
    plt.title("Model Comparison: Hybrid vs HYSPLIT")
    plt.savefig(output_path)
    logger.info(f"Comparison plot saved to {output_path}")
