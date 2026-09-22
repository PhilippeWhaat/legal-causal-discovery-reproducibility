# Textes sources bruts

Corpus SCJN (Suprema Corte de Justicia de la Nación, México), domaine *privacidad*.

| Fichier | Lignes | Description | Colonnes clés |
|---|---|---|---|
| `tesis_privacidad.csv` | 446 | Tesis jurisprudentielles | `sha256`, `titulo_subtitulo`, `texto`, + métadonnées (época, año, instancia, materia, …) |
| `precedentes_privacidad.csv` | 151 | Sentencias (décisions complètes) | `SHA-256`, `Título/Subtítulo`, `Texto`, + métadonnées (Instancia, Órgano, Época, Año, …) |

## Empreintes SHA-256 (intégrité)
```
tesis_privacidad.csv        705109e10df1b3280d76975c8c23226cca3443910b2ff4b94aec0ab21455a4a4
precedentes_privacidad.csv  f68981f938865c0391eab1bb1aff983fcd5fc79d4b3605d101df45074e5a20e6
concepts240.json            f2995ee45be957a2148453495b60ce66a9399533756b7136d7cd225ca0dc6af5
```

## Identifiants
`sha12` = 12 premiers caractères hexadécimaux de la colonne SHA-256 de chaque document. Il relie
un document brut à ses unités (`T_<sha12>`, `S_<sha12>_w<n>`) et à ses détections (`parent`).

Emplacement d'origine dans l'arborescence de thèse :
`3. Desarrollo experimental - implementación/Prototipos iniciales/01 - 02 - concept-identification/data/raw/`.
