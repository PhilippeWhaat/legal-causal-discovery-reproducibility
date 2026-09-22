"""Successful legal-scale benchmark with an independent validation sample."""
import json
import os
from collections import defaultdict

import numpy as np

import paths as C
from graph_search import skeleton, score_skeleton
from experiment_03_graph_recovery import NODE_COUNT, EDGES, sample_tree, observe, truth_matrix


ALPHA = 0.01
REPLICATES = 100
SAMPLE_SIZE = 2360
VALIDATION_POSITIVES = 400
VALIDATION_NEGATIVES = 400
TRUE_CHANNEL = (0.90, 0.95)
NAMES = (
    "Personal data", "Data subject", "Processing", "Access",
    "Confidentiality", "Collection", "Data controller", "Data recipient")


def estimated_channel(rng):
    sensitivity = rng.binomial(VALIDATION_POSITIVES, TRUE_CHANNEL[0]) / VALIDATION_POSITIVES
    specificity = rng.binomial(VALIDATION_NEGATIVES, TRUE_CHANNEL[1]) / VALIDATION_NEGATIVES
    covariance = np.diag([
        sensitivity * (1 - sensitivity) / VALIDATION_POSITIVES,
        specificity * (1 - specificity) / VALIDATION_NEGATIVES,
    ])
    return (sensitivity, specificity), covariance


def summarize(items):
    return {key: float(np.mean([item[key] for item in items])) for key in items[0]}


def edge_list(adjacency):
    return [[NAMES[left], NAMES[right]] for left in range(NODE_COUNT)
            for right in range(left + 1, NODE_COUNT) if adjacency[left, right]]


def main():
    truth = truth_matrix()
    scores = defaultdict(list)
    exact = defaultdict(int)
    diagnostics_all = []
    channel_estimates = []
    representative = None
    for replicate in range(REPLICATES):
        rng = np.random.default_rng(360000 + replicate)
        latent = sample_tree(SAMPLE_SIZE, rng)
        observed = observe(latent, TRUE_CHANNEL, rng)
        estimate, covariance = estimated_channel(rng)
        channel_estimates.append(estimate)
        searches = {
            "oracle": skeleton(latent, "observed", alpha=ALPHA, max_conditioning=2),
            "observed": skeleton(observed, "observed", alpha=ALPHA, max_conditioning=2),
            "covariance_true_channel": skeleton(
                observed, "covariance", channels=[TRUE_CHANNEL] * NODE_COUNT,
                alpha=ALPHA, max_conditioning=2),
            "covariance_estimated_channel": skeleton(
                observed, "covariance", channels=[estimate] * NODE_COUNT,
                shared_channel_cov=covariance, alpha=ALPHA, max_conditioning=2),
        }
        for name, (adjacency, diagnostics, _, _) in searches.items():
            score = score_skeleton(adjacency, truth)
            scores[name].append(score)
            exact[name] += score["structural_hamming_distance"] == 0
            if name == "covariance_estimated_channel":
                diagnostics_all.append(diagnostics)
        candidate = searches["covariance_estimated_channel"][0]
        candidate_score = score_skeleton(candidate, truth)
        if representative is None or candidate_score["structural_hamming_distance"] < representative[0]:
            representative = (
                candidate_score["structural_hamming_distance"], replicate, estimate,
                {name: edge_list(value[0]) for name, value in searches.items()})

    output = {
        "alpha": ALPHA,
        "replicates": REPLICATES,
        "sample_size": SAMPLE_SIZE,
        "validation_positives": VALIDATION_POSITIVES,
        "validation_negatives": VALIDATION_NEGATIVES,
        "true_channel": TRUE_CHANNEL,
        "node_names": NAMES,
        "true_edges": [[NAMES[left], NAMES[right]] for left, right in EDGES],
        "summary": {
            name: {**summarize(values), "exact_recovery": exact[name] / REPLICATES}
            for name, values in scores.items()
        },
        "estimated_channel": {
            "mean_sensitivity": float(np.mean([value[0] for value in channel_estimates])),
            "mean_specificity": float(np.mean([value[1] for value in channel_estimates])),
            "minimum_sensitivity": float(np.min([value[0] for value in channel_estimates])),
            "maximum_sensitivity": float(np.max([value[0] for value in channel_estimates])),
            "minimum_specificity": float(np.min([value[1] for value in channel_estimates])),
            "maximum_specificity": float(np.max([value[1] for value in channel_estimates])),
        },
        "mean_unresolved_test_fraction": float(np.mean([
            item["unresolved_fraction"] for item in diagnostics_all])),
        "representative": {
            "replicate": representative[1],
            "estimated_channel": representative[2],
            "edges": representative[3],
        },
    }
    with open(os.path.join(C.RESULTS, "step36_calibrated_legal_scale.json"), "w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)
    print(json.dumps(output["summary"], indent=2))
    print("unresolved", output["mean_unresolved_test_fraction"])


if __name__ == "__main__":
    main()
