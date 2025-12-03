#!/usr/bin/env python3
"""
List available GFS data dates in the gfs_data directory.
Helps users identify which dates are available for simulation.
"""
import os
import glob
from collections import defaultdict

def list_gfs_dates(gfs_data_dir="gfs_data"):
    """
    List all available GFS data dates and their file counts.
    
    Args:
        gfs_data_dir: Directory containing GFS GRIB2 files
    
    Returns:
        Dictionary mapping dates to file counts
    """
    if not os.path.exists(gfs_data_dir):
        print(f"GFS data directory not found: {gfs_data_dir}")
        return {}
    
    # Find all GRIB2 files
    grib_files = glob.glob(os.path.join(gfs_data_dir, "*.grib2"))
    
    if not grib_files:
        print(f"No GRIB2 files found in {gfs_data_dir}")
        return {}
    
    # Extract dates from filenames
    # Filename format: gfs_YYYYMMDD_HH_fHHH.grib2
    date_counts = defaultdict(int)
    dates_info = defaultdict(lambda: {'files': [], 'cycles': set(), 'forecast_hours': set()})
    
    for fname in grib_files:
        basename = os.path.basename(fname)
        parts = basename.split('_')
        if len(parts) >= 4:
            date = parts[1]  # YYYYMMDD
            cycle = parts[2]  # HH (00, 06, 12, 18)
            fhour_str = parts[3].split('.')[0]  # fHHH
            
            date_counts[date] += 1
            dates_info[date]['files'].append(basename)
            dates_info[date]['cycles'].add(cycle)
            try:
                fhour = int(fhour_str)
                dates_info[date]['forecast_hours'].add(fhour)
            except ValueError:
                pass
    
    # Print results
    print(f"\n{'='*70}")
    print(f"AVAILABLE GFS DATA DATES")
    print(f"{'='*70}")
    print(f"Directory: {gfs_data_dir}")
    print(f"Total files: {len(grib_files)}")
    print(f"Unique dates: {len(date_counts)}")
    print(f"\n{'Date':<12} {'Files':<8} {'Cycles':<15} {'Forecast Hours':<20}")
    print("-" * 70)
    
    # Sort dates chronologically
    sorted_dates = sorted(date_counts.keys())
    
    for date in sorted_dates:
        count = date_counts[date]
        cycles = sorted(dates_info[date]['cycles'])
        fhours = sorted(dates_info[date]['forecast_hours'])
        fhour_range = f"{min(fhours)}-{max(fhours)}" if fhours else "N/A"
        cycles_str = ", ".join(cycles)
        
        print(f"{date:<12} {count:<8} {cycles_str:<15} {fhour_range:<20}")
    
    print("-" * 70)
    print(f"\nTo use a specific date in main.py, set:")
    print(f'  GFS_DATE = "{sorted_dates[0]}"  # Example: Use first available date')
    print(f"\nOr set GFS_DATE = None to use all available dates.")
    print(f"{'='*70}\n")
    
    return dict(date_counts)

if __name__ == "__main__":
    list_gfs_dates()

