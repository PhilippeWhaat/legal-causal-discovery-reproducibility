# Model and parameters — concept detection step

## Model
| | |
|---|---|
| **Family** | Gemini 3.5 Flash-Lite (Google) |
| **Identifier used on run** | `gemini-3.5-flash-lite` |
| **Provider / API** | Google Generative Language API, `v1beta` |
| **Endpoint** | `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}` |
| **Method** | `generateContent` (REST, one call for each 10-concept batch) |

## Generation parameters (`generationConfig`)
| Parameter | Value |
|---|---|
| `temperature` | **0.0** |
| `response_mime_type` | `application/json` |
| `response_schema` | `prompts/response_schema.json` |
| others (`top_p`, `top_k`, `max_output_tokens`) | not specified (service defaults) |

The schema requires, for each concept present: `id` (integer, its number in the batch),
`rationale` (string), `confidence` (number ∈ [0,1]), `quotes` (list of exact fragments). The
model returns only the concepts deemed present.

## Call batching
| | |
|---|---|
| Concepts per call | **10** |
| Concept order | order in `concepts240.json` (`concept_id` 0 → 239) |
| Calls per unit | **24** (240 concepts / 10) |
| Units | 2,806 → **67,344 calls** total |
| `rationale` field | enabled |
| Citation location | `str.find` (first occurrence) → character offsets within the unit |

## Robustness / parallelism
- Concurrency limited by an `asyncio.Semaphore` (`--concurrency`, default 30).
- HTTP 429 → exponential backoff `2**attempt`; other exceptions → `1.5*(attempt+1)`;
  **5 attempts**, then `{"present": []}` is returned for that batch.
- Resume: units already written are skipped (idempotent).

## Pricing (at the time of processing)
- Input: **$0.30 / 1M tokens**; Output: **$2.50 / 1M tokens**.
- Estimate (no prompt cache): input ≈ 111M tokens, ≈ **$36**. With prompt caching (the
  instruction + concept-batch prefix is stable), the actual cost is significantly lower.
  See `outputs/run_metadata.json`.
