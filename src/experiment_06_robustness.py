"""Robustness of the covariance-aware search to design choices and assumptions.

Six supplementary analyses are reported together:

1. significance level: the null, power, graph, benchmark, and legal analyses
   are repeated at alpha = 0.001, 0.01, and 0.05 with the original seeds, so
   the 0.01 column reproduces the main results exactly;
2. graph scale and density: random multi-parent causal graphs with 8, 16, and
   32 nodes and two average degrees;
3. correlated classifier errors across concepts within the same text unit;
4. differential classifier errors that depend on another latent concept;
5. reference labels that contain errors but are treated as ground truth when
   sensitivity and specificity are estimated; and
6. random perturbation of the 200 adjudicated legal reference labels.

Every covariance-aware test executed here is also screened for negative
reconstructed cells close to zero.  Feasibility uses no numerical tolerance, so
the audit reports, for each analysis, how many infeasible tests had their most
negative cell within 1e-12 (floating-point rounding of an exactly zero cell) or
within 1e-6 of zero.  The null grids are also summarized with a tolerance of
1e-12 to show whether such a tolerance would change any reported result.
"""
import json
import os
from collections import defaultdict

import numpy as np
from scipy.special import expit, logit
from scipy.stats import norm

import paths as C
import covariance_test
import measurement_error as mec
from graph_search import skeleton, score_skeleton
from legal_data import load_sections
import experiment_02_covariance_and_power as null_design
import experiment_03_graph_recovery as tree_design
import experiment_04_estimated_calibration as benchmark_design
import experiment_05_legal_deployment as legal_design
import power_analysis as power_design


ALPHAS = (0.001, 0.01, 0.05)
ALPHA = 0.01
TOLERANCES = (1e-12, 1e-6)
ROUNDING_TOLERANCE = 1e-12
METHODS = ("oracle", "observed", "covariance")


# ---------------------------------------------------------------------------
# Audit of reconstructed cells that are negative but numerically close to zero
# ---------------------------------------------------------------------------
AUDIT = {}
SECTION = {"name": None}
_ci_test = covariance_test.ci_test


def _audited_ci_test(*args, **kwargs):
    result = _ci_test(*args, **kwargs)
    entry = AUDIT.setdefault(SECTION["name"], {
        "tests": 0, "infeasible": 0, "closest_negative_cell": None,
        **{f"infeasible_within_{tolerance:g}": 0 for tolerance in TOLERANCES}})
    entry["tests"] += 1
    if not result["feasible"]:
        cell = result["min_latent_cell"]
        entry["infeasible"] += 1
        for tolerance in TOLERANCES:
            entry[f"infeasible_within_{tolerance:g}"] += int(cell >= -tolerance)
        if entry["closest_negative_cell"] is None or cell > entry["closest_negative_cell"]:
            entry["closest_negative_cell"] = cell
    return result


covariance_test.ci_test = _audited_ci_test


def mean_scores(items):
    return {key: float(np.mean([item[key] for item in items])) for key in items[0]}


def graph_row(scores, exact, unresolved, replicates):
    row = {}
    for method, values in scores.items():
        row[method] = {**mean_scores(values), "exact_recovery": exact[method] / replicates}
    row["covariance"]["mean_unresolved_test_fraction"] = float(np.mean(unresolved))
    return row


# ---------------------------------------------------------------------------
# 1. Significance level
# ---------------------------------------------------------------------------
def null_by_alpha():
    """Re-run both null grids with their original seeds and threshold p-values."""
    marginal = []
    prevalence = (0.05, 0.20, 0.50, 0.80, 0.95)
    channels = ((0.90, 0.90), (0.70, 0.95), (0.95, 0.70), (0.667, 0.888))
    for ci, channel in enumerate(channels):
        for ix, px in enumerate(prevalence):
            for iy, py in enumerate(prevalence):
                rng = np.random.default_rng(32000 + 1000 * ci + 10 * ix + iy)
                scalar, covariance, tolerant = [], [], []
                for _ in range(null_design.REPS):
                    x = (rng.random(800) < px).astype(int)
                    y = (rng.random(800) < py).astype(int)
                    cols = [null_design.observe(x, channel, rng),
                            null_design.observe(y, channel, rng)]
                    scalar.append(mec.ci_test(cols, [channel, channel], True)["p_value"])
                    result = covariance_test.ci_test(cols, [channel, channel])
                    covariance.append(result["p_value"] if result["feasible"] else np.inf)
                    tolerant.append(result["p_value"]
                                    if result["min_latent_cell"] >= -ROUNDING_TOLERANCE else np.inf)
                marginal.append((np.asarray(scalar), np.asarray(covariance), np.asarray(tolerant)))
    conditional = []
    channels = [(0.80, 0.90), (0.70, 0.95), (0.70, 0.80)]
    for iz, pz in enumerate((0.10, 0.50, 0.90)):
        for strength in (0.60, 0.80):
            rng = np.random.default_rng(41000 + iz * 100 + int(100 * strength))
            scalar, covariance, tolerant = [], [], []
            for _ in range(null_design.REPS):
                z = (rng.random(2000) < pz).astype(int)
                low = 1 - strength
                x = (rng.random(2000) < np.where(z == 1, strength, low)).astype(int)
                y = (rng.random(2000) < np.where(z == 1, strength - 0.05, low + 0.03)).astype(int)
                cols = [null_design.observe(v, c, rng) for v, c in zip((x, y, z), channels)]
                scalar.append(mec.ci_test(cols, channels, True)["p_value"])
                result = covariance_test.ci_test(cols, channels)
                covariance.append(result["p_value"] if result["feasible"] else np.inf)
                tolerant.append(result["p_value"]
                                if result["min_latent_cell"] >= -ROUNDING_TOLERANCE else np.inf)
            conditional.append((np.asarray(scalar), np.asarray(covariance), np.asarray(tolerant)))

    rows = []
    for alpha in ALPHAS:
        row = {"alpha": alpha}
        for name, grid in (("marginal", marginal), ("conditional", conditional)):
            scalar = [float(np.mean(s < alpha)) for s, _, _ in grid]
            covariance = [float(np.mean(c < alpha)) for _, c, _ in grid]
            tolerant = [float(np.mean(t < alpha)) for _, _, t in grid]
            row[name] = {
                "scenarios": len(grid),
                "scalar_max": max(scalar),
                "scalar_mean": float(np.mean(scalar)),
                "scalar_cases_over_2_5_alpha": int(sum(v > 2.5 * alpha for v in scalar)),
                "covariance_max": max(covariance),
                "covariance_mean": float(np.mean(covariance)),
                "covariance_cases_over_2_5_alpha": int(sum(v > 2.5 * alpha for v in covariance)),
                "rounding_tolerance_covariance_max": max(tolerant),
                "rounding_tolerance_cases_over_2_5_alpha": int(sum(v > 2.5 * alpha for v in tolerant)),
                "rounding_tolerance_changed_scenarios": int(sum(
                    a != b for a, b in zip(covariance, tolerant))),
            }
        rows.append(row)
    return rows


def power_by_alpha():
    """Re-run the power grid with its original seeds for the covariance-aware test."""
    channels = {
        "high symmetric": (0.95, 0.95),
        "moderate symmetric": (0.90, 0.90),
        "asymmetric": (0.80, 0.95),
        "legal calibration": (0.667, 0.888),
    }
    effects = {"weak": 0.35, "moderate": 0.50, "strong": 0.70}
    rows = []
    for channel_index, (channel_name, channel) in enumerate(channels.items()):
        for effect_index, (effect_name, probability) in enumerate(effects.items()):
            for sample_size in (250, 500, 1000, 2500):
                rng = np.random.default_rng(
                    34000 + 1000 * channel_index + 100 * effect_index + sample_size)
                values = []
                for _ in range(power_design.REPLICATES):
                    x = (rng.random(sample_size) < 0.35).astype(int)
                    y = (rng.random(sample_size) < np.where(x == 1, probability, 0.20)).astype(int)
                    xo = power_design.observe(x, channel, rng)
                    yo = power_design.observe(y, channel, rng)
                    result = covariance_test.ci_test([xo, yo], [channel, channel])
                    values.append(result["p_value"] if result["feasible"] else np.inf)
                values = np.asarray(values)
                rows.append({
                    "channel_name": channel_name, "effect": effect_name,
                    "sample_size": sample_size,
                    "power": {str(alpha): float(np.mean(values < alpha)) for alpha in ALPHAS},
                })
    return rows


def tree_recovery_by_alpha():
    """Repeat the eight-node recovery experiment at each significance level."""
    channels = {
        "high": (0.95, 0.95),
        "moderate": (0.90, 0.90),
        "asymmetric": (0.80, 0.95),
        "legal calibration": (0.667, 0.888),
    }
    truth = tree_design.truth_matrix()
    rows = []
    for alpha in ALPHAS:
        for channel_index, (channel_name, channel) in enumerate(channels.items()):
            for sample_size in (1000, 2500, 5000):
                scores, exact, unresolved = defaultdict(list), defaultdict(int), []
                for replicate in range(tree_design.REPLICATES):
                    rng = np.random.default_rng(
                        350000 + 10000 * channel_index + sample_size + replicate)
                    latent = tree_design.sample_tree(sample_size, rng)
                    observed = tree_design.observe(latent, channel, rng)
                    for method, data, method_channels in (
                            ("oracle", latent, None),
                            ("observed", observed, None),
                            ("covariance", observed, [channel] * tree_design.NODE_COUNT)):
                        estimated, diagnostics, _, _ = skeleton(
                            data, "observed" if method == "oracle" else method,
                            channels=method_channels, alpha=alpha, max_conditioning=2)
                        scored = score_skeleton(estimated, truth)
                        scores[method].append(scored)
                        exact[method] += scored["structural_hamming_distance"] == 0
                        if method == "covariance":
                            unresolved.append(diagnostics["unresolved_fraction"])
                rows.append({"alpha": alpha, "channel_name": channel_name,
                             "sample_size": sample_size,
                             **graph_row(scores, exact, unresolved, tree_design.REPLICATES)})
    return rows


def benchmark_by_alpha():
    """Repeat the independently calibrated legal-scale benchmark."""
    truth = tree_design.truth_matrix()
    rows = []
    for alpha in ALPHAS:
        scores, exact, unresolved = defaultdict(list), defaultdict(int), []
        for replicate in range(benchmark_design.REPLICATES):
            rng = np.random.default_rng(360000 + replicate)
            latent = tree_design.sample_tree(benchmark_design.SAMPLE_SIZE, rng)
            observed = tree_design.observe(latent, benchmark_design.TRUE_CHANNEL, rng)
            estimate, covariance = benchmark_design.estimated_channel(rng)
            searches = {
                "oracle": skeleton(latent, "observed", alpha=alpha, max_conditioning=2),
                "observed": skeleton(observed, "observed", alpha=alpha, max_conditioning=2),
                "covariance": skeleton(
                    observed, "covariance", channels=[estimate] * tree_design.NODE_COUNT,
                    shared_channel_cov=covariance, alpha=alpha, max_conditioning=2),
            }
            for method, (adjacency, diagnostics, _, _) in searches.items():
                scored = score_skeleton(adjacency, truth)
                scores[method].append(scored)
                exact[method] += scored["structural_hamming_distance"] == 0
                if method == "covariance":
                    unresolved.append(diagnostics["unresolved_fraction"])
        rows.append({"alpha": alpha,
                     **graph_row(scores, exact, unresolved, benchmark_design.REPLICATES)})
    return rows


def legal_inputs():
    scores, _, groups = load_sections(False)
    binary = (scores >= 0.50).astype(int)
    prevalence = binary.mean(axis=0)
    keep = np.flatnonzero((prevalence >= 0.10) & (prevalence <= 0.60))
    calibration = json.load(open(os.path.join(C.RESULTS, "step25_calibrate.json")))
    return binary[:, keep], groups, calibration


def legal_by_alpha():
    """Repeat the cluster-aware measured and corrected legal searches."""
    binary, groups, calibration = legal_inputs()
    sens = calibration["llm_hard"]["sensitivity"]
    spec = calibration["llm_hard"]["specificity"]
    channel_cov = np.diag([sens * (1 - sens) / calibration["human_positive"],
                           spec * (1 - spec) / calibration["human_negative"]])
    nodes = binary.shape[1]
    rows = []
    for alpha in ALPHAS:
        measured, _ = legal_design.skeleton(binary, groups, [(1.0, 1.0)] * nodes, alpha=alpha)
        corrected, diagnostics = legal_design.skeleton(
            binary, groups, [(sens, spec)] * nodes, channel_cov, alpha=alpha)
        rows.append({
            "alpha": alpha,
            "cluster_measured_edges": int(measured.sum() // 2),
            "corrected_retained_edges": int(corrected.sum() // 2),
            "corrected_infeasible_fraction":
                diagnostics["negative_reconstructions"] / diagnostics["tests"],
        })
    return rows


# ---------------------------------------------------------------------------
# 2. Graph scale and density
# ---------------------------------------------------------------------------
SCALE_CHANNEL = (0.90, 0.95)
SCALE_REPLICATES = 20


def random_graph(node_count, average_degree, rng, max_parents=3):
    """Random causal graph in a fixed topological order with excitatory effects."""
    probability = average_degree / (node_count - 1)
    parents = {0: []}
    for child in range(1, node_count):
        candidates = [node for node in range(child) if rng.random() < probability]
        if len(candidates) > max_parents:
            candidates = sorted(rng.choice(candidates, max_parents, replace=False).tolist())
        parents[child] = candidates
    weights = {child: rng.uniform(1.2, 2.2, len(parents[child])) for child in parents}
    baseline = {child: rng.uniform(0.25, 0.50) if not parents[child] else rng.uniform(0.08, 0.25)
                for child in parents}
    return parents, weights, baseline


def sample_graph(parents, weights, baseline, sample_size, rng):
    data = np.zeros((sample_size, len(parents)), dtype=int)
    for child in range(len(parents)):
        score = np.full(sample_size, logit(baseline[child]))
        for parent, weight in zip(parents[child], weights[child]):
            score += weight * data[:, parent]
        data[:, child] = rng.random(sample_size) < expit(score)
    return data


def graph_truth(parents):
    truth = np.zeros((len(parents), len(parents)), dtype=bool)
    for child, values in parents.items():
        for parent in values:
            truth[parent, child] = truth[child, parent] = True
    return truth


def graph_scale():
    """With at most three parents, a separating set of size three always exists."""
    rows = []
    for size_index, node_count in enumerate((8, 16, 32)):
        for degree_index, average_degree in enumerate((2.0, 3.0)):
            for sample_size in (2500, 10000):
                scores, exact, unresolved = defaultdict(list), defaultdict(int), []
                edges, prevalence = [], []
                for replicate in range(SCALE_REPLICATES):
                    rng = np.random.default_rng(
                        610000 + 10000 * size_index + 1000 * degree_index + replicate)
                    parents, weights, baseline = random_graph(node_count, average_degree, rng)
                    truth = graph_truth(parents)
                    latent = sample_graph(parents, weights, baseline, sample_size, rng)
                    observed = tree_design.observe(latent, SCALE_CHANNEL, rng)
                    edges.append(int(truth.sum() // 2))
                    prevalence.append(float(np.median(latent.mean(axis=0))))
                    for method, data, method_channels in (
                            ("oracle", latent, None),
                            ("observed", observed, None),
                            ("covariance", observed, [SCALE_CHANNEL] * node_count)):
                        estimated, diagnostics, _, _ = skeleton(
                            data, "observed" if method == "oracle" else method,
                            channels=method_channels, alpha=ALPHA, max_conditioning=3)
                        scored = score_skeleton(estimated, truth)
                        scores[method].append(scored)
                        exact[method] += scored["structural_hamming_distance"] == 0
                        if method == "covariance":
                            unresolved.append(diagnostics["unresolved_fraction"])
                row = {"nodes": node_count, "average_degree": average_degree,
                       "sample_size": sample_size, "mean_true_edges": float(np.mean(edges)),
                       "median_node_prevalence": float(np.median(prevalence)),
                       **graph_row(scores, exact, unresolved, SCALE_REPLICATES)}
                rows.append(row)
                print("scale", node_count, average_degree, sample_size,
                      {m: round(row[m]["f1"], 3) for m in METHODS}, flush=True)
    return rows


# ---------------------------------------------------------------------------
# 3-5. Violated measurement assumptions in the legal-scale benchmark
# ---------------------------------------------------------------------------
VIOLATION_REPLICATES = 100


def observe_correlated(latent, channel, correlation, rng):
    """Shared Gaussian-copula error propensity across concepts in one unit.

    Each marginal channel is exact; only the conditional independence of the
    classifier errors across concepts is violated.
    """
    sensitivity, specificity = channel
    rows, columns = latent.shape
    shared = rng.standard_normal((rows, 1))
    own = rng.standard_normal((rows, columns))
    draw = norm.cdf(np.sqrt(correlation) * shared + np.sqrt(1 - correlation) * own)
    return np.where(latent == 1, draw < sensitivity, draw < 1 - specificity).astype(int)


def observe_differential(latent, channel, difference, rng):
    """Sensitivity of every non-root concept depends on the latent root concept."""
    sensitivity, specificity = channel
    sens = np.full(latent.shape, sensitivity, dtype=float)
    shift = np.where(latent[:, [0]] == 1, difference / 2, -difference / 2)
    sens[:, 1:] = sensitivity + shift
    draw = rng.random(latent.shape)
    return np.where(latent == 1, draw < sens, draw < 1 - specificity).astype(int)


def violation_searches(latent, observed, channels, covariance=None):
    return {
        "oracle": skeleton(latent, "observed", alpha=ALPHA, max_conditioning=2),
        "observed": skeleton(observed, "observed", alpha=ALPHA, max_conditioning=2),
        "covariance": skeleton(observed, "covariance", channels=channels,
                               shared_channel_cov=covariance, alpha=ALPHA,
                               max_conditioning=2),
    }


def score_searches(searches, truth, scores, exact, unresolved):
    for method, (adjacency, diagnostics, _, _) in searches.items():
        scored = score_skeleton(adjacency, truth)
        scores[method].append(scored)
        exact[method] += scored["structural_hamming_distance"] == 0
        if method == "covariance":
            unresolved.append(diagnostics["unresolved_fraction"])


def correlated_errors():
    truth = tree_design.truth_matrix()
    channel = benchmark_design.TRUE_CHANNEL
    rows = []
    for index, correlation in enumerate((0.0, 0.1, 0.2, 0.3, 0.5)):
        scores, exact, unresolved = defaultdict(list), defaultdict(int), []
        for replicate in range(VIOLATION_REPLICATES):
            rng = np.random.default_rng(620000 + 1000 * index + replicate)
            latent = tree_design.sample_tree(benchmark_design.SAMPLE_SIZE, rng)
            observed = observe_correlated(latent, channel, correlation, rng)
            score_searches(violation_searches(
                latent, observed, [channel] * tree_design.NODE_COUNT),
                truth, scores, exact, unresolved)
        rows.append({"copula_correlation": correlation,
                     **graph_row(scores, exact, unresolved, VIOLATION_REPLICATES)})
        print("correlated", correlation, rows[-1]["covariance"]["f1"], flush=True)
    return rows


def differential_errors():
    truth = tree_design.truth_matrix()
    channel = benchmark_design.TRUE_CHANNEL
    rows = []
    for index, difference in enumerate((0.0, 0.05, 0.10, 0.20)):
        scores, exact, unresolved = defaultdict(list), defaultdict(int), []
        for replicate in range(VIOLATION_REPLICATES):
            rng = np.random.default_rng(630000 + 1000 * index + replicate)
            latent = tree_design.sample_tree(benchmark_design.SAMPLE_SIZE, rng)
            observed = observe_differential(latent, channel, difference, rng)
            score_searches(violation_searches(
                latent, observed, [channel] * tree_design.NODE_COUNT),
                truth, scores, exact, unresolved)
        rows.append({"sensitivity_difference": difference,
                     **graph_row(scores, exact, unresolved, VIOLATION_REPLICATES)})
        print("differential", difference, rows[-1]["covariance"]["f1"], flush=True)
    return rows


def noisy_reference_channel(error, rng):
    """Estimate the channel against reference labels that are themselves wrong."""
    positives = benchmark_design.VALIDATION_POSITIVES
    negatives = benchmark_design.VALIDATION_NEGATIVES
    sensitivity, specificity = benchmark_design.TRUE_CHANNEL
    latent = np.r_[np.ones(positives, dtype=int), np.zeros(negatives, dtype=int)]
    detector = tree_design.observe(latent, (sensitivity, specificity), rng)
    reference = np.where(rng.random(len(latent)) < error, 1 - latent, latent)
    n_pos = int(reference.sum())
    n_neg = len(reference) - n_pos
    sens = float(detector[reference == 1].mean())
    spec = float(1 - detector[reference == 0].mean())
    covariance = np.diag([sens * (1 - sens) / n_pos, spec * (1 - spec) / n_neg])
    return (sens, spec), covariance


def reference_label_errors():
    truth = tree_design.truth_matrix()
    rows = []
    for index, error in enumerate((0.0, 0.02, 0.05, 0.10)):
        scores, exact, unresolved, estimates = (
            defaultdict(list), defaultdict(int), [], [])
        for replicate in range(VIOLATION_REPLICATES):
            rng = np.random.default_rng(640000 + 1000 * index + replicate)
            latent = tree_design.sample_tree(benchmark_design.SAMPLE_SIZE, rng)
            observed = tree_design.observe(latent, benchmark_design.TRUE_CHANNEL, rng)
            estimate, covariance = noisy_reference_channel(error, rng)
            estimates.append(estimate)
            score_searches(violation_searches(
                latent, observed, [estimate] * tree_design.NODE_COUNT, covariance),
                truth, scores, exact, unresolved)
        rows.append({"reference_error": error,
                     "mean_estimated_sensitivity": float(np.mean([e[0] for e in estimates])),
                     "mean_estimated_specificity": float(np.mean([e[1] for e in estimates])),
                     **graph_row(scores, exact, unresolved, VIOLATION_REPLICATES)})
        print("reference", error, rows[-1]["covariance"]["f1"], flush=True)
    return rows


# ---------------------------------------------------------------------------
# 6. Perturbed legal reference labels
# ---------------------------------------------------------------------------
LEGAL_PERTURBATIONS = 20


def legal_reference_perturbation():
    """Flip adjudicated labels at random and repeat the corrected legal search."""
    binary, groups, calibration = legal_inputs()
    hard = calibration["llm_hard"]
    detector = np.r_[np.ones(hard["TP"]), np.zeros(hard["FN"]),
                     np.ones(hard["FP"]), np.zeros(hard["TN"])].astype(int)
    reference = np.r_[np.ones(hard["TP"] + hard["FN"]),
                      np.zeros(hard["FP"] + hard["TN"])].astype(int)
    prevalence = binary.mean(axis=0)
    nodes = binary.shape[1]
    rows = []
    for index, error in enumerate((0.02, 0.05, 0.10)):
        draws = []
        for replicate in range(LEGAL_PERTURBATIONS):
            rng = np.random.default_rng(650000 + 1000 * index + replicate)
            labels = np.where(rng.random(len(reference)) < error, 1 - reference, reference)
            n_pos = int(labels.sum())
            n_neg = len(labels) - n_pos
            sens = float(detector[labels == 1].mean())
            spec = float(1 - detector[labels == 0].mean())
            covariance = np.diag([sens * (1 - sens) / n_pos, spec * (1 - spec) / n_neg])
            adjacency, diagnostics = legal_design.skeleton(
                binary, groups, [(sens, spec)] * nodes, covariance)
            draws.append({
                "sensitivity": sens, "specificity": spec,
                "marginally_incompatible_concepts": int(np.sum(
                    (prevalence < 1 - spec) | (prevalence > sens))),
                "retained_edges": int(adjacency.sum() // 2),
                "infeasible_fraction":
                    diagnostics["negative_reconstructions"] / diagnostics["tests"],
            })
        rows.append({
            "label_flip_probability": error,
            "perturbations": LEGAL_PERTURBATIONS,
            "sensitivity_range": [min(d["sensitivity"] for d in draws),
                                  max(d["sensitivity"] for d in draws)],
            "specificity_range": [min(d["specificity"] for d in draws),
                                  max(d["specificity"] for d in draws)],
            "infeasible_fraction_range": [min(d["infeasible_fraction"] for d in draws),
                                          max(d["infeasible_fraction"] for d in draws)],
            "minimum_retained_edges": min(d["retained_edges"] for d in draws),
            "perturbations_with_marginal_incompatibility": int(sum(
                d["marginally_incompatible_concepts"] > 0 for d in draws)),
        })
        print("legal labels", error, rows[-1]["infeasible_fraction_range"], flush=True)
    return rows


def main():
    result = {"significance_levels": list(ALPHAS), "alpha_other_analyses": ALPHA}

    def run(name, function):
        SECTION["name"] = name
        return function()

    result["significance_level"] = {
        "null": run("null_calibration", null_by_alpha),
        "power": run("power", power_by_alpha),
        "tree_recovery": run("tree_recovery", tree_recovery_by_alpha),
        "calibrated_benchmark": run("calibrated_benchmark", benchmark_by_alpha),
        "legal_deployment": run("legal_deployment", legal_by_alpha),
    }
    print("significance-level analysis complete", flush=True)
    result["graph_scale"] = {
        "channel": SCALE_CHANNEL, "replicates": SCALE_REPLICATES,
        "max_parents": 3, "max_conditioning": 3, "rows": run("graph_scale", graph_scale)}
    result["correlated_errors"] = {
        "channel": benchmark_design.TRUE_CHANNEL, "replicates": VIOLATION_REPLICATES,
        "rows": run("correlated_errors", correlated_errors)}
    result["differential_errors"] = {
        "channel": benchmark_design.TRUE_CHANNEL, "replicates": VIOLATION_REPLICATES,
        "rows": run("differential_errors", differential_errors)}
    result["reference_label_errors"] = {
        "channel": benchmark_design.TRUE_CHANNEL, "replicates": VIOLATION_REPLICATES,
        "rows": run("reference_label_errors", reference_label_errors)}
    result["legal_reference_perturbation"] = run(
        "legal_reference_perturbation", legal_reference_perturbation)
    result["feasibility_audit"] = AUDIT
    with open(os.path.join(C.RESULTS, "experiment_06_robustness.json"), "w",
              encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result["feasibility_audit"], indent=2))


if __name__ == "__main__":
    main()
