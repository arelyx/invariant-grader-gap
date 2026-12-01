"""Task A: the 34 (20 distinct) invariants UAutomizer proved and ESBMC 32-bit rejected.
Writes task_a.jsonl (one line per distinct pair) and raw outputs under raw_a/<n>/."""
import json
import os
from concurrent.futures import ThreadPoolExecutor

from common import BOUNDS, esbmc, instances, load, query, uautomizer_direct

inst = instances()
_, rows = load()
contra = [r for r in rows if r["full"] == "proved" and any(v == "REJECT" for v in r["cheap"].values())]
pairs = {}
for r in contra:
    pairs.setdefault((r["instance"], r["invariant"]), []).append(r)
print("candidates", len(contra), "distinct", len(pairs), "loops", len({i for i, _ in pairs}), flush=True)
keys = sorted(pairs)


def ua(n):
    iid, inv = keys[n]
    q = query(inst, iid, inv)
    return (uautomizer_direct(q, "bitvector", 120, keep=f"raw_a/{n:02d}/ua_bitvector"),
            uautomizer_direct(q, "default", 120, keep=f"raw_a/{n:02d}/ua_default"))


pool = ThreadPoolExecutor(3)
futs = [pool.submit(ua, n) for n in range(len(keys))]
res = []
for n, (iid, inv) in enumerate(keys):
    d = f"raw_a/{n:02d}"
    os.makedirs(d, exist_ok=True)
    q = query(inst, iid, inv)
    open(f"{d}/query.c", "w").write(q)
    cheap32 = pairs[(iid, inv)][0]["cheap"]
    ir = {k: esbmc(q, k, ("--ir",), 30, keep=f"{d}/esbmc_ir_k{k}.txt") for k in BOUNDS}
    kmin = min(k for k in BOUNDS if cheap32[k] == "REJECT")
    cex = esbmc(q, kmin, (), 30, keep=f"{d}/esbmc_32_k{kmin}.txt")
    res.append({"n": n, "instance": iid, "invariant": inv, "n_samples": len(pairs[(iid, inv)]),
                "cheap32": cheap32, "cex_k": kmin, "cex_rerun": cex["verdict"],
                "ir": {k: v["verdict"] for k, v in ir.items()},
                "ir_secs": {k: v["seconds"] for k, v in ir.items()},
                "ir_warn": sorted({w for v in ir.values() for w in v["warn"]})})
    print(n, iid, inv, cheap32, "ir:", res[-1]["ir"], flush=True)
for n, f in enumerate(futs):
    bv, de = f.result()
    res[n].update(ua_bitvector=bv, ua_default=de)
    print(n, "UA bitvector", bv, "default", de, flush=True)
with open("task_a.jsonl", "w") as o:
    for r in res:
        o.write(json.dumps(r) + "\n")
print("done")
