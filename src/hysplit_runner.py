import os
import subprocess
import logging
import shutil
import tempfile
import pandas as pd
from datetime import datetime
from typing import List, Tuple, Optional

# Set logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class HysplitRunner:
    """
    Wrapper to run HYSPLIT via PySPLIT using the local installation.

    Manages the execution of HYSPLIT trajectory and dispersion models,
    handling input file generation (CONTROL), execution in temporary
    directories to bypass path length limits, and parsing of output files.
    """

    def __init__(self, hysplit_root: str, working_dir: str):
        """
        Initialise the HYSPLIT runner.

        Args:
            hysplit_root (str): Path to the HYSPLIT root directory.
            working_dir (str): Path to the project working directory.
        """
        self.hysplit_root = hysplit_root
        self.exec_dir = os.path.join(hysplit_root, "exec")
        self.working_dir = working_dir
        self.storage_dir = os.path.join(working_dir, "hysplit_output")
        os.makedirs(self.storage_dir, exist_ok=True)

    def download_arl_data(self, date_str: str):
        """
        Download pre-converted ARL data from NOAA ARL.

        Wrapper for wind_downloader_arl.

        Args:
            date_str (str): Target date in YYYYMMDD format.
        """
        from src.wind_downloader_arl import download_arl_data

        return download_arl_data(target_date=date_str)

    def run_trajectory(
        self,
        origin_lat: float,
        origin_lon: float,
        altitude: float,
        start_time: datetime,
        duration_hours: int,
        meteo_file: str,
        run_name: Optional[str] = None,
    ) -> str:
        """
        Run a HYSPLIT trajectory simulation.

        Executes the `hyts_std` binary in a temporary directory to avoid
        legacy path length issues.

        Args:
            origin_lat (float): Start latitude.
            origin_lon (float): Start longitude.
            altitude (float): Start altitude (m AGL).
            start_time (datetime): Simulation start time.
            duration_hours (int): Duration of simulation in hours.
            meteo_file (str): Path to the ARL meteorological data file.

        Returns:
            str: Path to the generated 'tdump' output file.

        Raises:
            FileNotFoundError: If meteo file is missing.
            RuntimeError: If HYSPLIT execution fails.
        """
        # Ensure meteorological file exists
        if not os.path.exists(meteo_file):
            raise FileNotFoundError(f"Meteorological file not found: {meteo_file}")

        # Create Run Directory
        if run_name is None:
            run_name = f"traj_{start_time.strftime('%Y%m%d_%H')}_{int(origin_lat)}_{int(origin_lon)}"
        final_run_dir = os.path.join(self.storage_dir, run_name)
        os.makedirs(final_run_dir, exist_ok=True)

        output_file = "tdump"
        final_output_path = os.path.join(final_run_dir, output_file)

        # USE TEMP DIRECTORY FOR EXECUTION (Fixes HYSPLIT Path Limit & ASCDATA structure)
        with tempfile.TemporaryDirectory(prefix="hys_") as root_temp_dir:
            logger.info(f"Using temp root: {root_temp_dir}")

            # Create structure:
            #   root_temp_dir/run/      <-- CWD (Current Working Directory)
            #   root_temp_dir/bdyfiles/ <-- ASCDATA.CFG

            run_temp_dir = os.path.join(root_temp_dir, "run")
            bdy_temp_dir = os.path.join(root_temp_dir, "bdyfiles")
            os.makedirs(run_temp_dir, exist_ok=True)
            os.makedirs(bdy_temp_dir, exist_ok=True)

            # Copy ASCDATA.CFG if found
            hysplit_root = os.path.dirname(self.exec_dir)  # HYSPLIT/exec -> HYSPLIT
            ascdata_src = os.path.join(hysplit_root, "bdyfiles", "ASCDATA.CFG")
            if os.path.exists(ascdata_src):
                shutil.copy2(ascdata_src, bdy_temp_dir)
            else:
                logger.warning(f"ASCDATA.CFG not found at {ascdata_src}")

            # Copy Meteorological File to Run Dir
            meteo_filename = os.path.basename(meteo_file)
            temp_meteo_path = os.path.join(run_temp_dir, meteo_filename)
            shutil.copy2(meteo_file, temp_meteo_path)

            # Create CONTROL file inside run dir
            control_path = os.path.join(run_temp_dir, "CONTROL")
            with open(control_path, "w") as f:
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
                f.write("20000.0\n")
                # 7. Number of meteo grids
                f.write("1\n")
                # 8. Meteo Directory - CURRENT DIRECTORY
                f.write("./\n")
                # 9. Meteo Filename
                f.write(f"{meteo_filename}\n")
                # 10. Output Directory
                f.write("./\n")
                # 11. Output Filename
                f.write(f"{output_file}\n")

            # Run HYSPLIT
            hyts_exe = os.path.join(self.exec_dir, "hyts_std")
            if not os.path.exists(hyts_exe) and os.path.exists(hyts_exe + ".exe"):
                hyts_exe += ".exe"
            if not os.path.exists(hyts_exe):
                raise FileNotFoundError(
                    f"HYSPLIT trajectory executable not found: {hyts_exe}"
                )

            cwd = os.getcwd()
            try:
                os.chdir(run_temp_dir)
                logger.info(f"Running HYSPLIT Trajectory: {hyts_exe}")

                with open("hysplit.log", "w") as log:
                    subprocess.run(
                        [hyts_exe], check=True, stdout=log, stderr=subprocess.STDOUT
                    )

                logger.info("HYSPLIT run completed.")

                # Copy Outputs Back
                # 1. Tdump
                tdump_src = os.path.join(run_temp_dir, output_file)
                if os.path.exists(tdump_src):
                    shutil.copy2(tdump_src, final_run_dir)
                else:
                    message_path = os.path.join(run_temp_dir, "MESSAGE")
                    if os.path.exists(message_path):
                        try:
                            with open(message_path, "r", errors="replace") as mf:
                                tail = mf.readlines()[-80:]
                            logger.error(
                                "HYSPLIT MESSAGE tail (tdump missing):\n"
                                + "".join(tail)
                            )
                        except Exception:
                            pass
                    raise RuntimeError(
                        "HYSPLIT completed but did not produce tdump output."
                    )

                # 2. Log
                if os.path.exists(os.path.join(run_temp_dir, "hysplit.log")):
                    shutil.copy2(
                        os.path.join(run_temp_dir, "hysplit.log"), final_run_dir
                    )

                # 3. MESSAGE (Diagnostic)
                if os.path.exists(os.path.join(run_temp_dir, "MESSAGE")):
                    shutil.copy2(os.path.join(run_temp_dir, "MESSAGE"), final_run_dir)
                    try:
                        with open(
                            os.path.join(run_temp_dir, "MESSAGE"), "r", errors="replace"
                        ) as mf:
                            tail = mf.readlines()[-40:]
                        logger.info("HYSPLIT MESSAGE tail:\n" + "".join(tail))
                    except Exception:
                        pass

                return final_output_path
            except subprocess.CalledProcessError as e:
                logger.error("HYSPLIT run failed.")
                if os.path.exists(os.path.join(run_temp_dir, "hysplit.log")):
                    shutil.copy2(
                        os.path.join(run_temp_dir, "hysplit.log"), final_run_dir
                    )
                if os.path.exists(os.path.join(run_temp_dir, "MESSAGE")):
                    shutil.copy2(os.path.join(run_temp_dir, "MESSAGE"), final_run_dir)
                    try:
                        with open(
                            os.path.join(run_temp_dir, "MESSAGE"), "r", errors="replace"
                        ) as mf:
                            tail = mf.readlines()[-80:]
                        logger.error(
                            "HYSPLIT MESSAGE tail (failure):\n" + "".join(tail)
                        )
                    except Exception:
                        pass
                raise RuntimeError(f"HYSPLIT failed: {e}")
            finally:
                os.chdir(cwd)

    def run_trajectories(
        self,
        start_locations: List[Tuple[float, float, float]],
        start_time: datetime,
        duration_hours: int,
        meteo_file: str,
        run_name: Optional[str] = None,
    ) -> str:
        """
        Run a HYSPLIT trajectory simulation with multiple start locations.

        Args:
            start_locations: List of (lat, lon, altitude_m_agl)
            start_time: Simulation start time
            duration_hours: Duration of simulation in hours
            meteo_file: Path to ARL meteo file
            run_name: Optional name override for output folder
        """
        if not start_locations:
            raise ValueError("start_locations must contain at least one location")
        if not os.path.exists(meteo_file):
            raise FileNotFoundError(f"Meteorological file not found: {meteo_file}")

        if run_name is None:
            lat0, lon0, _ = start_locations[0]
            run_name = (
                f"traj_multi_{start_time.strftime('%Y%m%d_%H')}_{int(lat0)}_{int(lon0)}"
            )

        final_run_dir = os.path.join(self.storage_dir, run_name)
        os.makedirs(final_run_dir, exist_ok=True)

        output_file = "tdump"
        final_output_path = os.path.join(final_run_dir, output_file)

        logger.info(
            f"Running HYSPLIT trajectories as batch single-start runs (n={len(start_locations)})"
        )

        with open(final_output_path, "w") as out:
            for i, (lat, lon, alt) in enumerate(start_locations, start=1):
                logger.info(
                    f"HYSPLIT batch item {i}/{len(start_locations)} start=({float(lat):.5f},{float(lon):.5f},{float(alt):.1f}m)"
                )
                try:
                    tdump_i = self.run_trajectory(
                        origin_lat=float(lat),
                        origin_lon=float(lon),
                        altitude=float(alt),
                        start_time=start_time,
                        duration_hours=duration_hours,
                        meteo_file=meteo_file,
                        run_name=f"{run_name}_part_{i:04d}",
                    )
                except Exception as e:
                    raise RuntimeError(
                        f"HYSPLIT batch item {i} failed for start=({float(lat)},{float(lon)},{float(alt)}): {e}"
                    )

                try:
                    with open(tdump_i, "r") as f:
                        lines = f.readlines()

                    for line in lines:
                        parts = line.strip().split()
                        if len(parts) < 12:
                            continue
                        try:
                            int(parts[0])
                            int(parts[2])
                        except ValueError:
                            continue
                        parts[0] = str(i)
                        out.write(" ".join(parts) + "\n")
                except Exception as e:
                    raise RuntimeError(
                        f"Failed to merge tdump output from {tdump_i}: {e}"
                    )

        return final_output_path

    def run_dispersion(
        self,
        origin_lat: float,
        origin_lon: float,
        altitude: float,
        start_time: datetime,
        duration_hours: int,
        meteo_file: str,
    ) -> str:
        """
        Run a HYSPLIT dispersion simulation (Concentration).

        Args:
            origin_lat (float): Start latitude.
            origin_lon (float): Start longitude.
            altitude (float): Start altitude (m AGL).
            start_time (datetime): Simulation start time.
            duration_hours (int): Duration of simulation in hours.
            meteo_file (str): Path to the ARL meteorological data file.

        Returns:
            str: Path to the generated 'cdump' output file.
        """
        # Ensure meteo file exists
        if not os.path.exists(meteo_file):
            raise FileNotFoundError(f"Meteorological file not found: {meteo_file}")

        # Create Final Output Directory
        run_name = f"disp_{start_time.strftime('%Y%m%d_%H')}_{int(origin_lat)}_{int(origin_lon)}"
        final_run_dir = os.path.join(self.storage_dir, run_name)
        os.makedirs(final_run_dir, exist_ok=True)

        output_file = "cdump"
        final_output_path = os.path.join(final_run_dir, output_file)

        # USE TEMP DIRECTORY FOR EXECUTION
        # HYSPLIT legacy executables often fail with long paths (>80 chars).
        # We run in a temp dir (usually short path) and copy results back.

        with tempfile.TemporaryDirectory(prefix="hys_") as temp_dir:
            logger.info(f"Using temp execution dir: {temp_dir}")

            # Copy Meteo File to Temp Dir (to ensure short path in CONTROL)
            meteo_filename = os.path.basename(meteo_file)
            temp_meteo_path = os.path.join(temp_dir, meteo_filename)
            shutil.copy2(meteo_file, temp_meteo_path)

            # Create CONTROL file
            control_path = os.path.join(temp_dir, "CONTROL")
            with open(control_path, "w") as f:
                # 1. Start Time
                f.write(f"{start_time.strftime('%y %m %d %H')}\n")
                # 2. Num Locations
                f.write("1\n")
                # 3. Location: Lat Lon Hgt
                f.write(f"{origin_lat} {origin_lon} {altitude}\n")

                # 4. Run Time (hrs)
                f.write(f"{duration_hours}\n")
                # 5. Vert Motion (0=data)
                f.write("0\n")
                # 6. Top of Domain (m)
                f.write("20000.0\n")
                # 7. Num Meteo Grids
                f.write("1\n")
                # 8. Meteo Dir - CURRENT DIRECTORY
                f.write("./\n")
                # 9. Meteo File
                f.write(f"{meteo_filename}\n")

                # 10. Num Pollutants
                f.write("1\n")
                # 11. Pollutant: Name Rate Duration Start
                f.write("TEST 1.0 1.0 00 00\n")

                # 12. Num Grids
                f.write("1\n")
                # 13. Grid Def
                span = 10.0
                res = 0.05
                # Lat Lon Res Res Span Span
                f.write(f"{origin_lat} {origin_lon} {res} {res} {span} {span}\n")
                # Directory
                f.write("./\n")
                # Filename
                f.write(f"{output_file}\n")

                # 14. Deposition Definition
                # Set to 0 to disable deposition and calculate simple Air Concentration
                f.write("0\n")

            # Run HYSPLIT (hycs_std)
            hycs_exe = os.path.join(self.exec_dir, "hycs_std")
            if not os.path.exists(hycs_exe) and os.path.exists(hycs_exe + ".exe"):
                hycs_exe += ".exe"

            cwd = os.getcwd()
            try:
                os.chdir(temp_dir)
                logger.info(f"Running HYSPLIT Dispersion: {hycs_exe}")

                with open("hysplit.log", "w") as log:
                    subprocess.run(
                        [hycs_exe], check=True, stdout=log, stderr=subprocess.STDOUT
                    )

                logger.info("HYSPLIT run completed.")

                # Convert to ASCII locally in temp
                self._convert_binary_to_ascii(temp_dir, output_file)

                # Copy Output Back
                if os.path.exists(os.path.join(temp_dir, output_file)):
                    shutil.copy2(os.path.join(temp_dir, output_file), final_run_dir)

                if os.path.exists(os.path.join(temp_dir, output_file + ".txt")):
                    shutil.copy2(
                        os.path.join(temp_dir, output_file + ".txt"), final_run_dir
                    )

                # Copy Log
                if os.path.exists(os.path.join(temp_dir, "hysplit.log")):
                    shutil.copy2(os.path.join(temp_dir, "hysplit.log"), final_run_dir)

                return final_output_path

            except subprocess.CalledProcessError as e:
                logger.error("HYSPLIT run failed.")
                if os.path.exists(os.path.join(temp_dir, "hysplit.log")):
                    shutil.copy2(os.path.join(temp_dir, "hysplit.log"), final_run_dir)
                raise RuntimeError(f"HYSPLIT failed: {e}")
            finally:
                os.chdir(cwd)

    def _convert_binary_to_ascii(self, run_dir: str, binary_file: str):
        """
        Convert binary cdump to ASCII using con2asc tool.

        Args:
            run_dir (str): Working directory for the conversion.
            binary_file (str): Name of the binary file to convert.
        """
        con2asc = os.path.join(self.exec_dir, "con2asc")
        if not os.path.exists(con2asc) and os.path.exists(con2asc + ".exe"):
            con2asc += ".exe"

        if not os.path.exists(con2asc):
            logger.warning("con2asc tool not found, cannot convert binary output.")
            return

        cwd = os.getcwd()
        try:
            os.chdir(run_dir)
            logger.info(f"Converting {binary_file} to ASCII...")

            with open(f"{binary_file}.txt", "w") as outfile:
                subprocess.run(
                    [con2asc, "-i" + binary_file], stdout=outfile, check=True
                )

            logger.info(f"Conversion complete: {binary_file}.txt")
        except Exception as e:
            logger.error(f"ASCII conversion failed: {e}")
        finally:
            os.chdir(cwd)

    def parse_cdump(self, cdump_file: str) -> pd.DataFrame:
        """
        Parse ASCII cdump file (cdump.txt).

        Args:
            cdump_file (str): Path to the binary cdump file (requires .txt counterpart).

        Returns:
            pd.DataFrame: DataFrame containing concentration points (Lat, Lon, Conc).
        """
        ascii_file = cdump_file + ".txt"
        if not os.path.exists(ascii_file):
            logger.warning(f"ASCII file {ascii_file} not found.")
            return pd.DataFrame()

        # Parse simplified ASCII format from con2asc
        data = []
        try:
            with open(ascii_file, "r") as f:
                lines = f.readlines()

            for line in lines:
                parts = line.strip().split()
                if len(parts) < 6:
                    continue
                try:
                    # Typical con2asc default output:
                    # Year Month Day Hour Lat Lon Concentration
                    if len(parts) >= 6:
                        row = {
                            "lat": float(parts[-3]),
                            "lon": float(parts[-2]),
                            "conc": float(parts[-1]),
                        }
                        data.append(row)
                except ValueError:
                    continue

            return pd.DataFrame(data)
        except Exception as e:
            logger.error(f"Error parsing cdump: {e}")
            return pd.DataFrame()

    def parse_tdump(self, tdump_file: str) -> pd.DataFrame:
        """
        Parse the HYSPLIT tdump output file into a DataFrame.

        Args:
            tdump_file (str): Path to the tdump output file.

        Returns:
            pd.DataFrame: DataFrame containing trajectory points (lat, lon, height, etc.).
        """
        data = []
        try:
            with open(tdump_file, "r") as f:
                lines = f.readlines()

            # Find the start of data (first line that looks like a trajectory record)
            data_start_idx = 0
            for i, line in enumerate(lines):
                parts = line.split()
                if len(parts) < 12:
                    continue
                try:
                    int(parts[0])  # trajectory id
                    int(parts[2])  # year
                    data_start_idx = i
                    break
                except ValueError:
                    continue

            # Read fixed standard columns
            for line in lines[data_start_idx:]:
                parts = line.strip().split()
                if not parts:
                    continue

                # Check line length (need at least 12 columns for height at index 11)
                if len(parts) < 12:
                    continue

                # Parse standard fields
                try:
                    row = {
                        "traj": int(parts[0]),
                        "age": float(parts[8]),
                        "lat": float(parts[9]),
                        "lon": float(parts[10]),
                        "height": float(parts[11]),
                    }
                    data.append(row)
                except (ValueError, IndexError):
                    continue

            return pd.DataFrame(data)

        except Exception as e:
            logger.error(f"Failed to parse tdump: {e}")
            return pd.DataFrame()
