# -*- coding: utf-8 -*-
"""
Redactional-order sequence diagnostic.

Question: does the redactional ORDER of concept activations in SCJN rulings carry
structure beyond chance, and does that order-structure equal the expert REASONING
direction?  Three graphs over one vocabulary:
  G1 co-occurrence dependency (Paper 2, elsewhere), G2 redactional precedence (here),
  G3 expert reasoning (data/annotations.json benchmark).

Data: run240 section predictions (150 sentencias, ordered windows), concepts conf>=0.6.
Writes the machine-readable sequence diagnostic used by the manuscript.
Nulls: order-shuffle within document (precedence, position), section-shuffle (reactivation).
No AI attribution anywhere.
"""
import json, glob, io, re, collections, math, random, os
import paths

RUN = paths.PREDICTIONS
ANN = paths.DATA / "orientation" / "expert_graph_annotations.json"
OUT = paths.RESULTS / "step14_seq_diagnostic.json"
CONF = 0.6
MINN = 10          # min ordered co-occurrences to test a pair
PREV = 8           # keep concepts appearing in >= PREV sentencias

c240 = json.load(io.open(paths.ONTOLOGY, encoding="utf-8"))
lab2sha = {c["label"]: c["sha"] for c in c240}

# ---- build ordered activation sequences per sentencia (section granularity) ----
secs = collections.defaultdict(list)
for f in glob.glob(os.path.join(RUN, "*.json")):
    d = json.load(io.open(f, encoding="utf-8"))
    if d["kind"] != "section":
        continue
    m = re.search(r"_w(\d+)$", d["doc_id"]); wi = int(m.group(1)) if m else 0
    concs = {}
    for sha, v in d["present"].items():
        if v.get("confidence", 0) < CONF:
            continue
        starts = [sp.get("char_start", 0) for sp in v.get("spans", []) if isinstance(sp, dict)]
        concs[sha] = min(starts) if starts else 0
    secs[d["parent"]].append((wi, concs))

docseq, docsections = [], []
for p, lst in secs.items():
    lst.sort(key=lambda x: x[0])
    docsections.append([set(c.keys()) for _, c in lst])
    seen, order = set(), []
    for wi, concs in lst:
        for sha in sorted(concs, key=lambda s: concs[s]):
            if sha not in seen:
                seen.add(sha); order.append(sha)
    docseq.append(order)

prev = collections.Counter()
for o in docseq:
    for s in set(o):
        prev[s] += 1
KEEP = set(s for s, c in prev.items() if c >= PREV)

def precedence(seqs):
    pre = collections.Counter()
    for o in seqs:
        oo = [s for s in o if s in KEEP]
        for i in range(len(oo)):
            for j in range(i + 1, len(oo)):
                pre[(oo[i], oo[j])] += 1
    return pre

def frac_sig(pre):
    pairs = set(frozenset(k) for k in pre if len(set(k)) == 2)
    sig = tot = 0; asy = []
    for fs in pairs:
        a, b = tuple(fs)
        nab, nba = pre.get((a, b), 0), pre.get((b, a), 0); n = nab + nba
        if n < MINN:
            continue
        tot += 1; k = max(nab, nba)
        pval = min(1.0, 2 * sum(math.comb(n, i) * 0.5 ** n for i in range(k, n + 1)))
        asy.append(abs(nab - nba) / n)
        if pval < 0.05:
            sig += 1
    return tot, sig, (sum(asy) / len(asy) if asy else 0.0)

pre = precedence(docseq)
tot, sig, masy = frac_sig(pre)
random.seed(1)
nullseqs = [random.sample(o, len(o)) for o in docseq]
ntot, nsig, nmasy = frac_sig(precedence(nullseqs))

# ---- corpus precedence vs expert direction ----
gt = json.load(io.open(ANN, encoding="utf-8"))
agree = ntest = ties = miss = 0
for t in gt:
    o2l = {c["order"]: c["label"] for c in t["concepts"]}
    for e in t.get("edges", []):
        if e["r"] == "relacionado":
            continue
        a = lab2sha.get(o2l.get(e["s"])); b = lab2sha.get(o2l.get(e["t"]))
        if not a or not b:
            miss += 1; continue
        nab, nba = pre.get((a, b), 0), pre.get((b, a), 0)
        if nab + nba < 5:
            miss += 1; continue
        ntest += 1
        if nab > nba: agree += 1
        elif nab == nba: ties += 1

# ---- reactivation ----
def react_rate(sl):
    r = a = 0
    for ss in sl:
        ss = [s & KEEP for s in ss]
        for sha in KEEP:
            idxs = [i for i, s in enumerate(ss) if sha in s]
            if not idxs:
                continue
            a += 1
            if any(idxs[k + 1] - idxs[k] > 1 for k in range(len(idxs) - 1)):
                r += 1
    return r, a
r, a = react_rate(docsections)
random.seed(2)
rn, an = react_rate([random.sample(ss, len(ss)) for ss in docsections])

# ---- positional MI(concept ; tercile) ----
cell = collections.Counter(); cpos = collections.Counter(); posc = collections.Counter(); N = 0
for o in docseq:
    oo = [s for s in o if s in KEEP]; L = len(oo)
    if L < 3:
        continue
    for rank, s in enumerate(oo):
        ter = 0 if rank < L / 3 else (1 if rank < 2 * L / 3 else 2)
        cell[(s, ter)] += 1; cpos[s] += 1; posc[ter] += 1; N += 1
def MI(cell):
    mi = 0.0
    for (s, ter), n in cell.items():
        pxy = n / N; px = cpos[s] / N; py = posc[ter] / N
        mi += pxy * math.log2(pxy / (px * py))
    return mi
mi = MI(cell)
random.seed(3)
allter = []
for (s, ter), n in cell.items():
    allter += [ter] * n
random.shuffle(allter)
celln = collections.Counter(); i = 0
for o in docseq:
    oo = [s for s in o if s in KEEP]; L = len(oo)
    if L < 3:
        continue
    for rank, s in enumerate(oo):
        celln[(s, allter[i])] += 1; i += 1
min_ = MI(celln)

res = {
  "params": {"conf": CONF, "min_pair_n": MINN, "keep_prevalence": PREV},
  "corpus": {"sentencias": len(docseq), "vocab_kept": len(KEEP),
             "mean_seq_len": round(sum(len([s for s in o if s in KEEP]) for o in docseq)/len(docseq),2)},
  "precedence_asymmetry": {"pairs_tested": tot, "sig_real": sig, "sig_real_frac": round(sig/max(tot,1),3),
                            "sig_null": nsig, "sig_null_frac": round(nsig/max(ntot,1),3),
                            "mean_abs_asym_real": round(masy,3), "mean_abs_asym_null": round(nmasy,3)},
  "corpus_precedence_vs_expert_direction": {"testable": ntest, "agree": agree,
                            "agree_frac": round(agree/max(ntest,1),3), "ties": ties, "untestable": miss},
  "reactivation": {"real_frac": round(r/max(a,1),3), "null_frac": round(rn/max(an,1),3),
                   "n_activations": a},
  "position_mi_bits": {"real": round(mi,4), "null": round(min_,4), "max": round(math.log2(3),3)},
}
json.dump(res, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
