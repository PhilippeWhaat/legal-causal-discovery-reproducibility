# -*- coding: utf-8 -*-
"""
build_sections.py -- the SEGMENTATION program (raw court documents -> input units).

This is the exact, verified recovery of how the raw SCJN documents were turned into
the 2,806 text units that were sent to the LLM concept detector.

Two unit types
--------------
  * tesis   (446): the whole tesis is ONE unit.
      text  = titulo_subtitulo.strip() + " " + texto.strip()      (from tesis_privacidad.csv)
      doc_id = "T_<sha12>"           parent = <sha12>   (sha12 = first 12 hex of the row SHA-256)
  * section (2,360): each sentencia (precedentes_privacidad.csv) is concatenated as
      full  = "Título/Subtítulo" + " " + "Texto"        (NO strip -- the leading space of
                                                          Texto is part of the offsets)
      then cut into NON-OVERLAPPING 2,000-character windows:
      window w = full[2000*w : 2000*w + 2000]
      doc_id = "S_<sha12>_w<w>"      parent = <sha12>

Selection ("gate")
------------------
Not every window was sent to the detector: only 27.9 % of all sentencia windows were.
100 % of windows that literally contain a privacy term (see PRIVACY_GATE) were kept, plus
a further ~21 % of the remaining windows selected by a relevance pre-filter whose exact
scoring code was NOT preserved. Therefore the AUTHORITATIVE, byte-exact selection is
shipped as data: `data/segmentation/unit_manifest.csv` (equivalently, the set of files in
`outputs/predictions/`). This script rebuilds the exact per-unit input text for that
recorded selection, so `combined_texts.jsonl` is reproduced byte-for-byte. `PRIVACY_GATE`
below reproduces the deterministic part of the selection for inspection.

Verification: `--verify` re-derives every unit's text and checks it against the exact
character offsets of every quote stored in outputs/predictions/ (21,077 quotes).
Expected: 21077/21077.

Usage
-----
  python build_sections.py                 # regenerate combined_texts.jsonl + manifest
  python build_sections.py --verify        # regenerate AND verify against the detections
  python build_sections.py --emit-all-windows out.jsonl   # every 2000-char window (pre-selection)
"""
import os, re, csv, json, glob, argparse
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # bundle root
RAW  = os.path.join(HERE, "data", "raw")
SEG  = os.path.join(HERE, "data", "segmentation")
PRED = os.path.join(HERE, "outputs", "predictions")
WINDOW = 2000

# Deterministic part of the selection (reproduces 100 % of the privacy-term windows,
# which were all kept). The additional ~21 % of windows came from a relevance
# pre-filter whose scoring was not preserved; see the module docstring.
PRIVACY_GATE = re.compile(
    r'(datos personales|protecci[oó]n de datos|data protection|gdpr|rgpd|'
    r'lfpdppp|lgpdppso|habeas data|tratamiento de datos|privacidad)', re.I)


def _s(x): return "" if pd.isna(x) else str(x)


def load_raw():
    tes = pd.read_csv(os.path.join(RAW, "tesis_privacidad.csv"))
    pre = pd.read_csv(os.path.join(RAW, "precedentes_privacidad.csv"))
    tmap = {str(r["sha256"])[:12]: (_s(r["titulo_subtitulo"]).strip() + " " + _s(r["texto"]).strip())
            for _, r in tes.iterrows()}
    pmap = {str(r["SHA-256"])[:12]: (_s(r["Título/Subtítulo"]) + " " + _s(r["Texto"]))
            for _, r in pre.iterrows()}
    return tmap, pmap


def unit_text(tmap, pmap, kind, parent, widx):
    if kind == "tesis":
        return tmap[parent]
    return pmap[parent][WINDOW * widx: WINDOW * widx + WINDOW]


def read_manifest():
    """Authoritative selection. Prefer the shipped manifest; fall back to predictions/."""
    man = os.path.join(SEG, "unit_manifest.csv")
    units = []
    if os.path.exists(man):
        for r in csv.DictReader(open(man)):
            widx = int(r["window_index"]) if r["kind"] == "section" and r["window_index"] != "" else -1
            units.append((r["doc_id"], r["kind"], r["parent_sha12"], widx))
    else:
        for f in sorted(glob.glob(os.path.join(PRED, "*.json"))):
            d = json.load(open(f))
            widx = int(d["doc_id"].rsplit("_w", 1)[1]) if d["kind"] == "section" else -1
            units.append((d["doc_id"], d["kind"], d["parent"], widx))
    units.sort(key=lambda u: (0 if u[1] == "tesis" else 1, u[2], u[3]))
    return units


def build():
    tmap, pmap = load_raw()
    units = read_manifest()
    os.makedirs(SEG, exist_ok=True)
    with open(os.path.join(SEG, "combined_texts.jsonl"), "w") as jf, \
         open(os.path.join(SEG, "unit_manifest.csv"), "w", newline="") as mf:
        mw = csv.writer(mf); mw.writerow(["doc_id", "kind", "parent_sha12", "window_index", "char_len"])
        for doc, kind, parent, widx in units:
            T = unit_text(tmap, pmap, kind, parent, widx)
            jf.write(json.dumps({"doc_id": doc, "kind": kind, "parent": parent, "text": T},
                                ensure_ascii=False) + "\n")
            mw.writerow([doc, kind, parent, (widx if kind == "section" else ""), len(T)])
    print("wrote %d units -> data/segmentation/combined_texts.jsonl (+ unit_manifest.csv)" % len(units))
    return units


def emit_all_windows(path):
    """Every 2000-char window of every sentencia + every tesis, BEFORE selection.
    Illustrates the full windowing (8,465 sentencia windows + 446 tesis)."""
    tmap, pmap = load_raw()
    n = 0
    with open(path, "w") as jf:
        for sha, T in tmap.items():
            jf.write(json.dumps({"doc_id": "T_" + sha, "kind": "tesis", "parent": sha, "text": T},
                                ensure_ascii=False) + "\n"); n += 1
        for sha, full in pmap.items():
            nw = (len(full) + WINDOW - 1) // WINDOW
            for w in range(nw):
                win = full[WINDOW * w: WINDOW * w + WINDOW]
                jf.write(json.dumps({"doc_id": "S_%s_w%d" % (sha, w), "kind": "section", "parent": sha,
                                     "window_index": w, "text": win,
                                     "privacy_gate": bool(PRIVACY_GATE.search(win))}, ensure_ascii=False) + "\n")
                n += 1
    print("wrote %d windows (pre-selection) -> %s" % (n, path))


def verify():
    tmap, pmap = load_raw()
    ok = tot = badunits = 0
    for f in sorted(glob.glob(os.path.join(PRED, "*.json"))):
        d = json.load(open(f))
        widx = int(d["doc_id"].rsplit("_w", 1)[1]) if d["kind"] == "section" else -1
        T = unit_text(tmap, pmap, d["kind"], d["parent"], widx)
        bad = False
        for sha, v in d["present"].items():
            for s in v["spans"]:
                tot += 1
                if T[s["char_start"]:s["char_end"]] == s["quote"]: ok += 1
                else: bad = True
        badunits += bad
    print("VERIFY quote-offset exact match: %d/%d (%.4f%%); units with mismatch: %d"
          % (ok, tot, 100.0 * ok / max(tot, 1), badunits))
    return ok == tot


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--emit-all-windows", metavar="OUT.jsonl", default=None)
    a = ap.parse_args()
    if a.emit_all_windows:
        emit_all_windows(a.emit_all_windows)
    else:
        build()
        if a.verify:
            verify()
