# -*- coding: utf-8 -*-
"""
Necessity-asymmetry orientation diagnostic.

Idea: legal GROUNDING is a necessary-condition relation -- if concept A grounds
concept B, then B is rarely invoked without A, so P(A present | B present) >
P(B present | A present). Orient the edge toward the more-necessary concept.

(1) SYNTHETIC validity: does the rule recover true edge direction, and is it more than
a prevalence artefact? Compare the necessity rule to a PREVALENCE baseline (orient
toward the more-prevalent concept) under two mechanisms: 'necessary' (child needs ALL
parents; legal-grounding-like) and 'sufficient' (child triggered by ANY parent).
(2) REAL: apply to the expert's directed edges over corpus co-occurrence (2806 units,
conf>=0.5), broken down by relation type; compare to appearance-order (0.46) and chance.
No AI attribution.
"""
import json, io, os, glob, warnings, numpy as np
import paths
warnings.filterwarnings("ignore")
rng = np.random.default_rng(0)
RUN = paths.PREDICTIONS
OUT = paths.RESULTS / "step20_necessity_orient.json"

# ---------------- (1) synthetic validity ----------------
def gen_dag(K, p=0.18):
    order = rng.permutation(K); pa = {i: [] for i in range(K)}; edges = []
    for a_i in range(K):
        for b_i in range(a_i+1, K):
            if rng.random() < p:
                u, v = order[a_i], order[b_i]      # u -> v
                pa[v].append(u); edges.append((u, v))
    return order, pa, edges

def sample(K, pa, order, n, mech, base=0.4):
    X = np.zeros((n, K))
    for v in order:
        if not pa[v]:
            X[:, v] = (rng.random(n) < base).astype(float)
        else:
            P = X[:, pa[v]]
            if mech == "necessary":
                gate = (P.sum(1) == len(pa[v]))     # ALL parents
            else:
                gate = (P.sum(1) >= 1)              # ANY parent
            prob = np.where(gate, 0.85, 0.08)
            X[:, v] = (rng.random(n) < prob).astype(float)
    return X

def orient_scores(X):
    n, K = X.shape; pres = X.mean(0)
    co = (X.T @ X)                                  # co-occurrence counts
    return pres, co

def eval_rules(mech, K=12, n=446, M=40):
    nec_ok = prev_ok = tot = 0
    for _ in range(M):
        order, pa, edges = gen_dag(K)
        X = sample(K, pa, order, n, mech)
        pres, co = orient_scores(X)
        for (u, v) in edges:                        # true source u -> v
            cu, cv, cuv = co[u, u], co[v, v], co[u, v]
            if cu == 0 or cv == 0 or cuv == 0: continue
            tot += 1
            p_u_g_v = cuv/cv; p_v_g_u = cuv/cu       # P(u|v), P(v|u)
            nec_src = u if p_u_g_v > p_v_g_u else v  # more-necessary
            prev_src = u if pres[u] > pres[v] else v # more-prevalent
            nec_ok += (nec_src == u); prev_ok += (prev_src == u)
    return {"edges": tot, "necessity_acc": round(nec_ok/max(tot, 1), 3),
            "prevalence_acc": round(prev_ok/max(tot, 1), 3)}

synth = {m: eval_rules(m) for m in ["necessary", "sufficient"]}

# ---------------- (2) real: expert directed edges vs corpus co-occurrence ----------------
c240 = {c["sha"]: c["label"] for c in json.load(io.open(paths.ONTOLOGY, encoding="utf-8"))}
lab2sha = {lab: sha for sha, lab in c240.items()}
units = []
for f in glob.glob(os.path.join(RUN, "*.json")):
    d = json.load(io.open(f, encoding="utf-8"))
    units.append(set(sha for sha, v in d["present"].items() if v.get("confidence", 0) >= 0.5))
def cnt(s): return sum(1 for u in units if s in u)
def cocnt(a, b): return sum(1 for u in units if a in u and b in u)

ann = json.load(io.open(paths.DATA / "orientation" / "expert_graph_annotations.json", encoding="utf-8"))
by_rel = {}; overall = [0, 0, 0]   # agree, tot, ties
rows = []
for t in ann:
    o2l = {c["order"]: c["label"] for c in t["concepts"]}
    for e in t.get("edges", []):
        if e["r"] == "relacionado": continue
        a, b = o2l.get(e["s"]), o2l.get(e["t"])
        sa, sb = lab2sha.get(a), lab2sha.get(b)
        if not sa or not sb: continue
        na, nb, nab = cnt(sa), cnt(sb), cocnt(sa, sb)
        if na == 0 or nb == 0 or nab < 2: continue
        p_a_g_b = nab/nb; p_b_g_a = nab/na
        overall[1] += 1
        r = by_rel.setdefault(e["r"], [0, 0, 0]); r[1] += 1
        if p_a_g_b == p_b_g_a:
            overall[2] += 1; r[2] += 1; continue
        pred_src = a if p_a_g_b > p_b_g_a else b     # source = more-necessary
        ok = (pred_src == a)                          # expert source is a
        overall[0] += ok; r[0] += ok
        rows.append({"src": a, "dst": b, "rel": e["r"], "P(src|dst)": round(p_a_g_b, 2),
                     "P(dst|src)": round(p_b_g_a, 2), "correct": bool(ok)})

def frac(x): return round(x[0]/max(x[1]-x[2], 1), 3)
real = {"testable_edges": overall[1], "ties": overall[2], "agree": overall[0],
        "necessity_acc": frac(overall), "baseline_appearance_order": 0.46, "chance": 0.5,
        "by_relation": {k: {"n": v[1], "acc": frac(v)} for k, v in by_rel.items()},
        "edges": rows}

res = {"synthetic_validity": synth, "real_expert": real}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(res, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps({"synthetic_validity": synth,
                  "real_expert": {k: real[k] for k in real if k != "edges"}}, ensure_ascii=False, indent=2))
