"""Task B, step 2: fill the bounds the repo skipped. For each wrong invariant whose repo bracket
is (accepted at lo, rejected at hi) with hi - lo > 1, run ESBMC (usual flags, 30 s) at
lo+1, lo+2, ... and stop at the first REJECT. Appends to firstfail_runs.jsonl; resumable.
usage: python firstfail_run.py [workers=4] [out=firstfail_runs.jsonl] [only_keys_json]"""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import tools

workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
OUT = sys.argv[2] if len(sys.argv) > 2 else f"{tools.HERE}/firstfail_runs.jsonl"
cases = json.load(open(f"{tools.HERE}/firstfail_cases.json"))
if len(sys.argv) > 3:                       # re-run audit: explicit list of [instance, invariant, k]
    jobs = [tuple(x) for x in json.load(open(sys.argv[3]))]
else:
    jobs = None
done = set()
try:
    for l in open(OUT):
        r = json.loads(l)
        done.add((r["instance"], r["invariant"], r["k"]))
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(OUT, "a")
VMAP = {"SUCCESSFUL": "ACCEPT", "FAILED": "REJECT"}


def write(row):
    with lock:
        out.write(json.dumps(row) + "\n")
        out.flush()


def one(p):
    q = tools.inv_query(p["instance"], p["invariant"])
    for k in range(p["accept_below"] + 1, p["first_rej_repo"]):
        if (p["instance"], p["invariant"], k) in done:
            continue
        r = tools.esbmc(q, k, False, 30.0)
        v = VMAP.get(r["verdict"], r["verdict"])
        write({"instance": p["instance"], "invariant": p["invariant"], "k": k, "verdict": v,
               "seconds": r["seconds"], "tail": r["tail"][-400:]})
        if v == "REJECT":
            return


def audit(job):
    iid, inv, k = job
    r = tools.esbmc(tools.inv_query(iid, inv), k, False, 30.0)
    write({"instance": iid, "invariant": inv, "k": k, "verdict": VMAP.get(r["verdict"], r["verdict"]),
           "seconds": r["seconds"], "tail": r["tail"][-400:]})


with ThreadPoolExecutor(workers) as ex:
    if jobs:
        list(ex.map(audit, jobs))
    else:
        list(ex.map(one, [p for p in cases if p["first_rej_repo"]
                          and p["first_rej_repo"] - p["accept_below"] > 1]))
print("done", flush=True)
