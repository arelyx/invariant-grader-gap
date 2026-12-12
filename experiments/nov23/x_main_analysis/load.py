"""Load the repo's candidates and verdicts into one list of rows (same join as src/analyze.py)."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob, json, re, sys
from collections import defaultdict
sys.path.insert(0, _REPO + "/src")
import paths

BOUNDS = [1, 2, 5, 10, 20, 50]


def cap_of(file_name):
    """Loop cap written in the file name (unwindboundN), or None."""
    m = re.search(r"unwindbound(\d+)", file_name)
    return int(m.group(1)) if m else None


def rows():
    inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
    cands = [json.loads(l) for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))) for l in open(p)]
    full = {}
    for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            full[(r["instance"], r["invariant"])] = r
    cheap, secs = defaultdict(dict), defaultdict(dict)
    for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            cheap[r["cid"]][r["k"]] = r["verdict"]
            if not r.get("carried"):
                secs[r["cid"]][r["k"]] = r["seconds"]
    out = []
    for c in cands:
        if not c["valid"]:
            continue
        f = full.get((c["instance"], c["invariant"]), {})
        fc = c.get("full_correct") or f.get("full_correct")
        if fc is None or len(cheap.get(c["cid"], {})) < len(BOUNDS):
            continue
        i = inst[c["instance"]]
        out.append({"cid": c["cid"], "model": c["model"], "batch": c["batch"], "instance": c["instance"],
                    "file": i["file"], "split": i["split"], "invariant": c["invariant"],
                    "full": {"TRUE": "proved", "FALSE": "wrong"}.get(fc, "no answer"),
                    "cheap": cheap[c["cid"]], "secs": secs[c["cid"]], "cap": cap_of(i["file"]),
                    "t_full": c.get("t_correct") or f.get("t_correct")})
    return out
