# Raw source texts

SCJN corpus (Suprema Corte de Justicia de la Nación, Mexico), privacy domain.

| File | Rows | Description | Key columns |
|---|---|---|---|
| `raw/tesis_privacidad.csv` | 446 | Jurisprudential theses | `sha256`, `titulo_subtitulo`, `texto` |
| `raw/precedentes_privacidad.csv` | 151 | Rulings (full decisions) | `SHA-256`, `Título/Subtítulo`, `Texto` |
| `processed/teses.json` | 446 | Normalized thesis text (`text` field) used for the thesis units | `sha256`, `text` |

`sha12` = first 12 hex characters of a document's SHA-256; it links a raw document to its units
(`T_<sha12>`, `S_<sha12>_w<n>`) and to its detections (`parent`).

## SHA-256
```
raw/tesis_privacidad.csv           705109e10df1b3280d76975c8c23226cca3443910b2ff4b94aec0ab21455a4a4
raw/precedentes_privacidad.csv     f68981f938865c0391eab1bb1aff983fcd5fc79d4b3605d101df45074e5a20e6
ontology/concepts240.json          f2995ee45be957a2148453495b60ce66a9399533756b7136d7cd225ca0dc6af5
segmentation/combined_texts.jsonl  9f5e7118e5bde3a377c7f1e97afe267a14d854bd62dc90fbb36106d8e0560647
```
