"""Audit: re-run 10 pairs from kind_k10.jsonl (2 per outcome, seed 3) and compare outcomes."""
import json, random
import common
cands, full, cheap, cs, inst = common.load()
rs = [json.loads(l) for l in open("kind_k10.jsonl")]
rng = random.Random(3); pick = []
for o in ["proved", "violation", "unknown", "timeout", "error"]:
    pick += rng.sample([r for r in rs if r["outcome"] == o], 2)
with open("rerun_audit.jsonl", "w") as f:
    for r in pick:
        q = common.build_query(inst, r["instance"], r["invariant"])
        s = common.kind_check(q, 10, 30)
        f.write(json.dumps({"n": r["n"], "first": [r["outcome"], r["step"], r["k"], r["seconds"]],
                            "rerun": [s["outcome"], s["step"], s["k"], s["seconds"]]}) + "\n")
        print(r["n"], r["instance"], "|", r["invariant"][:40], "|", r["outcome"], r["step"], r["k"], r["seconds"], "->", s["outcome"], s["step"], s["k"], s["seconds"])
