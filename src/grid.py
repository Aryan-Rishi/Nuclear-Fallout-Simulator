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

    def plot_airborne_over_time(self, time_history, airborne_history):
        """
        Plots the number of airborne particles over time.
        
        Args:
            time_history: List of time values (seconds)
            airborne_history: List of airborne particle counts
        """
        plt.figure(figsize=(10, 6))
        plt.plot(time_history, airborne_history, linewidth=2, color='blue')
        plt.fill_between(time_history, airborne_history, alpha=0.3, color='blue')
        
        plt.title("Airborne Particles Over Time", fontsize=14, fontweight='bold')
        plt.xlabel("Time (seconds)", fontsize=12)
        plt.ylabel("Number of Airborne Particles", fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        
        plt.savefig("airborne_over_time.png", dpi=150)
        print("Airborne time plot saved to airborne_over_time.png")
        plt.close()

    def plot_particle_positions(self, particle_manager, origin_lat, origin_lon):
        """
        Plots the spatial distribution of all particles (airborne and deposited).
        
        Args:
            particle_manager: ParticleManager instance
            origin_lat: Original explosion latitude
            origin_lon: Original explosion longitude
        """
        lats = particle_manager.lats
        lons = particle_manager.lons
        active = particle_manager.active
        
        plt.figure(figsize=(12, 10))
        
        # Plot deposited particles
        deposited_mask = ~active
        if np.sum(deposited_mask) > 0:
            plt.scatter(
                lons[deposited_mask],
                lats[deposited_mask],
                c="red",
                s=5,
                alpha=0.6,
                label=f"Deposited ({np.sum(deposited_mask)})",
                edgecolors='darkred',
                linewidths=0.5
            )
        
        # Plot airborne particles
        if np.sum(active) > 0:
            plt.scatter(
                lons[active],
                lats[active],
                c="blue",
                s=5,
                alpha=0.6,
                label=f"Airborne ({np.sum(active)})",
                edgecolors='darkblue',
                linewidths=0.5
            )
        
        # Mark explosion origin
        plt.scatter(
            origin_lon,
            origin_lat,
            c="yellow",
            s=200,
            marker="*",
            edgecolors="black",
            linewidths=2,
            label="Explosion Origin",
            zorder=10
        )
        
        plt.title("Particle Positions (Relative to Explosion)", fontsize=14, fontweight='bold')
        plt.xlabel("Longitude", fontsize=12)
        plt.ylabel("Latitude", fontsize=12)
        plt.legend(loc='best', fontsize=10)
        plt.grid(True, alpha=0.3)
        plt.axis('equal')
        plt.tight_layout()
        
        plt.savefig("particle_positions.png", dpi=150)
        print("Particle positions plot saved to particle_positions.png")
        plt.close()
