"""Grade every valid ranking-function answer with ESBMC (bounds 1,2,5,10,20,50) and UAutomizer.

usage: python grade.py answers1.jsonl [answers2.jsonl ...]
Identical (instance, expression) pairs are checked once. Appends to esbmc.jsonl / ua.jsonl and skips
finished pairs, so it can be re-run. At most 3 ESBMC and 2 UAutomizer processes at once.
ESBMC: 30 s per run; a REJECT or TIMEOUT at bound k is carried to every larger bound (marked
"carried"), as in the repo's src/run_cheap.py. UAutomizer: 30 s easy, 120 s hard (src/run_full.py).
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import hashlib, json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools
from rank_query import queries, paths

HERE = _REPO + "/experiments/nov23/x_ranking"
BOUNDS = [1, 2, 5, 10, 20, 50]
UA_TO = {"easy": 30, "hard": 120}
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
pairs = {}
for fn in sys.argv[1:]:
    latest = {}
    for l in open(fn):
        r = json.loads(l)
        latest[(r["instance"], r["sample"])] = r
    for r in latest.values():
        if r["valid"]:
            pairs.setdefault((r["instance"], r["expr"]), None)


def load(fn, keyf):
    s = set()
    if os.path.exists(fn):
        for l in open(fn):
            s.add(keyf(json.loads(l)))
    return s


es_done = load(f"{HERE}/esbmc.jsonl", lambda r: (r["instance"], r["expr"], r["k"]))
ua_done = load(f"{HERE}/ua.jsonl", lambda r: (r["instance"], r["expr"]))
lock = threading.Lock()
es_out, ua_out = open(f"{HERE}/esbmc.jsonl", "a"), open(f"{HERE}/ua.jsonl", "a")
os.makedirs(f"{HERE}/ua_out", exist_ok=True)
progs = {}


def code_for(iid, e):
    i = inst[iid]
    with lock:
        if i["file"] not in progs:
            progs[i["file"]] = queries.build_program(i["original_program"])
        p = progs[i["file"]]
    return rq.ranking_query(p, i["marker"], e)


def h(iid, e):
    return hashlib.sha1(f"{iid}\0{e}".encode()).hexdigest()[:16]


def do_esbmc(key):
    iid, e = key
    todo = [k for k in BOUNDS if (iid, e, k) not in es_done]
    if not todo:
        return
    code = code_for(iid, e)
    carried = None
    for k in BOUNDS:
        if k not in todo:
            continue
        r = {**carried, "seconds": 0.0, "carried": True} if carried else tools.esbmc(code, k, 30.0)
        if r["verdict"] in ("REJECT", "TIMEOUT"):
            carried = {kk: v for kk, v in r.items() if kk != "carried"}
            carried["from_k"] = r.get("from_k", k)
        with lock:
            es_out.write(json.dumps({"instance": iid, "expr": e, "k": k, **r}) + "\n"); es_out.flush()


def do_ua(key):
    iid, e = key
    if key in ua_done:
        return
    code = code_for(iid, e)
    sp = inst[iid]["split"]
    r = tools.uautomizer(code, UA_TO[sp], save=f"{HERE}/ua_out/{h(iid, e)}.txt")
    with lock:
        ua_out.write(json.dumps({"instance": iid, "expr": e, "split": sp, "hash": h(iid, e),
                                 "decision": r["decision"], "seconds": r["seconds"]}) + "\n"); ua_out.flush()


keys = list(pairs)
keys.sort(key=lambda k: inst[k[0]]["split"] != "easy")
NE = int(os.environ.get("ES_WORKERS", 3)); NU = int(os.environ.get("UA_WORKERS", 2))
print("unique pairs", len(keys), "esbmc workers", NE, "ua workers", NU, flush=True)
# UAutomizer order: first the pairs ESBMC accepts at bound 1 (not settled by an ESBMC counterexample),
# submitted as soon as their ESBMC runs finish; then the pairs ESBMC rejects at bound 1.
ex_e, ex_u = ThreadPoolExecutor(NE), ThreadPoolExecutor(NU)
later, fu = [], []


def k1_verdict(key):
    with open(f"{HERE}/esbmc.jsonl") as f:
        for l in f:
            r = json.loads(l)
            if (r["instance"], r["expr"], r["k"]) == (key[0], key[1], 1):
                return r["verdict"]
    return None


def esbmc_then_queue(key):
    do_esbmc(key)
    if key in ua_done:
        return
    if k1_verdict(key) == "REJECT":
        with lock:
            later.append(key)
    else:
        fu.append(ex_u.submit(do_ua, key))


fe = [ex_e.submit(esbmc_then_queue, k) for k in keys]
for f in fe:
    try:
        f.result()
    except Exception as ex:
        print("job failed", repr(ex)[:300], flush=True)
print("esbmc done; ua phase 2 (rejected at bound 1):", len(later), flush=True)
fu += [ex_u.submit(do_ua, k) for k in later]
for f in fu:
    try:
        f.result()
    except Exception as ex:
        print("job failed", repr(ex)[:300], flush=True)
print("done", flush=True)
