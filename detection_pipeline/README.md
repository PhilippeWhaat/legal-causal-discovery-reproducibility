# Détection de concepts par LLM — dossier de reproductibilité

**Étape documentée : du document judiciaire brut aux détections de concepts (Gemini + prompting).**

Ce dossier est **autonome et portable**. Il contient tout ce qu'il faut pour reproduire,
et pour publier en toute transparence, le passage :

```
446 tesis + 151 sentencias (SCJN, privacidad)
        │   segmentation (build_sections.py)
        ▼
2 806 unités de texte  (combined_texts.jsonl)
        │   détection concept par concept, 240 concepts, Gemini 3.5 Flash-Lite,
        │   prompt fixe + schéma JSON, température 0 (run_detection.py)
        ▼
2 806 fichiers de détections  (outputs/predictions/)
```

Chaque détection porte le(s) **fragment(s) textuel(s) exact(s)** qui l'attestent, localisé(s)
au caractère près dans l'unité. C'est ce qui rend l'ensemble **vérifiable sans réseau** :
`verify_offsets.py` confirme que 21 077 / 21 077 citations retombent exactement à leur
position dans les textes régénérés.

---

## Carte des composants demandés → fichiers

| Ce que vous vouliez | Où c'est |
|---|---|
| **Les textes sources exacts** | `data/raw/tesis_privacidad.csv` (446 tesis), `data/raw/precedentes_privacidad.csv` (151 sentencias). SHA-256 dans `data/raw/SOURCES.md`. |
| **La segmentation exacte** | Programme : `src/build_sections.py`. Sortie : `data/segmentation/combined_texts.jsonl` (2 806 unités, texte intégral) + `data/segmentation/unit_manifest.csv`. |
| **Le programme de préparation des sections** | `src/build_sections.py` (fenêtrage 2 000 caractères vérifié, + `--verify`, + `--emit-all-windows`). |
| **La totalité de l'ontologie** | `data/ontology/concepts240.json` (240 concepts : `concept_id`, `sha`, `label`, `definition` — exactement ce qui a été fourni au modèle) et `concepts240_full.json` (même liste + catégorie, sources des définitions p.ex. RGPD/GDPR, `seed_text`). |
| **Les instructions données au modèle** | `prompts/system_instruction_and_fewshot.txt` (l'instruction + l'exemple few-shot, verbatim), `prompts/response_schema.json` (schéma JSON imposé), `prompts/prompt_template.txt`, `prompts/prompt_example_real.txt` (un prompt réel complet tel qu'envoyé). |
| **La version exacte du modèle** | `MODEL_AND_PARAMETERS.md` + `outputs/run_metadata.json` : `gemini-3.5-flash-lite`. |
| **Ses paramètres** | `MODEL_AND_PARAMETERS.md` : `temperature = 0.0`, sortie JSON contrainte par schéma, lots de 10 concepts/appel, endpoint, retry/back-off. |
| **Les composants intermédiaires absents** (désormais régénérés) | `data/segmentation/combined_texts.jsonl` (l'entrée exacte du modèle — n'existait plus), `data/segmentation/unit_manifest.csv` (la sélection définitive des unités), `outputs/run_metadata.json`, et les fichiers `prompts/` extraits verbatim du moteur. Détails dans `REPRODUCIBILITY.md`. |

---

## Reproduire — deux niveaux

### Niveau A — sans réseau, sans clé API (vérification intégrale)
Régénère les entrées exactes depuis les CSV bruts et vérifie qu'elles collent au caractère près
avec les détections livrées.
```bash
pip install pandas
python src/build_sections.py --verify     # -> 2806 unités ; VERIFY 21077/21077
python src/verify_offsets.py              # -> RESULT: PASS
```

### Niveau C — re-détection complète (nécessite une clé Gemini)
```bash
pip install pandas aiohttp
export GEMINI_API_KEY=...                  # votre clé
export GEMINI_MODEL=gemini-3.5-flash-lite  # identifiant stable utilisé dans l'étude
python src/run_detection.py --dry-run      # coût estimé, sans appel
python src/run_detection.py --concurrency 30
# -> outputs/predictions_new/  (à comparer avec outputs/predictions/)
```

---

## Arborescence
```
concept-detection-gemini/
├── README.md                       ← ce fichier
├── REPRODUCIBILITY.md              ← provenance détaillée + rapport de vérification + rétro-ingénierie
├── MODEL_AND_PARAMETERS.md         ← modèle exact, paramètres et endpoint
├── requirements.txt
├── data/
│   ├── raw/
│   │   ├── tesis_privacidad.csv          (446 tesis, colonne sha256)
│   │   ├── precedentes_privacidad.csv    (151 sentencias, colonne SHA-256)
│   │   └── SOURCES.md
│   ├── ontology/
│   │   ├── concepts240.json              (240 concepts — fourni au modèle)
│   │   └── concepts240_full.json         (240 concepts — provenance enrichie)
│   └── segmentation/
│       ├── combined_texts.jsonl          (2 806 unités, texte intégral) [RÉGÉNÉRÉ]
│       └── unit_manifest.csv             (sélection définitive des unités) [RÉGÉNÉRÉ]
├── prompts/
│   ├── system_instruction_and_fewshot.txt
│   ├── response_schema.json
│   ├── prompt_template.txt
│   └── prompt_example_real.txt
├── src/
│   ├── build_sections.py           (segmentation ; --verify ; --emit-all-windows)
│   ├── run_detection.py            (re-détection Gemini, autonome)
│   └── verify_offsets.py           (vérification hors-ligne)
└── outputs/
    ├── predictions/                (2 806 détections — le résultat livré)
    └── run_metadata.json
```

---

## Notes d'intégrité (à lire avant publication)
- **`combined_texts.jsonl` est régénéré, pas archivé.** Le texte exact fourni au modèle avait
  disparu ; il est reconstruit depuis les CSV bruts par des règles **vérifiées au caractère près**
  (21 077/21 077). Voir `REPRODUCIBILITY.md`.
- **La sélection des fenêtres de sentencia** (quelles fenêtres de 2 000 car. ont été envoyées)
  reposait sur un pré-filtre de pertinence dont le **code de score n'a pas été conservé**. La
  sélection **définitive** est néanmoins entièrement enregistrée comme donnée (`unit_manifest.csv`),
  ce qui garantit la reproduction exacte de l'entrée. Le composant déterministe connu (les fenêtres
  contenant un terme de confidentialité, toutes retenues) est reproduit dans `build_sections.py`.
- **Le modèle utilisé est `gemini-3.5-flash-lite`.** Il s'agit de l'identifiant stable explicite
  documenté par Google, et non d'un alias `-latest`.
- **La date exacte du run d'origine n'a pas été journalisée.** À consigner lors du prochain run figé.
- Les anciens scripts exploratoires dont les trois programmes autonomes ci-dessus sont issus ne
  sont pas distribués : ils ne sont pas nécessaires à la reproduction et contenaient des chemins
  propres à l'environnement de recherche.

Domaine : droit de la vie privée au Mexique (jurisprudence de la Suprema Corte de Justicia de la Nación). Thèse doctorale
« Inferencia Causal en Generación de Textos Jurídicos » (Philippe Prince, Universidad
Panamericana ; directeur Hiram Ponce). Ces détections sont les nœuds à haute fiabilité
utilisés en aval par le papier de découverte causale situé à la racine du présent dossier public.
