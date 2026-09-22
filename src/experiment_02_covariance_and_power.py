"""Hypothesis 2: null calibration of scalar and covariance-aware tests."""
import json
import os

import numpy as np

import paths as C
import measurement_error as mec
import covariance_test as mec_wald
from legal_data import load_sections, LABELS

ALPHA = 0.01
REPS = 500


def observe(x, channel, rng):
    sens, spec = channel
    u = rng.random(len(x))
    return np.where(x == 1, u < sens, u < 1 - spec).astype(int)


def marginal_grid():
    prevalence = (0.05, 0.20, 0.50, 0.80, 0.95)
    channels = ((0.90, 0.90), (0.70, 0.95), (0.95, 0.70), (0.667, 0.888))
    rows = []
    for ci, channel in enumerate(channels):
        for ix, px in enumerate(prevalence):
            for iy, py in enumerate(prevalence):
                rng = np.random.default_rng(32000 + 1000 * ci + 10 * ix + iy)
                scalar = wald = wald_admitted = negative = 0
                n = 800
                for _ in range(REPS):
                    x = (rng.random(n) < px).astype(int)
                    y = (rng.random(n) < py).astype(int)
                    cols = [observe(x, channel, rng), observe(y, channel, rng)]
                    scalar += mec.ci_test(cols, [channel, channel], True)["p_value"] < ALPHA
                    result = mec_wald.ci_test(cols, [channel, channel])
                    wald += result["p_value"] < ALPHA
                    wald_admitted += result["feasible"] and result["p_value"] < ALPHA
                    negative += not result["feasible"]
                rows.append({"channel": channel, "px": px, "py": py, "n": n,
                             "scalar": scalar / REPS, "wald": wald / REPS,
                             "wald_admitted": wald_admitted / REPS,
                             "negative": negative / REPS})
    return rows


def conditional_grid():
    rows = []
    channels = [(0.80, 0.90), (0.70, 0.95), (0.70, 0.80)]
    for iz, pz in enumerate((0.10, 0.50, 0.90)):
        for strength in (0.60, 0.80):
            rng = np.random.default_rng(41000 + iz * 100 + int(100 * strength))
            scalar = wald = wald_admitted = negative = 0
            n = 2000
            for _ in range(REPS):
                z = (rng.random(n) < pz).astype(int)
                low = 1 - strength
                x = (rng.random(n) < np.where(z == 1, strength, low)).astype(int)
                y = (rng.random(n) < np.where(z == 1, strength - 0.05, low + 0.03)).astype(int)
                cols = [observe(v, c, rng) for v, c in zip((x, y, z), channels)]
                scalar += mec.ci_test(cols, channels, True)["p_value"] < ALPHA
                result = mec_wald.ci_test(cols, channels)
                wald += result["p_value"] < ALPHA
                wald_admitted += result["feasible"] and result["p_value"] < ALPHA
                negative += not result["feasible"]
            rows.append({"pz": pz, "strength": strength, "n": n,
                         "scalar": scalar / REPS, "wald": wald / REPS,
                         "wald_admitted": wald_admitted / REPS,
                         "negative": negative / REPS})
    return rows


def real_compatibility():
    scores, concepts, _ = load_sections(False)
    binary = (scores >= 0.50).astype(int)
    prevalence = binary.mean(axis=0)
    keep = np.flatnonzero((prevalence >= 0.10) & (prevalence <= 0.60))
    calibration = json.load(open(os.path.join(C.RESULTS, "step25_calibrate.json")))
    sens = calibration["llm_hard"]["sensitivity"]
    spec = calibration["llm_hard"]["specificity"]
    youden = sens + spec - 1
    rows = []
    for k in keep:
        observed = float(prevalence[k])
        latent = (observed - (1 - spec)) / youden
        rows.append({"concept": LABELS.get(concepts[k], concepts[k][:10]),
                     "observed": observed, "implied_latent": latent,
                     "compatible_marginal": bool(0 <= latent <= 1)})
    return {"sensitivity": sens, "specificity": spec,
            "false_positive_floor": 1 - spec, "rows": rows}


def main():
    result = {"alpha": ALPHA, "replicates": REPS,
              "marginal_grid": marginal_grid(),
              "conditional_grid": conditional_grid(),
              "real_compatibility": real_compatibility()}
    result["summary"] = {
        "marginal_scalar_max": max(r["scalar"] for r in result["marginal_grid"]),
        "marginal_wald_max": max(r["wald"] for r in result["marginal_grid"]),
        "marginal_admitted_wald_max": max(r["wald_admitted"] for r in result["marginal_grid"]),
        "marginal_scalar_cases_over_0_025": sum(r["scalar"] > .025 for r in result["marginal_grid"]),
        "marginal_wald_cases_over_0_025": sum(r["wald"] > .025 for r in result["marginal_grid"]),
        "marginal_admitted_wald_cases_over_0_025": sum(r["wald_admitted"] > .025 for r in result["marginal_grid"]),
        "conditional_scalar_max": max(r["scalar"] for r in result["conditional_grid"]),
        "conditional_wald_max": max(r["wald"] for r in result["conditional_grid"]),
        "conditional_admitted_wald_max": max(r["wald_admitted"] for r in result["conditional_grid"]),
        "real_marginal_incompatibilities": sum(not r["compatible_marginal"]
                                                for r in result["real_compatibility"]["rows"]),
    }
    with open(os.path.join(C.RESULTS, "step32_covariance_validation.json"), "w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    print(json.dumps(result["summary"], indent=2))


if __name__ == "__main__":
    main()
