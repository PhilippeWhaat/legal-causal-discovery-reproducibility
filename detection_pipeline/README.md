# Concept Detection Using LLMs — Reproducibility Repository

**From raw legal document to concept detections (Gemini + prompting).**

Self-contained and portable. Everything needed to reproduce the following:

```
446 theses + 151 rulings (SCJN, privacy)
        │   segmentation (build_sections.py): whole thesis + 2,000-char ruling windows
        │   kept by common data-protection keywords
        ▼
2,806 text units  (combined_texts.jsonl)
        │   concept-by-concept detection, 240 concepts, Gemini 3.5 Flash-Lite,
        │   fixed prompt + JSON schema, temperature 0 (run_detection.py)
        ▼
2,806 detection files  (outputs/predictions/)
```

Each detection carries the exact text fragment(s) supporting it, located to the character
in the unit. `verify_offsets.py` confirms all 21,077 quotes fall at their recorded positions.

---

## Elements map

| Element | Location |
|---|---|
| **Exact source texts** | `data/raw/tesis_privacidad.csv` (446 theses), `data/raw/precedentes_privacidad.csv` (151 rulings); SHA-256 in `data/raw/SOURCES.md`. Normalized thesis text: `data/processed/teses.json`. |
| **Exact segmentation** | `data/segmentation/combined_texts.jsonl` (2,806 units, full text) + `data/segmentation/unit_manifest.csv`. Program: `src/build_sections.py`. |
| **Section preparation program** | `src/build_sections.py` (2,000-char windowing; the kept units are listed in `unit_manifest.csv`; `--emit-all-windows` shows the full window set before selection). |
| **Full ontology** | `data/ontology/concepts240.json` (240 concepts: `concept_id`, `sha`, `label`, `definition` — exactly what was sent to the model) and `concepts240_full.json` (same list + category, definition sources e.g. GDPR, `seed_text`). |
| **Instructions given to the model** | `prompts/system_instruction_and_fewshot.txt` (instruction + few-shot example, verbatim), `prompts/response_schema.json`, `prompts/prompt_template.txt`, `prompts/prompt_example_real.txt` (a complete real prompt as sent). |
| **Exact model version** | `MODEL_AND_PARAMETERS.md` + `outputs/run_metadata.json`: `gemini-3.5-flash-lite`. |
| **Parameters** | `MODEL_AND_PARAMETERS.md`: `temperature = 0.0`, schema-constrained JSON, batches of 10 concepts per call, endpoint, retry/back-off. |
| **Detections** | `outputs/predictions/` (2,806 files) + `outputs/run_metadata.json`. |

---

## Reproduce — two levels

### Level A — no network
```bash
pip install pandas
python src/build_sections.py     # -> data/segmentation/combined_texts.jsonl (2,806 units) + unit_manifest.csv
python src/verify_offsets.py     # -> RESULT: PASS  (21077/21077)
```

### Level B — full re-detection (requires a Gemini key)
```bash
pip install pandas aiohttp
export GEMINI_API_KEY=...                  # your key
export GEMINI_MODEL=gemini-3.5-flash-lite  # model used
python src/run_detection.py --dry-run      # estimated cost, without making a call
python src/run_detection.py --concurrency 30
# -> outputs/predictions_new/  (compare with outputs/predictions/)
```

---

## Folder structure
```
concept-detection-gemini/
├── README.md
├── REPRODUCIBILITY.md
├── MODEL_AND_PARAMETERS.md
├── requirements.txt
├── data/
│   ├── raw/
│   │   ├── tesis_privacidad.csv          (446 theses, sha256 column)
│   │   ├── precedentes_privacidad.csv    (151 rulings, SHA-256 column)
│   │   └── SOURCES.md
│   ├── processed/
│   │   └── teses.json                    (normalized thesis text — source of the thesis units)
│   ├── ontology/
│   │   ├── concepts240.json              (240 concepts — sent to the model)
│   │   └── concepts240_full.json         (240 concepts — enriched provenance)
│   └── segmentation/
│       ├── combined_texts.jsonl          (2,806 units, full text — the model input)
│       └── unit_manifest.csv             (the unit list)
├── prompts/
│   ├── system_instruction_and_fewshot.txt
│   ├── response_schema.json
│   ├── prompt_template.txt
│   └── prompt_example_real.txt
├── src/
│   ├── build_sections.py                 (segmentation; --emit-all-windows)
│   ├── run_detection.py                  (Gemini re-detection, self-contained)
│   ├── verify_offsets.py                 (offline check)
│   └── reference/                        (original engine + thesis-prep script, unchanged)
└── outputs/
    ├── predictions/                      (2,806 detections)
    └── run_metadata.json
```

Domain: privacy law in Mexico (SCJN jurisprudence). Doctoral thesis *"Inferencia Causal en
Generación de Textos Jurídicos"* (Philippe Prince, Universidad Panamericana; advisor Hiram
Ponce). These detections are the high-reliability nodes used downstream by the causal-discovery
paper (`../paper3/`).
