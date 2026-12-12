import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import sys, json, glob
from collections import defaultdict
from pathlib import Path
REPO = Path(_REPO)
sys.path.insert(0, str(REPO / "src"))
import paths
HERE = Path(__file__).resolve().parent
paths.TMP = HERE / "tmp"   # keep temp files out of the repo
BOUNDS = [1, 2, 5, 10, 20, 50]

def load_repo():
    cands = []
    for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))):
        cands += [json.loads(l) for l in open(p)]
    full = {}
    for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
        for l in open(p):
            r = json.loads(l); full[(r["instance"], r["invariant"])] = r
    cheap = defaultdict(dict)
    for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
        for l in open(p):
            r = json.loads(l); cheap[r["cid"]][r["k"]] = r["verdict"]
    inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
    return cands, full, cheap, inst

def full_of(c, full):
    return c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
