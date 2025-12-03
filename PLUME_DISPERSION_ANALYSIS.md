# Nuclear Fallout Plume Dispersion Analysis

## Current Issues

### 1. **Straight-Line Deposition Pattern**
The current simulation produces a narrow, straight-line deposition pattern, which is unrealistic. Real nuclear fallout patterns show:
- **Near-field**: Elliptical deposition pattern elongated in wind direction
- **Far-field**: Wide, fan-shaped plume that spreads and disperses

### 2. **Root Causes**

#### A. Insufficient Turbulence
- Current horizontal turbulence: 0.8 m/s (troposphere)
- Real atmospheric turbulence: 2-10 m/s typical, can exceed 20 m/s in storms
- **Impact**: Particles don't spread enough perpendicular to wind direction

#### B. Uniform Wind Field
- All particles at same altitude experience identical wind
- No spatial variation (mesoscale patterns)
- No temporal variation (wind changes over hours)
- **Impact**: Particles follow same trajectory = straight line

#### C. Weak Cross-Wind Dispersion
- Turbulence is isotropic (same in all directions)
- Need stronger dispersion perpendicular to mean wind
- **Impact**: No elliptical spread near origin

#### D. Insufficient Wind Shear Effects
- Wind direction changes with altitude (Ekman spiral)
- But particles deposit before experiencing much shear
- **Impact**: Limited cross-wind spread from altitude differences

## Real-World Fallout Patterns

### Near-Field (< 100 km)
- **Shape**: Elliptical, elongated downwind
- **Aspect Ratio**: ~3:1 to 10:1 (length:width)
- **Mechanism**: 
  - Initial cloud expansion (radial)
  - Wind advection (downwind)
  - Turbulent diffusion (cross-wind)
  - Particle size sorting (larger particles deposit first)

### Mid-Field (100-1000 km)
- **Shape**: Fan-shaped, widening plume
- **Mechanism**:
  - Wind shear (different altitudes = different directions)
  - Increased turbulence with distance
  - Particle size distribution (small particles travel far)

### Far-Field (> 1000 km)
- **Shape**: Wide, diffuse plume
- **Mechanism**:
  - Multiple wind layers experienced
  - Long transport time = more dispersion
  - Fine particles only

## Proposed Solutions

### 1. **Enhanced Turbulence Model**
- Increase horizontal turbulence: 2-5 m/s (troposphere)
- Make turbulence scale with wind speed: σ ∝ U^0.5
- Add altitude-dependent turbulence: stronger near surface
- Add cross-wind enhancement: stronger perpendicular to wind

### 2. **Spatial Wind Variation**
- Add mesoscale wind patterns (10-100 km scale)
- Random wind variations: ±20% speed, ±15° direction
- Correlated in space (smooth variation, not random per particle)

### 3. **Time-Dependent Wind**
- Wind direction/speed changes over time
- Simulate weather system movement
- Adds natural plume spreading

### 4. **Enhanced Cross-Wind Dispersion**
- Separate along-wind and cross-wind turbulence
- Cross-wind: 1.5-2x stronger than along-wind
- Creates elliptical pattern near origin

### 5. **Particle Size Effects**
- Larger particles deposit quickly (near origin)
- Smaller particles travel far (wide spread)
- Already implemented, but need stronger dispersion

### 6. **Plume Spread Model**
- Explicit plume width calculation
- Width increases with travel time/distance
- σ_width ∝ sqrt(time) or sqrt(distance)

## Implementation Priority

1. **High Priority** (Immediate Impact):
   - Increase turbulence magnitudes (2-5x)
   - Add cross-wind enhancement (1.5-2x)
   - Add spatial wind variation

2. **Medium Priority** (Better Realism):
   - Wind speed-dependent turbulence
   - Time-dependent wind patterns
   - Enhanced wind shear effects

3. **Low Priority** (Fine-tuning):
   - Explicit plume width model
   - Advanced mesoscale patterns
   - Real-time weather data integration

