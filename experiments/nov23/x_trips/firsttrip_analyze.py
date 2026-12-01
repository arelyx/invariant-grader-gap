"""Task B, extra: first failing trip t (from firsttrip_runs.jsonl) versus smallest rejecting
bound s (from firstfail_final.json), per distinct (loop, invariant) with s >= 2."""
import json
from collections import Counter, defaultdict

import tools

cases = json.load(open(f"{tools.HERE}/firstfail_final.json"))
runs = defaultdict(dict)
for r in map(json.loads, open(f"{tools.HERE}/firsttrip_runs.jsonl")):
    runs[(r["instance"], r["invariant"])][r["t"]] = r["verdict"]
pairs, bad = Counter(), []
for p in cases:
    s = p["smallest"]
    if not isinstance(s, int):
        continue
    if s == 1:
        pairs[(1, 1)] += 1
        continue
    rr = runs[(p["instance"], p["invariant"])]
    t = next((t for t in range(1, s) if rr.get(t) == "FAILED"), None)
    if t is None:
        if all(rr.get(t) == "SUCCESSFUL" for t in range(1, s)):
            t = s
        else:
            bad.append((p["instance"], p["invariant"], rr))
            continue
    pairs[(s, t)] += 1
    if t != s:
        print(f"s={s} t={t} {p['instance']} {p['invariant'][:70]!r}")
print("(smallest bound s, first failing trip t): count of distinct pairs")
for k in sorted(pairs):
    print(" ", k, pairs[k])
print("pairs with t != s:", sum(v for (s, t), v in pairs.items() if s != t), "of", sum(pairs.values()))
print("pairs not resolved (timeout/error):", len(bad), bad[:5])

# first failing trip t, bucketed, per distinct pair and per sample, capped vs uncapped
shape = json.load(open(f"{tools.HERE}/loop_shape.json"))
tval = {}
for p in cases:
    s = p["smallest"]
    if isinstance(s, int):
        rr = runs[(p["instance"], p["invariant"])]
        tval[(p["instance"], p["invariant"])] = 1 if s == 1 else next((t for t in range(1, s) if rr.get(t) == "FAILED"), s)
for unit in ("distinct pairs", "samples"):
    for g in ("all", "uncapped", "capped"):
        c = Counter()
        for p in cases:
            capped = shape[p["instance"]]["cap"] is not None
            if g != "all" and capped != (g == "capped"):
                continue
            key = tval.get((p["instance"], p["invariant"]), p["smallest"])
            c[key] += 1 if unit == "distinct pairs" else len(p["cids"])
        print(f"first failing trip, {unit}, {g}: n={sum(c.values())}", dict(sorted(c.items(), key=str)))
