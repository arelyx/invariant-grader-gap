"""Load the repo's existing candidates and verdicts, joined the same way src/analyze.py does it.

rows(): one dict per valid candidate graded by both tools, with
  full  = UAutomizer decision (TRUE/FALSE/UNKNOWN/TIMEOUT/ERROR), cls = proved/wrong/no answer,
  cheap = {k: ESBMC verdict}
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob
import json
from collections import defaultdict

REPO = _REPO
BOUNDS = [1, 2, 5, 10, 20, 50]


def full_class(d):
    return {"TRUE": "proved", "FALSE": "wrong"}.get(d, "no answer")


def load(cand_paths, full_paths, cheap_paths):
    cands = []
    for p in cand_paths:
        cands += [json.loads(l) for l in open(p)]
    full = {}
    for p in full_paths:
        for l in open(p):
            r = json.loads(l)
            full[(r["instance"], r["invariant"])] = r
    cheap = defaultdict(dict)
    for p in cheap_paths:
        for l in open(p):
            r = json.loads(l)
            cheap[r["cid"]][r["k"]] = r["verdict"]
    rows = []
    for c in cands:
        if not c["valid"]:
            continue
        fc = c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
        if fc is None or len(cheap.get(c["cid"], {})) < len(BOUNDS):
            continue
        rows.append({**c, "full": fc, "cls": full_class(fc), "cheap": dict(cheap[c["cid"]])})
    return cands, rows


def existing():
    return load(sorted(glob.glob(f"{REPO}/data/candidates*.jsonl")),
                sorted(glob.glob(f"{REPO}/results/full_*.jsonl")),
                sorted(glob.glob(f"{REPO}/results/cheap_*.jsonl")))
