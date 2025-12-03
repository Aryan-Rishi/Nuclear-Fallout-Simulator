# GFS Date Selection Feature

## Overview

The simulation now supports selecting which GFS (Global Forecast System) data date to use. This allows you to compare simulations under different wind conditions by using data from different dates.

## Usage

### In `main.py`

Set the `GFS_DATE` variable to select a specific date:

```python
# Use all available GFS files (default behavior)
GFS_DATE = None

# Use a specific date (format: YYYYMMDD)
GFS_DATE = "20251201"  # December 1st, 2025
GFS_DATE = "20251125"  # November 25th, 2025
```

### Finding Available Dates

Run the helper script to see which dates are available:

```bash
python list_gfs_dates.py
```

This will show:
- All available dates in your `gfs_data` directory
- Number of files per date
- Model cycles (00, 06, 12, 18) per date
- Forecast hour ranges per date

Example output:
```
======================================================================
AVAILABLE GFS DATA DATES
======================================================================
Directory: gfs_data
Total files: 64
Unique dates: 2

Date         Files    Cycles          Forecast Hours      
----------------------------------------------------------------------
20251125     15       00              0-14                
20251201     49       00              0-48                
----------------------------------------------------------------------
```

## How It Works

1. **Date Filtering**: When `GFS_DATE` is specified, only GFS files matching that date are loaded
   - Filename format: `gfs_YYYYMMDD_HH_fHHH.grib2`
   - Example: `gfs_20251201_00_f000.grib2` matches `GFS_DATE = "20251201"`

2. **All Dates (Default)**: When `GFS_DATE = None`, all available GFS files are loaded
   - Useful when you have data from multiple dates and want to use all of it
   - Note: This may cause issues if forecast hours overlap between dates

3. **Error Handling**: If the specified date has no files, an error is raised with a helpful message

## Example Use Cases

### Compare Wind Conditions

```python
# Simulation 1: December 1st wind conditions
GFS_DATE = "20251201"
# ... run simulation ...

# Simulation 2: November 25th wind conditions  
GFS_DATE = "20251125"
# ... run simulation ...

# Compare results to see how different wind patterns affect fallout
```

### Use Latest Data

```python
# Always use the most recent date available
# (check with list_gfs_dates.py first)
GFS_DATE = "20251201"  # Latest date
```

### Use All Available Data

```python
# Use all dates (if you have multiple dates and want maximum coverage)
GFS_DATE = None
```

## Implementation Details

The date filtering is implemented at multiple levels:

1. **`GFSWindData`** (`src/gfs_wind_data.py`):
   - Accepts `gfs_date` parameter in `__init__`
   - Filters files by date in `_load_gfs_data()`

2. **`RealWindData`** (`src/real_wind_data.py`):
   - Passes `gfs_date` to `GFSWindData`

3. **`WindModel`** (`src/wind.py`):
   - Accepts `gfs_date` parameter
   - Passes it to `RealWindData`

4. **`FalloutSimulation`** (`src/simulation.py`):
   - Accepts `gfs_date` parameter
   - Passes it to `WindModel`

5. **`main.py`**:
   - Defines `GFS_DATE` variable
   - Passes it to `FalloutSimulation`

## Notes

- **Date Format**: Must be exactly `YYYYMMDD` (e.g., "20251201", not "2025-12-01")
- **File Naming**: Assumes GFS files follow the naming convention from `download_gfs_data.py`
- **Multiple Cycles**: If a date has multiple cycles (00, 06, 12, 18), all cycles are loaded
- **Forecast Hours**: All forecast hours for the selected date are loaded

## Troubleshooting

**Error: "No GFS files found for date YYYYMMDD"**
- Check that files exist: `ls gfs_data/gfs_YYYYMMDD_*.grib2`
- Verify date format is correct (YYYYMMDD, no dashes)
- Run `python list_gfs_dates.py` to see available dates

**Error: "No GRIB2 files found"**
- Ensure GFS data has been downloaded: `python download_gfs_data.py`
- Check that `gfs_data` directory exists and contains `.grib2` files

**Simulation uses wrong date**
- Verify `GFS_DATE` is set correctly in `main.py`
- Check console output for "Wind Model: GFS DATA" message which shows the date being used

