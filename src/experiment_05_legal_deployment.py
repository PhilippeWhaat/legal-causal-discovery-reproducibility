"""Reanalyse the legal graph with cluster- and calibration-aware inference."""
import json
import os
from itertools import combinations

import numpy as np

import paths as C
import covariance_test as mec_wald
from legal_data import load_sections, LABELS

ALPHA = 0.01
MAX_COND = 2


def skeleton(binary, groups, channels, channel_cov=None, alpha=ALPHA):
    p = binary.shape[1]
    adjacency = np.ones((p, p), dtype=bool)
    np.fill_diagonal(adjacency, False)
    diagnostics = {"tests": 0, "negative_reconstructions": 0}
    for order in range(MAX_COND + 1):
        cuts = []
        frozen = adjacency.copy()
        for i in range(p):
            for j in range(i + 1, p):
                if not frozen[i, j]:
                    continue
                neighbours = [v for v in range(p) if v not in (i, j)
                              and (frozen[i, v] or frozen[j, v])]
                if len(neighbours) < order:
                    continue
                for condition in combinations(neighbours, order):
                    ids = (i, j) + condition
                    result = mec_wald.ci_test(
                        [binary[:, v] for v in ids],
                        [channels[v] for v in ids],
                        shared_channel_cov=channel_cov,
                        groups=groups)
                    diagnostics["tests"] += 1
                    diagnostics["negative_reconstructions"] += not result["feasible"]
                    # An infeasible reconstruction is unresolved, not evidence
                    # of independence.  It therefore cannot delete an edge.
                    if result["feasible"] and result["p_value"] > alpha:
                        cuts.append((i, j))
                        break
        for i, j in cuts:
            adjacency[i, j] = adjacency[j, i] = False
    return adjacency, diagnostics


def edge_names(adjacency, names):
    return [[names[i], names[j]] for i in range(len(names)) for j in range(i + 1, len(names))
            if adjacency[i, j]]


def main():
    scores, concepts, groups = load_sections(False)
    binary = (scores >= 0.50).astype(int)
    prevalence = binary.mean(axis=0)
    keep = np.flatnonzero((prevalence >= 0.10) & (prevalence <= 0.60))
    binary = binary[:, keep]
    names = [LABELS.get(concepts[k], concepts[k][:10]) for k in keep]

    calibration = json.load(open(os.path.join(C.RESULTS, "step25_calibrate.json")))
    hard = calibration["llm_hard"]
    sens, spec = hard["sensitivity"], hard["specificity"]
    channel = [(sens, spec)] * binary.shape[1]
    exact = [(1.0, 1.0)] * binary.shape[1]
    n_pos = calibration["human_positive"]
    n_neg = calibration["human_negative"]
    channel_cov = np.diag([sens * (1 - sens) / n_pos,
                           spec * (1 - spec) / n_neg])

    analyses = {}
    for label, channels, covariance in [
            ("observed_iid", exact, None),
            ("observed_cluster_robust", exact, None),
            ("corrected_cluster_known_channel", channel, None),
            ("corrected_cluster_estimated_channel", channel, channel_cov)]:
        use_groups = None if label == "observed_iid" else groups
        adjacency, diagnostics = skeleton(binary, use_groups, channels, covariance)
        analyses[label] = {"edge_count": int(adjacency.sum() // 2),
                           "edges": edge_names(adjacency, names),
                           **diagnostics}

    result = {"n_sections": len(groups), "n_rulings": len(set(groups)),
              "n_nodes": len(names), "alpha": ALPHA, "max_conditioning": MAX_COND,
              "channel": {"sensitivity": sens, "specificity": spec,
                          "validation_positives": n_pos, "validation_negatives": n_neg},
              "analyses": analyses}
    path = os.path.join(C.RESULTS, "step31_real_covariance_audit.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps({k: {"edges": v["edge_count"],
                                "negative_fraction": v["negative_reconstructions"] / max(v["tests"], 1)}
                      for k, v in analyses.items()}, indent=2))


if __name__ == "__main__":
    main()
