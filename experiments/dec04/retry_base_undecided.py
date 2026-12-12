"""4 December (AI-drafted). Give UAutomizer 300 s on the base-model invariants still undecided after the
first run (30 s / 120 s) and the double-limit rerun (60 s / 240 s). Same limit and code path as
nov23/x_undecided/retry_undecided.py, which did this for the 11 November data.
usage: python retry_base_undecided.py [workers=6] [timeout=300]   (writes retry_base.jsonl, skips finished)"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/src")
import paths, queries
from full_grader import run_uautomizer
R = _REPO + "/experiments/nov23/x_lake/results"
TAGS = ["llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"]
workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
OUT = "retry_base.jsonl"
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
final, answers = {}, {}
for t in TAGS:
    for r in map(json.loads, open(f"{R}/full_{t}.jsonl")):
        final[(r["instance"], r["invariant"])] = r["full_correct"]
    for r in map(json.loads, open(f"{R}/full2x_{t}.jsonl")):
        final[(r["instance"], r["invariant"])] = r["full_correct_2x"]
    for c in map(json.loads, open(f"{R}/cand_{t}.jsonl")):
        if c["valid"]:
            k = (c["instance"], c["invariant"]); answers[k] = answers.get(k, 0) + 1
todo = [k for k in answers if final.get(k) not in ("TRUE", "FALSE")]
print("undecided answers:", sum(answers[k] for k in todo), "distinct pairs:", len(todo),
      "| verdict before:", {v: sum(1 for k in todo if final.get(k) == v) for v in set(final.get(k) for k in todo)}, flush=True)
try:
    done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError:
    done = set()
todo = [k for k in todo if k not in done]
todo.sort(key=lambda k: inst[k[0]]["split"] != "easy")
print("to run:", len(todo), flush=True)
if "--count" in sys.argv: sys.exit()
lock, out = threading.Lock(), open(OUT, "a")
def one(key):
    i = inst[key[0]]
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], key[1])
    r = run_uautomizer(q, timeout)
    with lock:
        out.write(json.dumps({"instance": key[0], "invariant": key[1], "split": i["split"], "before": final.get(key),
                              "retry_verdict": r["decision"], "retry_seconds": r["seconds"]}) + "\n"); out.flush()
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, todo))
print("done")
