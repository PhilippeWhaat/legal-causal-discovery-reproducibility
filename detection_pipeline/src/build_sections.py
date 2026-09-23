# -*- coding: utf-8 -*-
"""
build_sections.py -- raw court documents -> the 2,806 text units.

  * tesis   (446): whole tesis = one unit; text from data/processed/teses.json.
                   doc_id = "T_<sha12>".
  * section (2,360): each ruling = "Título/Subtítulo" + " " + "Texto" (precedentes CSV),
                   cut into non-overlapping 2,000-char windows. Windows were selected from
                   the full set (8,476) by data-protection keyword matching; the exact kept
                   set is data/segmentation/unit_manifest.csv (== the units in this file).
                   doc_id = "S_<sha12>_w<w>".  window w = full[2000*w : 2000*w+2000].

This rebuilds each listed unit's text from the raw sources.

  python build_sections.py                    # write data/segmentation/combined_texts.jsonl + unit_manifest.csv
  python build_sections.py --emit-all-windows out.jsonl   # all candidate units before selection (8,922 lines)
"""
import os, csv, json, argparse
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW  = os.path.join(HERE, "data", "raw")
SEG  = os.path.join(HERE, "data", "segmentation")
TESES = os.path.join(HERE, "data", "processed", "teses.json")
WINDOW = 2000


def _s(x): return "" if pd.isna(x) else str(x)


def load_sources():
    teses = {t["sha256"][:12]: t["text"] for t in json.load(open(TESES))}
    pre = pd.read_csv(os.path.join(RAW, "precedentes_privacidad.csv"))
    rulings = {str(r["SHA-256"])[:12]: (_s(r["Título/Subtítulo"]) + " " + _s(r["Texto"]))
               for _, r in pre.iterrows()}
    return teses, rulings


def selected_units():
    """Unit list (doc_id, kind, parent, window_index) from the shipped manifest / dataset."""
    man = os.path.join(SEG, "unit_manifest.csv")
    if os.path.exists(man):
        for r in csv.DictReader(open(man)):
            wi = int(r["window_index"]) if r["kind"] == "section" and r["window_index"] != "" else -1
            yield r["doc_id"], r["kind"], r["parent_sha12"], wi
    else:
        for d in (json.loads(l) for l in open(os.path.join(SEG, "combined_texts.jsonl"))):
            wi = int(d["doc_id"].rsplit("_w", 1)[1]) if d["kind"] == "section" else -1
            yield d["doc_id"], d["kind"], d["parent"], wi


def build():
    teses, rulings = load_sources()
    units = list(selected_units())          # materialize before opening (may truncate) the outputs
    os.makedirs(SEG, exist_ok=True)
    n = 0
    with open(os.path.join(SEG, "combined_texts.jsonl"), "w") as jf, \
         open(os.path.join(SEG, "unit_manifest.csv"), "w", newline="") as mf:
        mw = csv.writer(mf); mw.writerow(["doc_id", "kind", "parent_sha12", "window_index", "char_len"])
        for doc, kind, parent, wi in units:
            text = teses[parent] if kind == "tesis" else rulings[parent][WINDOW*wi: WINDOW*wi+WINDOW]
            jf.write(json.dumps({"doc_id": doc, "kind": kind, "parent": parent, "text": text},
                                ensure_ascii=False) + "\n")
            mw.writerow([doc, kind, parent, (wi if kind == "section" else ""), len(text)]); n += 1
    print("wrote %d units -> data/segmentation/combined_texts.jsonl (+ unit_manifest.csv)" % n)


def emit_all_windows(path):
    """All candidate units before selection: 446 whole-thesis records and 8,476 ruling windows.
    The kept subset is data/segmentation/unit_manifest.csv."""
    teses, rulings = load_sources()
    n = 0
    with open(path, "w") as jf:
        for sha, t in teses.items():
            jf.write(json.dumps({"doc_id": "T_"+sha, "kind": "tesis", "parent": sha, "text": t},
                                ensure_ascii=False) + "\n"); n += 1
        for sha, full in rulings.items():
            for w in range((len(full)+WINDOW-1)//WINDOW):
                win = full[WINDOW*w: WINDOW*w+WINDOW]
                jf.write(json.dumps({"doc_id": "S_%s_w%d" % (sha, w), "kind": "section",
                                     "parent": sha, "window_index": w, "text": win},
                                    ensure_ascii=False) + "\n"); n += 1
    print("wrote %d candidate units (before selection) -> %s" % (n, path))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit-all-windows", metavar="OUT.jsonl", default=None)
    a = ap.parse_args()
    emit_all_windows(a.emit_all_windows) if a.emit_all_windows else build()
