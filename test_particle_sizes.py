"""
Test script to analyze particle size distribution and its effects.
"""

import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.particles import ParticleManager
from src.config import PARTICLE_DENSITY, GRAVITY, DYNAMIC_VISCOSITY, AIR_DENSITY

def analyze_particle_sizes():
    """Analyze particle size distribution and effects."""
    
    print("=" * 80)
    print("PARTICLE SIZE DISTRIBUTION ANALYSIS")
    print("=" * 80)
    print()
    
    # Initialize particles
    pm = ParticleManager()
    pm.initialise_cloud(yield_kt=100, origin_lat=51.5, origin_lon=0.0, num_particles=2000)
    
    diameters = pm.diameters
    diameters_um = diameters * 1e6  # Convert to microns
    
    print(f"Total particles: {len(diameters)}")
    print()
    
    # Size statistics
    print("Size Distribution Statistics:")
    print("-" * 80)
    print(f"  Mean diameter: {np.mean(diameters_um):.2f} μm ({np.mean(diameters)*1e6:.2f} μm)")
    print(f"  Median diameter: {np.median(diameters_um):.2f} μm")
    print(f"  Std deviation: {np.std(diameters_um):.2f} μm")
    print(f"  Min diameter: {np.min(diameters_um):.4f} μm ({np.min(diameters)*1e6:.4f} μm)")
    print(f"  Max diameter: {np.max(diameters_um):.2f} μm ({np.max(diameters)*1e6:.2f} μm)")
    print()
    
    # Size percentiles
    percentiles = [10, 25, 50, 75, 90, 95, 99]
    print("Size Percentiles:")
    print("-" * 80)
    for p in percentiles:
        val = np.percentile(diameters_um, p)
        print(f"  {p:2d}th percentile: {val:8.2f} μm")
    print()
    
    # Size categories
    print("Size Categories:")
    print("-" * 80)
    fine = diameters_um < 2.5
    coarse = diameters_um >= 2.5
    very_fine = diameters_um < 0.1
    fine_range = (diameters_um >= 0.1) & (diameters_um < 2.5)
    coarse_range = (diameters_um >= 2.5) & (diameters_um < 10)
    very_coarse = diameters_um >= 10
    
    print(f"  Very fine (< 0.1 μm):     {np.sum(very_fine):5d} particles ({100*np.sum(very_fine)/len(diameters):5.1f}%)")
    print(f"  Fine (0.1-2.5 μm):        {np.sum(fine_range):5d} particles ({100*np.sum(fine_range)/len(diameters):5.1f}%)")
    print(f"  Coarse (2.5-10 μm):       {np.sum(coarse_range):5d} particles ({100*np.sum(coarse_range)/len(diameters):5.1f}%)")
    print(f"  Very coarse (≥ 10 μm):   {np.sum(very_coarse):5d} particles ({100*np.sum(very_coarse)/len(diameters):5.1f}%)")
    print()
    
    # Calculate settling velocities for different sizes
    print("=" * 80)
    print("SETTLING VELOCITY BY PARTICLE SIZE")
    print("=" * 80)
    print()
    
    # Sample sizes
    sample_sizes_um = [0.1, 1.0, 10.0, 50.0, 100.0, 500.0, 1000.0]
    sample_sizes_m = [s * 1e-6 for s in sample_sizes_um]
    
    print("Settling Velocity (Stokes' Law with corrections):")
    print("-" * 80)
    print(f"{'Size (μm)':<12} {'Settling (m/s)':<15} {'Time to fall 1km':<20} {'Travel @ 10m/s wind':<25}")
    print("-" * 80)
    
    # Use sea level conditions for calculation
    rho_air = AIR_DENSITY
    mu = DYNAMIC_VISCOSITY
    rho_particle = PARTICLE_DENSITY
    g = GRAVITY
    
    for size_um, size_m in zip(sample_sizes_um, sample_sizes_m):
        radius = size_m / 2.0
        
        # Stokes' Law: v = (2/9) * (rho_p - rho_a) * g * r^2 / mu
        # Simplified (rho_p >> rho_a)
        v_stokes = (2.0/9.0) * rho_particle * g * radius**2 / mu
        
        # Cunningham slip correction (for small particles)
        # Mean free path ~ 68 nm at sea level
        mean_free_path = 68e-9  # meters
        knudsen = mean_free_path / radius  # Knudsen number
        if knudsen > 0.1:
            # Slip correction: C = 1 + 1.257*Kn + 0.4*Kn*exp(-1.1/Kn)
            C = 1.0 + 1.257*knudsen + 0.4*knudsen*np.exp(-1.1/knudsen)
            v_stokes *= C
        
        # Time to fall 1 km
        time_to_fall_1km = 1000.0 / v_stokes if v_stokes > 0 else np.inf
        
        # Distance traveled at 10 m/s wind during fall
        distance_traveled = 10.0 * time_to_fall_1km / 1000.0  # in km
        
        print(f"{size_um:>8.1f} μm   {v_stokes:>12.6f} m/s   {time_to_fall_1km:>15.1f} s ({time_to_fall_1km/3600:>5.2f} h)   {distance_traveled:>20.1f} km")
    
    print()
    
    # Calculate actual settling velocities for all particles
    print("=" * 80)
    print("SETTLING VELOCITY DISTRIBUTION (All Particles)")
    print("=" * 80)
    print()
    
    radii = diameters / 2.0
    v_settling = (2.0/9.0) * rho_particle * g * radii**2 / mu
    
    # Apply Cunningham correction
    mean_free_path = 68e-9
    knudsen = mean_free_path / radii
    C = np.ones_like(knudsen)
    small_particle_mask = knudsen > 0.1
    C[small_particle_mask] = 1.0 + 1.257*knudsen[small_particle_mask] + 0.4*knudsen[small_particle_mask]*np.exp(-1.1/knudsen[small_particle_mask])
    v_settling *= C
    
    print(f"Settling velocity statistics:")
    print(f"  Mean: {np.mean(v_settling):.6f} m/s")
    print(f"  Median: {np.median(v_settling):.6f} m/s")
    print(f"  Std: {np.std(v_settling):.6f} m/s")
    print(f"  Min: {np.min(v_settling):.6f} m/s")
    print(f"  Max: {np.max(v_settling):.6f} m/s")
    print()
    
    # Check if wind speed depends on particle size
    print("=" * 80)
    print("WIND SPEED vs PARTICLE SIZE")
    print("=" * 80)
    print()
    
    print("Question: Does wind speed depend on particle size?")
    print()
    print("Answer: NO - Wind speed does NOT depend on particle size.")
    print("  - Wind is an external force (atmospheric motion)")
    print("  - All particles at same location experience same wind")
    print("  - Particle size affects:")
    print("    * Settling velocity (larger = faster settling)")
    print("    * Deposition time (larger = deposits sooner)")
    print("    * Travel distance (larger = travels less before depositing)")
    print("    * Scavenging efficiency (size-dependent rain removal)")
    print()
    
    # Show how size affects travel distance
    print("=" * 80)
    print("EFFECT OF SIZE ON TRAVEL DISTANCE")
    print("=" * 80)
    print()
    
    # Assume 10 m/s horizontal wind
    wind_speed = 10.0  # m/s
    
    # Time to fall 5 km (typical cloud height)
    fall_height = 5000.0  # meters
    time_to_fall = fall_height / v_settling
    
    # Distance traveled during fall
    distance_traveled = wind_speed * time_to_fall / 1000.0  # km
    
    print(f"Assuming {wind_speed} m/s horizontal wind, particles falling from 5 km:")
    print()
    print(f"Travel distance statistics:")
    print(f"  Mean: {np.mean(distance_traveled):.2f} km")
    print(f"  Median: {np.median(distance_traveled):.2f} km")
    print(f"  Std: {np.std(distance_traveled):.2f} km")
    print(f"  Min: {np.min(distance_traveled):.2f} km")
    print(f"  Max: {np.max(distance_traveled):.2f} km")
    print()
    
    # Size vs distance correlation
    correlation = np.corrcoef(diameters_um, distance_traveled)[0, 1]
    print(f"Size-distance correlation: {correlation:.4f}")
    print("  (Negative = larger particles travel less, which is correct)")
    print()
    
    # Show size distribution across distance bins
    print("Size distribution by travel distance:")
    print("-" * 80)
    distance_bins = [0, 10, 50, 100, 500, 1000, np.inf]
    for i in range(len(distance_bins)-1):
        mask = (distance_traveled >= distance_bins[i]) & (distance_traveled < distance_bins[i+1])
        if np.any(mask):
            mean_size = np.mean(diameters_um[mask])
            median_size = np.median(diameters_um[mask])
            count = np.sum(mask)
            bin_end = '∞' if distance_bins[i+1] == np.inf else f"{distance_bins[i+1]:.0f}"
            print(f"  {distance_bins[i]:>4.0f}-{bin_end:>4s} km: "
                  f"{count:4d} particles, mean size: {mean_size:6.2f} μm, median: {median_size:6.2f} μm")
    
    print()
    print("=" * 80)
    print("CONCLUSION")
    print("=" * 80)
    print()
    print("✓ Particles have DIFFERENT sizes (log-normal distribution)")
    print("✓ Size affects SETTLING VELOCITY (larger = faster)")
    print("✓ Size affects TRAVEL DISTANCE (larger = shorter distance)")
    print("✗ Size does NOT affect WIND SPEED (all particles see same wind)")
    print()
    print("This means:")
    print("  - Different sizes create natural size sorting (larger particles deposit first)")
    print("  - But particles at same location still get same wind (plume spreading issue)")
    print("  - Size variation helps with vertical dispersion, not horizontal spreading")

if __name__ == "__main__":
    analyze_particle_sizes()

