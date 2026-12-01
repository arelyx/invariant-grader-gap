"""Audit: re-run changed verdicts (32-bit vs --ir) with full output saved to raw_audit/."""
import json
import sys

from common import esbmc, instances, query

inst = instances()
cases = json.load(open(sys.argv[1]))
res = []
for n, (iid, inv, k) in enumerate(cases):
    q = query(inst, iid, inv)
    open(f"raw_audit/changed{n}_query.c", "w").write(q)
    row = {"instance": iid, "invariant": inv, "k": k}
    for tag, ex in (("32", ()), ("ir", ("--ir",))):
        r = esbmc(q, k, ex, 30, keep=f"raw_audit/changed{n}_{tag}_k{k}.txt")
        row[tag] = r["verdict"]
        row[tag + "_s"] = r["seconds"]
    print(n, row, flush=True)
    res.append(row)
json.dump(res, open(sys.argv[2], "w"), indent=1)
