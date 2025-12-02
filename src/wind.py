import numpy as np
import xarray as xr
import os
import glob
import pandas as pd
from scipy.interpolate import RegularGridInterpolator


class WindModel:
    """
    handles retrieval and interpolation of wind vectors from local gfs grib2 files.
    """

    def __init__(self, data_dir="gfs_data"):
        """
        initialise the wind model by loading grib2 files from the data directory.
        """
        self.data_dir = data_dir
        self.ds = None
        self.valid = False

        # cache for interpolators: {step_index: (u_interp, v_interp, z_levels, p_levels)}
        self.cache = {}
        self.cache_size = 2

        # domain bounds
        self.lat_min = None
        self.lat_max = None
        self.lon_min = None
        self.lon_max = None
        self.p_min = None
        self.p_max = None

        print(f"initialising gfs wind model from {data_dir}...")
        self.load_data()

    def load_data(self):
        """
        loads and concatenates grib2 files into a single xarray dataset.
        """
        grib_files = sorted(glob.glob(os.path.join(self.data_dir, "*.grib2")))

        if not grib_files:
            print(
                f"[warning] no grib2 files found in {self.data_dir}. wind will be zero."
            )
            return

        try:
            print(f"found {len(grib_files)} grib2 files. loading...")

            backend_kwargs = {"filter_by_keys": {"typeOfLevel": "isobaricInhPa"}}

            # try dask-based loading first
            try:
                self.ds = xr.open_mfdataset(
                    grib_files,
                    engine="cfgrib",
                    combine="nested",
                    concat_dim="step",
                    backend_kwargs=backend_kwargs,
                    parallel=True,
                    chunks={
                        "step": 1,
                        "isobaricInhPa": -1,
                        "latitude": -1,
                        "longitude": -1,
                    },
                )
            except (ImportError, ValueError, Exception):
                # dask unavailable - load files individually
                print(f"  dask unavailable, using serial loading...")
                datasets = []
                for f in grib_files:
                    ds = xr.open_dataset(
                        f, engine="cfgrib", backend_kwargs=backend_kwargs
                    )
                    datasets.append(ds)
                self.ds = xr.concat(datasets, dim="step")

            # store domain bounds
            self.lat_min = float(self.ds.latitude.min())
            self.lat_max = float(self.ds.latitude.max())
            self.lon_min = float(self.ds.longitude.min())
            self.lon_max = float(self.ds.longitude.max())
            self.p_min = float(self.ds.isobaricInhPa.min())
            self.p_max = float(self.ds.isobaricInhPa.max())

            print("gfs data loaded successfully.")
            self.valid = True

        except Exception as e:
            print(f"[error] failed to load grib2 data: {e}")
            self.valid = False

    def _get_interpolator_for_step(self, step_idx):
        """
        fetches data for a specific time step and returns interpolators.
        """
        if step_idx in self.cache:
            return self.cache[step_idx]

        # evict old cache if full
        if len(self.cache) >= self.cache_size:
            oldest = min(self.cache.keys())
            del self.cache[oldest]

        ds_step = self.ds.isel(step=step_idx)

        # extract coordinates
        lats = ds_step.latitude.values
        lons = ds_step.longitude.values
        p_levels = ds_step.isobaricInhPa.values

        # vertical coordinate (pressure/height)
        if "gh" in ds_step:
            z_levels = ds_step["gh"].mean(dim=["latitude", "longitude"]).values
        else:
            # fallback standard atmosphere
            z_levels = 44330.0 * (1.0 - (p_levels / 1013.25) ** 0.1903)

        # ensure z is increasing for interpolation
        if z_levels[0] > z_levels[-1]:
            z_levels = z_levels[::-1]
            p_levels = p_levels[::-1]

        # load u and v into numpy
        u_data = ds_step["u"].values
        v_data = ds_step["v"].values

        u_interp = RegularGridInterpolator(
            (p_levels, lats, lons), u_data, bounds_error=False, fill_value=0.0
        )
        v_interp = RegularGridInterpolator(
            (p_levels, lats, lons), v_data, bounds_error=False, fill_value=0.0
        )

        self.cache[step_idx] = (u_interp, v_interp, z_levels, p_levels)
        return self.cache[step_idx]

    def get_wind_at(self, lats, lons, alts, time_seconds):
        """
        returns interpolated wind vectors (u, v, w) for arrays of particle positions.
        """
        count = len(lats)
        if not self.valid or self.ds is None:
            return np.zeros(count), np.zeros(count), np.zeros(count)

        try:
            # 1. determine time steps
            steps_ns = self.ds.step.values.astype(float)
            steps_s = steps_ns / 1e9
            idx = np.searchsorted(steps_s, time_seconds)

            if idx == 0:
                idx0, idx1 = 0, 0
                alpha = 0.0
            elif idx >= len(steps_s):
                idx0, idx1 = len(steps_s) - 1, len(steps_s) - 1
                alpha = 0.0
            else:
                idx0 = idx - 1
                idx1 = idx
                t0 = steps_s[idx0]
                t1 = steps_s[idx1]
                if t1 == t0:
                    alpha = 0.0
                else:
                    alpha = (time_seconds - t0) / (t1 - t0)

            # 2. get interpolators
            u0_func, v0_func, z0, p0 = self._get_interpolator_for_step(idx0)

            if idx1 != idx0:
                u1_func, v1_func, z1, p1 = self._get_interpolator_for_step(idx1)
            else:
                u1_func, v1_func = u0_func, v0_func
                z1, p1 = z0, p0

            # 3. prepare query points
            lons_wrapped = np.mod(lons, 360)

            if z0[0] > z0[-1]:
                z_lookup = z0[::-1]
                p_lookup = p0[::-1]
            else:
                z_lookup = z0
                p_lookup = p0

            target_pressures = np.interp(alts, z_lookup, p_lookup)

            # clamp coordinates to valid domain
            if self.lat_min is not None:
                lats_clamped = np.clip(lats, self.lat_min, self.lat_max)
                lons_clamped = np.clip(lons_wrapped, self.lon_min, self.lon_max)
                pressures_clamped = np.clip(target_pressures, self.p_min, self.p_max)
            else:
                lats_clamped = lats
                lons_clamped = lons_wrapped
                pressures_clamped = target_pressures

            query_points = np.column_stack(
                (pressures_clamped, lats_clamped, lons_clamped)
            )

            # 4. spatial interpolation
            u0 = u0_func(query_points)
            v0 = v0_func(query_points)

            if idx1 != idx0:
                u1 = u1_func(query_points)
                v1 = v1_func(query_points)

                # 5. time interpolation
                u = (1 - alpha) * u0 + alpha * u1
                v = (1 - alpha) * v0 + alpha * v1
            else:
                u = u0
                v = v0

            # no-escape boundary condition
            if self.lat_min is not None:
                south_of_domain = lats < self.lat_min
                v = np.where(south_of_domain & (v < 0), 0.0, v)

                north_of_domain = lats > self.lat_max
                v = np.where(north_of_domain & (v > 0), 0.0, v)

            return u, v, np.zeros(count)

        except Exception as e:
            print(f"interpolation error: {e}")
            return np.zeros(count), np.zeros(count), np.zeros(count)

    def debug_structure(self):
        if self.ds:
            print(self.ds)
