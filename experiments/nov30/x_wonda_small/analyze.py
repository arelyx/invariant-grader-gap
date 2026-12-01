"""Counts for the Wonda Qwen3-0.6B run of 30 November (AI-drafted). Reads results/*.jsonl in this folder.
Run from this folder: python3 analyze.py"""
import json, collections
tag = "wonda06_f16"; K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]
cand = J(f"results/cand_{tag}.jsonl")
valid = [c for c in cand if c["valid"]]
print("answers:", len(cand), "of 2896 | loops:", len({c["instance"] for c in cand}), "of 362 | usable (valid):", len(valid))
cheap = collections.defaultdict(dict)
for r in J(f"results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
cov = sum(len(cheap.get(c["cid"], {})) == 6 for c in valid)
print("ESBMC: usable answers with a row at all six bounds:", cov, "of", len(valid))
for k in K:
    print(f"  bound {k}:", dict(collections.Counter(cheap.get(c["cid"], {}).get(k, "not run") for c in valid)))
full = {}
try:
    for r in J(f"results/full_{tag}.jsonl"):   # 29+ pairs were run twice; keep a decided verdict if there is one
        k = (r["instance"], r["invariant"])
        if full.get(k) not in ("TRUE", "FALSE"): full[k] = r["full_correct"]
except FileNotFoundError: pass
def v(c): return full.get((c["instance"], c["invariant"]), "not run")
acc = [c for c in valid if cheap.get(c["cid"], {}).get(10) == "ACCEPT"]
rest = [c for c in valid if cheap.get(c["cid"], {}).get(10) != "ACCEPT"]
ca, cr = collections.Counter(v(c) for c in acc), collections.Counter(v(c) for c in rest)
print("UAutomizer on the", len(acc), "answers accepted at bound 10:", dict(ca), "| decided (TRUE or FALSE):", ca["TRUE"] + ca["FALSE"])
print("UAutomizer on the other", len(rest), "usable answers:", dict(cr))
wrong = [c for c in valid if v(c) == "FALSE"]
print("wrong (UAutomizer FALSE) so far:", len(wrong), "| accepted at each bound:", {k: sum(cheap.get(c["cid"], {}).get(k) == "ACCEPT" for c in wrong) for k in K})
w10 = [c for c in wrong if cheap.get(c["cid"], {}).get(10) == "ACCEPT"]
print("wrong and accepted at bound 10:", len(w10), "answers,", len({(c["instance"], c["invariant"]) for c in w10}), "distinct")
for (i, inv), n in sorted(collections.Counter((c["instance"], c["invariant"]) for c in w10).items()):
    cid = next(c["cid"] for c in w10 if (c["instance"], c["invariant"]) == (i, inv))
    print(f"  x{n} {''.join(cheap[cid].get(k, '?')[0] for k in K)} {i} | {inv[:110]}")
