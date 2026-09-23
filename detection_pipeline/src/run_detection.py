# -*- coding: utf-8 -*-
"""
run_detection.py -- text units -> concept detections (Gemini 3.5 Flash-Lite).

  input : data/segmentation/combined_texts.jsonl        (2,806 units)
          data/ontology/concepts240.json                 (240 concepts)
          prompts/system_instruction_and_fewshot.txt     (instruction, read verbatim)
          prompts/response_schema.json                    (JSON schema)
  output: outputs/predictions_new/<doc_id>.json

Per unit, the 240 concepts are sent in batches of 10 (24 calls/unit), schema-constrained
JSON at temperature 0.0. Model quotes are localised to character offsets in the unit text.
Requires GEMINI_API_KEY. Resumable (skips units already written).

  GEMINI_API_KEY=... GEMINI_MODEL=gemini-3.5-flash-lite python run_detection.py --concurrency 30
  python run_detection.py --dry-run
"""
import os, json, time, argparse, asyncio

HERE  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEG   = os.path.join(HERE, "data", "segmentation", "combined_texts.jsonl")
ONTO  = os.path.join(HERE, "data", "ontology", "concepts240.json")
PROMPTS = os.path.join(HERE, "prompts")
OUT   = os.path.join(HERE, "outputs", "predictions_new")

MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API   = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
PRICE_IN, PRICE_OUT = 0.30 / 1e6, 2.50 / 1e6
BATCH = 10

INSTR  = open(os.path.join(PROMPTS, "system_instruction_and_fewshot.txt"), encoding="utf-8").read()
SCHEMA = json.load(open(os.path.join(PROMPTS, "response_schema.json")))


def build_prompt(text, batch, base):
    lines = [f'{base+i}. {c["label"]} :: {c.get("definition","")}' for i, c in enumerate(batch)]
    return INSTR + "\n\nCONCEPTOS:\n" + "\n".join(lines) + "\n\nTEXTO DE LA TESIS:\n" + text + "\n\nJSON:"


def localize(text, quotes):
    out = []
    for q in quotes:
        i = text.find(q)
        if i >= 0: out.append({"char_start": i, "char_end": i + len(q), "quote": q})
    return out


def load():
    return [json.loads(l) for l in open(SEG) if l.strip()], json.load(open(ONTO))


def dry_run():
    docs, concepts = load()
    tin = ncalls = 0
    for d in docs:
        for base in range(0, len(concepts), BATCH):
            tin += max(1, len(build_prompt(d["text"], concepts[base:base+BATCH], base)) // 4); ncalls += 1
    print(f"units={len(docs)} concepts={len(concepts)} calls={ncalls:,} input~{tin/1e6:.1f}M "
          f"cost~${tin*PRICE_IN + (400*ncalls//24)*PRICE_OUT:,.2f} (no prompt cache)")


async def call(session, sem, key, prompt, retries=5):
    body = {"contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"response_mime_type": "application/json",
                                 "response_schema": SCHEMA, "temperature": 0.0}}
    url = API.format(model=MODEL, key=key)
    async with sem:
        for a in range(retries):
            try:
                async with session.post(url, json=body, timeout=120) as r:
                    if r.status == 429:
                        await asyncio.sleep(2 ** a); continue
                    j = await r.json()
                    txt = j["candidates"][0]["content"]["parts"][0]["text"]
                    um = j.get("usageMetadata", {})
                    return json.loads(txt), um.get("promptTokenCount", 0), um.get("candidatesTokenCount", 0)
            except Exception:
                await asyncio.sleep(1.5 * (a + 1))
    return {"present": []}, 0, 0


async def main(concurrency):
    import aiohttp
    key = os.environ.get("GEMINI_API_KEY"); assert key, "set GEMINI_API_KEY"
    os.makedirs(OUT, exist_ok=True)
    docs, concepts = load()
    todo = [d for d in docs if not os.path.exists(os.path.join(OUT, d["doc_id"] + ".json"))]
    print(f"{len(docs)} units; {len(todo)} to do; model={MODEL}; batch={BATCH}", flush=True)
    sem = asyncio.Semaphore(concurrency); tin = tout = done = 0; t0 = time.time()
    async with aiohttp.ClientSession() as s:
        async def one(d):
            nonlocal tin, tout, done
            present = {}
            for base in range(0, len(concepts), BATCH):
                ch = concepts[base:base+BATCH]
                j, pi, po = await call(s, sem, key, build_prompt(d["text"], ch, base))
                tin += pi; tout += po
                for e in j.get("present", []):
                    k = e.get("id")
                    if isinstance(k, int) and base <= k < base + len(ch):
                        present[concepts[k]["sha"]] = {"confidence": float(e.get("confidence", 1.0)),
                            "rationale": e.get("rationale", ""), "spans": localize(d["text"], e.get("quotes", []))}
            json.dump({"doc_id": d["doc_id"], "kind": d["kind"], "parent": d["parent"], "present": present},
                      open(os.path.join(OUT, d["doc_id"] + ".json"), "w"), ensure_ascii=False)
            done += 1
            if done % 100 == 0:
                print(f"  {done}/{len(todo)} | {time.time()-t0:.0f}s | cost=${tin*PRICE_IN + tout*PRICE_OUT:.2f}", flush=True)
        BN = concurrency * 4
        for i in range(0, len(todo), BN):
            await asyncio.gather(*[one(d) for d in todo[i:i+BN]])
    print(f"DONE {done} units | cost=${tin*PRICE_IN + tout*PRICE_OUT:.2f}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--concurrency", type=int, default=30)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dry_run() if a.dry_run else asyncio.run(main(a.concurrency))
