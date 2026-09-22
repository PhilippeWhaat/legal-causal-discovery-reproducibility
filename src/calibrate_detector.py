"""Estimate the pooled concept detector channel from 200 human labels."""
from __future__ import annotations

import csv
import json

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

import paths


def bootstrap_interval(labels, scores, function, repetitions=5000, seed=0):
    generator = np.random.default_rng(seed)
    values = []
    for _ in range(repetitions):
        selection = generator.choice(len(labels), len(labels), replace=True)
        selected_labels = labels[selection]
        if len(np.unique(selected_labels)) < 2:
            continue
        values.append(function(selected_labels, scores[selection]))
    return [float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))]


def wilson_interval(successes, trials, z=1.959963984540054):
    proportion = successes / trials
    denominator = 1 + z * z / trials
    centre = (proportion + z * z / (2 * trials)) / denominator
    half = z * np.sqrt(proportion * (1 - proportion) / trials
                       + z * z / (4 * trials * trials)) / denominator
    return [float(centre - half), float(centre + half)]


def main():
    folder = paths.DATA / "calibration"
    with (folder / "gt_human_labels.csv").open(encoding="utf-8", newline="") as handle:
        human_rows = list(csv.DictReader(handle))
    human = {(row["tesis_id"], int(row["concept_id"])): int(row["present"])
             for row in human_rows}
    confidence = {key: 0.0 for key in human}
    with (folder / "llm_gt_predictions.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            key = (row["tesis_id"], int(row["concept_id"]))
            if key in confidence:
                confidence[key] = float(row["confidence"])

    keys = sorted(human)
    labels = np.asarray([human[key] for key in keys], dtype=int)
    scores = np.asarray([confidence[key] for key in keys], dtype=float)
    detected = scores > 0
    true_positive = int(np.sum(detected & (labels == 1)))
    false_positive = int(np.sum(detected & (labels == 0)))
    true_negative = int(np.sum(~detected & (labels == 0)))
    false_negative = int(np.sum(~detected & (labels == 1)))
    positives = int(np.sum(labels == 1))
    negatives = int(np.sum(labels == 0))
    sensitivity = true_positive / positives
    specificity = true_negative / negatives

    def balanced_accuracy(y, s):
        prediction = s > 0
        return 0.5 * (np.mean(prediction[y == 1]) + np.mean(~prediction[y == 0]))

    reliability = []
    for value in sorted(set(np.round(scores[scores > 0], 2))):
        selected = np.isclose(scores, value)
        reliability.append({"confidence": float(value), "n_pairs": int(selected.sum()),
                            "empirical_present_rate": float(labels[selected].mean())})
    graded = scores > 0
    concept_rows = json.loads((folder / "gt_concepts.json").read_text(encoding="utf-8"))
    concept_labels = {int(row["concept_id"]): row["label"] for row in concept_rows}
    per_concept = []
    for concept_id in sorted(concept_labels):
        selected = np.asarray([key[1] == concept_id for key in keys])
        per_concept.append({
            "concept": concept_labels[concept_id],
            "n_positive": int(np.sum(labels[selected] == 1)),
            "n_negative": int(np.sum(labels[selected] == 0)),
            "both_classes": bool(len(np.unique(labels[selected])) > 1),
        })
    salience = json.loads((folder / "salience_doclevel.json").read_text(encoding="utf-8"))
    result = {
        "n_pairs": len(labels), "human_positive": positives, "human_negative": negatives,
        "llm_hard": {"TP": true_positive, "FP": false_positive,
                     "TN": true_negative, "FN": false_negative,
                     "sensitivity": sensitivity, "specificity": specificity,
                     "precision": true_positive / (true_positive + false_positive)},
        "wilson_95_percent_intervals": {
            "sensitivity": wilson_interval(true_positive, positives),
            "specificity": wilson_interval(true_negative, negatives),
            "positive_predictive_value": wilson_interval(
                true_positive, true_positive + false_positive),
        },
        "implied_symmetric_error_e": 0.5 * ((1 - sensitivity) + (1 - specificity)),
        "auc_hard_detector": 0.5 * (sensitivity + specificity),
        "auc_hard_detector_ci95": bootstrap_interval(labels, scores, balanced_accuracy),
        "auc_graded_confidence": float(roc_auc_score(labels, scores)),
        "auc_graded_confidence_ci95": bootstrap_interval(labels, scores, roc_auc_score),
        "confidence_is_calibrated": {
            "grid": sorted(set(np.round(scores[scores > 0], 2).tolist())),
            "reliability_table": reliability,
            "mean_abs_calibration_gap": float(np.mean(np.abs(scores[graded] - labels[graded]))),
            "spearman_confidence_vs_correct": float(spearmanr(scores[graded], labels[graded]).statistic),
            "note": "Confidence sits on a coarse ordinal grid and its value does not track the empirical present-rate; it is NOT a posterior probability, so the correction uses estimated sensitivity/specificity, not the raw score.",
        },
        "per_concept": per_concept,
        "salience_reference_docAUC": {
            "mBERT": round(salience["mBERT"]["doc_auc"], 3),
            "BETO": round(salience["BETO"]["doc_auc"], 3),
            "note": "from results/step09_paper1_compare.json",
        },
    }
    output = paths.RESULTS / "step25_calibrate.json"
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result["llm_hard"], indent=2))


if __name__ == "__main__":
    main()
