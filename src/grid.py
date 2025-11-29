import numpy as np
import matplotlib.pyplot as plt


class GridMapper:
    """
    Handles the Eulerian aggregation and visualization.
    """

    def __init__(self):
        pass

    def plot_deposition(self, particle_manager):
        """
        Plots a scatter map of deposited particles.
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active

        # Plot only deposited particles (inactive)
        deposited_mask = ~active

        if np.sum(deposited_mask) == 0:
            print("No deposition to plot yet.")
            return

        plt.figure(figsize=(10, 8))
        plt.scatter(
            lons[deposited_mask],
            lats[deposited_mask],
            c="red",
            s=1,
            alpha=0.5,
            label="Fallout",
        )

        # Plot active particles lightly
        plt.scatter(
            lons[active], lats[active], c="blue", s=1, alpha=0.1, label="Airborne"
        )

        plt.title("Nuclear Fallout Deposition Map")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend()
        plt.grid(True)

        # Save to file instead of showing (better for headless environments)
        plt.savefig("fallout_map.png")
        print("Map saved to fallout_map.png")
