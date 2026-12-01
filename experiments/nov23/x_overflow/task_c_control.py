"""Control for Task C timeouts: 20 of the bit-precise timeouts (random, seed 0) re-run with the
Default settings (single pass, 60 s) under the same machine load. Also keeps raw output for 3
bit-precise audit re-runs (one TRUE, one FALSE, one TIMEOUT)."""
import json
import random
from concurrent.futures import ThreadPoolExecutor

from common import instances, query, uautomizer_direct

inst = instances()
rs = [json.loads(l) for l in open("task_c.jsonl")]
to = [r for r in rs if r["decision"] == "TIMEOUT"]
pick = random.Random(0).sample(to, 20)
aud = [next(r for r in rs if r["decision"] == d) for d in ("TRUE", "FALSE", "TIMEOUT")]
jobs = [("default", r, None) for r in pick] + \
       [("bitvector", r, f"raw_c_audit/{n}_{r['decision']}") for n, r in enumerate(aud)]


def one(j):
    s, r, keep = j
    x = uautomizer_direct(query(inst, r["instance"], r["invariant"]), s, 60, keep=keep)
    return {"instance": r["instance"], "invariant": r["invariant"], "orig": r["orig"],
            "bitvector_first": r["decision"], "settings_run": s, **x}


with ThreadPoolExecutor(2) as ex, open("task_c_control.jsonl", "w") as o:
    for row in ex.map(one, jobs):
        o.write(json.dumps(row) + "\n")
        o.flush()
        print(row["settings_run"], row["bitvector_first"], "->", row["decision"], row["seconds"], flush=True)
print("done")
