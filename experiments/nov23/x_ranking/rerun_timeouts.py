"""Re-run once every (instance, expression) pair whose first UAutomizer verdict was TIMEOUT.
First runs happened while the machine was heavily overloaded (load average up to ~80 on 32 cores).
Same timeouts (30 s easy, 120 s hard). Writes ua_rerun.jsonl (first result kept in ua.jsonl).
usage: python rerun_timeouts.py [workers=3]"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools
from rank_query import queries, paths
H = _REPO + "/experiments/nov23/x_ranking"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 3
UA_TO = {"easy": 30, "hard": 120}
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
first = {}
for l in open(f"{H}/ua.jsonl"):
    r = json.loads(l); first[(r["instance"], r["expr"])] = r
todo = [k for k, r in first.items() if r["decision"] == "TIMEOUT"]
done = set()
if os.path.exists(f"{H}/ua_rerun.jsonl"):
    done = {(r["instance"], r["expr"]) for r in map(json.loads, open(f"{H}/ua_rerun.jsonl"))}
todo = [k for k in todo if k not in done]
print("timeouts to re-run", len(todo), flush=True)
os.makedirs(f"{H}/ua_out_rerun", exist_ok=True)
lock = threading.Lock(); out = open(f"{H}/ua_rerun.jsonl", "a")
def one(key):
    iid, e = key
    i = inst[iid]
    code = rq.ranking_query(queries.build_program(i["original_program"]), i["marker"], e)
    hh = first[key]["hash"]
    r = tools.uautomizer(code, UA_TO[i["split"]], save=f"{H}/ua_out_rerun/{hh}.txt")
    with lock:
        out.write(json.dumps({"instance": iid, "expr": e, "split": i["split"], "hash": hh,
                              "first_decision": "TIMEOUT", "decision": r["decision"], "seconds": r["seconds"]}) + "\n")
        out.flush()
with ThreadPoolExecutor(W) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
