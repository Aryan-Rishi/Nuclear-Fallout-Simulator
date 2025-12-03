#!/usr/bin/env python3
"""
Explanation of Wind Vector Components (u, v)

This script demonstrates what u and v components mean in wind vectors.
"""
import numpy as np
import matplotlib.pyplot as plt

def explain_wind_components():
    """
    Explain u and v wind components with examples.
    """
    print("="*70)
    print("WIND VECTOR COMPONENTS EXPLANATION")
    print("="*70)
    print("\nWind vectors are represented by two components: u and v")
    print("These are Cartesian components in the horizontal plane.\n")
    
    print("="*70)
    print("COMPONENT DEFINITIONS")
    print("="*70)
    print("\n1. U COMPONENT (Eastward Wind)")
    print("   - Positive u = Wind blowing TOWARD the EAST (eastward wind)")
    print("   - Negative u = Wind blowing TOWARD the WEST (westward wind)")
    print("   - Units: m/s")
    print("   - Example: u = 10 m/s means wind is moving eastward at 10 m/s")
    print("   - Example: u = -5 m/s means wind is moving westward at 5 m/s")
    
    print("\n2. V COMPONENT (Northward Wind)")
    print("   - Positive v = Wind blowing TOWARD the NORTH (northward wind)")
    print("   - Negative v = Wind blowing TOWARD the SOUTH (southward wind)")
    print("   - Units: m/s")
    print("   - Example: v = 8 m/s means wind is moving northward at 8 m/s")
    print("   - Example: v = -12 m/s means wind is moving southward at 12 m/s")
    
    print("\n" + "="*70)
    print("METEOROLOGICAL CONVENTION")
    print("="*70)
    print("\nImportant: Wind direction is where wind COMES FROM (not where it goes)")
    print("This is the standard meteorological convention.\n")
    
    print("Example: 'Westerly wind' means wind COMING FROM the west")
    print("  - This wind moves particles EASTWARD")
    print("  - So u would be POSITIVE (eastward movement)")
    print("  - And v would be approximately ZERO (no north/south component)")
    
    print("\n" + "="*70)
    print("CONVERTING (u, v) TO SPEED AND DIRECTION")
    print("="*70)
    
    # Example wind vectors
    examples = [
        ("Westerly wind (from west)", -10.0, 0.0),
        ("Easterly wind (from east)", 10.0, 0.0),
        ("Northerly wind (from north)", 0.0, -10.0),
        ("Southerly wind (from south)", 0.0, 10.0),
        ("Southwesterly wind (from SW)", 7.07, 7.07),
        ("Northeasterly wind (from NE)", -7.07, -7.07),
        ("Northwesterly wind (from NW)", 7.07, -7.07),
        ("Southeasterly wind (from SE)", -7.07, 7.07),
    ]
    
    print("\nExamples of wind vectors:\n")
    print(f"{'Description':<30} {'u (m/s)':<12} {'v (m/s)':<12} {'Speed (m/s)':<15} {'Direction':<15}")
    print("-" * 85)
    
    for desc, u, v in examples:
        speed = np.sqrt(u**2 + v**2)
        # Wind direction (where wind comes FROM) in degrees
        # Meteorological convention: atan2(-u, -v) gives direction wind comes FROM
        direction_rad = np.arctan2(-u, -v)
        direction_deg = np.degrees(direction_rad)
        if direction_deg < 0:
            direction_deg += 360
        
        # Convert to compass direction
        if direction_deg < 22.5 or direction_deg >= 337.5:
            dir_name = "N"
        elif direction_deg < 67.5:
            dir_name = "NE"
        elif direction_deg < 112.5:
            dir_name = "E"
        elif direction_deg < 157.5:
            dir_name = "SE"
        elif direction_deg < 202.5:
            dir_name = "S"
        elif direction_deg < 247.5:
            dir_name = "SW"
        elif direction_deg < 292.5:
            dir_name = "W"
        else:
            dir_name = "NW"
        
        print(f"{desc:<30} {u:<12.2f} {v:<12.2f} {speed:<15.2f} {dir_name} ({direction_deg:.0f}°)")
    
    print("\n" + "="*70)
    print("FORMULAS")
    print("="*70)
    print("\nFrom (u, v) components:")
    print("  Wind Speed = √(u² + v²)")
    print("  Wind Direction = atan2(-u, -v)  [in radians]")
    print("  Wind Direction = atan2(-u, -v) * 180/π  [in degrees]")
    print("\nFrom speed and direction:")
    print("  u = -speed * sin(direction)")
    print("  v = -speed * cos(direction)")
    print("\nNote: The negative signs account for meteorological convention")
    print("      (direction is where wind COMES FROM, not where it goes)")
    
    print("\n" + "="*70)
    print("VISUAL EXAMPLE")
    print("="*70)
    print("\nConsider a particle at location (lat, lon):")
    print("  - If u = 10 m/s, v = 0 m/s:")
    print("    → Wind is blowing FROM the WEST (westerly)")
    print("    → Particle moves EASTWARD")
    print("    → After 1 hour: particle is ~36 km EAST of starting point")
    print("\n  - If u = 0 m/s, v = 10 m/s:")
    print("    → Wind is blowing FROM the SOUTH (southerly)")
    print("    → Particle moves NORTHWARD")
    print("    → After 1 hour: particle is ~36 km NORTH of starting point")
    print("\n  - If u = 7.07 m/s, v = 7.07 m/s:")
    print("    → Wind is blowing FROM the SOUTHWEST (southwesterly)")
    print("    → Particle moves NORTHEASTWARD")
    print("    → Speed = √(7.07² + 7.07²) = 10 m/s")
    print("    → Direction = 45° (Northeast)")
    
    print("\n" + "="*70)
    print("IN YOUR SIMULATION")
    print("="*70)
    print("\nWhen GFS data returns (u, v) for a particle:")
    print("  1. u and v are interpolated from GFS grid at particle's exact lat/lon/alt")
    print("  2. Each particle gets its own (u, v) based on its location")
    print("  3. Particle velocity is updated: vx += u, vy += v")
    print("  4. Particle moves according to these wind components")
    print("\nThis means:")
    print("  - Particles at different locations get different wind vectors")
    print("  - Wind direction and speed vary spatially (as in real atmosphere)")
    print("  - Particles naturally disperse based on local wind conditions")
    
    print("\n" + "="*70)
    print("EXAMPLE FROM YOUR GFS DATA")
    print("="*70)
    print("\nFrom the verification script, we saw:")
    print("  Point 1 (51.5074°N, -0.1278°W, 5km):")
    print("    u = 18.09 m/s, v = 1.08 m/s")
    print("    Speed = √(18.09² + 1.08²) = 18.12 m/s")
    print("    Direction = atan2(-18.09, -1.08) = 263° (Westerly, slightly south)")
    print("    → Wind is coming FROM the west-southwest")
    print("    → Particle moves east-northeast")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    explain_wind_components()

