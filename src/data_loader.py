import xarray as xr
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from src.wind import WindGrid
import requests
import re

def fetch_gfs_data():
    """
    Fetches GFS 0.25 degree forecast data from NOAA NOMADS via OPeNDAP.
    Returns a WindGrid object.
    """
    print("Connecting to NOAA GFS server...")
    
    base_url = "http://nomads.ncep.noaa.gov/dods/gfs_0p25"
    
    # 1. Discovery: Check what dates are actually available on the server
    # This avoids guessing and 404s
    try:
        print(f"Checking available dates at {base_url}...")
        response = requests.get(base_url, timeout=10)
        if response.status_code == 200:
            # Look for links like gfsYYYYMMDD
            # Regex to find dates
            dates = sorted(list(set(re.findall(r'gfs(\d{8})', response.text))), reverse=True)
            if not dates:
                print("No dates found in directory listing. Falling back to date guessing.")
                available_dates = []
            else:
                print(f"Found available dates: {dates[:5]}...")
                available_dates = dates
        else:
            print(f"Failed to list directory: {response.status_code}")
            available_dates = []
    except Exception as e:
        print(f"Error checking directory: {e}")
        available_dates = []

    dataset = None
    
    # If we found dates, try them. If not, try the last 5 days from today.
    if not available_dates:
        today = datetime.utcnow().date()
        candidates = [(today - timedelta(days=i)).strftime("%Y%m%d") for i in range(5)]
    else:
        candidates = available_dates

    for date_str in candidates:
        # Try cycles in reverse order
        for cycle in [18, 12, 6, 0]:
            cycle_str = f"{cycle:02d}z"
            
            url = f"{base_url}/gfs{date_str}/gfs_0p25_{cycle_str}"
            
            try:
                print(f"Trying {url}...")
                # Open dataset with xarray, explicitly using netcdf4 engine for OPeNDAP
                ds = xr.open_dataset(url, use_cftime=True, engine='netcdf4')
                dataset = ds
                print(f"Successfully opened GFS run: {date_str} {cycle_str}")
                break
            except Exception as e:
                print(f"Failed to open {url}: {e}") 
                continue
        
        if dataset:
            break
            
    if dataset is None:
        raise RuntimeError("Could not locate valid GFS data on NOMADS server.")

    # Define UK region
    lat_min, lat_max = 49.0, 61.0
    lon_min, lon_max = -10.0, 3.0
    
    print("Downloading subset for UK region...")
    
    # Check latitude order
    lat_first = dataset.lat.values[0]
    lat_last = dataset.lat.values[-1]
    
    if lat_first > lat_last:
        lat_slice = slice(lat_max, lat_min)
    else:
        lat_slice = slice(lat_min, lat_max)

    try:
        subset = dataset[['ugrdprs', 'vgrdprs', 'vvelprs', 'hgtprs']].sel(
            lat=lat_slice,
            lev=slice(1000, 10), # 1000mb to 10mb
            time=slice(dataset.time[0], dataset.time[12]) # First 12 steps
        )
        
        print("Loading data into memory (this may take a moment)...")
        data = subset.load()
        
    except Exception as e:
        print(f"Error slicing/loading: {e}")
        raise

    # Handle longitude wrapping
    mask = (data.lon >= 350) | (data.lon <= 3)
    data = data.where(mask, drop=True)
    
    data.coords['lon'] = (data.coords['lon'] + 180) % 360 - 180
    data = data.sortby('lon')
    
    times_rel = (data.time - data.time[0]).dt.total_seconds().values
    lats = data.lat.values
    lons = data.lon.values
    
    print("Interpolating to fixed altitude grid...")
    
    fixed_alts = np.linspace(0, 20000, 20) # 0 to 20km
    
    shape = (len(times_rel), len(fixed_alts), len(lats), len(lons))
    u_grid = np.zeros(shape)
    v_grid = np.zeros(shape)
    w_grid = np.zeros(shape)
    
    hgt = data.hgtprs.values
    u = data.ugrdprs.values
    v = data.vgrdprs.values
    w_pa = data.vvelprs.values
    w = -w_pa / 10.0
    
    for t in range(shape[0]):
        for y in range(shape[2]):
            for x in range(shape[3]):
                heights = hgt[t, :, y, x]
                if heights[0] > heights[-1]:
                    heights = heights[::-1]
                    u_col = u[t, :, y, x][::-1]
                    v_col = v[t, :, y, x][::-1]
                    w_col = w[t, :, y, x][::-1]
                else:
                    u_col = u[t, :, y, x]
                    v_col = v[t, :, y, x]
                    w_col = w[t, :, y, x]
                
                u_grid[t, :, y, x] = np.interp(fixed_alts, heights, u_col)
                v_grid[t, :, y, x] = np.interp(fixed_alts, heights, v_col)
                w_grid[t, :, y, x] = np.interp(fixed_alts, heights, w_col)
                
    print("Data processing complete.")
    
    return WindGrid(times_rel, fixed_alts, lats, lons, u_grid, v_grid, w_grid)

def load_wind_data():
    try:
        return fetch_gfs_data()
    except Exception as e:
        print(f"Failed to fetch real data: {e}")
        print("Falling back to synthetic data...")
        from main import generate_wind_data
        return generate_wind_data()
