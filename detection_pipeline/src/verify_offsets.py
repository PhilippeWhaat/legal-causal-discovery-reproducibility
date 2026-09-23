# -*- coding: utf-8 -*-
"""
verify_offsets.py -- offline integrity check (no network).

Confirms every quote in outputs/predictions/ is found at its recorded character offset in
the corresponding unit of data/segmentation/combined_texts.jsonl. Expected: 21077/21077.

  python verify_offsets.py
"""
import os, json, glob

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEG  = os.path.join(HERE, "data", "segmentation", "combined_texts.jsonl")
PRED = os.path.join(HERE, "outputs", "predictions")

texts = {d["doc_id"]: d["text"] for d in (json.loads(l) for l in open(SEG) if l.strip())}
ok = tot = 0
for f in sorted(glob.glob(os.path.join(PRED, "*.json"))):
    d = json.load(open(f)); T = texts.get(d["doc_id"], "")
    for v in d["present"].values():
        for s in v["spans"]:
            tot += 1
            ok += T[s["char_start"]:s["char_end"]] == s["quote"]
print("quote-offset match: %d/%d (%.4f%%)" % (ok, tot, 100.0 * ok / max(tot, 1)))
print("RESULT:", "PASS" if ok == tot else "FAIL")
