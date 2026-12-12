"""Bound-10 false accepts, split by the trip cap written into the file name.

Files named ..._unwindboundN... contain a counter that stops the loop after N trips.
Reads only the repo's data/ and results/ files (same joins as src/analyze.py).
usage: python capped_split.py
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob
import json
import re
from collections import Counter

REPO = _REPO

# 1. The cap of each loop, taken from its file name (None = no cap).
def cap_of(file_name):
    m = re.search(r"_unwindbound(\d+)", file_name)
    return int(m.group(1)) if m else None

loops = json.load(open(f"{REPO}/data/instances.json"))
cap = {i["id"]: cap_of(i["file"]) for i in loops}
print("loops per cap:", dict(Counter("none" if c is None else c for c in cap.values())))

# 2. UAutomizer verdicts. The "single" batch carries them in the candidate rows;
#    the w4b8 batch keeps them in results/full_w4b8.jsonl, keyed by (loop, invariant).
full = {}
for line in open(f"{REPO}/results/full_w4b8.jsonl"):
    r = json.loads(line)
    full[(r["instance"], r["invariant"])] = r["full_correct"]

# 3. ESBMC verdicts: one row per (candidate id, bound).
esbmc = {}
for path in glob.glob(f"{REPO}/results/cheap_*.jsonl"):
    for line in open(path):
        r = json.loads(line)
        esbmc.setdefault(r["cid"], {})[r["k"]] = r["verdict"]

# 4. Wrong invariants: valid C, UAutomizer said FALSE, ESBMC ran at all six bounds.
wrong = []
for path in glob.glob(f"{REPO}/data/candidates*.jsonl"):
    for line in open(path):
        c = json.loads(line)
        if not c["valid"]:
            continue
        verdict = c.get("full_correct") or full.get((c["instance"], c["invariant"]))
        if verdict == "FALSE" and len(esbmc.get(c["cid"], {})) == 6:
            wrong.append(c)
print("wrong invariants:", len(wrong))

# 5. Put each wrong invariant in one of three groups and count bound-10 accepts.
def group(c):
    n = cap[c["instance"]]
    if n is None:
        return "no cap"
    return "cap <= 10" if n <= 10 else "cap > 10"

total, accepted = Counter(), Counter()
for c in wrong:
    g = group(c)
    total[g] += 1
    accepted[g] += esbmc[c["cid"]][10] == "ACCEPT"

for g in ("no cap", "cap <= 10", "cap > 10"):
    print(f"{g:10s} accepted at bound 10: {accepted[g]} of {total[g]}")
