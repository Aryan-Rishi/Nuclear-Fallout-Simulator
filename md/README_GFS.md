# GFS Wind Data Integration

This simulator now supports using high-resolution GFS (Global Forecast System) data from NOAA NOMADS for more accurate wind modeling.

## Benefits of GFS Data

- **Higher Resolution**: 0.25 degree (~25 km) resolution vs Open-Meteo's coarser grid
- **Full Atmospheric Column**: Data from surface (1000 mb) to upper stratosphere (1 mb)
- **More Accurate**: Direct from NOAA's operational GFS model
- **Better for Nuclear Fallout**: Includes geopotential height for accurate altitude mapping

## Setup Instructions

### 1. Install Required Libraries

You need either `pygrib` or `xarray` with `cfgrib` to read GRIB2 files:

```bash
# Option 1: Using pygrib (recommended)
pip install pygrib

# Option 2: Using xarray/cfgrib
pip install xarray cfgrib eccodes
```

**Note**: `pygrib` requires the `eccodes` library. On macOS:
```bash
brew install eccodes
pip install pygrib
```

On Linux (Ubuntu/Debian):
```bash
sudo apt-get install libeccodes-dev
pip install pygrib
```

### 2. Download GFS Data

Run the download script to fetch GFS data:

```bash
python download_gfs_data.py
```

This will:
- Download data from yesterday (GFS data is typically available with 1-day delay)
- Download 24 hours of forecast data (1-hourly steps)
- Save files to `gfs_data/` directory
- Cover full atmospheric column (1 mb to 1000 mb)

### 3. Run Simulation

The simulation will automatically detect and use GFS data if available:

```python
# In main.py, set:
USE_REAL_WIND = True
WIND_MODE = "realtime"
```

The wind model will:
1. First check for GFS files in `gfs_data/` directory
2. If found, use GFS data (highest priority)
3. If not found, fall back to Open-Meteo API
4. If API fails, use synthetic wind model

## File Structure

```
Nuclear-Fallout-Simulator/
├── download_gfs_data.py      # Script to download GFS data
├── gfs_data/                 # Directory for downloaded GRIB2 files
│   ├── gfs_YYYYMMDD_HH_f000.grib2
│   ├── gfs_YYYYMMDD_HH_f001.grib2
│   └── ...
├── src/
│   ├── gfs_wind_data.py      # GFS data reader
│   └── real_wind_data.py     # Updated to support GFS
└── ...
```

## GFS Data Details

### Pressure Levels Downloaded

- **Stratosphere**: 1, 2, 3, 5, 7, 10, 20, 30, 50, 70 mb
- **Tropopause/Jet Stream**: 100, 150, 200, 250, 300 mb
- **Troposphere**: 400, 500, 600, 700 mb
- **Boundary Layer**: 850, 925, 1000 mb

### Variables

- **UGRD**: U-component of wind (eastward)
- **VGRD**: V-component of wind (northward)
- **TMP**: Temperature (for air density calculations)
- **HGT**: Geopotential height (for accurate altitude mapping)

### Spatial Coverage

- **Latitude**: 35°N to 65°N (covers UK and Europe)
- **Longitude**: 0° to 360° (full wrap-around)

## Troubleshooting

### "No GRIB2 files found"
- Run `download_gfs_data.py` first
- Check that files are in `gfs_data/` directory

### "GRIB2 reading requires pygrib or xarray"
- Install one of the required libraries (see Setup Instructions)

### "Could not load GFS data"
- Check that GRIB2 files are valid
- Verify file permissions
- Try re-downloading the data

## Data Source

- **Provider**: NOAA NOMADS (National Operational Model Archive and Distribution System)
- **Model**: GFS (Global Forecast System) 0.25 degree
- **URL**: https://nomads.ncep.noaa.gov/
- **Update Frequency**: 4 times daily (00, 06, 12, 18 UTC)
- **Data Availability**: ~10 days of historical data

## References

- NOAA NOMADS: https://nomads.ncep.noaa.gov/
- GFS Documentation: https://www.ncep.noaa.gov/products/gfs/
- GRIB2 Format: https://www.wmo.int/pages/prog/www/WMOCodes/Guides/GRIB/GRIB2_062006.pdf

