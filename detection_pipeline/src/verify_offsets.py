# -*- coding: utf-8 -*-
"""
verify_offsets.py -- integrity check with NO network.

Confirms that every quote stored in outputs/predictions/ is found at its recorded
character offset inside the corresponding unit text in data/segmentation/combined_texts.jsonl.
This proves the shipped inputs and the shipped detections are mutually consistent, i.e.
combined_texts.jsonl is exactly the text the detector was given.

Expected: 21077/21077 quotes matched, 0 units with mismatch.

  python verify_offsets.py
"""
import os, json, glob

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEG  = os.path.join(HERE, "data", "segmentation", "combined_texts.jsonl")
PRED = os.path.join(HERE, "outputs", "predictions")

texts = {d["doc_id"]: d["text"] for d in (json.loads(l) for l in open(SEG) if l.strip())}
ok = tot = badunits = missing = 0
for f in sorted(glob.glob(os.path.join(PRED, "*.json"))):
    d = json.load(open(f))
    T = texts.get(d["doc_id"])
    if T is None:
        missing += 1; continue
    bad = False
    for sha, v in d["present"].items():
        for s in v["spans"]:
            tot += 1
            if T[s["char_start"]:s["char_end"]] == s["quote"]: ok += 1
            else: bad = True
    badunits += bad
print("units in combined_texts.jsonl:", len(texts))
print("prediction units missing from combined_texts.jsonl:", missing)
print("quote-offset exact match: %d/%d (%.4f%%)" % (ok, tot, 100.0 * ok / max(tot, 1)))
print("units with any mismatch:", badunits)
print("RESULT:", "PASS" if (ok == tot and missing == 0) else "FAIL")
