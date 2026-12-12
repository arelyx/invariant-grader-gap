"""Load candidates, UAutomizer verdicts and reading-A verdicts the way the repo's analyze.py does."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import glob, json
from collections import defaultdict
R = _REPO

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
