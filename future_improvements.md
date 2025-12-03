# Future Improvements

This document outlines potential enhancements for the nuclear fallout simulation project.

## 1. Physics Enhancements
*   **Rain Drag**: Re-enable and tune the logic where falling raindrops physically push particles downwards (`w_total -= rain_mmph * factor`), even if they are not "scavenged".
*   **Particle Size Distribution**: Instead of a generic `1e-4` scavenging coefficient, calculate unique coefficients for each particle based on its diameter (smaller particles are harder to scavenge).
*   **Wind Model**: Implement a realistic wind field (e.g., reading from GFS/ECMWF data) instead of the placeholder zero-wind model.

## 2. Visualization
*   **Heatmaps**: Generate density heatmaps (contour plots) for ground deposition instead of just scatter plots.
*   **Interactive 3D**: Export 3D trajectories to a format like `.json` or `.gltf` for interactive web-based visualization (e.g., using Three.js or Plotly).

## 3. Simulation Logic
*   **Terrain**: Add digital elevation models (DEM) to simulate particles hitting mountains or hills.
*   **Multi-Burst**: Allow simulating multiple explosions at different times and locations.




