import numpy as np
from src.wind import WindModel

def test_wind_interpolation():
    print("=== WIND INTERPOLATION CHECK ===")
    
    # 1. Initialize Wind Model (fetches 2x2 grid)
    wm = WindModel()
    
    if wm.grid_u is None:
        print("[ERROR] Wind data failed to load.")
        return

    # 2. Test Spatial Variation (Same Alt, Same Time, Diff Loc)
    print("\n--- Spatial Variation Check (t=0, z=5000m) ---")
    lats = np.array([51.5, 52.5]) # Origin vs Mid-Grid
    lons = np.array([-0.12, 0.88]) # Origin vs Mid-Grid
    alts = np.array([5000.0, 5000.0])
    
    u, v, w = wm.get_wind_at(lats, lons, alts, 0)
    
    print(f"P0 (Origin): u={u[0]:.2f}, v={v[0]:.2f}")
    print(f"P1 (Offset): u={u[1]:.2f}, v={v[1]:.2f}")
    
    if abs(u[0] - u[1]) > 0.1 or abs(v[0] - v[1]) > 0.1:
        print("[OK] Spatial variation detected.")
    else:
        print("[WARNING] Wind is identical spatially (could be uniform weather).")

    # 3. Test Temporal Variation (Same Loc, Same Alt, Diff Time)
    print("\n--- Temporal Variation Check (Loc=Origin, z=5000m) ---")
    t0 = 0
    t1 = 3600 * 6 # 6 hours later
    
    u0, v0, w0 = wm.get_wind_at(lats[:1], lons[:1], alts[:1], t0)
    u1, v1, w1 = wm.get_wind_at(lats[:1], lons[:1], alts[:1], t1)
    
    print(f"T=0h: u={u0[0]:.2f}, v={v0[0]:.2f}")
    print(f"T=6h: u={u1[0]:.2f}, v={v1[0]:.2f}")
    
    if abs(u0[0] - u1[0]) > 0.1 or abs(v0[0] - v1[0]) > 0.1:
        print("[OK] Temporal variation detected.")
    else:
        print("[WARNING] Wind is identical temporally.")

    # 4. Test Vertical Variation (Same Loc, Same Time, Diff Alt)
    print("\n--- Vertical Variation Check (Loc=Origin, t=0) ---")
    alts_v = np.array([100.0, 10000.0])
    u_v, v_v, w_v = wm.get_wind_at(np.array([51.5, 51.5]), np.array([-0.12, -0.12]), alts_v, 0)
    
    print(f"Z=100m:   u={u_v[0]:.2f}, v={v_v[0]:.2f}")
    print(f"Z=10000m: u={u_v[1]:.2f}, v={v_v[1]:.2f}")
    
    if abs(u_v[0] - u_v[1]) > 1.0:
        print("[OK] Vertical shear detected.")
    else:
        print("[WARNING] No vertical shear.")

if __name__ == "__main__":
    test_wind_interpolation()
