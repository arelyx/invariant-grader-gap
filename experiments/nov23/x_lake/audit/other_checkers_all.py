"""Reading C (bounded, per-claim) and k-induction on every distinct valid (loop, invariant) pair of the
three base models. Same commands as x_loopinv_form (mode Cump) and x_kinduction (max-k-step 10), 30 s limit.
  Cump   = marker form: esbmc --loop-invariant-check --unwind 10 --no-unwinding-assertions --multi-property
  kind10 = assert form: esbmc --k-induction --max-k-step 10
usage (from experiments/nov23): python x_lake/audit/other_checkers_all.py [workers]
Output: x_lake/audit/other_checkers_all.jsonl, resumable."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, sys, collections, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_loopinv_form/src")
sys.path.insert(0, _REPO + "/src")
import build, runner, queries
runner.MODES["Cump"] = ["--loop-invariant-check", "--unwind", "10", "--no-unwinding-assertions", "--multi-property"]
runner.MODES["kind10"] = ["--k-induction", "--max-k-step", "10"]
I = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
pairs = collections.OrderedDict()
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    for l in open(f"x_lake/results/cand_{tag}.jsonl"):
        c = json.loads(l)
        if c["valid"]: pairs.setdefault((c["instance"], c["invariant"]), None)
OUT = "x_lake/audit/other_checkers_all.jsonl"
done = set()
try: done = {(r["instance"], r["invariant"], r["mode"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError: pass
jobs = [(k, m) for m in ("Cump", "kind10") for k in pairs if (*k, m) not in done]
print("distinct valid pairs", len(pairs), "runs to do", len(jobs), flush=True)
lock = threading.Lock(); out = open(OUT, "a"); progs = {}
def one(job):
    (iid, inv), mode = job; i = I[iid]
    rec = {"instance": iid, "invariant": inv, "mode": mode}
    try:
        if mode == "Cump":
            with lock:
                if i["file"] not in progs: progs[i["file"]] = build.build_program(i["original_program"])
            code, _ = build.check_file(progs[i["file"]], i["marker"], inv, mode="marker")
        else:
            code = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], inv)
    except Exception as e:
        rec.update(verdict="BUILD_ERROR", seconds=0, error=repr(e)[:200])
    else:
        r = runner.run(code, mode, 30.0)
        rec.update(verdict=r["verdict"], seconds=r["seconds"], claims=[(c["status"], c["text"][:70]) for c in r["claims"]],
                   violated=r["violated"][:3], tail=r["tail"][-300:])
    with lock: out.write(json.dumps(rec) + "\n"); out.flush()
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex: list(ex.map(one, jobs))
print("done", flush=True)
