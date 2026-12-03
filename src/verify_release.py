"""Check the immutable inputs and compare regenerated summaries to the release."""
from __future__ import annotations

import json
from pathlib import Path

import paths


FILES = (
    "step25_calibrate.json",
    "experiment_01_error_regimes.json",
    "step31_real_covariance_audit.json",
    "step32_covariance_validation.json",
    "step34_power_validation.json",
    "step35_graph_recovery.json",
    "step36_calibrated_legal_scale.json",
    "step14_seq_diagnostic.json",
    "step16_orientation.json",
    "step20_necessity_orient.json",
    "experiment_06_robustness.json",
)


def canonical(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    failures = []
    for name in FILES:
        generated = paths.RESULTS / name
        reference = paths.REFERENCE_RESULTS / name
        if not generated.exists():
            failures.append(f"missing generated result: {name}")
        elif not reference.exists():
            failures.append(f"missing reference result: {name}")
        elif canonical(generated) != canonical(reference):
            failures.append(f"content differs from reference: {name}")
        else:
            print(f"PASS {name}")
    if failures:
        raise SystemExit("\n".join(failures))
    print("All generated result objects equal the published reference objects.")


if __name__ == "__main__":
    main()
