"""Rerun, on a quiet machine, every reading-B run (marker before the loop, plain bounded mode,
bound 10) that timed out on 23 November, and the matching no-candidate runs of the same programs.
Same build and runner code as x_loopinv_form, same 30 s limit. AI-drafted working script.
usage: taskset -c 8-15 python b_rerun.py [workers=8]"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, sys, os, threading
from concurrent.futures import ThreadPoolExecutor
X = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, X + "/src")
import build, data, runner
inst, _ = data.load()
jobs = []
for f, kind in (("B", "marker"), ("B_baseline", "none")):
    for l in open(f"{X}/out/{f}.jsonl"):
        r = json.loads(l)
        if r["mode"] == "B" and r["verdict"] == "TIMEOUT":
            jobs.append((kind, r["instance"], r["invariant"]))
out_path = "b_rerun.jsonl"
done = {(r["kind"], r["instance"], r["invariant"]) for r in map(json.loads, open(out_path))} if os.path.exists(out_path) else set()
jobs = [j for j in jobs if j not in done]
print(len(jobs), "runs to do", flush=True)
lock = threading.Lock(); out = open(out_path, "a")
def one(j):
    kind, ins, inv = j
    if kind == "none":
        i = next(v for v in inst.values() if v["file"] == ins); marker, cand = None, None
    else:
        i = inst[ins]; marker, cand = i["marker"], inv
    code, _ = build.check_file(build.build_program(i["original_program"]), marker, cand, mode=kind)
    res = runner.run(code, "B", 30.0)
    with lock:
        out.write(json.dumps({"kind": kind, "instance": ins, "invariant": inv, "first": "TIMEOUT", **res}) + "\n"); out.flush()
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex:
    list(ex.map(one, jobs))
print("done", flush=True)
