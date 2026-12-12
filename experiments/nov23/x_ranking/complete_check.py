"""Settle UAutomizer no-answer cases with ESBMC run as a complete check: --unwind 60 WITH unwinding
assertions. If ESBMC reports VERIFICATION SUCCESSFUL, no execution makes more than 60 trips around
any loop and the ranking assertion holds on all of them (a proof, in ESBMC's 32-bit semantics).
FAILED is split by the reason ESBMC prints: an unwinding assertion (inconclusive) or the ranking
assertion (a real counterexample). usage: python complete_check.py [workers=3]"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, os, re, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools, cheap_grader
from rank_query import queries, paths
H = _REPO + "/experiments/nov23/x_ranking"
W = int(sys.argv[1]) if len(sys.argv) > 1 else 3
K, TO = 60, 60
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
ua = {}
for fn in ("ua.jsonl", "ua_rerun.jsonl"):
    for r in map(json.loads, open(f"{H}/{fn}")):
        ua[(r["instance"], r["expr"])] = r["decision"]
todo = [k for k, d in ua.items() if d not in ("TRUE", "FALSE")]
done = set()
if os.path.exists(f"{H}/complete.jsonl"):
    done = {(r["instance"], r["expr"]) for r in map(json.loads, open(f"{H}/complete.jsonl"))}
todo = [k for k in todo if k not in done]
print("pairs", len(todo), flush=True)
FLAGS = [f for f in cheap_grader.FLAGS if f != "--no-unwinding-assertions"]  # unwinding assertions are on by default in ESBMC 8.6
os.makedirs(f"{H}/complete_out", exist_ok=True)
lock = threading.Lock(); out = open(f"{H}/complete.jsonl", "a")
def one(key):
    iid, e = key
    i = inst[iid]
    code = rq.ranking_query(queries.build_program(i["original_program"]), i["marker"], e)
    import tempfile, hashlib
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=tools.TMP, delete=False) as f:
        f.write(cheap_grader.PRELUDE + code); src = f.name
    cmd = [str(paths.ESBMC), src, "--unwind", str(K), *FLAGS]
    o, to, sec = tools._run(cmd, TO)
    os.unlink(src)
    if to: v = "TIMEOUT"
    elif "VERIFICATION SUCCESSFUL" in o: v = "PROVED"
    elif "VERIFICATION FAILED" in o:
        v = "UNWIND_FAIL" if re.search(r"unwinding assertion", o) else "VIOLATION"
    else: v = "ERROR"
    hh = hashlib.sha1(f"{iid}\0{e}".encode()).hexdigest()[:16]
    open(f"{H}/complete_out/{hh}.txt", "w").write(f"# cmd: {' '.join(cmd)}\n# verdict {v} seconds {sec}\n" + o[-15000:])
    with lock:
        out.write(json.dumps({"instance": iid, "expr": e, "verdict": v, "seconds": sec, "hash": hh}) + "\n"); out.flush()
with ThreadPoolExecutor(W) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
