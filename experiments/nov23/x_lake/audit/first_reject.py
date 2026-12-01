"""For each wrong answer of the lake models: the smallest of the six bounds at which ESBMC rejects it.
Wrong = refuted in the main pass or the longer-limit rerun. Run from experiments/nov23."""
import json, collections
K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]
tot = collections.Counter(); per = {}
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"x_lake/results/full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(f"x_lake/results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    c = collections.Counter()
    for r in J(f"x_lake/results/cand_{tag}.jsonl"):
        if not r["valid"]: continue
        key = (r["instance"], r["invariant"])
        if not (full.get(key) == "FALSE" or (full.get(key) not in ("TRUE", "FALSE") and f2.get(key) == "FALSE")): continue
        ch = cheap[r["cid"]]
        pat = [ch.get(k) for k in K]
        if "REJECT" in pat:
            i = pat.index("REJECT")
            c["no answer below the rejecting bound" if any(p != "ACCEPT" for p in pat[:i]) else f"first rejected at {K[i]}"] += 1
        elif all(p == "ACCEPT" for p in pat): c["accepted at all six"] += 1
        else: c["no rejection, some no answer"] += 1
    print(tag, sum(c.values()), dict(sorted(c.items(), key=lambda x: str(x))))
    tot += c
    per[tag] = dict(c)
print("all three", sum(tot.values()), dict(tot))
per["all"] = dict(tot); json.dump(per, open("x_lake/audit/first_reject.json", "w"), indent=1)
