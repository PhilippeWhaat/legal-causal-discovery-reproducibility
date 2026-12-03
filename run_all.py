"""Run every analysis and regenerate every figure in manuscript order."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SCRIPTS = (
    "calibrate_detector.py",
    "experiment_01_error_regimes.py",
    "experiment_02_covariance_and_power.py",
    "power_analysis.py",
    "experiment_03_graph_recovery.py",
    "experiment_04_estimated_calibration.py",
    "experiment_05_legal_deployment.py",
    "orientation_01_sequence.py",
    "orientation_02_appearance.py",
    "orientation_03_necessity.py",
    "experiment_06_robustness.py",
    "make_conceptual_figure.py",
    "make_result_figures.py",
)


def main():
    for name in SCRIPTS:
        print(f"\n=== {name} ===", flush=True)
        subprocess.run([sys.executable, str(ROOT / "src" / name)], cwd=ROOT, check=True)
    subprocess.run([sys.executable, str(ROOT / "src" / "verify_release.py")],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    main()

