"""Figures for the self-contained scientific manuscript."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

import paths as C


def box(ax, xy, width, height, text, color, fontsize=9):
    patch = FancyBboxPatch(xy, width, height, boxstyle="round,pad=0.02",
                           facecolor=color, edgecolor="#264653", linewidth=1)
    ax.add_patch(patch)
    ax.text(xy[0] + width / 2, xy[1] + height / 2, text,
            ha="center", va="center", fontsize=fontsize, wrap=True)


def arrow(ax, start, end):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=12,
                                color="#52616b", linewidth=1.1))


def conceptual_figure():
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    ax = axes[0]
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    box(ax, (0.4, 6.4), 2.1, 1.4, "Latent concept\nX", "#edf5ef")
    box(ax, (3.9, 6.4), 2.1, 1.4, "Latent concept\nY", "#edf5ef")
    arrow(ax, (2.5, 7.1), (3.9, 7.1))
    box(ax, (0.4, 2.0), 2.1, 1.4, "Detected label\nX*", "#fbf2e8")
    box(ax, (3.9, 2.0), 2.1, 1.4, "Detected label\nY*", "#fbf2e8")
    arrow(ax, (1.45, 6.4), (1.45, 3.4)); arrow(ax, (4.95, 6.4), (4.95, 3.4))
    ax.text(3.2, 8.5, "Endpoint error attenuates dependence", ha="center",
            fontsize=10, fontweight="bold", color="#143642")
    ax.text(3.2, .8, "The observed relation can disappear", ha="center",
            fontsize=9, color="#8b3a2b")

    ax = axes[1]
    ax.set_xlim(0, 12); ax.set_ylim(0, 10); ax.axis("off")
    box(ax, (.2, 6.4), 2.0, 1.4, "Latent\nX", "#edf5ef")
    box(ax, (4.0, 6.4), 2.0, 1.4, "Latent\nZ", "#edf5ef")
    box(ax, (7.8, 6.4), 2.0, 1.4, "Latent\nY", "#edf5ef")
    arrow(ax, (2.2, 7.1), (4.0, 7.1)); arrow(ax, (6.0, 7.1), (7.8, 7.1))
    box(ax, (4.0, 2.0), 2.0, 1.4, "Detected\nZ*", "#fbf2e8")
    arrow(ax, (5.0, 6.4), (5.0, 3.4))
    ax.plot([1.2, 8.8], [4.5, 4.5], linestyle="--", color="#a93d40", linewidth=1.5)
    ax.text(5.0, 8.5, "Conditioner error breaks separation", ha="center",
            fontsize=10, fontweight="bold", color="#143642")
    ax.text(5.0, .8, "A residual X-Y association can appear", ha="center",
            fontsize=9, color="#8b3a2b")
    fig.tight_layout()
    fig.savefig(os.path.join(C.FIGURES, "fig_imrad_measurement_regimes.png"), dpi=220)
    plt.close(fig)


if __name__ == "__main__":
    conceptual_figure()
    print("wrote conceptual measurement-regime figure")
