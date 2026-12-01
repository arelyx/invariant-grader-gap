"""Task B: ESBMC with the repo's flags plus --ir on every valid distinct (loop, invariant) pair.

usage: python run_ir.py [out=ir_all.jsonl] [workers=5] [timeout=30]
Same skip-ahead logic as src/run_cheap.py: a REJECT or TIMEOUT at k is carried to larger k
(row marked carried=true). One line per (instance, invariant, k). Appends; finished pairs skipped.
"""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

from common import BOUNDS, esbmc, instances, load, query

out_path = sys.argv[1] if len(sys.argv) > 1 else "ir_all.jsonl"
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 5
timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 30.0

inst = instances()
cands, _ = load()
pairs = []
seen = set()
for c in cands:
    if c["valid"] and (c["instance"], c["invariant"]) not in seen:
        seen.add((c["instance"], c["invariant"]))
        pairs.append((c["instance"], c["invariant"]))
done = set()
prev = {}   # (instance, invariant, k) -> row already written, so a restart still carries
try:
    for l in open(out_path):
        r = json.loads(l)
        done.add((r["instance"], r["invariant"], r["k"]))
        prev[(r["instance"], r["invariant"], r["k"])] = r
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(out_path, "a")
print("pairs", len(pairs), "rows done", len(done), flush=True)


def one(key):
    todo = [k for k in BOUNDS if (*key, k) not in done]
    if not todo:
        return
    try:
        q = query(inst, *key)
    except Exception as e:  # instrumentation failure: record, do not guess a verdict
        q, err = None, repr(e)[:300]
    carried = None
    for k in BOUNDS:
        if (*key, k) in prev and prev[(*key, k)]["verdict"] in ("REJECT", "TIMEOUT") and k < min(todo):
            carried = {x: prev[(*key, k)][x] for x in ("verdict", "rc", "warn", "tail")}
    for k in todo:
        if q is None:
            r = {"verdict": "ERROR", "seconds": 0.0, "rc": None, "warn": [err], "tail": ""}
        elif carried:
            r = {**carried, "seconds": 0.0, "carried": True}
        else:
            r = esbmc(q, k, ("--ir",), timeout)
        if r["verdict"] in ("REJECT", "TIMEOUT"):
            carried = r
        with lock:
            out.write(json.dumps({"instance": key[0], "invariant": key[1], "k": k, **r}) + "\n")
            out.flush()


with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, pairs))
print("done", flush=True)
