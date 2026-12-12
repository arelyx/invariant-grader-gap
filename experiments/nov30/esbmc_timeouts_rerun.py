"""Rerun, on a quiet machine, every distinct (loop, invariant) pair of the 11 November data whose
bound-10 ESBMC verdict is TIMEOUT (run or carried from a smaller bound). Same flags and 30 s
limit as the repo's cheap grader, bound 10 run directly. AI-drafted working script.
usage: taskset -c 8-15,24-31 <repo venv python> esbmc_timeouts_rerun.py [workers=12]"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_overflow")
import common
common.TMP = os.path.abspath("tmp")
inst = common.instances()
cands, rows = common.load()
pairs = sorted({(r["instance"], r["invariant"]) for r in rows if r["cheap"].get(10) == "TIMEOUT"})
OUT = "esbmc_timeouts_rerun.jsonl"
done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
todo = [p for p in pairs if p not in done]
print(len(pairs), "distinct pairs timed out at bound 10;", len(todo), "to run", flush=True)
lock = threading.Lock(); out = open(OUT, "a")
def mem_ok():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"): return int(l.split()[1]) > 6 * 1024 * 1024
def one(p):
    while not mem_ok(): time.sleep(10)
    r = common.esbmc(common.query(inst, *p), 10)
    with lock:
        out.write(json.dumps({"instance": p[0], "invariant": p[1], "verdict": r["verdict"], "seconds": r["seconds"]}) + "\n"); out.flush()
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 12) as ex: list(ex.map(one, todo))
print("done", flush=True)
