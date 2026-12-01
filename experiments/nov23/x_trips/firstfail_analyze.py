"""Task B, analysis: smallest bound at which ESBMC rejects each wrong invariant, combining the
repo's runs (bounds 1,2,5,10,20,50) with the new runs that fill the gaps."""
import json
from collections import Counter, defaultdict

import tools

cases = json.load(open(f"{tools.HERE}/firstfail_cases.json"))
shape = json.load(open(f"{tools.HERE}/loop_shape.json"))
new = defaultdict(dict)
for l in open(f"{tools.HERE}/firstfail_runs.jsonl"):
    r = json.loads(l)
    new[(r["instance"], r["invariant"])].setdefault(r["k"], r["verdict"])   # first run counts


def smallest(p):
    """Returns the smallest rejecting bound (int), 'never' (accepted at 50) or 'no answer'."""
    hi = p["first_rej_repo"]
    if hi is None:
        return "never (accepted at 50)" if p["repo"]["50"] == "ACCEPT" else "no answer at 50"
    runs = new[(p["instance"], p["invariant"])]
    for k in range(p["accept_below"] + 1, hi):
        v = runs.get(k)
        if v == "REJECT":
            return k
        if v != "ACCEPT":
            raise SystemExit(f"gap not filled: {p['instance']} {p['invariant']} k={k} -> {v}")
    return hi


def bucket(s):
    if not isinstance(s, int):
        return s
    if s <= 5:
        return str(s)
    return "6-10" if s <= 10 else "11-20" if s <= 20 else "21-50"


ORDER = ["1", "2", "3", "4", "5", "6-10", "11-20", "21-50", "never (accepted at 50)", "no answer at 50"]


def show(title, counter):
    n = sum(counter.values())
    print(f"{title} (n={n}): " + ", ".join(f"{b}: {counter[b]}" for b in ORDER if counter[b]))


for p in cases:
    p["smallest"] = smallest(p)
    p["capped"] = shape[p["instance"]]["cap"] is not None
json.dump(cases, open(f"{tools.HERE}/firstfail_final.json", "w"), indent=0)

print("== per distinct (loop, invariant) ==")
show("all", Counter(bucket(p["smallest"]) for p in cases))
show("capped loops", Counter(bucket(p["smallest"]) for p in cases if p["capped"]))
show("uncapped loops", Counter(bucket(p["smallest"]) for p in cases if not p["capped"]))
print("== per sampled candidate ==")
samples = [(p, m) for p in cases for m in p["models"]]
show("all", Counter(bucket(p["smallest"]) for p, _ in samples))
show("capped loops", Counter(bucket(p["smallest"]) for p, _ in samples if p["capped"]))
show("uncapped loops", Counter(bucket(p["smallest"]) for p, _ in samples if not p["capped"]))
for m in sorted({m for _, m in samples}):
    show(f"model {m}", Counter(bucket(p["smallest"]) for p, mm in samples if mm == m))
print("== exact smallest bound above 2, per distinct pair ==")
print(sorted(Counter(p["smallest"] for p in cases if isinstance(p["smallest"], int) and p["smallest"] > 2).items()))
for p in cases:
    if isinstance(p["smallest"], int) and p["smallest"] > 5:
        print(" ", p["smallest"], p["instance"], repr(p["invariant"]), len(p["cids"]), "samples")
