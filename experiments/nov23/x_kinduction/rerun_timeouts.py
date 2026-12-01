"""Coordinator: re-run the max-k 10 timeouts on the quiet machine (the first run, 17:23-17:48, was
made while the machine was overloaded). Same call and 30 s limit. usage: rerun_timeouts.py [workers=5]"""
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import common
cands, full, cheap, cs, inst = common.load()
rs = [r for r in map(json.loads, open("kind_k10.jsonl")) if r["outcome"] == "timeout"]
OUT = "kind_k10_timeout_rerun.jsonl"
done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT))} if os.path.exists(OUT) else set()
lock = threading.Lock(); out = open(OUT, "a")
def one(r):
    if (r["instance"], r["invariant"]) in done: return
    s = common.kind_check(common.build_query(inst, r["instance"], r["invariant"]), 10, 30)
    with lock:
        out.write(json.dumps({"n": r["n"], "instance": r["instance"], "invariant": r["invariant"],
                              "first_step": r["step"], "first_k": r["k"], **s}) + "\n"); out.flush()
print(len(rs), "timeouts,", len(done), "done", flush=True)
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 5) as ex:
    list(ex.map(one, rs))
print("done", flush=True)
