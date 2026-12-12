"""First failing trip for every distinct wrong invariant of the three base models (same method as
x_trips: smallest rejecting bound s, then the smallest t for which `(++__trips > t) || (inv)` is
rejected at bound s). Both searches are binary searches, which is valid because a rejection at a
bound (or at a trip limit t) implies a rejection at every larger one.
Wrong = UAutomizer FALSE in the main pass or in the 2x rerun.
usage (from experiments/nov23): python x_lake/audit/firsttrip_lake.py [workers]
Output: x_lake/audit/firsttrip_lake.jsonl, one line per pair, resumable."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, sys, collections, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_trips")
import tools
K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]
pairs = collections.OrderedDict()
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"x_lake/results/full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(f"x_lake/results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"x_lake/results/cand_{tag}.jsonl"):
        key = (c["instance"], c["invariant"])
        if c["valid"] and (full.get(key) == "FALSE" or (full.get(key) not in ("TRUE", "FALSE") and f2.get(key) == "FALSE")):
            p = pairs.setdefault(key, {"models": collections.Counter(), "cheap": cheap[c["cid"]]})
            p["models"][tag] += 1
OUT = "x_lake/audit/firsttrip_lake.jsonl"
done = set()
try: done = {(r["instance"], r["invariant"]) for r in map(json.loads, open(OUT))}
except FileNotFoundError: pass
lock = threading.Lock(); out = open(OUT, "a")
def check(iid, inv, bound):
    r = tools.esbmc(tools.inv_query(iid, inv), bound, False, 60.0)
    return r["verdict"]
def one(key):
    iid, inv = key; ch = pairs[key]["cheap"]; pat = [ch.get(k) for k in K]
    rec = {"instance": iid, "invariant": inv, "models": dict(pairs[key]["models"]), "pattern": "".join(p[0] for p in pat), "runs": 0}
    try:
        # bracket: a = largest bound known accepted, b = smallest bound known rejected
        if "REJECT" in pat:
            i = pat.index("REJECT"); b = K[i]; a = K[i - 1] if i else 0
            if any(p != "ACCEPT" for p in pat[:i]): rec["note"] = "no answer below the rejecting bound"; a = 0
        elif all(p == "ACCEPT" for p in pat):
            a, b = 50, None
            for cand in (64, 128):
                rec["runs"] += 1; v = check(iid, inv, cand)
                if v == "FAILED": b = cand; break
                if v != "SUCCESSFUL": raise RuntimeError(f"no answer at bound {cand}: {v}")
                a = cand
            if b is None: rec["s"] = None; rec["trip"] = None; rec["status"] = "accepted up to 128"; return rec
        else:
            rec["status"] = "never rejected, some no answer"; rec["s"] = rec["trip"] = None; return rec
        while b - a > 1:
            m = (a + b) // 2; rec["runs"] += 1; v = check(iid, inv, m)
            if v == "FAILED": b = m
            elif v == "SUCCESSFUL": a = m
            else: raise RuntimeError(f"no answer at bound {m}: {v}")
        s = b; rec["s"] = s
        lo, hi = 0, s          # trip limit lo is known not to reject (lo = 0: nothing asserted), hi rejects
        while hi - lo > 1:
            t = (lo + hi) // 2; rec["runs"] += 1
            v = tools.esbmc("int __trips = 0;\n" + tools.inv_query(iid, f"(++__trips > {t}) || ({inv})"), s, False, 60.0)["verdict"]
            if v == "FAILED": hi = t
            elif v == "SUCCESSFUL": lo = t
            else: raise RuntimeError(f"no answer at trip limit {t}, bound {s}: {v}")
        rec["trip"] = hi; rec["status"] = "ok"
    except Exception as e:
        rec["status"] = "no answer"; rec["error"] = repr(e)[:200]; rec.setdefault("s", None); rec.setdefault("trip", None)
    return rec
todo = [k for k in pairs if k not in done]
print("distinct wrong pairs", len(pairs), "to do", len(todo), flush=True)
def work(k):
    r = one(k)
    with lock: out.write(json.dumps(r) + "\n"); out.flush()
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 8) as ex: list(ex.map(work, todo))
print("done", flush=True)
