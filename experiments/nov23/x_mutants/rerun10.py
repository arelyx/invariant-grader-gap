"""Audit: re-run 10 random (seed 1) ESBMC (mutant, bound) verdicts from the analysis set, not carried."""
import random
from common import *
import queries
from cheap_grader import bounded_check
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
C = {c["cid"]: c for c in map(json.loads, open(HERE / "candidates_mutants_ranked.jsonl"))}
order = list(C)[:638]
R = [r for r in map(json.loads, open(HERE / "cheap_mutants.jsonl")) if r["cid"] in set(order) and not r.get("carried")]
pick = random.Random(1).sample(R, 10)
out = open(HERE / "rerun10.jsonl", "w")
for r in pick:
    c = C[r["cid"]]; i = inst[c["instance"]]
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], c["invariant"])
    n = bounded_check(q, r["k"], 30)
    row = {"cid": r["cid"], "k": r["k"], "invariant": c["invariant"], "old": r["verdict"], "old_s": r["seconds"], "new": n["verdict"], "new_s": n["seconds"]}
    print(row, flush=True); out.write(json.dumps(row) + "\n"); out.flush()
