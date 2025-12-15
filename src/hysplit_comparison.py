"""
Comparison module for verifying the Fallout Simulation against HYSPLIT.

Provides statistical metrics (RMSE, Fractional Bias, NMSE) and visualization
tools to compare trajectory and concentration outputs from both models.
"""
import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import pandas as pd
import logging
from scipy.interpolate import griddata
from typing import Tuple, Optional
from src.config import R_EARTH

logger = logging.getLogger(__name__)

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great circle distance between two points on Earth.

    Args:
        lat1, lon1: Coordinates of point 1 in degrees.
        lat2, lon2: Coordinates of point 2 in degrees.

    Returns:
        float: Distance in kilometres.
    """
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlambda = np.radians(lon2 - lon1)
    
    a = np.sin(dphi/2)**2 + np.cos(phi1)*np.cos(phi2)*np.sin(dlambda/2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1-a))
    return R_EARTH * c / 1000.0 # m to km

def calculate_rmse(sim_lats: np.ndarray, sim_lons: np.ndarray, 
                  hys_lats: np.ndarray, hys_lons: np.ndarray) -> float:
    """
    Calculate Root Mean Square Error (RMSE) between two sets of points.
    
    Typically used to compare the path of the simulation centroid against
    the HYSPLIT trajectory reference.

    Args:
        sim_lats, sim_lons: Arrays of simulation coordinates.
        hys_lats, hys_lons: Arrays of HYSPLIT coordinates.

    Returns:
        float: RMSE value in kilometres.
    """
    dists = haversine(sim_lats, sim_lons, hys_lats, hys_lons)
    rmse = np.sqrt(np.mean(dists**2))
    return float(rmse)

def align_grids(sim_data: pd.DataFrame, hys_data: pd.DataFrame, 
                res: float = 0.05, bounds: Optional[Tuple[float, float, float, float]] = None):
    """
    Align and Regrid both datasets onto a common grid for spatial comparison.
    
    Useful for comparing concentration plumes (dispersion mode).

    Args:
        sim_data (pd.DataFrame): User Model data with ['lat', 'lon', 'val'].
        hys_data (pd.DataFrame): HYSPLIT data with ['lat', 'lon', 'val'].
        res (float): Grid resolution in degrees.
        bounds (tuple): Optional (min_lat, max_lat, min_lon, max_lon).
        
    Returns:
        tuple: (grid_lat, grid_lon, grid_sim, grid_hys) as 2D arrays.
    """
    if bounds is None:
        # Auto-detect bounds from combined data
        all_lats = pd.concat([sim_data['lat'], hys_data['lat']])
        all_lons = pd.concat([sim_data['lon'], hys_data['lon']])
        bounds = (all_lats.min(), all_lats.max(), all_lons.min(), all_lons.max())
        
    # Create common grid
    lat_range = np.arange(bounds[0], bounds[1], res)
    lon_range = np.arange(bounds[2], bounds[3], res)
    grid_lon, grid_lat = np.meshgrid(lon_range, lat_range)
    
    # Interpolate User Model
    # Fill NaN with 0 (no concentration)
    try:
        if len(sim_data) > 3:
            grid_sim = griddata(
                (sim_data['lat'], sim_data['lon']), 
                sim_data['val'], 
                (grid_lat, grid_lon), 
                method='linear', 
                fill_value=0
            )
        else:
            grid_sim = np.zeros_like(grid_lat)
    except Exception as e:
        logger.warning(f"Grid alignment failed (Sim): {e}")
        grid_sim = np.zeros_like(grid_lat)

    # Interpolate HYSPLIT
    try:
        if len(hys_data) > 3:
            grid_hys = griddata(
                (hys_data['lat'], hys_data['lon']), 
                hys_data['val'], 
                (grid_lat, grid_lon), 
                method='linear', 
                fill_value=0
            )
        else:
             grid_hys = np.zeros_like(grid_lat)
    except Exception as e:
        logger.warning(f"Grid alignment failed (HYSPLIT): {e}")
        grid_hys = np.zeros_like(grid_lat)
        
    return grid_lat, grid_lon, grid_sim, grid_hys

def calculate_fractional_bias(obs: np.ndarray, pred: np.ndarray) -> float:
    """
    Calculate Fractional Bias (FB).
    
    FB = 2 * (mean(obs) - mean(pred)) / (mean(obs) + mean(pred))
    Range: -2 to +2. Ideal: 0.

    Args:
        obs (np.ndarray): HYSPLIT (Reference) values.
        pred (np.ndarray): User Model (Predicted) values.

    Returns:
        float: Fractional Bias.
    """
    mean_obs = np.mean(obs)
    mean_pred = np.mean(pred)
    if mean_obs + mean_pred == 0: return 0.0
    return 2 * (mean_pred - mean_obs) / (mean_pred + mean_obs)

def calculate_nmse(obs: np.ndarray, pred: np.ndarray) -> float:
    """
    Calculate Normalised Mean Square Error (NMSE).
    
    NMSE = mean((obs - pred)^2) / (mean(obs) * mean(pred))
    Ideal: 0.

    Args:
        obs (np.ndarray): HYSPLIT (Reference) values.
        pred (np.ndarray): User Model (Predicted) values.

    Returns:
        float: NMSE value.
    """
    mse = np.mean((obs - pred)**2)
    product_mean = np.mean(obs) * np.mean(pred)
    if product_mean == 0: return 0.0
    return mse / product_mean

def calculate_fms(obs: np.ndarray, pred: np.ndarray, threshold: float = 1e-12) -> float:
    """
    Calculate Figure of Merit in Space (FMS).
    
    Ratio of intersection to union of areas above threshold.
    Ideal: 1.0 (100% overlap).

    Args:
        obs (np.ndarray): HYSPLIT binary or concentration grid.
        pred (np.ndarray): User Model binary or concentration grid.
        threshold (float): Threshold to define 'plume presence'.

    Returns:
        float: FMS ratio (0.0 to 1.0).
    """
    # Create binary masks
    mask_obs = obs > threshold
    mask_pred = pred > threshold
    
    area_obs = np.sum(mask_obs)
    area_pred = np.sum(mask_pred)
    area_overlap = np.sum(mask_obs & mask_pred)
    
    denom = area_obs + area_pred - area_overlap
    if denom == 0: return 0.0
    return area_overlap / denom

def plot_difference_map(grid_lat: np.ndarray, grid_lon: np.ndarray, 
                       grid_sim: np.ndarray, grid_hys: np.ndarray, 
                       output_path: str = "diff_map.png"):
    """
    Plot the difference map (Sim - HYSPLIT) for concentration fields.
    """
    diff_map = grid_sim - grid_hys
    
    plt.figure(figsize=(10, 8))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.add_feature(cfeature.COASTLINE)
    ax.add_feature(cfeature.BORDERS, linestyle=':')
    
    # Plot using pcolormesh
    mesh = ax.pcolormesh(grid_lon, grid_lat, diff_map, cmap='RdBu_r', 
                         transform=ccrs.PlateCarree(), shading='auto')
    plt.colorbar(mesh, label='Difference (User Model - HYSPLIT)')
    
    plt.title("Difference Map: User Model - HYSPLIT")
    plt.savefig(output_path)
    logger.info(f"Difference map saved to {output_path}")

def plot_comparison(sim_history: list, hysplit_df: Optional[pd.DataFrame] = None, 
                   origin: Tuple[float, float] = (0,0), output_path: str = "comparison_map.png"):
    """
    Plot a visual comparison of particle distributions or trajectories.
    
    Overlay User Model particles (scatter) and HYSPLIT trajectory or concentration
    points (scatter) on a map.

    Args:
        sim_history (list): List of particle snapshots from FalloutSimulation.
        hysplit_df (pd.DataFrame, optional): HYSPLIT data points.
        origin (tuple): (Lat, Lon) origin point.
        output_path (str): Output filename.
    """
    plt.figure(figsize=(12, 10))
    ax = plt.axes(projection=ccrs.PlateCarree())
    ax.add_feature(cfeature.COASTLINE)
    ax.add_feature(cfeature.BORDERS, linestyle=':')
    
    ax.plot(origin[1], origin[0], 'k*', markersize=15, transform=ccrs.PlateCarree(), label='Origin')
    
    # Plot HYSPLIT Points (if available)
    if hysplit_df is not None and not hysplit_df.empty:
         ax.scatter(hysplit_df['lon'], hysplit_df['lat'], c='b', s=10, 
                    alpha=0.6, transform=ccrs.PlateCarree(), label='HYSPLIT Reference')

    # Plot Local Sim (Latest snapshot)
    if len(sim_history) > 0:
        last_snap = sim_history[-1]
        ax.scatter(last_snap['lons'], last_snap['lats'], c='r', s=5, 
                   alpha=0.4, transform=ccrs.PlateCarree(), label='User Model Particles')
    
    ax.legend()
    plt.title("Model Comparison: Particle Distribution / Trajectory")
    plt.savefig(output_path)
    logger.info(f"Comparison plot saved to {output_path}")
