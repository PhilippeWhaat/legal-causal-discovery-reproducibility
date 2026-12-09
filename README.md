# Covariance-aware causal skeleton recovery

This is the publication-ready companion to **"Covariance-Aware Causal Skeleton
Recovery from Classifier-Derived Binary Variables."** It contains the exact legal inputs and archived concept detections,
the five hypothesis-oriented analyses, the sensitivity and robustness analyses, figure-generation
scripts, and the reference results.

## Start here

### Reproduce all statistical analyses

Python 3.10 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_all.py
```

The complete run executes the five hypothesis-oriented analyses, the orientation
diagnostics, the sensitivity and robustness analyses, and figure generation, then compares every regenerated JSON result with the
published reference object. Generated artifacts go to ignored `results/generated/` and
`figures/generated/` directories. On an ordinary laptop, the simulation grid is the
longest part of the run.

Run the small implementation tests separately with:

```bash
python -m unittest discover -s tests -v
```

### Verify raw documents, segmentation, and archived detections without a network call

```bash
cd detection_pipeline
python src/build_sections.py
python src/verify_offsets.py
```

Expected result: 2,806 reconstructed units and 21077 of 21077 exact quotation-offset
matches. See `detection_pipeline/README.md` for the optional external re-detection route.

## Repository map

| Path | Purpose |
|---|---|
| `src/measurement_error.py` | Scalar inverse-matrix comparator |
| `src/covariance_test.py` | Proposed full-covariance conditional-independence test |
| `src/graph_search.py` | Stable-order skeleton search and graph metrics |
| `src/experiment_01_*.py` … `experiment_05_*.py` | Analyses tied to hypotheses 1–5 |
| `src/experiment_06_robustness.py` | Significance level, graph size and density, violated error assumptions, and reference-label errors |
| `src/calibrate_detector.py` | Pooled sensitivity and specificity from the 200 human labels |
| `src/orientation_*.py` | Three preregistered-style orientation diagnostics reported in the paper |
| `data/calibration/` | Human reference labels, matching detector outputs, agreement summary, and comparator scores |
| `data/orientation/` | Expert concept and directed-relation annotations |
| `detection_pipeline/` | Raw judgments, ontology, segmentation, verbatim prompts, model metadata, and 2,806 archived outputs |
| `results/reference/` | Published machine-readable outputs |
| `REPRODUCIBILITY.md` | Provenance, execution order, admission assumptions, and known limits |
| `DATA_DICTIONARY.md` | Units, variables, thresholds, and formats |
| `checksums.sha256` | Integrity hashes for every release file except the checksum itself |

The simulations establish that the proposed procedure can recover the undirected adjacency
structure of a latent causal graph when its assumptions and measurement channel are valid.
The Mexican legal deployment does not pass the channel-transport admission check; its latent
graph is therefore unresolved. The released measured graph describes concept co-detection,
not an intervention effect, a counterfactual claim, or a normative relation in law.

## Citation and licensing

Bibliographic metadata are in `CITATION.cff`. The source judicial records and third-party
materials retain their original legal status.
