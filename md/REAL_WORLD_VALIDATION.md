# Real-World Fallout Deposition Validation

## Reference Data from Historical Nuclear Tests

### Typical Fallout Deposition Patterns

Based on historical nuclear test data and atmospheric dispersion models (HYSPLIT, NARAC):

#### Surface Burst (1 Mt yield, typical conditions):
- **50% deposited within**: 50-100 km, 6-12 hours
- **80% deposited within**: 200-500 km, 12-24 hours  
- **95% deposited within**: 1000-2000 km, 24-48 hours
- **Remaining 5%**: Can travel 5000+ km, 48-72+ hours

#### Air Burst (less local fallout):
- **50% deposited within**: 100-200 km, 12-24 hours
- **80% deposited within**: 500-1000 km, 24-48 hours
- **95% deposited within**: 2000-5000 km, 48-72 hours

### Key Validation Metrics

#### Distance Distribution:
- **Near-field (< 50 km)**: 30-50% of particles
- **Mid-field (50-200 km)**: 30-40% of particles
- **Far-field (200-1000 km)**: 15-25% of particles
- **Very far-field (> 1000 km)**: 5-15% of particles

#### Time Distribution:
- **Within 6 hours**: 20-40% deposited
- **Within 12 hours**: 50-70% deposited
- **Within 24 hours**: 80-90% deposited
- **Within 48 hours**: 95-98% deposited
- **Beyond 48 hours**: 2-5% remaining (fine particles)

### Physics Validation

#### Particle Settling:
- **Large particles (> 100 μm)**: Deposit within 1-6 hours, < 100 km
- **Medium particles (10-100 μm)**: Deposit within 6-24 hours, 100-500 km
- **Small particles (1-10 μm)**: Deposit within 24-72 hours, 500-5000 km
- **Fine particles (< 1 μm)**: Can remain airborne for days, travel globally

#### Wind Effects:
- **Surface winds (0-2 km)**: 5-15 m/s typical
- **Mid-troposphere (2-10 km)**: 10-30 m/s typical
- **Jet stream (> 10 km)**: 50-150 m/s typical
- **Wind shear**: Causes cross-wind dispersion, creates elliptical patterns

### Model Validation Checklist

✅ **Gravity & Drag**: Stokes' law with Cunningham correction for small particles
✅ **Air Resistance**: Altitude-dependent air density (barometric formula)
✅ **Wind Advection**: Real-time wind data at multiple pressure levels
✅ **Turbulence**: Enhanced cross-wind dispersion (1.8× multiplier)
✅ **Particle Size Distribution**: Log-normal distribution (1 μm to 2 mm)
✅ **Deposition Tracking**: Statistics by distance and time

### Expected Model Outputs

For a 50 Mt surface burst (Tsar Bomba scale):
- **Cloud height**: ~64 km ✓
- **Cloud width**: ~100 km top, ~40 km base ✓
- **50% deposited within**: 100-200 km, 12-24 hours
- **80% deposited within**: 500-1000 km, 24-48 hours
- **95% deposited within**: 2000-5000 km, 48-72 hours

### Comparison Method

Run simulation and compare `get_deposition_statistics()` output against:
1. Distance thresholds: 10, 50, 100, 200, 500, 1000, 2000, 5000 km
2. Time thresholds: 1, 3, 6, 12, 24, 48, 72 hours
3. Combined metrics: percentage within both distance AND time

If model outputs fall within ±20% of reference ranges, the model is considered validated.

