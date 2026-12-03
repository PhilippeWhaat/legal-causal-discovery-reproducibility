"""Figures for power, graph recovery, successful calibration, and real graphs."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

import paths as C


COLORS = {
    "oracle": "#2f4858",
    "observed": "#a93d40",
    "scalar": "#d08b3e",
    "covariance": "#17705b",
}


CHANNEL_TICKS = ["Se 0.95\nSp 0.95", "Se 0.90\nSp 0.90", "Se 0.80\nSp 0.95",
                 "Se 0.667\nSp 0.888"]
plt.rcParams.update({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
                     "xtick.labelsize": 6.5, "ytick.labelsize": 6.5,
                     "axes.spines.top": False, "axes.spines.right": False})


def operating_region():
    power = json.load(open(os.path.join(C.RESULTS, "step34_power_validation.json")))
    recovery = json.load(open(os.path.join(C.RESULTS, "step35_graph_recovery.json")))
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.6))

    ax = axes[0]
    labels = {
        "high symmetric": "Se 0.95, Sp 0.95",
        "moderate symmetric": "Se 0.90, Sp 0.90",
        "asymmetric": "Se 0.80, Sp 0.95",
        "legal calibration": "Se 0.667, Sp 0.888",
    }
    for index, channel in enumerate(labels):
        rows = sorted([row for row in power["rows"]
                       if row["channel_name"] == channel and row["effect"] == "moderate"],
                      key=lambda row: row["sample_size"])
        ax.plot([row["sample_size"] for row in rows],
                [row["covariance"] for row in rows], marker="o", markersize=3,
                linewidth=1.2, label=labels[channel])
    ax.set_xscale("log")
    ax.minorticks_off()
    ax.set_xticks([250, 500, 1000, 2500])
    ax.set_xticklabels(["250", "500", "1,000", "2,500"])
    ax.set_ylim(-.03, 1.04)
    ax.set_xlabel("Sample size")
    ax.set_ylabel("Power")
    ax.set_title("A. Power, moderate dependence")
    ax.legend(frameon=False, fontsize=6, loc="lower right", handlelength=1.5)

    selected = [row for row in recovery["rows"] if row["sample_size"] == 2500]
    channels = ["high", "moderate", "asymmetric", "legal calibration"]
    methods = ["oracle", "observed", "scalar", "covariance"]
    method_labels = ["Oracle latent", "Observed labels", "Scalar correction", "Covariance-aware"]
    x = np.arange(len(channels))
    width = .19
    ax = axes[1]
    for offset, (method, label) in enumerate(zip(methods, method_labels)):
        values = [next(row["exact_recovery"] for row in selected
                       if row["channel_name"] == channel and row["method"] == method)
                  for channel in channels]
        ax.bar(x + (offset - 1.5) * width, values, width, label=label,
               color=COLORS[method])
    ax.set_xticks(x)
    ax.set_xticklabels(CHANNEL_TICKS)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Exact recovery rate")
    ax.set_title("B. Exact recovery, n = 2,500")
    method_handles, method_legend = ax.get_legend_handles_labels()

    ax = axes[2]
    for method, label in zip(methods, method_labels):
        values = [next(row["f1"] for row in selected
                       if row["channel_name"] == channel and row["method"] == method)
                  for channel in channels]
        ax.plot(x, values, marker="o", markersize=3, linewidth=1.2, label=label,
                color=COLORS[method])
    ax.set_xticks(x)
    ax.set_xticklabels(CHANNEL_TICKS)
    ax.set_xlim(-.4, len(channels) - .6)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Harmonic mean")
    ax.set_title("C. Harmonic mean, n = 2,500")
    fig.legend(method_handles, method_legend, frameon=False, fontsize=6.5,
               ncol=4, loc="lower center", bbox_to_anchor=(.5, 0.0),
               handlelength=1.2, columnspacing=1.2)
    fig.tight_layout(pad=0.3, w_pad=1.2, rect=(0, .07, 1, 1))
    fig.savefig(os.path.join(C.FIGURES, "fig_positive_operating_region.png"), dpi=400)
    plt.close(fig)


def graph_from_edges(edges, directed=False):
    graph = nx.DiGraph() if directed else nx.Graph()
    graph.add_edges_from([tuple(edge) for edge in edges])
    return graph


def draw_labels(ax, position, labels, placement, fontsize):
    """Place each label beside its node without crossing incident edges."""
    for name, (x, y) in position.items():
        dx, dy, ha, va = placement[name]
        ax.text(x + dx, y + dy, labels[name], ha=ha, va=va, fontsize=fontsize,
                linespacing=1.0, zorder=4,
                bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none"))


def successful_benchmark():
    result = json.load(open(os.path.join(C.RESULTS, "step36_calibrated_legal_scale.json")))
    names = result["node_names"]
    truth_directed = [[names[left], names[right]] for left, right in
                      ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6), (6, 7))]
    observed = result["representative"]["edges"]["observed"]
    corrected = result["representative"]["edges"]["covariance_estimated_channel"]
    # Leaves alternate between two rows so that every label fits on one line.
    position = {
        names[0]: (0, 2.2), names[1]: (-1.5, 1.1), names[2]: (1.5, 1.1),
        names[3]: (-2.3, 0), names[4]: (-.75, -.75), names[5]: (.75, 0),
        names[6]: (2.3, -.75), names[7]: (2.3, -1.85),
    }
    labels = {name: name for name in names}
    below = (0, -.2, "center", "top")
    placement = {
        names[0]: (0, .2, "center", "bottom"), names[1]: (-.27, 0, "right", "center"),
        names[2]: (.27, 0, "left", "center"), names[3]: below, names[4]: below,
        names[5]: below, names[6]: (.27, 0, "left", "center"), names[7]: below,
    }
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9))
    panels = [
        (truth_directed, True, "A. Planted causal graph\n7 directed edges", "#2f4858"),
        (observed, False, f"B. Observed-label skeleton\n{len(observed)} edges", "#a93d40"),
        (corrected, False, "C. Covariance-aware skeleton\n7 of 7 edges, no extras", "#17705b"),
    ]
    node_size = 55
    for ax, (edges, directed, title, color) in zip(axes, panels):
        graph = graph_from_edges(edges, directed)
        graph.add_nodes_from(names)
        edge_options = {"edge_color": color, "width": 1.0, "node_size": node_size}
        if directed:
            edge_options.update(arrows=True, arrowstyle="-|>", arrowsize=7)
        nx.draw_networkx_edges(graph, position, ax=ax, **edge_options)
        nx.draw_networkx_nodes(graph, position, ax=ax, node_color="#eef4f4",
                               edgecolors=color, node_size=node_size, linewidths=1.0)
        draw_labels(ax, position, labels, placement, 6.5)
        ax.set_title(title, fontsize=7.5)
        ax.set_xlim(-3.15, 3.55)
        ax.set_ylim(-2.25, 2.6)
        ax.axis("off")
    fig.tight_layout(pad=0.3, w_pad=0.6)
    fig.savefig(os.path.join(C.FIGURES, "fig_successful_calibrated_graph.png"), dpi=400)
    plt.close(fig)


def empirical_graphs():
    result = json.load(open(os.path.join(C.RESULTS, "step31_real_covariance_audit.json")))
    analyses = result["analyses"]
    all_names = sorted({name for analysis in analyses.values()
                        for edge in analysis["edges"] for name in edge})
    translation = {
        "Acceso a datos personales": "Access to personal data",
        "Clasificación de la información con categoría “datos personales”": "Classification as personal data",
        "Confidencialidad de datos personales": "Confidentiality of personal data",
        "Datos personales": "Personal data",
        "Derecho a la información sobre el tratamiento de datos personales": "Right to processing information",
        "Expectativa razonable de privacidad": "Reasonable expectation of privacy",
        "Indemnización por daños y perjuicios / daño moral": "Compensation for harm",
        "Recopilación / obtención de datos personales": "Collection of personal data",
        "Responsable del tratamiento de datos personales (rol)": "Data controller",
        "Tercero / destinatario de datos": "Third party or recipient",
        "Titular de los datos": "Data subject",
        "Tratamiento": "Processing",
    }
    number = {name: str(index + 1) for index, name in enumerate(all_names)}
    position = nx.circular_layout(all_names)
    panels = [
        ("observed_iid", "A. Sections treated as independent", "#a93d40"),
        ("observed_cluster_robust", "B. Ruling-cluster covariance", "#547aa5"),
        ("corrected_cluster_estimated_channel", "C. Corrected search: unresolved", "#d08b3e"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.35))
    for ax, (key, title, color) in zip(axes, panels):
        analysis = analyses[key]
        graph = graph_from_edges(analysis["edges"])
        graph.add_nodes_from(all_names)
        nx.draw_networkx_edges(
            graph, position, ax=ax, edge_color=color,
            alpha=.6 if key == "corrected_cluster_estimated_channel" else .75,
            width=.6, style="dashed" if key == "corrected_cluster_estimated_channel" else "solid")
        nx.draw_networkx_nodes(graph, position, ax=ax, node_color="#f7fafb",
                               edgecolors=color, node_size=120, linewidths=.9)
        nx.draw_networkx_labels(graph, position, labels=number, ax=ax,
                                font_size=5.5, font_weight="bold")
        subtitle = f"{analysis['edge_count']} retained edges"
        if key == "corrected_cluster_estimated_channel":
            fraction = analysis["negative_reconstructions"] / analysis["tests"]
            subtitle += f"; {100 * fraction:.1f}% of tests infeasible"
        ax.set_title(title + "\n" + subtitle, fontsize=7.5)
        ax.set_xlim(-1.18, 1.18)
        ax.set_ylim(-1.18, 1.18)
        ax.set_aspect("equal")
        ax.axis("off")
    legend = [f"{number[name]}  {translation[name]}" for name in all_names]
    columns = 3
    rows = int(np.ceil(len(legend) / columns))
    for index, text in enumerate(legend):
        column, row = divmod(index, rows)
        fig.text(.07 + .33 * column, .165 - .04 * row, text, ha="left", va="top",
                 fontsize=6.5)
    fig.subplots_adjust(left=.01, right=.99, top=.87, bottom=.2, wspace=.06)
    fig.savefig(os.path.join(C.FIGURES, "fig_empirical_graph_comparison.png"), dpi=400)
    plt.close(fig)


def main():
    operating_region()
    successful_benchmark()
    empirical_graphs()


if __name__ == "__main__":
    main()
