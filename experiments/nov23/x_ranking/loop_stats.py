"""Per-loop facts: nested or not, loop kind, nondet condition, capped (unwindbound in name)."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, sys
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq
from rank_query import queries, paths
from pycparser import c_generator
inst = json.load(open(paths.DATA / "instances.json"))
rows = []
progs = {}
for i in inst:
    p = progs.get(i["file"]) or queries.build_program(i["original_program"])
    progs[i["file"]] = p
    loop, parent, slot, depth = rq._find_loop(p.marked_ast, i["marker"])
    cond = c_generator.CGenerator().visit(loop.cond) if loop.cond is not None else ""
    rows.append({"id": i["id"], "split": i["split"], "nested": depth > 0, "kind": type(loop).__name__,
                 "cond": cond, "nondet_cond": "nondet" in cond, "capped": "unwindbound" in i["file"]})
json.dump(rows, open("loop_stats.json", "w"), indent=0)
from collections import Counter
print("loops", len(rows))
print("nested", Counter(r["nested"] for r in rows))
print("kind", Counter(r["kind"] for r in rows))
print("nondet cond", Counter(r["nondet_cond"] for r in rows))
print("capped x nested", Counter((r["capped"], r["nested"]) for r in rows))
print("uncapped&nondet", sum(r["nondet_cond"] and not r["capped"] for r in rows))
print("cond empty", sum(not r["cond"] for r in rows), Counter(r["cond"] for r in rows).most_common(8))
