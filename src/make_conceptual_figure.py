"""Figures for the self-contained scientific manuscript."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

import paths as C


LATENT = "#edf5ef"
DETECTED = "#fbf2e8"
WARNING = "#a93d40"


def box(ax, centre, text, color, width=2.3, height=1.5, fontsize=7.5):
    x, y = centre
    patch = FancyBboxPatch((x - width / 2, y - height / 2), width, height,
                           boxstyle="round,pad=0.05", facecolor=color,
                           edgecolor="#264653", linewidth=0.8)
    ax.add_patch(patch)
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, linespacing=1.15)


def arrow(ax, start, end, **options):
    style = dict(arrowstyle="-|>", mutation_scale=8, color="#52616b", linewidth=0.9,
                 shrinkA=0, shrinkB=0)
    style.update(options)
    ax.add_patch(FancyArrowPatch(start, end, **style))


def conceptual_figure():
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 2.55))
    for ax in axes:
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 9)
        ax.axis("off")

    ax = axes[0]
    ax.set_title("A. Endpoint error attenuates dependence", fontsize=8,
                 fontweight="bold", color="#143642", pad=4)
    box(ax, (2.3, 7.3), "Latent\nconcept $X$", LATENT)
    box(ax, (7.7, 7.3), "Latent\nconcept $Y$", LATENT)
    box(ax, (2.3, 3.0), "Detected\nlabel $X^*$", DETECTED)
    box(ax, (7.7, 3.0), "Detected\nlabel $Y^*$", DETECTED)
    arrow(ax, (3.5, 7.3), (6.5, 7.3))
    arrow(ax, (2.3, 6.5), (2.3, 3.8))
    arrow(ax, (7.7, 6.5), (7.7, 3.8))
    ax.plot([3.5, 6.5], [3.0, 3.0], linestyle=":", color=WARNING, linewidth=1.1)
    ax.text(5.0, 3.45, "weaker", ha="center", va="bottom", fontsize=6.5, color=WARNING)
    ax.text(5.0, 0.6, "The observed $X^*$–$Y^*$ association\nmay become undetectable",
            ha="center", va="center", fontsize=7, color="#8b3a2b")

    ax = axes[1]
    ax.set_title("B. Conditioner error breaks separation", fontsize=8,
                 fontweight="bold", color="#143642", pad=4)
    box(ax, (1.4, 7.3), "Latent\n$X$", LATENT, width=2.0)
    box(ax, (5.0, 7.3), "Latent\n$Z$", LATENT, width=2.0)
    box(ax, (8.6, 7.3), "Latent\n$Y$", LATENT, width=2.0)
    box(ax, (5.0, 3.0), "Detected\nlabel $Z^*$", DETECTED, width=2.3)
    arrow(ax, (2.45, 7.3), (3.95, 7.3))
    arrow(ax, (6.05, 7.3), (7.55, 7.3))
    arrow(ax, (5.0, 6.5), (5.0, 3.8))
    arrow(ax, (1.4, 6.5), (8.6, 6.5), arrowstyle="-", linestyle="--", color=WARNING,
          linewidth=1.0, connectionstyle="arc3,rad=0.45")
    ax.text(5.0, 0.6, "Given $Z^*$, a residual $X$–$Y$\nassociation can appear",
            ha="center", va="center", fontsize=7, color="#8b3a2b")

    fig.tight_layout(pad=0.3, w_pad=1.0)
    fig.savefig(os.path.join(C.FIGURES, "fig_imrad_measurement_regimes.png"), dpi=400)
    plt.close(fig)


if __name__ == "__main__":
    conceptual_figure()
    print("wrote conceptual measurement-regime figure")
