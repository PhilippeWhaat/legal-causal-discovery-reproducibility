"""Paths shared by every public reproduction script."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DETECTION = ROOT / "detection_pipeline"
PREDICTIONS = DETECTION / "outputs" / "predictions"
ONTOLOGY = DETECTION / "data" / "ontology" / "concepts240.json"
RESULTS = ROOT / "results" / "generated"
FIGURES = ROOT / "figures" / "generated"
REFERENCE_RESULTS = ROOT / "results" / "reference"

RESULTS.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)
