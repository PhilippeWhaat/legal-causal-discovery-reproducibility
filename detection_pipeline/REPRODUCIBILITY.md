# Reproductibilité — provenance, rétro-ingénierie et vérification

Ce document explique, pièce par pièce, **d'où vient chaque fichier**, ce qui **manquait** et a dû
être **reconstruit**, et **comment la reconstruction a été vérifiée**. Rien n'est affirmé sans preuve.

---

## 1. Textes sources (`data/raw/`)

| Fichier | Contenu | Provenance | SHA-256 |
|---|---|---|---|
| `tesis_privacidad.csv` | 446 tesis de la SCJN (privacidad) | Export SCJN du corpus de thèse | `705109e1…55a4a4` |
| `precedentes_privacidad.csv` | 151 sentencias (precedentes) | Export SCJN du corpus de thèse | `f68981f9…5a20e6` |

Colonnes utilisées : tesis → `sha256`, `titulo_subtitulo`, `texto` ; sentencias → `SHA-256`,
`Título/Subtítulo`, `Texto`. L'identifiant court d'un document (`sha12`) est **les 12 premiers
caractères hexadécimaux** de sa colonne SHA-256.

Contrôle d'identité (100 %) : les 446 « parents » des unités *tesis* correspondent aux `sha256[:12]`
des tesis ; les 150 « parents » des unités *section* correspondent aux `SHA-256[:12]` des sentencias.
(Une des 151 sentencias n'a produit aucune section retenue : elle a été entièrement écartée par le
pré-filtre de pertinence.)

---

## 2. Ontologie (`data/ontology/`)

- `concepts240.json` — **240 concepts** (`concept_id`, `sha`, `label`, `definition`). C'est
  **exactement** la liste soumise au modèle, dans cet ordre.
- Provenance : sous-ensemble du set consolidé maître de **4 313 concepts**
  (`legal-concept-pipeline-full/data/processed/concepts.json`), lui-même construit à partir de
  l'export du diccionariojuridico.org et des définitions étudiantes. **Contrôle : les 240 `sha`
  sont tous présents dans le set maître et leurs définitions y coïncident (240/240).**
- `concepts240_full.json` — même liste, enrichie de la `category`, de l'`experiment_role`, des
  **sources de chaque définition** (p.ex. « REGLAMENTO (UE) 2016/679 … » = RGPD/GDPR) et du
  `seed_text`, pour la transparence de la provenance définitionnelle.

---

## 3. Segmentation (`data/segmentation/`) — **composant reconstruit et vérifié**

L'entrée exacte du modèle (le fichier historique `combined_texts.jsonl`) **n'existait plus** ; et
**aucun script du dépôt n'écrivait ce fichier** (seul `step11` le *lisait*). Il a donc été
reconstruit. La reconstruction a été **rétro-conçue à partir des offsets de citation** stockés dans
chaque détection, puis vérifiée au caractère près.

### Règles recouvrées (exactes)
- **Unité *tesis*** (446) — la tesis entière est une unité :
  `text = titulo_subtitulo.strip() + " " + texto.strip()`. Pas de fenêtrage.
  `doc_id = "T_<sha12>"`.
- **Unité *section*** (2 360) — chaque sentencia est concaténée :
  `full = "Título/Subtítulo" + " " + "Texto"` **(sans `strip`** — l'espace initial de `Texto`
  fait partie des offsets). Puis découpée en **fenêtres non chevauchantes de 2 000 caractères** :
  `fenêtre w = full[2000*w : 2000*w+2000]`. `doc_id = "S_<sha12>_w<w>"`.

### Comment ces règles ont été trouvées
- Les offsets `char_end` des citations plafonnent **exactement à 2 000** → taille de fenêtre = 2 000.
- On a testé les constructeurs de texte candidats (avec/sans `strip`, titre seul, titre+texte) en
  vérifiant si `texte[char_start:char_end] == citation` pour **toutes** les citations. Un seul
  constructeur atteint 100 % pour chaque type d'unité (voir ci-dessous).

### Vérification (rejouable : `python src/build_sections.py --verify` ou `src/verify_offsets.py`)
```
UNITÉS vérifiées : 2806  (446 tesis + 2360 sections)
Citations vérifiées : 21077
Concordance offset↔citation : 21077 / 21077 = 100.0000 %
Unités avec la moindre discordance : 0
```
Autrement dit, `combined_texts.jsonl` est **bit-à-bit** le texte que le détecteur a réellement lu.

---

## 4. La « porte » de sélection des sections — limite honnête

Toutes les fenêtres de 2 000 car. n'ont **pas** été envoyées au modèle : sur 8 465 fenêtres de
sentencia, **2 360 (27,9 %)** ont été retenues.

- **100 % des fenêtres contenant littéralement un terme de confidentialité** (voir `PRIVACY_GATE`
  dans `build_sections.py` : *datos personales, protección de datos, privacidad, habeas data, …*)
  ont été retenues — composante **déterministe et reproductible**.
- **≈ 21 % des autres fenêtres** ont aussi été retenues, par un **pré-filtre de pertinence**
  supplémentaire. Aucun lexique simple ne sépare proprement les fenêtres retenues des écartées
  (le meilleur atteint 100 % de précision mais 33 % de rappel ; élargir le lexique effondre la
  précision). **Le code de score de ce pré-filtre n'a pas été conservé.**

**Conséquence pour la reproductibilité.** La sélection **définitive** est fournie comme **donnée** :
`data/segmentation/unit_manifest.csv` (de façon équivalente, l'ensemble des fichiers de
`outputs/predictions/`). `build_sections.py` reconstruit le texte exact **pour cette sélection
enregistrée**, ce qui garantit la reproduction **bit-à-bit** de l'entrée du modèle. Ce qui n'est
**pas** rejouable comme algorithme, c'est le *choix* des ~21 % de fenêtres non lexicales ; il est
donc archivé comme manifeste plutôt que comme règle. `--emit-all-windows` permet d'inspecter la
totalité des 8 465 fenêtres et leur drapeau `privacy_gate`.

---

## 5. Instructions au modèle (`prompts/`)

Extraites **verbatim** du moteur d'origine (ancien script exploratoire non distribué, car le
client autonome `src/run_detection.py` le remplace pour la reproduction) :
- `system_instruction_and_fewshot.txt` — l'instruction (annotateur juridique expert ; présence
  explicite **et** implicite ; éviter les faux positifs par homonymie) + l'exemple few-shot.
- `response_schema.json` — le schéma JSON imposé à la sortie.
- `prompt_template.txt` — le gabarit d'assemblage (`INSTRUCTION` + `CONCEPTOS:` numérotés +
  `TEXTO DE LA TESIS:` + `JSON:`).
- `prompt_example_real.txt` — **un prompt réel complet** (une unité × un lot de 10 concepts) tel
  qu'envoyé à l'API, pour lever toute ambiguïté.

---

## 6. Modèle et paramètres

Voir `MODEL_AND_PARAMETERS.md`. En bref : `gemini-3.5-flash-lite` (identifiant stable explicite),
`temperature = 0.0`, sortie JSON contrainte par schéma, lots de 10 concepts (24 appels/unité),
endpoint `v1beta:generateContent`.

---

## 7. Détections (`outputs/predictions/`)

2 806 fichiers JSON, un par unité, format :
```json
{"doc_id": "...", "kind": "tesis|section", "parent": "<sha12>",
 "present": {"<concept_sha256>": {"confidence": 0.85, "rationale": "...",
   "spans": [{"char_start": 234, "char_end": 264, "quote": "Protección de Datos Personales"}]}}}
```
16 430 enregistrements de présence au total (≈ 5,9 concepts/unité). `outputs/run_metadata.json`
récapitule modèle, paramètres, volumétrie et coût estimé.

---

## 8. Ce qui était « absent » et est désormais présent
| Composant | État avant | Action |
|---|---|---|
| `combined_texts.jsonl` (entrée exacte) | disparu ; aucun script ne le générait | **reconstruit** depuis les CSV, vérifié 21077/21077 |
| `unit_manifest.csv` (sélection définitive) | implicite dans les noms de fichiers | **matérialisé** |
| `build_sections.py` (programme de sections) | inexistant (run ad hoc) | **écrit**, cwd-indépendant, `--verify` |
| Prompt / schéma comme artefacts | seulement dans le code | **extraits verbatim** dans `prompts/` |
| Métadonnées de run (modèle, coût) | non journalisées | **recomposées** (`run_metadata.json`) + mises en garde |
| Textes bruts + ontologie | hors du dossier | **regroupés** dans `data/` |

---

## 9. Environnement
Python ≥ 3.10. Tier A : `pandas`. Tier C : `pandas` + `aiohttp`. Aucune autre dépendance
(bibliothèque standard sinon). Voir `requirements.txt`.
