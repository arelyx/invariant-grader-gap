"""Final status of every valid answer, combining UAutomizer (first run, re-run of timeouts), the bounded
ESBMC runs, and the complete ESBMC run (unwind 60 with unwinding assertions) on UA no-answer pairs."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json
from collections import Counter, defaultdict
H = _REPO + "/experiments/nov23/x_ranking"
es = defaultdict(dict)
for r in map(json.loads, open(f"{H}/esbmc.jsonl")): es[(r["instance"], r["expr"])][r["k"]] = r["verdict"]
ua = {}
for f in ("ua.jsonl", "ua_rerun.jsonl"):
    for r in map(json.loads, open(f"{H}/{f}")): ua[(r["instance"], r["expr"])] = r["decision"]
comp = {(r["instance"], r["expr"]): r["verdict2"] for r in json.load(open(f"{H}/complete_classified.json"))}
stats = {r["id"]: r for r in json.load(open(f"{H}/loop_stats.json"))}
rows = []
for f, lab in (("answers_haiku.jsonl", "haiku"), ("answers_sonnet.jsonl", "sonnet")):
    for a in map(json.loads, open(f"{H}/{f}")):
        if not a["valid"]: continue
        k = (a["instance"], a["expr"]); e = es[k]
        if ua[k] == "TRUE": s = "correct (UA proved)"
        elif ua[k] == "FALSE": s = "wrong (UA counterexample)"
        elif "REJECT" in e.values() or comp.get(k) == "VIOLATION": s = "wrong (ESBMC counterexample only)"
        elif comp.get(k) == "PROVED": s = "correct (complete ESBMC run only)"
        else: s = "unsettled"
        rows.append({"model": lab, "instance": a["instance"], "expr": a["expr"], "status": s,
                     "capped": stats[a["instance"]]["capped"], "es": e, "ua": ua[k], "complete": comp.get(k)})
json.dump(rows, open(f"{H}/final_status.json", "w"), indent=0)
c = Counter(r["status"] for r in rows)
print("valid answers", len(rows)); [print(" ", k, v) for k, v in sorted(c.items())]
uns = [r for r in rows if r["status"] == "unsettled"]
print("unsettled: ESBMC accept at 10:", sum(r["es"].get(10) == "ACCEPT" for r in uns),
      "| statement-expression answers:", sum("({" in r["expr"] for r in uns),
      "| calls to undefined helper functions:", sum(r["ua"] == "UNKNOWN" for r in uns))
print("complete-run verdicts on UA no-answer pairs:", Counter(comp.values()))
# wrong = UA FALSE plus ESBMC-only; acceptance per bound
W = [r for r in rows if r["status"].startswith("wrong")]
print(f"\nall wrong answers (both kinds): {len(W)}")
for k in [1, 2, 5, 10, 20, 50]:
    print(f"  bound {k}: accepted {sum(r['es'].get(k) == 'ACCEPT' for r in W)} / {len(W)}")
