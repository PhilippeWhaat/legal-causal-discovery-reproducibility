"""Load the archived concept detections used by the legal case study."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

import paths


ONTOLOGY = json.loads(paths.ONTOLOGY.read_text(encoding="utf-8"))
LABELS = {row["sha"]: row["label"] for row in ONTOLOGY}


def load_sections(include_teses: bool = False):
    """Return confidence matrix, concept identifiers, and ruling clusters.

    Rows are sorted by ruling identifier and numeric window position.  A missing
    concept detection receives confidence zero, exactly as in the paper.
    """
    records = []
    for filename in paths.PREDICTIONS.glob("*.json"):
        row = json.loads(filename.read_text(encoding="utf-8"))
        if row["kind"] == "section" or (include_teses and row["kind"] == "tesis"):
            match = re.search(r"_w(\d+)$", row["doc_id"])
            row["_window"] = int(match.group(1)) if match else -1
            records.append(row)
    # Preserve the historical order exactly: lexical document identifier, then
    # first appearance of each concept while scanning those records.
    records.sort(key=lambda row: row["doc_id"])
    column = {}
    for row in records:
        for concept in row["present"]:
            column.setdefault(concept, len(column))
    concepts = list(column)
    scores = np.zeros((len(records), len(concepts)), dtype=float)
    for row_index, row in enumerate(records):
        for concept, information in row["present"].items():
            scores[row_index, column[concept]] = float(information.get("confidence", 1.0))
    groups = np.asarray([row.get("parent", row["doc_id"]) for row in records])
    return scores, concepts, groups
