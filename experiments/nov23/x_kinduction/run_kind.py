"""Full run: ESBMC --k-induction on every valid distinct (loop, invariant) pair.

usage: python run_kind.py <max_k> <timeout_s> <out.jsonl> [workers=6] [only_unsettled_in=<earlier.jsonl>]
With the last argument, only pairs whose outcome in the earlier run was unknown or timeout are run.
One line per pair, appended and flushed as it finishes; finished pairs are skipped on restart.
Raw ESBMC output for each pair is kept gzipped in raw/k<max_k>/<n>.out.gz (n = row index in the
sorted pair list, also written in the jsonl as "n").
"""
import gzip, json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
import common

maxk, timeout, out_path = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 6
assert workers <= 6
cands, full, cheap, cs, inst = common.load()
keys = sorted({(c["instance"], c["invariant"]) for c in cands if c["valid"]})
if len(sys.argv) > 5:
    unsettled = {(r["instance"], r["invariant"]) for r in map(json.loads, open(sys.argv[5]))
                 if r["outcome"] in ("unknown", "timeout")}
else:
    unsettled = None
done = set()
if os.path.exists(out_path):
    for l in open(out_path):
        r = json.loads(l); done.add((r["instance"], r["invariant"]))
rawdir = os.path.join(common.HERE, "raw", f"k{maxk}"); os.makedirs(rawdir, exist_ok=True)
lock = threading.Lock(); out = open(out_path, "a")

def one(nk):
    n, (instance, invariant) = nk
    if (instance, invariant) in done or (unsettled is not None and (instance, invariant) not in unsettled):
        return
    q = common.build_query(inst, instance, invariant)
    tmpraw = os.path.join(rawdir, f"{n}.out")
    r = common.kind_check(q, maxk, timeout, keep_raw=tmpraw)
    with open(tmpraw, "rb") as f, gzip.open(tmpraw + ".gz", "wb") as g:
        g.write(f.read())
    os.unlink(tmpraw)
    with lock:
        out.write(json.dumps({"n": n, "instance": instance, "invariant": invariant, "max_k": maxk,
                              "timeout": timeout, **r}) + "\n"); out.flush()

print(len(keys), "pairs,", len(done), "already done", flush=True)
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, list(enumerate(keys))))
print("done", flush=True)
