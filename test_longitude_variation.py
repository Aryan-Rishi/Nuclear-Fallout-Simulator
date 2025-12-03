#!/usr/bin/env python3
"""Test if wind varies with longitude after wrap-around fix."""
from src.wind import WindModel
import numpy as np

wind_model = WindModel(mode='realtime', origin_lat=51.5074, origin_lon=-0.1278, use_real_data=True)

# Test wind at different longitudes
origin_lat = 51.5074
test_alt = 10000.0
time_0h = 0.0

locations = [
    ('Origin', origin_lat, -0.1278),
    ('100 km East', origin_lat, -0.1278 + 100/111.0),
    ('100 km West', origin_lat, -0.1278 - 100/111.0),
    ('200 km East', origin_lat, -0.1278 + 200/111.0),
    ('500 km East', origin_lat, -0.1278 + 500/111.0),
]

print('Wind at different longitudes (same latitude, altitude=10km):')
print('Location             Lon         U (m/s)      V (m/s)      U diff')
print('-' * 70)

base_u = None
u_values = []
for name, lat, lon in locations:
    u, v, w = wind_model.get_wind_at(
        np.array([lat]), np.array([lon]), np.array([test_alt]), time_0h
    )
    u_val = u[0]
    v_val = v[0]
    u_values.append(u_val)
    u_diff = u_val - base_u if base_u is not None else 0.0
    if base_u is None:
        base_u = u_val
    print(f'{name:<20} {lon:<12.4f} {u_val:<12.2f} {v_val:<12.2f} {u_diff:<12.2f}')

print('-' * 70)
u_unique = len(np.unique(np.round(u_values, 1)))
print(f'\nUnique U values: {u_unique}/{len(locations)}')
if u_unique > 1:
    print('✓ Wind varies with longitude - interpolation is working!')
else:
    print('⚠ Wind does NOT vary with longitude - interpolation issue!')

