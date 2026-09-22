"""Hypothesis 1: endpoint error attenuates; conditioner error creates dependence."""
from __future__ import annotations

import collections
import json

import numpy as np
from sklearn.metrics import mutual_info_score

import paths


def generate_graph(nodes=12, edges=10, seed=5):
    generator = np.random.default_rng(seed)
    order = generator.permutation(nodes)
    adjacency = np.zeros((nodes, nodes), dtype=bool)
    candidates = [(order[left], order[right]) for left in range(nodes)
                  for right in range(left + 1, nodes)]
    generator.shuffle(candidates)
    for source, target in candidates[:edges]:
        adjacency[source, target] = True
    return adjacency


def sample_system(adjacency, sample_size=30_000, seed=6, base=0.30, weight=2.4):
    generator = np.random.default_rng(seed)
    in_degree = adjacency.sum(axis=0).astype(int).copy()
    working = adjacency.copy()
    queue = collections.deque(np.where(in_degree == 0)[0])
    order = []
    while queue:
        source = queue.popleft()
        order.append(source)
        for target in np.where(working[source])[0]:
            working[source, target] = False
            in_degree[target] -= 1
            if in_degree[target] == 0:
                queue.append(target)
    values = np.zeros((sample_size, adjacency.shape[0]), dtype=int)
    intercept = np.log(base / (1 - base))
    for target in order:
        parents = np.where(adjacency[:, target])[0]
        logit = intercept + (weight * values[:, parents].sum(1) if len(parents) else 0)
        values[:, target] = generator.random(sample_size) < 1 / (1 + np.exp(-logit))
    return values


def endpoint_attenuation():
    accuracy_grid = (0.55, 0.60, 0.65, 0.70, 0.80, 0.90, 1.00)
    adjacency = generate_graph()
    latent = sample_system(adjacency)
    edges = np.argwhere(adjacency)
    latent_information = np.mean([
        mutual_info_score(latent[:, source], latent[:, target])
        for source, target in edges
    ])
    rows = []
    for accuracy in accuracy_grid:
        generator = np.random.default_rng(7 + int(accuracy * 1000))
        observed = latent ^ (generator.random(latent.shape) < 1 - accuracy)
        observed_information = np.mean([
            mutual_info_score(observed[:, source], observed[:, target])
            for source, target in edges
        ])
        rows.append({
            "balanced_accuracy": accuracy,
            "observed_to_latent_mutual_information": observed_information / latent_information,
            "local_fourth_power_prediction": (2 * accuracy - 1) ** 4,
        })
    return {"nodes": 12, "edges": 10, "sample_size": 30_000,
            "latent_mean_mutual_information": float(latent_information), "rows": rows}


def conditional_mutual_information(x, y, z):
    value = 0.0
    for state in (0, 1):
        selected = z == state
        weight = selected.mean()
        table = np.asarray([[np.sum(selected & (x == xv) & (y == yv))
                             for yv in (0, 1)] for xv in (0, 1)], dtype=float)
        table /= table.sum()
        expected = table.sum(1, keepdims=True) @ table.sum(0, keepdims=True)
        positive = table > 0
        value += weight * np.sum(table[positive] * np.log(table[positive] / expected[positive]))
    return float(value)


def conditioner_error():
    sample_size = 400_000
    generator = np.random.default_rng(20260916)
    x = (generator.random(sample_size) < 0.50).astype(int)
    mediator = (generator.random(sample_size) < np.where(x == 1, 0.80, 0.20)).astype(int)
    y = (generator.random(sample_size) < np.where(mediator == 1, 0.80, 0.20)).astype(int)
    rows = []
    for error in (0.00, 0.05, 0.10, 0.20, 0.30, 0.40):
        observed_mediator = mediator ^ (generator.random(sample_size) < error)
        rows.append({"symmetric_error_rate": error,
                     "conditional_mutual_information_nats":
                         conditional_mutual_information(x, y, observed_mediator)})
    return {"sample_size": sample_size, "rows": rows}


def main():
    result = {"endpoint_attenuation": endpoint_attenuation(),
              "conditioner_error": conditioner_error()}
    output = paths.RESULTS / "experiment_01_error_regimes.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
