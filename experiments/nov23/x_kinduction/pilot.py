"""Pilot: ~25 hand-picked (loop, invariant) pairs, raw ESBMC output kept in raw/pilot/."""
import json, os, random, sys
from concurrent.futures import ThreadPoolExecutor
import common
cands, full, cheap, cs, inst = common.load()
fc = lambda c: c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
pairs = {}
for c in cands:
    if c["valid"]:
        pairs.setdefault((c["instance"], c["invariant"]), c)
P = list(pairs.values())
pick = []
w10 = [c for c in P if fc(c) == "FALSE" and cheap[c["cid"]].get(10) == "ACCEPT"]
pick += [("delay", c) for c in w10 if "nested_delay" in c["instance"]]
seenprog = set()
for c in w10:
    f = c["instance"].split("::")[0]
    if "nested_delay" not in f and f not in seenprog:
        seenprog.add(f); pick.append(("pointer", c))
contra = [c for c in P if fc(c) == "TRUE" and any(x == "REJECT" for x in cheap[c["cid"]].values())]
seenprog = set()
for c in contra:
    f = c["instance"].split("::")[0]
    if f not in seenprog:
        seenprog.add(f); pick.append(("contra", c))
rng = random.Random(0)
pick += [("ua_proved", c) for c in rng.sample([c for c in P if fc(c) == "TRUE"], 4)]
pick += [("ua_wrong", c) for c in rng.sample([c for c in P if fc(c) == "FALSE"], 4)]
maxk = int(sys.argv[1]) if len(sys.argv) > 1 else 10
d = f"raw/pilot_k{maxk}"; os.makedirs(d, exist_ok=True)
def one(i_tc):
    i, (tag, c) = i_tc
    q = common.build_query(inst, c["instance"], c["invariant"])
    r = common.kind_check(q, maxk, 30, keep_raw=f"{d}/{i:02d}.out")
    open(f"{d}/{i:02d}.c", "w").write(common.PRELUDE + q)
    return {"i": i, "tag": tag, "instance": c["instance"], "invariant": c["invariant"],
            "ua": common.full_class(fc(c)), "bmc10": cheap[c["cid"]].get(10), "bmc50": cheap[c["cid"]].get(50), **r}
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(one, enumerate(pick)))
with open(f"{d}/results.jsonl", "w") as f:
    for r in res:
        f.write(json.dumps(r) + "\n")
        print(r["i"], r["tag"], r["ua"], r["bmc10"], "->", r["outcome"], r["step"], r["k"], r["seconds"], "|", r["instance"], "|", r["invariant"][:60])
