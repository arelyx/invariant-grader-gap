"""For answers accepted at bound 10 and refuted by UAutomizer, find the smallest bound k
at which ESBMC rejects (bound k = every loop makes at most k trips, assertion checked on
trips 1..k of the target loop). Binary search on 11..20 if rejected at 20, else 21..50 if
rejected at 50. Rejection is monotone in k for this check (a violation within k trips is
within k+1 trips). usage: python firsttrip.py <tag> [workers=3]
Appends to firsttrip_<tag>.jsonl, skipping done pairs."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys, threading
sys.path.insert(0, _REPO + "/src")
import paths, queries
from cheap_grader import bounded_check
from concurrent.futures import ThreadPoolExecutor
tag = sys.argv[1]; workers = int(sys.argv[2]) if len(sys.argv) > 2 else 3
I = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
rows = json.load(open(f"answers_{tag}.json"))
out_path = f"firsttrip_{tag}.jsonl"
try: done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(out_path))}
except FileNotFoundError: done = set()
jobs = {}
for r in rows:
    if r["outcome"] == "accepted_refuted" and (r["instance"], r["invariant"]) not in done:
        jobs[(r["instance"], r["invariant"])] = r
lock = threading.Lock(); out = open(out_path, "a")
def one(key):
    r = jobs[key]; i = I[key[0]]
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], key[1])
    if r["k20"] == "REJECT": lo, hi = 11, 20
    elif r["k50"] == "REJECT": lo, hi = 21, 50
    else:
        res = {"first_reject_k": None, "note": f"k20={r['k20']} k50={r['k50']}", "calls": []}
        lo = hi = None
    calls = []
    if lo is not None:
        # invariant: ACCEPT at lo-1, REJECT at hi
        bad = False
        while lo < hi:
            mid = (lo + hi) // 2
            v = bounded_check(q, mid, 60)
            calls.append({"k": mid, "verdict": v["verdict"], "seconds": v["seconds"]})
            if v["verdict"] == "REJECT": hi = mid
            elif v["verdict"] == "ACCEPT": lo = mid + 1
            else: bad = True; break
        res = {"first_reject_k": None if bad else lo, "note": "timeout/error during search" if bad else "", "calls": calls}
    with lock:
        out.write(json.dumps({"instance": key[0], "invariant": key[1], **res}) + "\n"); out.flush()
with ThreadPoolExecutor(workers) as ex: list(ex.map(one, list(jobs)))
print("done", len(jobs))
