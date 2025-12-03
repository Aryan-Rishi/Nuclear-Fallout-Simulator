"""
Test to verify turbulence rotation from along/cross-wind to u/v components is correct.
"""

import numpy as np

def test_turbulence_rotation():
    """Test the rotation math for turbulence components."""
    
    print("=" * 80)
    print("TURBULENCE ROTATION VERIFICATION")
    print("=" * 80)
    print()
    
    # Test cases: different wind directions
    test_cases = [
        ("North (0°)", 0.0, 0.0, -1.0),  # Wind from north (blowing south)
        ("East (90°)", 1.0, 0.0, 0.0),   # Wind from east (blowing west)
        ("South (180°)", 0.0, 1.0, 0.0), # Wind from south (blowing north)
        ("West (270°)", -1.0, 0.0, 0.0), # Wind from west (blowing east)
        ("Northeast (45°)", 0.707, -0.707, 0.0),  # Wind from NE
    ]
    
    for name, u_wind, v_wind, expected_dir in test_cases:
        print(f"Test: {name}")
        print(f"  Wind vector: u={u_wind:.3f}, v={v_wind:.3f}")
        
        # Calculate wind direction (meteorological convention: where wind comes FROM)
        wind_speed = np.sqrt(u_wind**2 + v_wind**2)
        if wind_speed > 0.1:
            wind_dir = np.arctan2(-u_wind, -v_wind)  # Angle in radians
            wind_dir_deg = np.degrees(wind_dir)
        else:
            wind_dir = 0.0
            wind_dir_deg = 0.0
        
        print(f"  Wind direction: {wind_dir_deg:.1f}° (from)")
        print(f"  Wind speed: {wind_speed:.3f} m/s")
        
        # Test turbulence components
        turbulence_along = 5.0  # m/s (along-wind)
        turbulence_cross = 10.0   # m/s (cross-wind)
        
        # Current implementation rotation
        turbulence_u = (turbulence_along * np.sin(wind_dir) + 
                        turbulence_cross * np.cos(wind_dir))
        turbulence_v = (turbulence_along * np.cos(wind_dir) - 
                       turbulence_cross * np.sin(wind_dir))
        
        print(f"  Turbulence along-wind: {turbulence_along:.2f} m/s")
        print(f"  Turbulence cross-wind: {turbulence_cross:.2f} m/s")
        print(f"  Rotated to u: {turbulence_u:.2f} m/s")
        print(f"  Rotated to v: {turbulence_v:.2f} m/s")
        
        # Verify: along-wind should be parallel to wind direction
        # Cross-wind should be perpendicular
        wind_unit_u = u_wind / wind_speed if wind_speed > 0.1 else 0.0
        wind_unit_v = v_wind / wind_speed if wind_speed > 0.1 else 0.0
        
        # Project turbulence onto wind direction
        along_projection = (turbulence_u * wind_unit_u + turbulence_v * wind_unit_v)
        cross_magnitude = np.sqrt(turbulence_u**2 + turbulence_v**2 - along_projection**2)
        
        print(f"  Along-wind projection: {along_projection:.2f} m/s (should be ~{turbulence_along:.2f})")
        print(f"  Cross-wind magnitude: {cross_magnitude:.2f} m/s (should be ~{turbulence_cross:.2f})")
        print()
    
    print("=" * 80)
    print("ISSUE CHECK: Vertical Turbulence Scaling")
    print("=" * 80)
    print()
    print("Current implementation:")
    print("  - Horizontal turbulence: scales with wind speed")
    print("    σ_along = base + TURBULENCE_WIND_SCALING * wind_speed")
    print("  - Vertical turbulence: does NOT scale with wind speed")
    print("    σ_v = base * 0.4 (troposphere) or base * 0.3 (stratosphere)")
    print()
    print("Question: Should vertical turbulence also scale with wind speed?")
    print("  - Real-world: Stronger winds create more vertical mixing")
    print("  - Current: Vertical turbulence is constant regardless of wind")
    print("  - Impact: May underestimate vertical mixing in strong winds")
    print()
    print("Recommendation: Consider scaling vertical turbulence with wind speed")
    print("  similar to horizontal turbulence, but with a smaller scaling factor.")
    print()

if __name__ == "__main__":
    test_turbulence_rotation()

