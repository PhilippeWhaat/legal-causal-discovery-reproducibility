# Reproducibility

## Segmentation
- **Thesis unit** (446): the whole thesis is one unit; text = `text` field of `data/processed/teses.json`.
  `doc_id = "T_<sha12>"` (`sha12` = first 12 hex of the document SHA-256).
- **Section unit** (2,360): each ruling = `"Título/Subtítulo" + " " + "Texto"` from
  `precedentes_privacidad.csv`, cut into non-overlapping 2,000-char windows
  (`window w = full[2000*w : 2000*w+2000]`). `doc_id = "S_<sha12>_w<w>"`.

## Unit selection
The 151 rulings yield 8,476 windows; 2,360 were kept by data-protection keyword matching, which
(with the 446 theses) gives the 2,806 units. The **exact kept set is provided as data** —
`data/segmentation/unit_manifest.csv` (equivalently, the units in `combined_texts.jsonl`) — since
the original selection lexicon is not reproduced by a single short regex. `build_sections.py`
rebuilds each listed unit's text from the raw sources; `--emit-all-windows` writes all 8,922
candidate records (446 whole-thesis units + 8,476 ruling windows), the material from which the
published corpus was selected.

## Ontology
`concepts240.json` — 240 privacy concepts (id, sha, label, definition), a subset of the master
4,313-concept set. `concepts240_full.json` adds category, definition sources (e.g. GDPR/RGPD)
and `seed_text`.

## Detections
`outputs/predictions/` — one JSON per unit:
```json
{"doc_id": "...", "kind": "tesis|section", "parent": "<sha12>",
 "present": {"<concept_sha256>": {"confidence": 0.85, "rationale": "...",
   "spans": [{"char_start": 234, "char_end": 264, "quote": "Protección de Datos Personales"}]}}}
```

## Verify (no network)
```bash
python src/build_sections.py     # rebuild combined_texts.jsonl + unit_manifest.csv
python src/verify_offsets.py     # every quote (21,077) sits at its recorded offset -> PASS
```

## Environment
Python ≥ 3.10. Level A: `pandas`. Level B: `pandas` + `aiohttp`. See `requirements.txt`.
