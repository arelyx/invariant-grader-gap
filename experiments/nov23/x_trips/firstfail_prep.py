"""Task B, step 1: from the repo's data, list every wrong invariant (UAutomizer FALSE) with the
bracket the repo gives for its smallest rejecting bound. Writes firstfail_cases.json."""
import glob
import json

import tools

REPO = tools.REPO
BOUNDS = [1, 2, 5, 10, 20, 50]
full = {}
for l in open(f"{REPO}/results/full_w4b8.jsonl"):
    r = json.loads(l)
    full[(r["instance"], r["invariant"])] = r["full_correct"]
cheap = {}
for p in glob.glob(f"{REPO}/results/cheap_*.jsonl"):
    for l in open(p):
        r = json.loads(l)
        cheap.setdefault(r["cid"], {})[r["k"]] = (r["verdict"], bool(r.get("carried")))

cands = []
for p in sorted(glob.glob(f"{REPO}/data/candidates*.jsonl")):
    for l in open(p):
        c = json.loads(l)
        if not c["valid"]:
            continue
        v = c.get("full_correct") or full.get((c["instance"], c["invariant"]))
        if v == "FALSE" and len(cheap.get(c["cid"], {})) == 6:
            cands.append(c)

pairs = {}
for c in cands:
    ch = cheap[c["cid"]]
    first_rej = next((k for k in BOUNDS if ch[k][0] == "REJECT"), None)
    # largest repo bound below first_rej that ESBMC really answered ACCEPT
    lo = max([k for k in BOUNDS if (first_rej is None or k < first_rej) and ch[k][0] == "ACCEPT"],
             default=0)
    key = (c["instance"], c["invariant"])
    p = pairs.setdefault(key, {"instance": c["instance"], "invariant": c["invariant"],
                               "repo": {k: ch[k][0] for k in BOUNDS}, "first_rej_repo": first_rej,
                               "accept_below": lo, "cids": [], "models": []})
    assert p["first_rej_repo"] == first_rej, key   # same pair must have same verdicts
    p["cids"].append(c["cid"])
    p["models"].append(c["model"])
out = list(pairs.values())
json.dump(out, open(f"{tools.HERE}/firstfail_cases.json", "w"), indent=0)
print("wrong samples", len(cands), "distinct pairs", len(out))
gap = [p for p in out if p["first_rej_repo"] and p["first_rej_repo"] - p["accept_below"] > 1]
print("pairs rejected somewhere", sum(p["first_rej_repo"] is not None for p in out),
      "needing new runs", len(gap), "new runs at most", sum(p["first_rej_repo"] - p["accept_below"] - 1 for p in gap))
nonacc = [p for p in out if p["first_rej_repo"] and p["accept_below"] != max([0] + [k for k in BOUNDS if k < p["first_rej_repo"]])]
print("pairs whose bracket has a timeout/error below the first reject", len(nonacc))
