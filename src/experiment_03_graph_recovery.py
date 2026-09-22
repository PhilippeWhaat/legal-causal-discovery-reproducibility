"""Full latent-skeleton recovery over sample size and detector quality."""
import json
import os
from collections import defaultdict, deque

import numpy as np

import paths as C
from graph_search import skeleton, score_skeleton


ALPHA = 0.01
REPLICATES = 30
NODE_COUNT = 8
EDGES = ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6), (6, 7))


def truth_matrix():
    truth = np.zeros((NODE_COUNT, NODE_COUNT), dtype=bool)
    for left, right in EDGES:
        truth[left, right] = truth[right, left] = True
    return truth


def sample_tree(sample_size, rng):
    parents = {child: parent for parent, child in EDGES}
    data = np.zeros((sample_size, NODE_COUNT), dtype=int)
    data[:, 0] = rng.random(sample_size) < 0.40
    for child in range(1, NODE_COUNT):
        parent = parents[child]
        probability = np.where(data[:, parent] == 1, 0.72, 0.16)
        data[:, child] = rng.random(sample_size) < probability
    return data


def observe(latent, channel, rng):
    sensitivity, specificity = channel
    draw = rng.random(latent.shape)
    return np.where(latent == 1, draw < sensitivity, draw < 1 - specificity).astype(int)


def mean_metrics(items):
    keys = items[0].keys()
    return {key: float(np.mean([item[key] for item in items])) for key in keys}


def main():
    channels = {
        "high": (0.95, 0.95),
        "moderate": (0.90, 0.90),
        "asymmetric": (0.80, 0.95),
        "legal calibration": (0.667, 0.888),
    }
    sample_sizes = (1000, 2500, 5000)
    truth = truth_matrix()
    rows = []
    for channel_index, (channel_name, channel) in enumerate(channels.items()):
        for sample_size in sample_sizes:
            metrics = defaultdict(list)
            unresolved = []
            exact = defaultdict(int)
            for replicate in range(REPLICATES):
                rng = np.random.default_rng(
                    350000 + 10000 * channel_index + sample_size + replicate)
                latent = sample_tree(sample_size, rng)
                observed = observe(latent, channel, rng)
                for method, data, method_channels in (
                        ("oracle", latent, None),
                        ("observed", observed, None),
                        ("scalar", observed, [channel] * NODE_COUNT),
                        ("covariance", observed, [channel] * NODE_COUNT)):
                    estimated, diagnostics, _, _ = skeleton(
                        data, "observed" if method == "oracle" else method,
                        channels=method_channels, alpha=ALPHA, max_conditioning=2)
                    scored = score_skeleton(estimated, truth)
                    metrics[method].append(scored)
                    exact[method] += scored["structural_hamming_distance"] == 0
                    if method == "covariance":
                        unresolved.append(diagnostics["unresolved_fraction"])
            for method in ("oracle", "observed", "scalar", "covariance"):
                row = {
                    "channel_name": channel_name,
                    "sensitivity": channel[0],
                    "specificity": channel[1],
                    "sample_size": sample_size,
                    "method": method,
                    **mean_metrics(metrics[method]),
                    "exact_recovery": exact[method] / REPLICATES,
                }
                if method == "covariance":
                    row["mean_unresolved_test_fraction"] = float(np.mean(unresolved))
                rows.append(row)
                print(channel_name, sample_size, method, row["precision"], row["recall"], row["f1"], row["exact_recovery"])
    output = {
        "alpha": ALPHA,
        "replicates": REPLICATES,
        "nodes": NODE_COUNT,
        "true_edges": [list(edge) for edge in EDGES],
        "rows": rows,
    }
    with open(os.path.join(C.RESULTS, "step35_graph_recovery.json"), "w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)


if __name__ == "__main__":
    main()

