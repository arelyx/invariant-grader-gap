"""Step 5 driver: UAutomizer on ESBMC-accepted mutants, started while ESBMC is still running.
Sample rule: shuffle all new mutant cids with random.Random(0) (the order ESBMC also runs in,
candidates_mutants_ranked.jsonl); the sample is the first N=300 queue members in that order.
"Frontier" = first position in that order whose ESBMC verdicts are not all in; only queue
members before the frontier are started, so the sample is fixed regardless of timing.
Same call as src/run_full.py (correctness query, 30 s easy / 120 s hard). Appends to
full_mutants.jsonl; resumable. At the end writes candidates_ua.jsonl (the final sample)."""
import random, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import *
import queries
from full_grader import run_uautomizer
N = 300   # 2026-11-23 19:15: coordinator lowered the cap to 300; UAutomizer starts only after ESBMC finishes
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
TIMEOUT = {"easy": 30, "hard": 120}
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
C = [json.loads(l) for l in open(HERE / "candidates_mutants.jsonl")]
order = sorted(c["cid"] for c in C); random.Random(0).shuffle(order)
rank = {cid: i for i, cid in enumerate(order)}
byc = {c["cid"]: c for c in C}
OUT = HERE / "full_mutants.jsonl"
done = set()
# only definite answers count as done; TIMEOUT/UNKNOWN/ERROR rows from the overloaded period are re-run
if OUT.exists(): done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT)) if r["full_correct"] in ("TRUE", "FALSE")}
lock = threading.Lock(); out = open(OUT, "a"); submitted = set()

def queue_state():
    ch = defaultdict(dict)
    for l in open(HERE / "cheap_mutants.jsonl"):
        r = json.loads(l); ch[r["cid"]][r["k"]] = r["verdict"]
    q = [cid for cid in byc if len(ch[cid]) == 6 and all(ch[cid][k] == "ACCEPT" for k in BOUNDS[:4])
         and all(ch[cid][k] in ("ACCEPT", "TIMEOUT") for k in BOUNDS[4:])]
    complete = all(len(ch[cid]) == 6 for cid in byc)
    frontier = min((rank[cid] for cid in byc if len(ch[cid]) < 6), default=len(order))
    return sorted((cid for cid in q if rank[cid] < frontier), key=rank.get), complete, frontier

def one(cid):
    c = byc[cid]; i = inst[c["instance"]]
    prog = queries.build_program(i["original_program"])
    rc = run_uautomizer(queries.correctness_query(prog, i["marker"], c["invariant"]), TIMEOUT[i["split"]])
    with lock:
        out.write(json.dumps({"instance": c["instance"], "invariant": c["invariant"], "split": i["split"], "cid": cid,
                              "full_correct": rc["decision"], "t_correct": rc["seconds"]}) + "\n"); out.flush()

ex = ThreadPoolExecutor(WORKERS); t0 = time.time()
while True:
    q, complete, frontier = queue_state()
    target = q[:N]
    for cid in target:
        if cid not in submitted and (byc[cid]["instance"], byc[cid]["invariant"]) not in done:
            submitted.add(cid); ex.submit(one, cid)
    with open(HERE / "candidates_ua.jsonl", "w") as f:
        for cid in target: f.write(json.dumps(byc[cid]) + "\n")
    if complete or len(q) >= N:
        print(f"sample fixed: {len(target)} (queue before frontier {len(q)}, frontier {frontier}, complete {complete}); last sampled rank {rank[target[-1]] if target else None}", flush=True)
        break
    print(f"{time.time()-t0:.0f}s frontier {frontier}, queue before frontier {len(q)}, submitted {len(submitted)}", flush=True)
    time.sleep(60)
ex.shutdown(wait=True)
print(f"done, wall {time.time()-t0:.0f}s", flush=True)
