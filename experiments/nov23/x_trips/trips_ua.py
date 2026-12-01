"""Task A, phase 2: UAutomizer (60 s) on the (loop, K) pairs ESBMC left unknown.

Answers are first spread by monotonicity: "more than K trips" at K implies it for every
smaller K, "never more than K" at K implies it for every larger K. Only pairs still unknown
are sent to UAutomizer, in ascending K per loop: TRUE -> never, FALSE -> more.
Only loops whose ESBMC phase is finished are considered.
usage: python trips_ua.py [workers=2] [esbmc_jsonl] [out_jsonl]   (PER_ENTRY=1 for per-entry files)
"""
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import tools

KS = [1, 2, 5, 10, 20, 50]
workers = int(sys.argv[1]) if len(sys.argv) > 1 else 2
ESB = sys.argv[2] if len(sys.argv) > 2 else f"{tools.HERE}/trips_esbmc.jsonl"
OUT = sys.argv[3] if len(sys.argv) > 3 else f"{tools.HERE}/trips_ua.jsonl"
QUERY = tools.trips_query_per_entry if os.environ.get("PER_ENTRY") else tools.trips_query


def load(path):
    try:
        return [json.loads(l) for l in open(path)]
    except FileNotFoundError:
        return []


def infer(answers):
    """answers: {K: 'more'|'never'|other}. Returns {K: 'more'|'never'|'unknown'} for all KS."""
    res = {}
    for K in KS:
        if any(a == "more" and k2 >= K for k2, a in answers.items()):
            res[K] = "more"
        elif any(a == "never" and k2 <= K for k2, a in answers.items()):
            res[K] = "never"
        else:
            res[K] = "unknown"
    return res


def finished(rows):
    return any(r["answer"] == "never" for r in rows) or any(r["K"] == 50 for r in rows)


esb = {}
for r in load(ESB):
    esb.setdefault(r["instance"], []).append(r)
# answers from the wide-unwind ESBMC phase (trips_wide.py), if any, count as ESBMC answers
WIDE = ESB.replace("trips_esbmc", "trips_wide")
for r in load(WIDE):
    if r["answer"] in ("more", "never"):
        esb.setdefault(r["instance"], []).append(r)
ua = {}
for r in load(OUT):
    ua.setdefault(r["instance"], {})[r["K"]] = r
lock = threading.Lock()
out = open(OUT, "a")


def one(iid):
    ans = {r["K"]: r["answer"] for r in esb[iid]}
    for K, r in ua.get(iid, {}).items():
        ans.setdefault(K, "unknown")
        ans[K] = {"TRUE": "never", "FALSE": "more"}.get(r["verdict"], ans[K])
    for K in KS:
        if infer(ans)[K] != "unknown" or K in ua.get(iid, {}):
            continue
        r = tools.uautomizer(QUERY(iid, K), 60.0)
        with lock:
            out.write(json.dumps({"instance": iid, "K": K, **r}) + "\n")
            out.flush()
        ans[K] = {"TRUE": "never", "FALSE": "more"}.get(r["verdict"], ans.get(K, "unknown"))


todo = [i for i, rows in esb.items() if finished(rows)
        and "unknown" in infer({r["K"]: r["answer"] for r in rows}).values()]
print("loops with unknowns", len(todo), flush=True)
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
