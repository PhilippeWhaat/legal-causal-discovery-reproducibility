# Modèle et paramètres — étape de détection de concepts

## Modèle
| | |
|---|---|
| **Famille** | Gemini 3.5 Flash-Lite (Google) |
| **Identifiant utilisé au run** | `gemini-3.5-flash-lite` |
| **Fournisseur / API** | Google Generative Language API, `v1beta` |
| **Endpoint** | `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}` |
| **Méthode** | `generateContent` (REST, un appel par lot de 10 concepts) |

> **Note d'intégrité sur la version.** Le run a utilisé l'identifiant explicite stable
> `gemini-3.5-flash-lite`, et non un alias `-latest`. Les détections livrées
> (`outputs/predictions/`) sont les artefacts probants du run. La date exacte du run d'origine
> n'avait toutefois pas été journalisée ; elle devra l'être lors de toute nouvelle exécution.

## Paramètres de génération (`generationConfig`)
| Paramètre | Valeur |
|---|---|
| `temperature` | **0.0** (déterministe autant que le permet le service) |
| `response_mime_type` | `application/json` |
| `response_schema` | imposé — voir `prompts/response_schema.json` |
| autres (`top_p`, `top_k`, `max_output_tokens`) | non fixés → valeurs par défaut du service |

Le schéma impose, par concept présent : `id` (entier, son numéro dans le lot), `rationale`
(chaîne), `confidence` (nombre ∈ [0,1]), `quotes` (liste de fragments exacts). Le modèle ne
renvoie que les concepts jugés présents.

## Découpage des appels (batching)
| | |
|---|---|
| Concepts par appel | **10** (`--batch` du moteur d'origine ; défaut de `step11`) |
| Ordre des concepts | ordre de `concepts240.json` (`concept_id` 0 → 239) |
| Appels par unité | **24** (240 concepts / 10) |
| Unités | 2 806 → **67 344 appels** au total |
| Champ `rationale` | activé (le moteur supporte aussi `--no-rationale`) |
| Localisation des citations | `str.find` (première occurrence) → offsets caractères dans l'unité |

## Robustesse / parallélisme (identique au moteur d'origine)
- Concurrence bornée par un `asyncio.Semaphore` (`--concurrency`, défaut 30).
- HTTP 429 → back-off exponentiel `2**tentative` ; autre exception → `1.5*(tentative+1)` ;
  **5 tentatives** puis on renvoie `{"present": []}` pour cette unité-lot.
- Reprise : les unités déjà écrites sont sautées (idempotent).

## Tarification (au moment du travail)
- Entrée : **0,30 $ / 1 M tokens** ; Sortie : **2,50 $ / 1 M tokens**.
- Estimation (sans cache de prompt) : entrée ≈ 111 M tokens, ≈ **36 $**. Avec cache de prompt
  (le préfixe instruction+lot de concepts est stable), le coût réel est nettement inférieur.
  Voir `outputs/run_metadata.json`.

## Clé API
Fournie par la variable d'environnement `GEMINI_API_KEY`. **Aucune clé n'est stockée dans ce
dossier.** Ne committez jamais votre clé.
