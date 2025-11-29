# Task: Add Wind Grid and UK Map Plotting

## Phase 1: Wind Model Implementation
- [/] **Design Wind Model Architecture** <!-- id: 0 -->
    - [x] Explore existing `src/wind.py`.
    - [ ] Plan `WindGrid` class structure.
- [ ] **Implement Wind Grid Class** <!-- id: 1 -->
    - [ ] Create `WindGrid` class in `src/wind.py`.
    - [ ] Implement `__init__` to accept grid data (lat, lon, alt, time, u, v, w).
    - [ ] Implement `update(current_time)` to handle time evolution (or interpolation between time steps).
    - [ ] Implement `get_wind_at(lats, lons, alts)` using `scipy.interpolate.RegularGridInterpolator`.
- [ ] **Generate Synthetic Wind Data** <!-- id: 2 -->
    - [ ] Create a helper function to generate realistic mock wind data for the UK region (varying with height and time).
    - [ ] Ensure dimensions match the simulation scale.

## Phase 2: Simulation Integration
- [ ] **Update Simulation Loop** <!-- id: 3 -->
    - [ ] Modify `FalloutSimulation` in `src/simulation.py` to initialize the `WindGrid`.
    - [ ] Update `run` loop to call `wind.update(time)` at each step.

## Phase 3: Visualization
- [ ] **Implement Map Plotting** <!-- id: 4 -->
    - [ ] Update `GridMapper` in `src/grid.py`.
    - [ ] Add `plot_trajectories_on_map` method.
    - [ ] Implement basic UK map visualization (lat/lon bounds, grid lines, maybe simple coastline approximation if possible or just clear labeling).
    - [ ] Overlay particle trajectories.

## Phase 4: Verification
- [ ] **Test and Verify** <!-- id: 5 -->
    - [ ] Run `main.py` with the new wind model.
    - [ ] Check if particles move according to the wind field.
    - [ ] Verify the output plots.