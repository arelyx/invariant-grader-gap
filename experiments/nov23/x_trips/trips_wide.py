"""Task A, phase 3: (loop, K) pairs still unknown after ESBMC (--unwind K+1) and UAutomizer.
Most are unknown because ANOTHER loop of the program needs more than K+1 unwindings (an
unwinding assertion failed). Re-run ESBMC with --unwind 101 for every loop; the counter
assertion still stops the target loop at trip K+1, so the meaning of the answer is unchanged:
run 1 FAILED -> more; run 1 SUCCESSFUL and run 2 (unwinding assertions) SUCCESSFUL -> never.
usage: python trips_wide.py [workers] [esbmc_jsonl] [ua_jsonl] [out_jsonl]   (PER_ENTRY=1 ok)"""
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor

import tools

HERE = tools.HERE
workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
ESB = sys.argv[2] if len(sys.argv) > 2 else f"{HERE}/trips_esbmc.jsonl"
UA = sys.argv[3] if len(sys.argv) > 3 else f"{HERE}/trips_ua.jsonl"
OUT = sys.argv[4] if len(sys.argv) > 4 else f"{HERE}/trips_wide.jsonl"
QUERY = tools.trips_query_per_entry if os.environ.get("PER_ENTRY") else tools.trips_query
U = 101

# current answers, via the analysis script's logic
final = json.loads(subprocess.run([sys.executable, f"{HERE}/trips_analyze.py", ESB, UA, "/dev/null", "--json"],
                                  capture_output=True, text=True).stdout.splitlines()[-1])
done = set()
try:
    done = {(r["instance"], r["K"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(OUT, "a")


def infer(ans, K):
    if any(a == "more" and k2 >= K for k2, a in ans.items()):
        return "more"
    if any(a == "never" and k2 <= K for k2, a in ans.items()):
        return "never"
    return "unknown"


def run_pair(iid, K):
    q = QUERY(iid, K)
    r1 = tools.esbmc(q, U, False, 60.0)
    r2 = tools.esbmc(q, U, True, 60.0) if r1["verdict"] == "SUCCESSFUL" else None
    if r1["verdict"] == "FAILED":
        ans = "more"
    elif r2 and r2["verdict"] == "SUCCESSFUL":
        ans = "never"
    else:
        ans = "unknown"
    with lock:
        out.write(json.dumps({"instance": iid, "K": K, "unwind": U, "answer": ans, "run1": r1, "run2": r2}) + "\n")
        out.flush()
    return ans, r1["verdict"]


def one(iid):
    """Unknown K of one loop, largest first: "more" at K settles every smaller K.
    After a run-1 timeout, smaller K are still tried (they are cheaper)."""
    ans = {int(K): a for K, a in final[iid].items()}
    for K in sorted([K for K, a in ans.items() if a == "unknown"], reverse=True):
        if infer(ans, K) != "unknown" or (iid, K) in done:
            continue
        ans[K], _ = run_pair(iid, K)


loops = [i for i, row in final.items() if "unknown" in row.values()]
print("loops", len(loops), "unknown pairs", sum(list(final[i].values()).count("unknown") for i in loops), flush=True)
with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, loops))
print("done", flush=True)
