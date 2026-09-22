"""Power, resolution, and calibration comparison under known binary channels."""
import json
import os

import numpy as np

import paths as C
import measurement_error as mec
import covariance_test as mec_wald


ALPHA = 0.01
REPLICATES = 500


def observe(latent, channel, rng):
    sensitivity, specificity = channel
    draw = rng.random(len(latent))
    return np.where(latent == 1, draw < sensitivity, draw < 1 - specificity).astype(int)


def one_scenario(sample_size, channel, conditional_probability, seed):
    rng = np.random.default_rng(seed)
    counts = {name: 0 for name in ("oracle", "observed", "scalar", "covariance")}
    unresolved = 0
    for _ in range(REPLICATES):
        x = (rng.random(sample_size) < 0.35).astype(int)
        probability = np.where(x == 1, conditional_probability, 0.20)
        y = (rng.random(sample_size) < probability).astype(int)
        xo = observe(x, channel, rng)
        yo = observe(y, channel, rng)
        counts["oracle"] += mec.ci_test([x, y])["p_value"] < ALPHA
        counts["observed"] += mec.ci_test([xo, yo])["p_value"] < ALPHA
        counts["scalar"] += mec.ci_test(
            [xo, yo], [channel, channel], correct=True)["p_value"] < ALPHA
        corrected = mec_wald.ci_test([xo, yo], [channel, channel])
        unresolved += not corrected["feasible"]
        counts["covariance"] += corrected["feasible"] and corrected["p_value"] < ALPHA
    return {name: value / REPLICATES for name, value in counts.items()} | {
        "unresolved": unresolved / REPLICATES
    }


def main():
    sample_sizes = (250, 500, 1000, 2500)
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
            for sample_size in sample_sizes:
                result = one_scenario(
                    sample_size, channel, probability,
                    34000 + 1000 * channel_index + 100 * effect_index + sample_size)
                row = {
                    "channel_name": channel_name,
                    "sensitivity": channel[0],
                    "specificity": channel[1],
                    "effect": effect_name,
                    "probability_y_given_x0": 0.20,
                    "probability_y_given_x1": probability,
                    "sample_size": sample_size,
                    **result,
                }
                rows.append(row)
                print(channel_name, effect_name, sample_size, result)
    output = {"alpha": ALPHA, "replicates": REPLICATES, "rows": rows}
    with open(os.path.join(C.RESULTS, "step34_power_validation.json"), "w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)


if __name__ == "__main__":
    main()

