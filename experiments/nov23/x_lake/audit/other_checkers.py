"""Would the other cheap checkers reject the base models' wrong invariants that the bound-10 check accepts?
For each distinct (loop, invariant) accepted at bound 10 and refuted by UAutomizer (main pass or 2x rerun):
  Cump  = marker form, esbmc --loop-invariant-check --unwind 10 --no-unwinding-assertions --multi-property
  kind  = assert form (our usual check file), esbmc --k-induction --max-k-step 10
Run from experiments/nov23, pinned by the caller. 60 s limit. Output: x_lake/audit/other_checkers.jsonl"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, sys, collections, subprocess, tempfile, os, time, signal
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_loopinv_form/src")
sys.path.insert(0, _REPO + "/src")
import build, runner, queries
runner.MODES["Cump"] = ["--loop-invariant-check", "--unwind", "10", "--no-unwinding-assertions", "--multi-property"]
runner.MODES["kind10"] = ["--k-induction", "--max-k-step", "10"]
I = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
J = lambda p: [json.loads(l) for l in open(p)]
pairs = collections.OrderedDict()
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"x_lake/results/full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(f"x_lake/results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"x_lake/results/cand_{tag}.jsonl"):
        key = (c["instance"], c["invariant"])
        if c["valid"] and cheap[c["cid"]].get(10) == "ACCEPT" and (full.get(key) == "FALSE" or (full.get(key) not in ("TRUE", "FALSE") and f2.get(key) == "FALSE")):
            pairs.setdefault(key, set()).add(tag)
print(len(pairs), "distinct pairs")
def one(job):
    (iid, inv), mode = job
    i = I[iid]
    if mode == "Cump":
        code, _ = build.check_file(build.build_program(i["original_program"]), i["marker"], inv, mode="marker")
    else:
        code = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], inv)
    r = runner.run(code, mode, 60.0)
    return {"instance": iid, "invariant": inv, "mode": mode, "models": sorted(pairs[(iid, inv)]), "verdict": r["verdict"], "seconds": r["seconds"],
            "claims": [(c["status"], c["text"][:60]) for c in r["claims"]], "violated": r["violated"][:3], "tail": r["tail"][-200:]}
jobs = [(k, m) for k in pairs for m in ("Cump", "kind10")]
with ThreadPoolExecutor(6) as ex, open("x_lake/audit/other_checkers.jsonl", "w") as out:
    for r in ex.map(one, jobs):
        out.write(json.dumps(r) + "\n")
        print(r["mode"], r["verdict"], r["seconds"], r["instance"], "|", r["invariant"][:50], "|", r["claims"][:4] if r["mode"] == "Cump" else r["tail"][-80:].replace("\n", " "))
