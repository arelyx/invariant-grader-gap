"""Score esbmc_timeouts_rerun.jsonl: the bound-10 timeouts of the 11 November data, rerun on a
quiet machine. Reuses the loader and the "nonlinear" text test of nov23/x_main_analysis. AI-drafted."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, sys, collections, re
sys.path.insert(0, _REPO + "/experiments/nov23/x_main_analysis")
from load import rows
def nonlinear(inv):
    return bool(re.search(r"[A-Za-z_\)]\s*\*\s*[A-Za-z_\(]", inv)) or "%" in inv or "/" in inv
J = lambda p: [json.loads(l) for l in open(p)]
N23 = _REPO + "/experiments/nov23"
new = {(r["instance"], r["invariant"]): r for r in J("esbmc_timeouts_rerun.jsonl")}
retry = {(r["instance"], r["invariant"]): r["retry_verdict"] for r in J(f"{N23}/x_undecided/retry.jsonl")}
ptr = {r["cid"] for r in J(f"{N23}/x_pointer/the23.jsonl")}
R = rows()
print("reran", len(new), "distinct pairs:", dict(collections.Counter(r["verdict"] for r in new.values())))
print("seconds of answered reruns: ", sorted(r["seconds"] for r in new.values() if r["verdict"] != "TIMEOUT")[::max(1, len(new)//15)])
def cls(r):
    if r["full"] in ("proved", "wrong"): return r["full"]
    return {"TRUE": "proved", "FALSE": "wrong"}.get(retry.get((r["instance"], r["invariant"])), "undecided")
t10 = [r for r in R if r["cheap"][10] == "TIMEOUT"]
print("answers with a bound-10 timeout on 11 Nov:", len(t10), "| missing from rerun:", sum((r["instance"], r["invariant"]) not in new for r in t10))
tab = collections.Counter((cls(r), new[(r["instance"], r["invariant"])]["verdict"]) for r in t10)
for c in ("proved", "wrong", "undecided"):
    print(f"  UAutomizer {c}: before {sum(v for (a, _), v in tab.items() if a == c)} timeouts | after:", {b: v for (a, b), v in sorted(tab.items()) if a == c})
w = [r for r in t10 if cls(r) == "wrong" and new[(r["instance"], r["invariant"])]["verdict"] == "ACCEPT"]
print("wrong answers that timed out at 10 before and are ACCEPTED now:", len(w), sorted({(r["instance"], r["invariant"][:70], r["cid"] in ptr) for r in w})[:12])
proved = [r for r in R if r["full"] == "proved"]
print("\nproved (main pass):", len(proved))
for name, test in (("with a product of variables, % or /", nonlinear), ("without", lambda s: not nonlinear(s))):
    g = [r for r in proved if test(r["invariant"])]
    b = sum(r["cheap"][10] == "TIMEOUT" for r in g)
    a = sum(r["cheap"][10] == "TIMEOUT" and new[(r["instance"], r["invariant"])]["verdict"] == "TIMEOUT" for r in g)
    print(f"  {name}: {len(g)} | no answer at bound 10 on 11 Nov: {b} ({100*b/len(g):.1f}%) | still no answer on the quiet machine: {a} ({100*a/len(g):.1f}%)")
