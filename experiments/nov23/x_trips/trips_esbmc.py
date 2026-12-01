"""Task A, phase 1: can loop L be entered more than K times? ESBMC only.

For each loop and K in 1,2,5,10,20,50 (ascending):
  run 1: usual flags, --unwind K+1.  FAILED -> "more" (definite).
  run 2 (only if run 1 SUCCESSFUL): same but with unwinding assertions.
         SUCCESSFUL -> "never" (definite; then also never for every larger K, not run).
         an unwinding assertion fails -> "unknown" (left for UAutomizer).
usage: python trips_esbmc.py [workers=4] [timeout=60] [Ks=1,2,5,10,20,50] [out=trips_esbmc.jsonl]
Appends one line per (loop, K); finished pairs are skipped on restart.
"""
import json
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import tools

workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
timeout = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0
KS = [int(k) for k in (sys.argv[3] if len(sys.argv) > 3 else "1,2,5,10,20,50").split(",")]
OUT = sys.argv[4] if len(sys.argv) > 4 else f"{tools.HERE}/trips_esbmc.jsonl"

# PER_ENTRY=1: reset the counter before the loop (counts trips of one entry of the loop)
QUERY = tools.trips_query_per_entry if os.environ.get("PER_ENTRY") else tools.trips_query
done = {}
try:
    for l in open(OUT):
        r = json.loads(l)
        done[(r["instance"], r["K"])] = r
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(OUT, "a")


def one(iid):
    for K in KS:
        if (iid, K) in done:
            if done[(iid, K)]["answer"] == "never":
                return
            continue
        q = QUERY(iid, K)
        # once run 1 has timed out at a smaller K, larger K are not run with ESBMC (saves time;
        # they are left "unknown" for UAutomizer)
        if any(done.get((iid, k2), {}).get("run1", {}).get("verdict") == "TIMEOUT" for k2 in KS if k2 < K):
            row = {"instance": iid, "K": K, "unwind": K + 1, "answer": "unknown", "skipped": True,
                   "run1": {"verdict": "SKIPPED", "seconds": 0.0, "tail": ""}, "run2": None}
            with lock:
                out.write(json.dumps(row) + "\n")
                out.flush()
            done[(iid, K)] = row
            continue
        r1 = tools.esbmc(q, K + 1, False, timeout)
        r2 = None
        if r1["verdict"] == "FAILED":
            ans = "more"
        elif r1["verdict"] == "SUCCESSFUL":
            r2 = tools.esbmc(q, K + 1, True, timeout)
            ans = {"SUCCESSFUL": "never", "FAILED_UNWIND": "unknown"}.get(r2["verdict"], "unknown")
            if r2["verdict"] == "FAILED":
                ans = "odd"   # property fails with unwinding assertions on but not off: inspect
        else:
            ans = "unknown"
        row = {"instance": iid, "K": K, "unwind": K + 1, "answer": ans, "run1": r1, "run2": r2}
        with lock:
            out.write(json.dumps(row) + "\n")
            out.flush()
        done[(iid, K)] = row
        if ans == "never":
            return


ids = sys.argv[5].split(",") if len(sys.argv) > 5 else list(tools.INST)
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, ids))
print("done", flush=True)
