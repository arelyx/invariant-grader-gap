"""Task A, extra: for loops that can make more than 10 trips, can the same loop also be left
after only 1..10 trips in another run? If yes, its trip count varies from run to run (it is
set by an input or a nondeterministic choice), not fixed by a constant.
ESBMC, usual flags, --unwind 11, 30 s. FAILED -> varies. SUCCESSFUL -> no such run found
within the bound (consistent with a fixed count above 10). Appends to trips_vary.jsonl."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
import threading

import tools

final = json.load(open(f"{tools.HERE}/trips_final.json"))
OUT = f"{tools.HERE}/trips_vary.jsonl"
try:
    done = {json.loads(l)["instance"] for l in open(OUT)}
except FileNotFoundError:
    done = set()
lock = threading.Lock()
out = open(OUT, "a")


def one(iid):
    r = tools.esbmc(tools.trips_exit_query(iid, 10), 11, False, 30.0)
    with lock:
        out.write(json.dumps({"instance": iid, **r}) + "\n")
        out.flush()


ids = [i for i, row in final.items() if row["10"] == "more" and i not in done]
print("loops", len(ids), flush=True)
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as ex:
    list(ex.map(one, ids))
print("done", flush=True)
