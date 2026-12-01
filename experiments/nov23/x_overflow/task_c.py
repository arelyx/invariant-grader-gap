"""Task C: bit-precise UAutomizer (one pass, Bitvector settings, 60 s) on a random sample
(seed 0) of 150 distinct pairs UAutomizer proved and 150 it refuted. Appends to task_c.jsonl."""
import json
import random
import threading
from concurrent.futures import ThreadPoolExecutor

from common import instances, load, query, uautomizer_direct

inst = instances()
_, rows = load()
uniq = {}
for r in rows:
    uniq.setdefault((r["instance"], r["invariant"]), r)
proved = sorted(k for k, r in uniq.items() if r["full"] == "proved")
wrong = sorted(k for k, r in uniq.items() if r["full"] == "wrong")
rng = random.Random(0)
sample = [("proved", k) for k in rng.sample(proved, 150)] + [("wrong", k) for k in rng.sample(wrong, 150)]
print("distinct proved", len(proved), "distinct wrong", len(wrong), flush=True)
done = set()
try:
    done = {(r["instance"], r["invariant"]) for r in map(json.loads, open("task_c.jsonl"))}
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open("task_c.jsonl", "a")


def one(item):
    orig, (iid, inv) = item
    if (iid, inv) in done:
        return
    r = uautomizer_direct(query(inst, iid, inv), "bitvector", 60)
    with lock:
        out.write(json.dumps({"instance": iid, "invariant": inv, "orig": orig,
                              "orig_raw": uniq[(iid, inv)]["full_raw"], **r}) + "\n")
        out.flush()


with ThreadPoolExecutor(3) as ex:
    list(ex.map(one, sample))
print("done", flush=True)
