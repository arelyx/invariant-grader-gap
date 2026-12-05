"""Demo for the presentation: grade one (loop, invariant) pair with both tools and print the verdicts.

usage: python scripts/demo_one.py "<loop id>" "<invariant>" [bounds=2,10,20] [--show]
example: python scripts/demo_one.py "fermat2-ll_unwindbound20_1.c::INVARIANT_MARKER_1" "counter < 20"
--show prints the C file both tools check (the program with assert(invariant) at the top of the loop body).
AI-drafted (4 December 2026); it only calls the repo's own graders."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import paths, queries
from cheap_grader import bounded_check
from full_grader import run_uautomizer

args = [a for a in sys.argv[1:] if a != "--show"]
iid, inv = args[0], args[1]
bounds = [int(b) for b in (args[2] if len(args) > 2 else "2,10,20").split(",")]
i = {d["id"]: d for d in json.load(open(paths.DATA / "instances.json"))}[iid]
q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], inv)
if "--show" in sys.argv:
    print(q, "\n" + "-" * 70)
print(f"loop {iid}\ninvariant  {inv}")
for k in bounds:
    r = bounded_check(q, k)
    print(f"ESBMC, bound k={k:<3} {r['verdict']:8} {r['seconds']:6.1f} s")
limit = {"easy": 30, "hard": 120}[i["split"]]
r = run_uautomizer(q, limit)
print(f"UAutomizer         {r['decision']:8} {r['seconds']:6.1f} s   (TRUE = proved for all runs, FALSE = a run violates it)")
