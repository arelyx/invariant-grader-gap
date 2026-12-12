"""Quick summary of one new run made with `make generate` and `make grade`.

usage: .venv/bin/python scripts/summarize_run.py runs/<tag>

Reads runs/<tag>/candidates.jsonl, cheap.jsonl (ESBMC, per bound) and full.jsonl (UAutomizer)
and prints, for each bound k, how many wrong answers (UAutomizer FALSE) the bounded check accepts.
This is a first look only. The final tables (src/final_tables.py) also retry undecided answers
with longer limits, set aside pointer comparisons with 0, and give intervals over programs.
"""
import collections
import json
import sys
from pathlib import Path

d = Path(sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__))
J = lambda p: [json.loads(l) for l in open(p)] if p.exists() else []  # noqa: E731
cands = J(d / "candidates.jsonl")
if not cands:
    sys.exit(f"no answers in {d}/candidates.jsonl")
full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(d / "full.jsonl")}
cheap = collections.defaultdict(dict)
for r in J(d / "cheap.jsonl"):
    cheap[r["cid"]][r["k"]] = r["verdict"]

usable = [c for c in cands if c["valid"]]
ua = collections.Counter(full.get((c["instance"], c["invariant"]), "not run") for c in usable)
print(f"{d}: {len(cands)} answers on {len({c['instance'] for c in cands})} loops, {len(usable)} usable")
print("UAutomizer: " + ", ".join(f"{v} {n}" for v, n in ua.most_common()))
wrong = [c for c in usable if full.get((c["instance"], c["invariant"])) == "FALSE"]
proved = [c for c in usable if full.get((c["instance"], c["invariant"])) == "TRUE"]
ks = sorted({k for v in cheap.values() for k in v})
print(f"\n{'bound k':>8}  {'wrong answers accepted':>24}  {'proved answers not accepted':>28}")
for k in ks:
    acc = sum(cheap[c["cid"]].get(k) == "ACCEPT" for c in wrong)
    miss = sum(cheap[c["cid"]].get(k) != "ACCEPT" for c in proved)
    pct = f"({100 * acc / len(wrong):.1f}%)" if wrong else ""
    print(f"{k:>8}  {acc:>8} of {len(wrong):<5} {pct:>8}  {miss:>12} of {len(proved)}")
