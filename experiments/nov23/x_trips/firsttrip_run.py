"""Task B, extra: the smallest rejecting bound s is only an upper bound on the trip of the
target loop where the invariant first fails, because --unwind s also limits every other loop
(an inner loop with 20 trips needs --unwind 21 before the outer loop reaches its 2nd trip).
Here: for each wrong invariant with s >= 2, check `(++__trips > t) || (inv)` at the loop head
with --unwind s, for t = 1, 2, ..., s-1. The first t that ESBMC rejects is the first failing
trip (counting total entries into the loop body in that run); if none, it is s.
Appends to firsttrip_runs.jsonl; resumable."""
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import tools

cases = [p for p in json.load(open(f"{tools.HERE}/firstfail_final.json"))
         if isinstance(p["smallest"], int) and p["smallest"] >= 2]
OUT = f"{tools.HERE}/firsttrip_runs.jsonl"
done = set()
try:
    done = {(r["instance"], r["invariant"], r["t"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(OUT, "a")


def one(p):
    s = p["smallest"]
    for t in range(1, s):
        if (p["instance"], p["invariant"], t) in done:
            continue
        q = "int __trips = 0;\n" + tools.inv_query(p["instance"], f"(++__trips > {t}) || ({p['invariant']})")
        r = tools.esbmc(q, s, False, 30.0)
        with lock:
            out.write(json.dumps({"instance": p["instance"], "invariant": p["invariant"], "s": s,
                                  "t": t, **{**r, "tail": r["tail"][-300:]}}) + "\n")
            out.flush()
        if r["verdict"] == "FAILED":
            return


print("pairs", len(cases), flush=True)
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
    list(ex.map(one, cases))
print("done", flush=True)
