"""Step 5: mutants ESBMC accepts at every bound up to 50, or accepts at 10 and times out later.
Writes ua_queue_all.jsonl and candidates_ua.jsonl (random 600, seed 0, if more than 600)."""
import random
from common import *
ch = defaultdict(dict)
for r in map(json.loads, open(HERE / "cheap_mutants.jsonl")): ch[r["cid"]][r["k"]] = r["verdict"]
C = {c["cid"]: c for c in map(json.loads, open(HERE / "candidates_mutants.jsonl"))}
q = []
for cid, c in C.items():
    v = ch.get(cid, {})
    if len(v) < 6: continue
    if all(v[k] == "ACCEPT" for k in BOUNDS[:4]) and all(v[k] in ("ACCEPT", "TIMEOUT") for k in BOUNDS[4:]):
        q.append(c)
print("finished ESBMC:", sum(len(ch.get(c, {})) == 6 for c in C), "of", len(C), " queue:", len(q))
with open(HERE / "ua_queue_all.jsonl", "w") as f:
    for c in q: f.write(json.dumps(c) + "\n")
sel = q if len(q) <= 600 else random.Random(0).sample(q, 600)
with open(HERE / "candidates_ua.jsonl", "w") as f:
    for c in sel: f.write(json.dumps(c) + "\n")
print("sent to UAutomizer:", len(sel))
