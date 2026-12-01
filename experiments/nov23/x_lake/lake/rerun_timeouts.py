"""Re-run every UAutomizer TIMEOUT from a run_full.py output once, with double the time limit.
usage: rerun_timeouts.py <full.jsonl> <out.jsonl> [workers=6]
Writes {instance, invariant, split, full_correct_2x, t_correct_2x, limit_2x}; appends, skips finished."""
import json, sys, threading
from concurrent.futures import ThreadPoolExecutor
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/invariant-grader-gap/src")
import paths, queries
from full_grader import run_uautomizer
src, out_path = sys.argv[1], sys.argv[2]
workers = int(sys.argv[3]) if len(sys.argv) > 3 else 6
LIMIT2 = {"easy": 60, "hard": 240}
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
todo = [r for r in map(json.loads, open(src)) if r["full_correct"] == "TIMEOUT"]
done = set()
try:
    done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(out_path))}
except FileNotFoundError:
    pass
todo = [r for r in todo if (r["instance"], r["invariant"]) not in done]
print("timeouts to re-run", len(todo), flush=True)
lock = threading.Lock(); out = open(out_path, "a")
def one(r):
    i = inst[r["instance"]]
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], r["invariant"])
    rc = run_uautomizer(q, LIMIT2[i["split"]])
    with lock:
        out.write(json.dumps({"instance": r["instance"], "invariant": r["invariant"], "split": i["split"],
                              "full_correct_2x": rc["decision"], "t_correct_2x": rc["seconds"],
                              "limit_2x": LIMIT2[i["split"]]}) + "\n"); out.flush()
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print("done")
