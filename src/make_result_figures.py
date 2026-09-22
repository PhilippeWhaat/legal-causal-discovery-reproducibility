"""Figures for power, graph recovery, successful calibration, and real graphs."""
import json
import os
import textwrap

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


def operating_region():
    power = json.load(open(os.path.join(C.RESULTS, "step34_power_validation.json")))
    recovery = json.load(open(os.path.join(C.RESULTS, "step35_graph_recovery.json")))
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.2))

    ax = axes[0]
    labels = {
        "high symmetric": "Sensitivity 0.95, specificity 0.95",
        "moderate symmetric": "Sensitivity 0.90, specificity 0.90",
        "asymmetric": "Sensitivity 0.80, specificity 0.95",
        "legal calibration": "Sensitivity 0.667, specificity 0.888",
    }
    for index, channel in enumerate(labels):
        rows = sorted([row for row in power["rows"]
                       if row["channel_name"] == channel and row["effect"] == "moderate"],
                      key=lambda row: row["sample_size"])
        ax.plot([row["sample_size"] for row in rows],
                [row["covariance"] for row in rows], marker="o", linewidth=2,
                label=labels[channel])
    ax.set_xscale("log")
    ax.set_xticks([250, 500, 1000, 2500])
    ax.set_xticklabels(["250", "500", "1,000", "2,500"])
    ax.set_ylim(-.03, 1.04)
    ax.set_xlabel("Sample size")
    ax.set_ylabel("Probability of detecting dependence")
    ax.set_title("A. Power under moderate dependence")
    ax.legend(frameon=False, fontsize=7, loc="lower right")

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
    ax.set_xticklabels(["0.95 / 0.95", "0.90 / 0.90", "0.80 / 0.95", "0.667 / 0.888"],
                       rotation=20, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Exact skeleton recovery rate")
    ax.set_xlabel("Sensitivity / specificity")
    ax.set_title("B. Exact recovery at 2,500 observations")
    method_handles, method_legend = ax.get_legend_handles_labels()

    ax = axes[2]
    for method, label in zip(methods, method_labels):
        values = [next(row["f1"] for row in selected
                       if row["channel_name"] == channel and row["method"] == method)
                  for channel in channels]
        ax.plot(x, values, marker="o", linewidth=2, label=label,
                color=COLORS[method])
    ax.set_xticks(x)
    ax.set_xticklabels(["0.95 / 0.95", "0.90 / 0.90", "0.80 / 0.95", "0.667 / 0.888"],
                       rotation=20, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Harmonic mean of precision and recall")
    ax.set_xlabel("Sensitivity / specificity")
    ax.set_title("C. Overall skeleton accuracy")
    fig.legend(method_handles, method_legend, frameon=False, fontsize=8,
               ncol=4, loc="lower center", bbox_to_anchor=(.66, -.01))
    fig.tight_layout(rect=(0, .09, 1, 1))
    fig.savefig(os.path.join(C.FIGURES, "fig_positive_operating_region.png"), dpi=240)
    plt.close(fig)


def graph_from_edges(edges, directed=False):
    graph = nx.DiGraph() if directed else nx.Graph()
    graph.add_edges_from([tuple(edge) for edge in edges])
    return graph


def successful_benchmark():
    result = json.load(open(os.path.join(C.RESULTS, "step36_calibrated_legal_scale.json")))
    names = result["node_names"]
    truth_directed = [[names[left], names[right]] for left, right in
                      ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6), (6, 7))]
    observed = result["representative"]["edges"]["observed"]
    corrected = result["representative"]["edges"]["covariance_estimated_channel"]
    position = {
        names[0]: (0, 2), names[1]: (-1.4, 1), names[2]: (1.4, 1),
        names[3]: (-2.2, 0), names[4]: (-.7, 0), names[5]: (.7, 0),
        names[6]: (2.2, 0), names[7]: (2.2, -1.1),
    }
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8))
    panels = [
        (truth_directed, True, "A. Planted causal graph", "#2f4858"),
        (observed, False, "B. Naive observed skeleton\n13 edges", "#a93d40"),
        (corrected, False, "C. Corrected skeleton\n7 of 7 edges, no extras", "#17705b"),
    ]
    for ax, (edges, directed, title, color) in zip(axes, panels):
        graph = graph_from_edges(edges, directed)
        graph.add_nodes_from(names)
        nx.draw_networkx_nodes(graph, position, ax=ax, node_color="#eef4f4",
                               edgecolors=color, node_size=1150, linewidths=1.5)
        edge_options = {"edge_color": color, "width": 1.8}
        if directed:
            edge_options.update(arrows=True, arrowsize=18,
                                connectionstyle="arc3,rad=0.02")
        nx.draw_networkx_edges(graph, position, ax=ax, **edge_options)
        wrapped = {name: "\n".join(textwrap.wrap(name, 13)) for name in names}
        nx.draw_networkx_labels(graph, position, labels=wrapped, ax=ax, font_size=7)
        ax.set_title(title, fontsize=11)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(C.FIGURES, "fig_successful_calibrated_graph.png"), dpi=240)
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
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.4))
    for ax, (key, title, color) in zip(axes, panels):
        analysis = analyses[key]
        graph = graph_from_edges(analysis["edges"])
        graph.add_nodes_from(all_names)
        nx.draw_networkx_nodes(graph, position, ax=ax, node_color="#f7fafb",
                               edgecolors=color, node_size=480, linewidths=1.4)
        nx.draw_networkx_edges(
            graph, position, ax=ax, edge_color=color,
            alpha=.55 if key == "corrected_cluster_estimated_channel" else .72,
            width=.9, style="dashed" if key == "corrected_cluster_estimated_channel" else "solid")
        nx.draw_networkx_labels(graph, position, labels=number, ax=ax,
                                font_size=7.5, font_weight="bold")
        subtitle = f"{analysis['edge_count']} retained edges"
        if key == "corrected_cluster_estimated_channel":
            fraction = analysis["negative_reconstructions"] / analysis["tests"]
            subtitle += f"; {100 * fraction:.1f}% tests infeasible"
        ax.set_title(title + "\n" + subtitle, fontsize=10)
        ax.axis("off")
    legend = [f"{number[name]}  {translation[name]}" for name in all_names]
    fig.text(.5, .015, "    |    ".join(legend[:6]) + "\n" + "    |    ".join(legend[6:]),
             ha="center", va="bottom", fontsize=7)
    fig.tight_layout(rect=(0, .10, 1, 1))
    fig.savefig(os.path.join(C.FIGURES, "fig_empirical_graph_comparison.png"), dpi=240)
    plt.close(fig)


def main():
    operating_region()
    successful_benchmark()
    empirical_graphs()


if __name__ == "__main__":
    main()
