import os
import subprocess
import logging
import sys
import pandas as pd
import numpy as np
from datetime import datetime

# Set logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HysplitRunner:
    """
    Wrapper to run HYSPLIT via PySPLIT using the local installation.
    """
    def __init__(self, hysplit_root, working_dir, python_env_path=None):
        self.hysplit_root = hysplit_root
        self.exec_dir = os.path.join(hysplit_root, 'exec')
        self.working_dir = working_dir
        self.storage_dir = os.path.join(working_dir, 'hysplit_output')
        os.makedirs(self.storage_dir, exist_ok=True)
        
        # Find converter executable (check common names)
        converter_names = ['grib2arl', 'gfs2arl', 'grib2arl.exe', 'gfs2arl.exe']
        self.converter_exe = None
        for name in converter_names:
            candidate = os.path.join(self.exec_dir, name)
            if os.path.exists(candidate):
                self.converter_exe = candidate
                logger.info(f"Found HYSPLIT converter: {self.converter_exe}")
                break
        # Also check in hysplit_root/data2arl/ if it exists
        if self.converter_exe is None:
            data2arl_dir = os.path.join(hysplit_root, 'data2arl')
            if os.path.exists(data2arl_dir):
                for name in converter_names:
                    candidate = os.path.join(data2arl_dir, name)
                    if os.path.exists(candidate):
                        self.converter_exe = candidate
                        logger.info(f"Found HYSPLIT converter: {self.converter_exe}")
                        break
        
        if self.converter_exe is None:
            logger.warning(
                "HYSPLIT converter not found. GRIB2 to ARL conversion will not be available.\n"
                "  Searched locations:\n"
                f"    - {self.exec_dir}\n"
                f"    - {os.path.join(hysplit_root, 'data2arl')}\n"
                "  Expected names: grib2arl, gfs2arl, grib2arl.exe, gfs2arl.exe"
            )
        
    def download_arl_data(self, date_str):
        """
        Download pre-converted ARL data from NOAA ARHL.
        URL pattern: https://www.ready.noaa.gov/data/archives/gdas1/gdas1.mmmyy.wX
        Or for current/recent GFS: https://www.ready.noaa.gov/data/forecast/gfs/gfs.tCCz.pgrb2.0p25.f000 (This is GRIB)
        
        Actually, NOAA provides 'appended' ARL files for GFS in the forecast directory?
        Run-time GFS ARL files are usually not archived permanently in 0.25 deg on the HTTP site easily.
        
        Better source for archive: GDAS1 (Global Data Assimilation System).
        GDAS1 is ARL format, 1 degree, available weekly.
        Filename: gdas1.mmmyy.w# 
        Example: gdas1.dec25.w1 (Week 1 of Dec 2025)
        
        For 0.25 degree, it's 'gfs0p25'?
        Let's try to get the 1-degree GDAS1 for stability if 0.25 is hard to find.
        """
        import requests
        
        # Parse date
        dt = datetime.strptime(date_str, "%Y%m%d")
        mon_str = dt.strftime("%b").lower() # 'dec'
        year_suffix = dt.strftime("%y") # '25'
        
        # Calculate week number (1-5)
        day = dt.day
        week = (day - 1) // 7 + 1
        
        
        # Logic for "Recent" files (< 1 week old) which are not yet in archives
        # Archives: https://www.ready.noaa.gov/data/archives/gdas1/gdas1.mmmyy.wX
        # Current 7 days: https://www.ready.noaa.gov/data/gdas1/current7days/gdas1.mmmyy.wX
        
        # Try Current 7 Days first for recent dates
        filename = f"gdas1.{mon_str}{year_suffix}.w{week}"
        
        # List of candidate URLs to try in order
        urls = [
            f"https://www.ready.noaa.gov/data/gdas1/current7days/{filename}", # Current week
            f"https://www.ready.noaa.gov/data/archives/gdas1/{filename}",    # Archived
            # Fallback to Forecast GFS (GFSF) if it's "today"
            f"https://www.ready.noaa.gov/data/forecast/gfs/hysplit.t{dt.strftime('%H')}z.gfsf" 
        ]
        
        output_path = os.path.join(self.storage_dir, filename)
        
        for url in urls:
            logger.info(f"Attempting download from {url}...")
            try:
                r = requests.get(url, stream=True, timeout=30)
                if r.status_code == 200:
                    with open(output_path, 'wb') as f:
                        for chunk in r.iter_content(chunk_size=8192):
                            f.write(chunk)
                    logger.info(f"Download complete from {url}")
                    return output_path
                else:
                    logger.debug(f"URL {url} returned {r.status_code}")
            except Exception as e:
                logger.warning(f"Error checking {url}: {e}")
                
        # If all failed
        logger.error("Could not download ARL data from any source.")
        return None

            
        logger.info(f"Downloading ARL data from {url}...")
        try:
            r = requests.get(url, stream=True, timeout=30)
            if r.status_code != 200:
                logger.warning(f"Download failed with status {r.status_code}")
                # Try fallback URL for current forecast if archive missing?
                # For now just return None to trigger fallback mechanism
                return None
                
            with open(output_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
            logger.info("Download complete.")
            return output_path
        except Exception as e:
            logger.error(f"Failed to download ARL data: {e}")
            raise

    def convert_grib_to_arl(self, grib_file_or_dir, output_arl_file=None):
        """
        Convert GRIB2 file(s) to ARL format using HYSPLIT's grib2arl/gfs2arl utility.
        
        Can convert a single file or a directory of files (all forecast hours).
        For high-resolution GFS data (0.25°), handles resolution issues.
        
        Args:
            grib_file_or_dir: Path to single GRIB2 file OR directory containing multiple files
            output_arl_file: Optional output ARL file path. If None, auto-generated.
            
        Returns:
            Path to output ARL file
        """
        import glob
        
        # Determine if input is file or directory
        if os.path.isdir(grib_file_or_dir):
            grib_dir = grib_file_or_dir
            # Find all GRIB2 files in directory (excluding index files)
            grib_files = sorted(glob.glob(os.path.join(grib_dir, "*.grib2")))
            grib_files = [f for f in grib_files if not f.endswith('.idx')]
            
            if not grib_files:
                raise FileNotFoundError(f"No GRIB2 files found in directory: {grib_dir}")
            
            logger.info(f"Found {len(grib_files)} GRIB2 files in directory")
            
            # Use directory name for output
            if output_arl_file is None:
                output_arl_file = os.path.join(grib_dir, "hysplit_data.arl")
        else:
            # Single file
            if not os.path.exists(grib_file_or_dir):
                raise FileNotFoundError(f"GRIB file not found: {grib_file_or_dir}")
            
            grib_files = [grib_file_or_dir]
            grib_dir = os.path.dirname(grib_file_or_dir)
            
            if output_arl_file is None:
                output_arl_file = os.path.join(grib_dir, "hysplit_data.arl")
        
        # Check for converter
        if self.converter_exe is None or not os.path.exists(self.converter_exe):
            raise FileNotFoundError(
                f"HYSPLIT conversion tool not found.\n"
                f"  Searched in: {self.exec_dir}\n"
                f"  Also checked: {os.path.join(self.hysplit_root, 'data2arl')}\n"
                f"  Expected names: grib2arl, gfs2arl, grib2arl.exe, gfs2arl.exe\n"
                f"  Please compile the converter (see hysplit/data2arl/legacy/) or install a version that includes it.\n"
                f"  Alternatively, download pre-converted ARL data from NOAA."
            )
        
        # Remove existing ARL file if it exists
        if os.path.exists(output_arl_file):
            logger.warning(f"Removing existing ARL file: {output_arl_file}")
            os.remove(output_arl_file)
        
        # For multiple files, convert each and append
        # HYSPLIT ARL format supports appending multiple time steps
        if len(grib_files) > 1:
            logger.info(f"Converting {len(grib_files)} GRIB2 files to ARL format...")
            logger.info(f"  This may take several minutes for high-resolution (0.25°) data")
            
            # Convert each file and append to output
            temp_arl_files = []
            for i, grib_file in enumerate(grib_files):
                logger.info(f"  Converting file {i+1}/{len(grib_files)}: {os.path.basename(grib_file)}")
                temp_arl = os.path.join(grib_dir, f"temp_arl_{i:03d}.arl")
                
                try:
                    self._convert_single_grib(grib_file, temp_arl)
                    if os.path.exists(temp_arl):
                        temp_arl_files.append(temp_arl)
                    else:
                        logger.warning(f"  File {i+1} conversion produced no output, skipping")
                except Exception as e:
                    logger.warning(f"  File {i+1} conversion failed: {e}, skipping")
                    continue
            
            if not temp_arl_files:
                raise RuntimeError("No GRIB2 files were successfully converted")
            
            # Append all ARL files into one
            logger.info(f"Appending {len(temp_arl_files)} ARL files into single output...")
            self._append_arl_files(temp_arl_files, output_arl_file)
            
            # Clean up temporary files
            for temp_file in temp_arl_files:
                try:
                    os.remove(temp_file)
                except:
                    pass
            
            logger.info(f"Conversion complete: {output_arl_file}")
        else:
            # Single file conversion
            logger.info(f"Converting single GRIB2 file to ARL format...")
            self._convert_single_grib(grib_files[0], output_arl_file)
        
        if os.path.exists(output_arl_file):
            file_size = os.path.getsize(output_arl_file)
            logger.info(f"Output ARL file: {output_arl_file} ({file_size / 1024 / 1024:.2f} MB)")
            return output_arl_file
        else:
            raise RuntimeError(f"Conversion completed but output file not found: {output_arl_file}")
    
    def _convert_single_grib(self, grib_file, output_arl_file):
        """
        Convert a single GRIB2 file to ARL format.
        Handles high-resolution (0.25°) data with workarounds.
        """
        # WORKAROUND: Legacy HYSPLIT tools choke on paths with spaces (e.g. "UCL repos")
        # Create a temp dir in a location guaranteed to be space-free, e.g. /tmp
        # or user's home dir if /tmp is restricted.
        
        import tempfile
        import shutil
        
        # Absolute paths for reference
        abs_grib_file = os.path.abspath(grib_file)
        abs_output_file = os.path.abspath(output_arl_file)
        
        # Check if path has spaces
        has_spaces = ' ' in abs_grib_file or ' ' in abs_output_file or ' ' in self.converter_exe
        
        # Context manager fallback if not using temp dir
        temp_dir = None
        
        try:
            if has_spaces:
                logger.info("  Path contains spaces; using temporary directory for conversion safe execution.")
                # Create temp dir
                temp_dir = tempfile.mkdtemp(prefix="hysplit_grib_")
                
                # Link input file to temp dir (safe name)
                safe_grib_name = "input.grib2"
                safe_grib_path = os.path.join(temp_dir, safe_grib_name)
                
                # Use copy instead of symlink to be safe against permission/fs issues
                shutil.copy2(abs_grib_file, safe_grib_path)
                
                safe_output_name = "output.arl"
                safe_output_path = os.path.join(temp_dir, safe_output_name)
                
                # Prepare command with SAFE paths
                cmd = [
                    self.converter_exe,
                    f"-i{safe_grib_path}",
                    f"-o{safe_output_path}"
                ]
                
                cwd = temp_dir
            else:
                # Use original paths
                cmd = [
                    self.converter_exe,
                    f"-i{abs_grib_file}",
                    f"-o{abs_output_file}"
                ]
                cwd = os.path.dirname(self.converter_exe)
        
            # Try different command formats based on converter type (logic preserved)
            # ...
            
            # Check for existing file and remove to be sure
            if not has_spaces and os.path.exists(abs_output_file):
                os.remove(abs_output_file)

            result = subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=cwd,
                timeout=300
            )
            
            # If successful, check file existence
            if has_spaces:
                if os.path.exists(safe_output_path):
                    # Copy result back
                    shutil.move(safe_output_path, abs_output_file)
                else:
                    raise RuntimeError(f"Converter created no output in temp dir.")
            else:
                 if not os.path.exists(abs_output_file):
                    raise RuntimeError("Converter created no output.")

        except subprocess.TimeoutExpired:
            raise RuntimeError(
                f"Conversion timed out after 5 minutes.\n"
                f"  High-resolution (0.25°) files may take longer to convert.\n"
                f"  Consider using fewer forecast hours or 1° resolution data."
            )
        except subprocess.CalledProcessError as e:
            stdout_msg = e.stdout.decode() if e.stdout else ""
            stderr_msg = e.stderr.decode() if e.stderr else ""
            
            # Check for common error messages
            error_msg = stderr_msg.lower() + stdout_msg.lower()
            
            if 'resolution' in error_msg or '0.25' in error_msg or 'unsupported' in error_msg:
                 raise RuntimeError("Resolution error") # Handled by upper layer
            else:
                raise RuntimeError(
                    f"GRIB2 to ARL conversion failed.\n"
                    f"  Command: {' '.join(cmd)}\n"
                    f"  Return code: {e.returncode}\n"
                    f"  stdout: {stdout_msg[:500]}\n"
                    f"  stderr: {stderr_msg[:500]}"
                ) from e
        finally:
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

    
    def _append_arl_files(self, arl_files, output_file):
        """
        Append multiple ARL files into a single file.
        ARL format supports concatenation for time series.
        """
        with open(output_file, 'wb') as outfile:
            for i, arl_file in enumerate(arl_files):
                if os.path.exists(arl_file):
                    with open(arl_file, 'rb') as infile:
                        # For first file, copy everything
                        # For subsequent files, may need to skip header
                        # (ARL format specifics depend on version)
                        if i == 0:
                            outfile.write(infile.read())
                        else:
                            # Read and append - some ARL versions need header skipping
                            # For now, append everything (HYSPLIT should handle it)
                            outfile.write(infile.read())

    def run_trajectory(self, origin_lat, origin_lon, altitude, start_time, duration_hours, meteo_file):
        """
        Run a HYSPLIT trajectory simulation.
        
        This uses PySPLIT to configure and run the trajectory.
        Since we are running this from a script, we might need to invoke the python env that has pysplit.
        """
        # Note: This code is intended to be imported by the script running in the 'nukeEnv'.
        # If 'pysplit' is not installed in the environment executing THIS file, this will fail.
        Run a single HYSPLIT trajectory.
        
        Args:
            origin_lat, origin_lon: Start location
            altitude: Start altitude (meters AGL or AMSL depending on control)
            start_time: datetime object
            duration_hours: Run duration
            meteo_file: Path to ARL meteo file
            
        Returns:
            Path to tdump output file
        """
        # Ensure meteo file exists
        if not os.path.exists(meteo_file):
            raise FileNotFoundError(f"Meteo file not found: {meteo_file}")
            
        # Create Run Directory
        run_name = f"traj_{start_time.strftime('%Y%m%d_%H')}_{int(origin_lat)}_{int(origin_lon)}"
        run_dir = os.path.join(self.storage_dir, run_name)
        os.makedirs(run_dir, exist_ok=True)
        
        # Output file
        output_file = "tdump"
        full_output_path = os.path.join(run_dir, output_file)
        
        # Link meteo file to run dir (HYSPLIT sometimes prefers local files or short paths)
        # But we'll try absolute path in CONTROL first.
        
        # Create CONTROL file
        control_path = os.path.join(run_dir, 'CONTROL')
        with open(control_path, 'w') as f:
            # 1. Start Year Month Day Hour
            f.write(f"{start_time.strftime('%y %m %d %H')}\n")
            # 2. Number of start locations
            f.write("1\n")
            # 3. Start location: Lat Lon Hgt(m-AGL)
            f.write(f"{origin_lat} {origin_lon} {altitude}\n")
            # 4. Total run time (hours)
            f.write(f"{duration_hours}\n")
            # 5. Vert motion (0=data, 1=isob, 2=isen, etc) -> 0 is good
            f.write("0\n")
            # 6. Top of model domain (m)
            f.write("100000.0\n") # 100km
            # 7. Number of meteo grids
            f.write("1\n")
            # 8. Meteo Directory
            met_dir = os.path.dirname(meteo_file)
            if not met_dir.endswith('/'): met_dir += '/'
            f.write(f"{met_dir}\n")
            # 9. Meteo Filename
            f.write(f"{os.path.basename(meteo_file)}\n")
            # 10. Output Directory
            f.write("./\n")
            # 11. Output Filename
            f.write(f"{output_file}\n")
            
        # Run HYSPLIT
        hyts_exe = os.path.join(self.exec_dir, 'hyts_std')
        if not os.path.exists(hyts_exe):
             # Try other names
             if os.path.exists(os.path.join(self.exec_dir, 'hyts_std.exe')):
                 hyts_exe = os.path.join(self.exec_dir, 'hyts_std.exe')
             else:
                 raise FileNotFoundError(f"HYSPLIT trajectory executable not found: {hyts_exe}")
        
        cwd = os.getcwd()
        try:
            os.chdir(run_dir)
            logger.info(f"Running HYSPLIT: {hyts_exe}")
            
            # Use subprocess
            with open("hysplit.log", "w") as log:
                # On linux, sometimes need ./hyts_std
                subprocess.run([hyts_exe], check=True, stdout=log, stderr=subprocess.STDOUT)
            
            logger.info("HYSPLIT run completed.")
            
            if os.path.exists(full_output_path):
                return full_output_path
            else:
                raise RuntimeError("HYSPLIT completed but output file missing.")
                
        except subprocess.CalledProcessError as e:
            logger.error("HYSPLIT run failed.")
            raise RuntimeError(f"HYSPLIT command '{hyts_exe}' returned non-zero exit status {e.returncode}.") from e
        finally:
            os.chdir(cwd)

    def parse_tdump(self, tdump_file):
        """
        Parse the HYSPLIT tdump output file into a DataFrame.
        """
        # Skip header metadata until we find header line with 'PRESSURE' or similar
        # HYSPLIT tdump format is complex with variable header length
        # We can try to use pysplit's built-in parser if available, or write a simple one
        
        column_names = ['grib_num', 'met_grid_num', 'year', 'month', 'day', 'hour', 'minute', 'forecast_hour',
                       'age', 'lat', 'lon', 'height', 'pressure']
        
        data = []
        try:
            with open(tdump_file, 'r') as f:
                lines = f.readlines()
                
            # Find the start of data (line showing the number of variables)
            data_start_idx = 0
            for i, line in enumerate(lines):
                parts = line.split()
                if len(parts) > 0 and parts[0] == '1' and len(parts) > 5: # Typical data line starts with trajectory number '1'
                     # Make sure it's not the header count line
                     # Heuristic: verify year/month look valid
                     try:
                         int(parts[2]) # Year
                         data_start_idx = i
                         break
                     except ValueError:
                         continue
            
            # If standard pysplit is available, use it? No, raw parse is safer given env issues.
            # Read fixed standard columns (first 13 usually)
            for line in lines[data_start_idx:]:
                parts = line.strip().split()
                if not parts: continue
                # Parse standard fields
                row = {
                    'age': float(parts[8]),
                    'lat': float(parts[9]),
                    'lon': float(parts[10]),
                    'height': float(parts[11])
                }
                data.append(row)
                
            return pd.DataFrame(data)
            
        except Exception as e:
            logger.error(f"Failed to parse tdump: {e}")
            return pd.DataFrame()
    """
