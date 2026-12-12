"""Give UAutomizer more time on the invariants it did not decide the first time.

First run used 30 s (easy loops) and 120 s (hard loops). Here: 300 s for every one.
usage: python retry_undecided.py [workers=3] [timeout=300]
Writes retry.jsonl line by line; finished pairs are skipped on restart.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob, json, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/src")
import paths, queries
from full_grader import run_uautomizer

workers = int(sys.argv[1]) if len(sys.argv) > 1 else 3
timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
OUT = "retry.jsonl"

inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
cands = [json.loads(l) for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))) for l in open(p)]
full = {}
for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
    for l in open(p):
        r = json.loads(l)
        full[(r["instance"], r["invariant"])] = r

# first verdict and first time for every valid distinct (loop, invariant)
first = {}
for c in cands:
    if c["valid"]:
        key = (c["instance"], c["invariant"])
        f = full.get(key, {})
        first[key] = (c.get("full_correct") or f.get("full_correct"), c.get("t_correct") or f.get("t_correct"))
todo = [k for k, (v, _) in first.items() if v not in ("TRUE", "FALSE", None)]
try:
    done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError:
    done = set()
todo = [k for k in todo if k not in done]
# easy loops first, so a partial run covers one whole group
todo.sort(key=lambda k: inst[k[0]]["split"] != "easy")
print("undecided distinct pairs still to run:", len(todo), flush=True)
lock, out = threading.Lock(), open(OUT, "a")


def one(key):
    i = inst[key[0]]
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], key[1])
    r = run_uautomizer(q, timeout)
    with lock:
        out.write(json.dumps({"instance": key[0], "invariant": key[1], "split": i["split"],
                              "first_verdict": first[key][0], "first_seconds": first[key][1],
                              "retry_verdict": r["decision"], "retry_seconds": r["seconds"]}) + "\n")
        out.flush()


with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print("done")
