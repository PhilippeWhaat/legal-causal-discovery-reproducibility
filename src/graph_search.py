"""Comparable skeleton searches for binary measured variables.

The covariance-aware search uses three outcomes for each conditional-
independence test: dependent, independent, or unresolved.  An infeasible
reconstruction is unresolved and therefore cannot delete an edge.  This is
deliberately conservative: lack of an admissible separating set is not evidence
that the endpoints are causally adjacent.
"""
from itertools import combinations

import numpy as np

import measurement_error as mec
import covariance_test as mec_wald


def skeleton(binary, method="observed", channels=None, alpha=0.01,
             max_conditioning=2, groups=None, shared_channel_cov=None):
    binary = np.asarray(binary, dtype=int)
    node_count = binary.shape[1]
    adjacency = np.ones((node_count, node_count), dtype=bool)
    np.fill_diagonal(adjacency, False)
    unresolved_by_edge = np.zeros((node_count, node_count), dtype=int)
    tested_by_edge = np.zeros((node_count, node_count), dtype=int)
    diagnostics = {"tests": 0, "resolved_tests": 0, "unresolved_tests": 0}

    for order in range(max_conditioning + 1):
        frozen = adjacency.copy()
        cuts = []
        for left in range(node_count):
            for right in range(left + 1, node_count):
                if not frozen[left, right]:
                    continue
                neighbours = [node for node in range(node_count)
                              if node not in (left, right)
                              and (frozen[left, node] or frozen[right, node])]
                if len(neighbours) < order:
                    continue
                for condition in combinations(neighbours, order):
                    ids = (left, right) + condition
                    cols = [binary[:, node] for node in ids]
                    diagnostics["tests"] += 1
                    tested_by_edge[left, right] += 1
                    tested_by_edge[right, left] += 1

                    if method == "observed":
                        result = mec.ci_test(cols)
                        feasible = True
                    elif method == "scalar":
                        selected = [channels[node] for node in ids]
                        result = mec.ci_test(cols, selected, correct=True)
                        feasible = True
                    elif method == "covariance":
                        selected = [channels[node] for node in ids]
                        result = mec_wald.ci_test(
                            cols, selected, groups=groups,
                            shared_channel_cov=shared_channel_cov)
                        feasible = bool(result["feasible"])
                    else:
                        raise ValueError(f"unknown method: {method}")

                    if not feasible:
                        diagnostics["unresolved_tests"] += 1
                        unresolved_by_edge[left, right] += 1
                        unresolved_by_edge[right, left] += 1
                        continue

                    diagnostics["resolved_tests"] += 1
                    if result["p_value"] > alpha:
                        cuts.append((left, right))
                        break
        for left, right in cuts:
            adjacency[left, right] = adjacency[right, left] = False

    retained_unresolved = adjacency & (unresolved_by_edge > 0)
    diagnostics.update({
        "retained_edges": int(adjacency.sum() // 2),
        "retained_edges_with_unresolved_tests": int(retained_unresolved.sum() // 2),
        "unresolved_fraction": diagnostics["unresolved_tests"] / max(diagnostics["tests"], 1),
    })
    return adjacency, diagnostics, unresolved_by_edge, tested_by_edge


def score_skeleton(estimated, truth):
    mask = np.triu(np.ones_like(truth, dtype=bool), 1)
    estimated = np.asarray(estimated, dtype=bool)[mask]
    truth = np.asarray(truth, dtype=bool)[mask]
    true_positive = int(np.sum(estimated & truth))
    false_positive = int(np.sum(estimated & ~truth))
    false_negative = int(np.sum(~estimated & truth))
    precision = true_positive / (true_positive + false_positive) if estimated.any() else 1.0
    recall = true_positive / truth.sum() if truth.any() else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "structural_hamming_distance": false_positive + false_negative,
    }

