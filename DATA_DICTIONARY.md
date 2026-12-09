# Data dictionary

## Observation levels

| Level | Identifier | Count | Use |
|---|---|---:|---|
| Thesis summary | `T_<sha12>` | 446 | Detector calibration source population and archived detection audit |
| Judgment | first 12 hexadecimal characters of its SHA-256 | 151 raw; 150 represented | Parent cluster for sections |
| Judgment section | `S_<sha12>_w<index>` | 2,360 | Row of the empirical discovery matrix |
| Detector unit | thesis summary or judgment section | 2,806 | Input supplied to the concept detector |
| Human reference pair | thesis identifier × concept identifier | 200 | Sensitivity, specificity, and score validation |

## Core fields

### `detection_pipeline/data/segmentation/combined_texts.jsonl`

- `doc_id`: unique textual-unit identifier.
- `kind`: `tesis` or `section`.
- `parent`: 12-character source-document digest.
- `text`: exact detector input.

### `detection_pipeline/outputs/predictions/*.json`

- `doc_id`, `kind`, `parent`: as above.
- `present`: sparse mapping from full concept digest to a returned detection.
- `confidence`: ordinal detector score between zero and one; not treated as a calibrated posterior probability.
- `rationale`: model-supplied explanation.
- `spans`: supporting `quote` plus zero-based, end-exclusive `char_start` and `char_end` offsets.

Absence from `present` is converted to score zero. The empirical binary variable equals one at
confidence at least 0.50. A repeated concept mention does not create another row or another
count: the paper uses presence per textual unit. The spans preserve repetition and position for
audit and the separate order diagnostics.

### `data/calibration/gt_human_labels.csv`

- `tesis_id`: 12-character thesis digest.
- `concept_id`: integer index into `gt_concepts.json`.
- `present`: adjudicated binary human reference label.

### `data/orientation/expert_graph_annotations.json`

- `doc_id`: annotated thesis summary.
- `concepts`: concept order, label, confidence, and first position.
- `edges`: expert directed relation using source order `s`, target order `t`, and relation `r`.

## Derived variables

- **Sensitivity:** probability of a positive detector label given a positive reference label.
- **Specificity:** probability of a negative detector label given a negative reference label.
- **Youden index:** sensitivity + specificity − 1.
- **Candidate node:** concept with observed section prevalence between 0.10 and 0.60.
- **Cluster:** all section rows with the same parent judgment.
- **Feasible reconstruction:** every inverse-channel probability cell is nonnegative; no numerical tolerance is applied.
- **Unresolved test:** a corrected table is infeasible, so the test supplies neither independence nor dependence evidence.

