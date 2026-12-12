"""Coordinator's analysis of the bounded reading C (out/Cu.jsonl): --loop-invariant-check --unwind 10.
Reuses classify_C from analyze.py without running its report."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, sys, collections, statistics, io, contextlib
HERE = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, HERE + "/src")
name = sys.argv[1] if len(sys.argv) > 1 else "Cu"   # read before the import: analyze.py overwrites sys.argv
with contextlib.redirect_stdout(io.StringIO()):
    import analyze as A
d = A.load(name)
uniq, rows = A.uniq, A.rows
print(f"{name}: ran {len(d)} of {len(uniq)} distinct pairs;", dict(collections.Counter(r["verdict"] for r in d.values())))
print("time:", A.timing(d.values()))
cls = {k: A.classify_C(r) for k, r in d.items()}
for grp in ("wrong", "proved", "no answer"):
    dk = [k for k in uniq if uniq[k]["full"] == grp and k in d]
    allk = [(r["instance"], r["invariant"]) for r in rows if r["full"] == grp]
    alld = [k for k in allk if k in d]
    print(f"\nUAutomizer {grp}: distinct {len(dk)}, samples {len(alld)} of {len(allk)}")
    cd, ca = collections.Counter(cls[k] for k in dk), collections.Counter(cls[k] for k in alld)
    for o in sorted(set(cd) | set(ca)):
        print(f"  {o:70s} {cd[o]:5d} {ca[o]:5d}")
print("\nwrong and accepted:")
for k in sorted(k for k in d if uniq[k]["full"] == "wrong" and d[k]["verdict"] == "ACCEPT"):
    print("  ", k[0], "|", k[1], "| A@1,10 =", uniq[k]["A"].get(1), uniq[k]["A"].get(10))
print("\nproved, by plain bounded check at 10 x this reading:")
ct = collections.Counter((uniq[k]["A"].get(10), cls[k]) for k in d if uniq[k]["full"] == "proved")
for k, v in sorted(ct.items(), key=str): print("  ", k, v)
