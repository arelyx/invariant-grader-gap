"""Re-run one (loop, invariant) with ESBMC at given bounds and UAutomizer, keeping full outputs.
usage: audit_one.py <outdir> <instance> <invariant> <k,k,...>"""
import os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/invariant-grader-gap/src")
import json, paths, queries, cheap_grader
out, iid, inv, ks = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], [int(k) for k in sys.argv[4].split(",")]
os.makedirs(out, exist_ok=True)
i = {d["id"]: d for d in json.load(open(paths.DATA / "instances.json"))}[iid]
q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], inv)
src = os.path.join(out, "query.c"); open(src, "w").write(cheap_grader.PRELUDE + q)
for k in ks:
    t0 = time.monotonic()
    p = subprocess.run([str(paths.ESBMC), src, "--unwind", str(k), *cheap_grader.FLAGS], capture_output=True, text=True, timeout=120)
    open(os.path.join(out, f"esbmc_k{k}.txt"), "w").write(p.stdout + p.stderr)
    o = p.stdout + p.stderr; v = "ACCEPT" if "VERIFICATION SUCCESSFUL" in o else "REJECT" if "VERIFICATION FAILED" in o else "ERROR"
    print(f"esbmc k={k} {v} {time.monotonic()-t0:.1f}s")
uq = os.path.join(out, "ua"); os.makedirs(uq, exist_ok=True); open(os.path.join(uq, "prog.c"), "w").write(q)
env = dict(os.environ, PATH=str(paths.ULTIMATE.parent) + os.pathsep + os.environ["PATH"])
t0 = time.monotonic()
p = subprocess.run(["python3", str(paths.ULTIMATE), "--spec", str(paths.PRP), "--architecture", "32bit", "--file", os.path.join(uq, "prog.c"),
                    "--full-output", "--witness-dir", uq, "--witness-name", "w"], cwd=uq, env=env, capture_output=True, text=True, timeout=300)
open(os.path.join(uq, "stdout.txt"), "w").write(p.stdout)
import re
m = re.search(r"Result:\s*\n(ERROR|TRUE|FALSE|UNKNOWN)", p.stdout)
print("uautomizer", m.group(1) if m else "ERROR", f"{time.monotonic()-t0:.1f}s")
