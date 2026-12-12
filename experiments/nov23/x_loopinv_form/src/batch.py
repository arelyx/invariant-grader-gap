"""Batch driver. usage: python src/batch.py <job-set> [workers=3]

job sets:
  baseline   every program once, no candidate, target assertion kept; modes B and B2
  bsample    300 distinct pairs that reading A rejects at k=1 + 100 UAutomizer-proved pairs
             (seed 0); modes B and B2
  C          every valid distinct (loop, invariant) pair; mode C
  C2         same; mode C2
  Cmp        pairs where C left a claim NOT CHECKED; mode C plus --multi-property
  C2nounwind 30 random pairs (seed 2); --loop-invariant without --unwind, to see whether
             --unwind changes anything under --loop-invariant
Results go to out/<mode>.jsonl, one line per run, skipping keys already done.
Raw ESBMC output is kept for the 20 audit pairs (seed 1) in raw/<mode>/.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import hashlib
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

HERE = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, HERE + "/src")
import build  # noqa: E402
import data  # noqa: E402
import runner  # noqa: E402

runner.MODES["Cmp"] = runner.MODES["C"] + ["--multi-property"]
runner.MODES["C2nounwind"] = ["--loop-invariant"]
# added by the coordinator: reading C with a bound of 10 on every loop. Without a bound, ESBMC
# unwinds the other loops of the program (the ones that carry no marker) forever, which is what
# made 1,147 of the first 2,177 C runs time out.
runner.MODES["Cu"] = ["--loop-invariant-check", "--unwind", "10", "--no-unwinding-assertions"]

jobset = sys.argv[1]
workers = int(sys.argv[2]) if len(sys.argv) > 2 else 3
inst, rows = data.load()
uniq = data.distinct(rows)
keys = sorted(uniq)


def bsample():
    rej = [k for k in keys if uniq[k]["A"].get(1) == "REJECT"]
    prv = [k for k in keys if uniq[k]["full"] == "proved"]
    rnd = random.Random(0)
    s1 = rnd.sample(rej, 300)
    s2 = rnd.sample([k for k in prv if k not in set(s1)], 100)
    return s1, s2


AUDIT = set(random.Random(1).sample(keys, 20))
BASE_AUDIT = set(random.Random(1).sample(sorted({i["file"] for i in inst.values()}), 20))

jobs = []   # (mode, key, kind) where key is (instance, invariant) or ("FILE", file)
if jobset == "baseline":
    files = sorted({i["file"] for i in inst.values()})
    jobs = [(m, ("FILE", f), "none") for m in ("B", "B2") for f in files]
elif jobset == "bsample":
    s1, s2 = bsample()
    jobs = [(m, k, "marker") for m in ("B", "B2") for k in s1 + s2]
elif jobset == "C":
    jobs = [("C", k, "marker") for k in keys]
elif jobset == "Cump":
    # bounded reading C with --multi-property on every pair, so that the base case, the inductive
    # step and the program's own assertion each get a verdict (without it ESBMC stops at the first failure)
    runner.MODES["Cump"] = runner.MODES["Cu"] + ["--multi-property"]
    jobs = [("Cump", k, "marker") for k in keys]
elif jobset == "Cu":
    jobs = [("Cu", k, "marker") for k in keys]
elif jobset == "C2":
    # restarted session, CPU limit: C2 on a random 500 distinct pairs (seed 0)
    jobs = [("C2", k, "marker") for k in random.Random(0).sample(keys, 500)]
elif jobset == "Cmp":
    todo = []
    for l in open(f"{HERE}/out/C.jsonl"):
        r = json.loads(l)
        if any(c["status"] == "NOT CHECKED" for c in r["claims"]):
            todo.append((r["instance"], r["invariant"]))
    jobs = [("Cmp", k, "marker") for k in sorted(set(todo))]
elif jobset == "C2nounwind":
    jobs = [("C2nounwind", k, "marker") for k in random.Random(2).sample(keys, 30)]
else:
    raise SystemExit("unknown job set")

done = set()
for m in {j[0] for j in jobs}:
    p = f"{HERE}/out/{m}{'_baseline' if jobset == 'baseline' else ''}.jsonl"
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            done.add((m, r["instance"], r["invariant"]))
jobs = [j for j in jobs if (j[0], *j[1]) not in done]
print(f"{jobset}: {len(jobs)} runs to do", flush=True)

lock = threading.Lock()
progs = {}
handles = {}


def prog_for(file_name, text):
    with lock:
        if file_name not in progs:
            progs[file_name] = build.build_program(text)
        return progs[file_name]


def mem_ok():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"):
            return int(l.split()[1]) > 4 * 1024 * 1024
    return True


def one(job):
    mode, key, kind = job
    while not mem_ok():
        time.sleep(20)
    if key[0] == "FILE":
        i = next(v for v in inst.values() if v["file"] == key[1])
        marker, inv = None, None
    else:
        i = inst[key[0]]
        marker, inv = i["marker"], key[1]
    rec = {"mode": mode, "instance": key[0] if key[0] != "FILE" else key[1],
           "invariant": inv if inv is not None else "", "kind": kind}
    try:
        p = prog_for(i["file"], i["original_program"])
        code, where = build.check_file(p, marker, inv, mode=kind)
    except Exception as e:  # build failure: never a verdict
        rec.update({"verdict": "BUILD_ERROR", "seconds": 0, "error": repr(e)[:300]})
        where = None
    else:
        keep = None
        if key in AUDIT or (kind == "none" and key[1] in BASE_AUDIT):
            os.makedirs(f"{HERE}/raw/{mode}", exist_ok=True)
            keep = f"{HERE}/raw/{mode}/{hashlib.md5(repr(key).encode()).hexdigest()[:10]}.txt"
        res = runner.run(code, mode, 30.0, keep=keep)
        rec.update(res)
        rec["where"] = where
        if keep:
            rec["raw"] = keep
    path = f"{HERE}/out/{mode}{'_baseline' if jobset == 'baseline' else ''}.jsonl"
    with lock:
        if path not in handles:
            handles[path] = open(path, "a")
        handles[path].write(json.dumps(rec) + "\n")
        handles[path].flush()


with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, jobs))
print("done", flush=True)
