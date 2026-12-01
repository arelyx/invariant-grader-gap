"""Pick 30 distinct (loop, invariant) pairs from the repo's results to check the lake copy.
10 UAutomizer TRUE, 10 FALSE, 10 ESBMC ACCEPT at k=1 and first REJECT at k=2 or k=5.
Only pairs whose recorded verdicts are definite at every bound (no TIMEOUT/ERROR) and agree across
all copies are eligible, so a slower machine cannot produce a spurious mismatch. Seed 0."""
import json, random
from load_existing import existing, BOUNDS
cands, rows = existing()
by = {}
for r in rows:
    by.setdefault((r["instance"], r["invariant"]), []).append(r)
elig = {}
for key, rs in by.items():
    sig = {(r["full"], tuple(r["cheap"][k] for k in BOUNDS)) for r in rs}
    if len(sig) != 1:
        continue
    full, ch = sig.pop()
    if full not in ("TRUE", "FALSE") or any(v not in ("ACCEPT", "REJECT") for v in ch):
        continue
    elig[key] = (full, ch, rs[0])
keys = sorted(elig)
rnd = random.Random(0)
g3 = [k for k in keys if elig[k][1][0] == "ACCEPT" and "REJECT" in elig[k][1] and elig[k][1].index("REJECT") in (1, 2)]
pick3 = rnd.sample(g3, 10)
rest = [k for k in keys if k not in pick3]
pick1 = rnd.sample([k for k in rest if elig[k][0] == "TRUE"], 10)
pick2 = rnd.sample([k for k in rest if elig[k][0] == "FALSE"], 10)
print("eligible", len(elig), "group3 pool", len(g3))
with open("check30_candidates.jsonl", "w") as f:
    for grp, ks in (("ua_true", pick1), ("ua_false", pick2), ("esbmc_1A_then_R", pick3)):
        for n, k in enumerate(ks):
            full, ch, r = elig[k]
            f.write(json.dumps({"cid": f"check:{grp}:{n}", "batch": "check", "model": r["model"], "instance": k[0],
                                "sample": 0, "split": r["split"], "valid": True, "invariant": k[1], "group": grp,
                                "rec_full": full, "rec_cheap": dict(zip(BOUNDS, ch))}) + "\n")
