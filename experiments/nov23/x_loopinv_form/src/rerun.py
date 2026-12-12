"""Audit: re-run 10 recorded cases per given mode (seed 3) and compare verdicts.
usage: python src/rerun.py B B2 C C2"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json
import random
import sys

HERE = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, HERE + "/src")
import build  # noqa: E402
import data  # noqa: E402
import runner  # noqa: E402
runner.MODES["Cu"] = ["--loop-invariant-check", "--unwind", "10", "--no-unwinding-assertions"]
runner.MODES["Cump"] = runner.MODES["Cu"] + ["--multi-property"]
N = int(__import__("os").environ.get("N", "10"))

inst, _ = data.load()
out = open(f"{HERE}/out/rerun.jsonl", "a")
for m in sys.argv[1:]:
    rs = [json.loads(l) for l in open(f"{HERE}/out/{m}.jsonl")]
    rs = [r for r in rs if r["verdict"] != "BUILD_ERROR"]
    for r in random.Random(3).sample(rs, N):
        i = inst[r["instance"]]
        p = build.build_program(i["original_program"])
        code, _ = build.check_file(p, i["marker"], r["invariant"])
        x = runner.run(code, m, 30.0)
        rec = {"mode": m, "instance": r["instance"], "invariant": r["invariant"],
               "first": r["verdict"], "again": x["verdict"], "s1": r["seconds"], "s2": x["seconds"],
               "claims_same": [(c["status"], c["text"]) for c in r["claims"]] == [(c["status"], c["text"]) for c in x["claims"]]}
        out.write(json.dumps(rec) + "\n"); out.flush()
        print(rec, flush=True)
