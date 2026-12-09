# Reproducibility protocol

## 1. Scope

The release supports two distinct claims of reproducibility:

1. **Offline analytical reproduction.** Starting from the archived detector outputs and
   human annotations, all statistics, graph searches, and figures can be regenerated without
   a network connection.
2. **Raw-text traceability and optional re-detection.** The exact detector inputs can be
   rebuilt from the raw judicial files and every archived supporting quotation can be checked.
   A new external detector run is possible with the same explicit model identifier, although
   hosted inference is not guaranteed to be byte-identical across separate executions.

## 2. End-to-end data flow

```text
446 tesis + 151 sentencias
        │ exact construction and 2,000-character judgment windows
        ▼
2,806 admitted text units (446 tesis + 2,360 judgment sections)
        │ 240-concept prompted detector; 24 calls per unit
        ▼
2,806 archived sparse detection files
        │ confidence at least 0.50 → binary presence per unit
        ▼
2,360 × 240 section-level measurement matrix
        │ prevalence restriction leaves 12 discovery nodes
        ▼
cluster-aware and measurement-error-aware skeleton searches
```

The statistical matrix is rebuilt in memory from the sparse archived JSON files; no second
copy of those detections is shipped.

## 3. Execution order

`run_all.py` uses this fixed order:

1. `calibrate_detector.py` — reproduce the 200-pair detector channel.
2. `experiment_01_error_regimes.py` — endpoint attenuation, noisy conditioning, scalar level,
   and the preliminary operating map.
3. `experiment_02_covariance_and_power.py` and `power_analysis.py` — complete covariance under
   null and alternative distributions.
4. `experiment_03_graph_recovery.py` — full eight-node skeleton recovery.
5. `experiment_04_estimated_calibration.py` — independent validation-sample uncertainty.
6. `experiment_05_legal_deployment.py` — the clustered Mexican legal deployment.
7. `orientation_01_sequence.py`, `orientation_02_appearance.py`, and
   `orientation_03_necessity.py` — the three orientation diagnostics.
8. `experiment_06_robustness.py` — significance levels 0.001, 0.01, and 0.05; random graphs
   with 8, 16, and 32 nodes; correlated and differential classifier errors; errors in the
   reference labels; and an audit of negative reconstructed cells near zero.
9. Figure scripts and `verify_release.py`.

The random seeds, sample sizes, channels, thresholds, and replication counts are declared in
the corresponding scripts and summarized in Appendix A of the manuscript.

## 4. Reference-result verification

`src/verify_release.py` parses generated and reference JSON and requires exact object equality.
The verified set covers detector calibration, both error-regime analyses, null calibration,
power, full graph recovery, estimated-channel recovery, the real legal graph, orientation, and
the sensitivity and robustness analyses.
Figures are regenerated from those JSON objects; binary image equality is not required because
font rendering can differ across operating systems.

## 5. Detector provenance

The autonomous `detection_pipeline/` subdirectory contains:

- the two raw comma-separated judicial files and their SHA-256 hashes;
- the complete 240-concept ontology, including enriched provenance;
- the 2,806 exact textual units and archived unit manifest;
- the verbatim instruction, worked example, prompt template, and output schema;
- model identifier and generation parameters;
- the standalone detector client; and
- all 2,806 archived outputs with 21,077 exact supporting quotations.

The model used was `gemini-3.5-flash-lite`.

## 6. Corpus selection

The textual units were drawn from the broader SCJN corpus of rulings and thesis summaries using
common data-protection keywords. The exact 2,806 units submitted to the detector are supplied in
`combined_texts.jsonl` and identified in `unit_manifest.csv`; `build_sections.py` reconstructs
each listed unit from the released source documents.

## 7. Statistical admission assumptions

Latent interpretation requires more than algebraic invertibility. The study assumes that the
validation channel matches the detector, threshold, concept definition, textual unit, and
deployment population; detector errors are nondifferential conditional on latent states; and
per-variable errors combine through the stated joint channel. The thesis-derived channel
fails a prevalence and reconstructed-table compatibility check on judgment sections. The
three-outcome procedure consequently reports the corrected legal skeleton as unresolved.

## 8. Integrity and privacy check

`checksums.sha256` records every distributed file other than itself. Before release, run:

```bash
shasum -a 256 -c checksums.sha256
```
