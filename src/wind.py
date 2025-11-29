import numpy as np
import requests
import json

class WindModel:
    """
    Handles retrieval of wind vectors using the Open-Meteo API.
    Fetches a Continental Scale Grid (Europe) of vertical wind profiles at 15-minute resolution.
    Interpolates in 4D: Latitude, Longitude, Altitude, Time.
    Uses robust manual bilinear interpolation to avoid external dependencies and handle boundaries safely.
    """

    def __init__(self):
        # Define High-Res Continental Grid (10x10 points)
        # Covers Europe from Spain/Med (35N) to North Scandinavia (75N)
        # and from Atlantic (-15E) to Russia (45E).
        # 10x10 = 100 points. Resolution approx 4 degrees (~400km).
        # This is dense enough to capture major synoptic systems (cyclones).
        self.lat_steps = 10
        self.lon_steps = 10
        self.grid_lats = np.linspace(35, 75, self.lat_steps)
        self.grid_lons = np.linspace(-15, 45, self.lon_steps)
        
        # Pressure levels (hPa) and approx altitudes (m)
        # Extended to include stratospheric levels
        self.levels_mb = [1000, 850, 500, 250, 100, 50, 10]
        self.levels_alt = np.array([100.0, 1500.0, 5500.0, 10400.0, 16000.0, 20000.0, 30000.0])
        
        # Data storage: [LatIdx, LonIdx, LevelIdx, TimeIdx]
        self.grid_u = None
        self.grid_v = None
        self.time_steps = None # Unix timestamps
        
        self.fetch_data()

    def fetch_data(self):
        """
        Fetches 15-min wind data for the 10x10 grid from Open-Meteo.
        Uses chunking to avoid URL length limits.
        """
        print(f"Fetching High-Res Continental Wind Grid ({self.lat_steps}x{self.lon_steps} points)...")
        
        variables = [
            "windspeed_1000hPa", "winddirection_1000hPa",
            "windspeed_850hPa", "winddirection_850hPa",
            "windspeed_500hPa", "winddirection_500hPa",
            "windspeed_250hPa", "winddirection_250hPa",
            "windspeed_100hPa", "winddirection_100hPa",
            "windspeed_50hPa", "winddirection_50hPa",
            "windspeed_10hPa", "winddirection_10hPa"
        ]
        
        # Generate all grid points
        all_lats = []
        all_lons = []
        for lat in self.grid_lats:
            for lon in self.grid_lons:
                all_lats.append(lat)
                all_lons.append(lon)
        
        # Chunking configuration
        chunk_size = 50 # Safe limit for URL length
        total_points = len(all_lats)
        
        # Temporary storage for all chunks
        all_results = []
        
        url = "https://api.open-meteo.com/v1/forecast"
        
        try:
            for i in range(0, total_points, chunk_size):
                chunk_lats = all_lats[i:i+chunk_size]
                chunk_lons = all_lons[i:i+chunk_size]
                
                print(f"  Fetching chunk {i//chunk_size + 1}/{(total_points-1)//chunk_size + 1}...")
                
                params = {
                    "latitude": ",".join(map(str, chunk_lats)),
                    "longitude": ",".join(map(str, chunk_lons)),
                    "minutely_15": ",".join(variables),
                    "forecast_days": 2
                }
                
                response = requests.get(url, params=params, timeout=20)
                if response.status_code != 200:
                    print(f"[ERROR] API chunk failed: {response.status_code}")
                    self.grid_u = None
                    return
                
                # Append results (list of point data)
                chunk_data = response.json()
                # If single point requested, API returns dict, not list. Handle that.
                if isinstance(chunk_data, dict) and "minutely_15" in chunk_data:
                    all_results.append(chunk_data)
                else:
                    all_results.extend(chunk_data)

            # Process combined results
            # Initialize arrays: [Lat, Lon, Level, Time]
            times_str = all_results[0]["minutely_15"]["time"]
            self.time_steps = np.arange(len(times_str)) * 900.0
            
            n_time = len(self.time_steps)
            n_levels = len(self.levels_mb)
            
            self.grid_u = np.zeros((self.lat_steps, self.lon_steps, n_levels, n_time))
            self.grid_v = np.zeros((self.lat_steps, self.lon_steps, n_levels, n_time))
            
            for i, point_data in enumerate(all_results):
                lat_idx = i // self.lon_steps
                lon_idx = i % self.lon_steps
                
                min15 = point_data["minutely_15"]
                
                for lvl_idx, mb in enumerate(self.levels_mb):
                    ws = np.array(min15[f"windspeed_{mb}hPa"]) / 3.6
                    wd = np.array(min15[f"winddirection_{mb}hPa"])
                    
                    wd_rad = np.radians(wd)
                    u = -ws * np.sin(wd_rad)
                    v = -ws * np.cos(wd_rad)
                    
                    self.grid_u[lat_idx, lon_idx, lvl_idx, :] = u
                    self.grid_v[lat_idx, lon_idx, lvl_idx, :] = v
            
            print(f"Wind Grid Loaded. Shape: {self.grid_u.shape}")
            
        except Exception as e:
            print(f"[ERROR] Failed to fetch wind data: {e}")
            self.grid_u = None

    def get_wind_at(self, lats, lons, alts, time_seconds):
        """
        Returns interpolated wind vectors (u, v, w) for arrays of particle positions.
        
        Args:
            lats, lons, alts: numpy arrays of particle positions
            time_seconds: simulation time in seconds
            
        Returns:
            tuple: (u, v, w) arrays in m/s (w is always 0 for now)
        """
        count = len(lats)
        if self.grid_u is None:
            return np.zeros(count), np.zeros(count), np.zeros(count)
        
        # --- 1. Temporal Interpolation ---
        t_max = self.time_steps[-1]
        t_clamped = min(time_seconds, t_max)
        
        t_idx_float = t_clamped / 900.0
        t0 = int(np.floor(t_idx_float))
        t1 = min(t0 + 1, len(self.time_steps) - 1)
        alpha_t = t_idx_float - t0
        
        # Interpolate Grid at t0 and t1
        # Result shape: (Lat, Lon, Levels)
        u_grid_t = (1 - alpha_t) * self.grid_u[:, :, :, t0] + alpha_t * self.grid_u[:, :, :, t1]
        v_grid_t = (1 - alpha_t) * self.grid_v[:, :, :, t0] + alpha_t * self.grid_v[:, :, :, t1]
        
        # --- 2. Spatial Interpolation (Manual Bilinear) ---
        # We need to find which grid cell (i, j) each particle is in.
        # Grid definition:
        lat_min, lat_max = self.grid_lats[0], self.grid_lats[-1]
        lon_min, lon_max = self.grid_lons[0], self.grid_lons[-1]
        dlat = self.grid_lats[1] - self.grid_lats[0]
        dlon = self.grid_lons[1] - self.grid_lons[0]
        
        # Calculate float indices
        lat_idx_float = (lats - lat_min) / dlat
        lon_idx_float = (lons - lon_min) / dlon
        
        # Clamp to grid bounds (0 to N-1)
        # This prevents extrapolation crashes; assumes constant wind at edges
        lat_idx_float = np.clip(lat_idx_float, 0, self.lat_steps - 1.0001)
        lon_idx_float = np.clip(lon_idx_float, 0, self.lon_steps - 1.0001)
        
        # Integer indices
        i0 = np.floor(lat_idx_float).astype(int)
        j0 = np.floor(lon_idx_float).astype(int)
        i1 = i0 + 1
        j1 = j0 + 1
        
        # Weights
        alpha_lat = lat_idx_float - i0
        alpha_lon = lon_idx_float - j0
        
        # Bilinear weights
        # w00 = (1-y)(1-x), w01 = (1-y)x, w10 = y(1-x), w11 = yx
        # Here y=lat, x=lon
        w00 = (1 - alpha_lat) * (1 - alpha_lon)
        w01 = (1 - alpha_lat) * alpha_lon
        w10 = alpha_lat * (1 - alpha_lon)
        w11 = alpha_lat * alpha_lon
        
        # Vectorized interpolation for all 4 levels
        # u_grid_t shape: (Lat, Lon, Levels)
        # We need to gather values at (i0, j0), (i0, j1), etc.
        # Advanced indexing: u_grid_t[i0, j0, :] returns (N, Levels)
        
        u_levels = (
            w00[:, None] * u_grid_t[i0, j0, :] +
            w01[:, None] * u_grid_t[i0, j1, :] +
            w10[:, None] * u_grid_t[i1, j0, :] +
            w11[:, None] * u_grid_t[i1, j1, :]
        )
        
        v_levels = (
            w00[:, None] * v_grid_t[i0, j0, :] +
            w01[:, None] * v_grid_t[i0, j1, :] +
            w10[:, None] * v_grid_t[i1, j0, :] +
            w11[:, None] * v_grid_t[i1, j1, :]
        )
        
        # --- 3. Vertical Interpolation (Linear) ---
        u_final = np.zeros(count)
        v_final = np.zeros(count)
        
        for k in range(len(self.levels_alt) - 1):
            z0 = self.levels_alt[k]
            z1 = self.levels_alt[k+1]
            
            mask = (alts >= z0) & (alts < z1)
            
            if np.any(mask):
                alpha_z = (alts[mask] - z0) / (z1 - z0)
                u_final[mask] = (1 - alpha_z) * u_levels[mask, k] + alpha_z * u_levels[mask, k+1]
                v_final[mask] = (1 - alpha_z) * v_levels[mask, k] + alpha_z * v_levels[mask, k+1]
        
        # Handle out of bounds
        below = alts < self.levels_alt[0]
        u_final[below] = u_levels[below, 0]
        v_final[below] = v_levels[below, 0]
        
        above = alts >= self.levels_alt[-1]
        u_final[above] = u_levels[above, -1]
        v_final[above] = v_levels[above, -1]
        
        # No vertical wind component - drag physics handles vertical motion
        return u_final, v_final, np.zeros(count)
