"""Intervals for the bound-10 accept rate of wrong answers that respect clustering: resample whole
programs with replacement (5,000 times, seed 0), same method as nov23/x_main_analysis/cluster_ci.py.
Three base models, the Coder model alone, and the 11 November data with the pointer cases set
aside and the longer rerun included. AI-drafted. Run from experiments/nov30."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, glob, random, collections
N23 = _REPO + "/experiments/nov23"; REPO = _REPO
J = lambda p: [json.loads(l) for l in open(p)]
trips = {k: v["10"] for k, v in json.load(open(f"{N23}/x_trips/trips_final.json")).items()}
sets = {}
def add(name, inst, acc): sets.setdefault(name, []).append((inst, acc))
for tag, name in (("llama32_1b_f16", "Llama-3.2-1B"), ("qwen25coder15_f16", "Qwen2.5-Coder-1.5B"), ("qwen3_17b_f16", "Qwen3-1.7B (lake)")):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"{N23}/x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"{N23}/x_lake/results/full2x_{tag}.jsonl")}
    k10 = {r["cid"]: r["verdict"] for r in J(f"{N23}/x_lake/results/cheap_{tag}.jsonl") if r["k"] == 10}
    for c in J(f"{N23}/x_lake/results/cand_{tag}.jsonl"):
        k = (c["instance"], c["invariant"])
        if c["valid"] and "FALSE" in (full.get(k), f2.get(k)) and full.get(k) != "TRUE":
            for n in (name, "three base models"): add(n, c["instance"], k10.get(c["cid"]) == "ACCEPT")
full = {}
for p in sorted(glob.glob(f"{REPO}/results/full_*.jsonl")):
    for r in J(p): full[(r["instance"], r["invariant"])] = r["full_correct"]
k10 = {r["cid"]: r["verdict"] for p in sorted(glob.glob(f"{REPO}/results/cheap_*.jsonl")) for r in J(p) if r["k"] == 10}
retry = {(r["instance"], r["invariant"]): r["retry_verdict"] for r in J(f"{N23}/x_undecided/retry.jsonl")}
ptr = {r["cid"] for r in J(f"{N23}/x_pointer/the23.jsonl")}
for p in sorted(glob.glob(f"{REPO}/data/candidates*.jsonl")):
    for c in J(p):
        k = (c["instance"], c["invariant"]); v1 = c.get("full_correct") or full.get(k)
        v = v1 if v1 in ("TRUE", "FALSE") else retry.get(k)
        if c["valid"] and c["cid"] not in ptr and v == "FALSE": add("four Qwen3 models, 11 Nov data", c["instance"], k10.get(c["cid"]) == "ACCEPT")
def boot(rows, reps=5000, seed=0):
    g = collections.defaultdict(lambda: [0, 0])
    for inst, acc in rows:
        f = inst.split("::")[0]; g[f][0] += acc; g[f][1] += 1
    keys = sorted(g); rnd = random.Random(seed); vals = []
    for _ in range(reps):
        x = n = 0
        for f in (rnd.choice(keys) for _ in keys): x += g[f][0]; n += g[f][1]
        vals.append(x / n)
    vals.sort(); return vals[int(0.025 * reps)], vals[int(0.975 * reps)], len(keys), sum(1 for f in keys if g[f][0])
for name, rows in sets.items():
    for lab, rs in (("all loops", rows), ("loops that can pass 10 trips", [r for r in rows if trips[r[0]] == "more"])):
        x = sum(a for _, a in rs); lo, hi, nprog, nhit = boot(rs)
        print(f"{name} | {lab}: {x} of {len(rs)} = {100*x/len(rs):.2f}% | accepted ones sit on {nhit} of {nprog} programs | 95% interval, resampling programs: {100*lo:.2f}% to {100*hi:.2f}%")
