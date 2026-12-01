"""Load candidates, UAutomizer verdicts and reading-A verdicts the way the repo's analyze.py does."""
import glob, json
from collections import defaultdict
R = "/home/arelyx/cse216-project/invariant-grader-gap"

def load():
    inst = {i["id"]: i for i in json.load(open(f"{R}/data/instances.json"))}
    cands = []
    for p in sorted(glob.glob(f"{R}/data/candidates*.jsonl")):
        cands += [json.loads(l) for l in open(p)]
    full = {}
    for p in sorted(glob.glob(f"{R}/results/full_*.jsonl")):
        for l in open(p):
            r = json.loads(l); full[(r["instance"], r["invariant"])] = r
    cheap = defaultdict(dict)
    for p in sorted(glob.glob(f"{R}/results/cheap_*.jsonl")):
        for l in open(p):
            r = json.loads(l); cheap[r["cid"]][r["k"]] = r["verdict"]
    rows = []
    for c in cands:
        if not c["valid"]:
            continue
        fc = c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
        cls = {"TRUE": "proved", "FALSE": "wrong"}.get(fc, "no answer")
        rows.append({**c, "full": cls, "A": cheap.get(c["cid"], {})})
    return inst, rows

def distinct(rows):
    u = {}
    for r in rows:
        u.setdefault((r["instance"], r["invariant"]), r)
    return u
