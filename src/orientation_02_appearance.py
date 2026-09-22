# -*- coding: utf-8 -*-
"""
Appearance-order orientation diagnostic.

Constraint-based discovery returns a mostly-unoriented skeleton (Markov
equivalence: PC/FCI orient only v-structures + Meek rules). We use the expert
directed edges to test whether the natural observational orienter --- redactional
(appearance) order --- recovers the expert's arrow directions.

Metric: for each directed expert edge (src->dst) in a ruling, is first(src) <
first(dst)? Chance = 0.5. It also loads the corpus-precedence diagnostic.
"""
import json, io, os, math
import paths

ANN = paths.DATA / "orientation" / "expert_graph_annotations.json"
S14 = paths.RESULTS / "step14_seq_diagnostic.json"
OUT = paths.RESULTS / "step16_orientation.json"

ann = json.load(io.open(ANN, encoding="utf-8"))
conc = disc = tie = 0
per = []
for t in ann:
    first = {c["order"]: c.get("first") for c in t["concepts"]}
    a = b = c = 0
    for e in t.get("edges", []):
        if e["r"] == "relacionado":
            continue
        fs, fd = first.get(e["s"]), first.get(e["t"])
        if fs is None or fd is None:
            continue
        if fs < fd: conc += 1; a += 1
        elif fs > fd: disc += 1; b += 1
        else: tie += 1; c += 1
    per.append({"doc_id": t["doc_id"], "concordant": a, "discordant": b, "ties": c})

n_dir = conc + disc + tie
n_eff = conc + disc                      # excluding ties
# two-sided binomial vs 0.5
k = max(conc, disc)
pval = min(1.0, 2 * sum(math.comb(n_eff, i) * 0.5 ** n_eff for i in range(k, n_eff + 1))) if n_eff else None

corpus = json.load(io.open(S14, encoding="utf-8"))["corpus_precedence_vs_expert_direction"]

res = {
  "within_tesis_order_orientation": {
     "directed_edges": n_dir, "concordant": conc, "discordant": disc, "ties": tie,
     "concordance_excl_ties": round(conc / n_eff, 3) if n_eff else None,
     "binomial_p_vs_0.5": round(pval, 3) if pval is not None else None,
     "per_tesis": per},
  "corpus_precedence_order_orientation": corpus,
  "interpretation": ("Appearance/redactional order recovers expert arrow direction at "
     "~chance (within-tesis %d/%d=%.0f%%; corpus %d/%d=%.0f%%). Order works on the linear "
     "causal-chain ruling and inverts on the dialectical one (title=holding, recite-then-"
     "reject). Orientation therefore cannot be inferred from observational text order; "
     "PC/FCI leave the skeleton unoriented -> the honest object stays a Pearl level-1 "
     "unoriented dependence graph.") % (conc, n_eff, 100*conc/max(n_eff,1),
        corpus["agree"], corpus["testable"], 100*corpus["agree"]/max(corpus["testable"],1)),
}
json.dump(res, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
