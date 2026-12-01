"""Which correct invariants does the bounded check fail to answer in 30 s, and is there a pattern?

A checker used as a training score that gives no answer in time has to be scored somehow.
If the unanswered ones are a particular kind of invariant, the score is biased against that kind.
"""
import re
from collections import Counter, defaultdict
from load import rows, BOUNDS

R = rows()
proved = [r for r in R if r["full"] == "proved"]
print("proved", len(proved))


def family(f):
    # nla-digbench style names: cohencu-ll_unwindbound5_3.c -> cohencu ; others: prefix letters
    return re.split(r"[-_.\d]", f)[0]


def nonlinear(inv):
    """A product of two things that are not plain numbers, or a % or /."""
    return bool(re.search(r"[A-Za-z_\)]\s*\*\s*[A-Za-z_\(]", inv)) or "%" in inv or "/" in inv


for k in (10, 50):
    print(f"\n== bound {k}: verdict of the bounded check on proved invariants")
    c = Counter(r["cheap"][k] for r in proved)
    print(dict(c))
    for name, test in (("nonlinear (product of variables, % or /)", nonlinear),
                       ("linear", lambda s: not nonlinear(s))):
        g = [r for r in proved if test(r["invariant"])]
        t = sum(r["cheap"][k] == "TIMEOUT" for r in g)
        print(f"  {name}: no answer {t}/{len(g)} = {100*t/max(1,len(g)):.1f}%")
    for name, test in (("loop has a cap in the file name", lambda r: r["cap"] is not None),
                       ("no cap", lambda r: r["cap"] is None)):
        g = [r for r in proved if test(r)]
        t = sum(r["cheap"][k] == "TIMEOUT" for r in g)
        print(f"  {name}: no answer {t}/{len(g)} = {100*t/max(1,len(g)):.1f}%")
    fam = defaultdict(lambda: [0, 0])
    for r in proved:
        fam[family(r["file"])][1] += 1
        fam[family(r["file"])][0] += r["cheap"][k] == "TIMEOUT"
    top = sorted(fam.items(), key=lambda kv: -kv[1][0])[:10]
    tot = sum(v[0] for v in fam.values())
    print("  program families with the most unanswered (unanswered/proved):",
          ", ".join(f"{f} {a}/{b}" for f, (a, b) in top), "| total unanswered", tot)

# split by hard/easy and by whether the program itself is slow for UAutomizer
for k in (10, 50):
    for s in ("easy", "hard"):
        g = [r for r in proved if r["split"] == s]
        t = sum(r["cheap"][k] == "TIMEOUT" for r in g)
        print(f"bound {k}, {s} loops: no answer {t}/{len(g)} = {100*t/len(g):.1f}%")

# among proved invariants: how often is each grader the faster one (non-carried bounded-check times only)
import statistics
for k in (10, 50):
    pairs = [(r["secs"][k], r["t_full"]) for r in proved if k in r["secs"] and r["t_full"] and r["cheap"][k] == "ACCEPT"]
    print(f"bound {k}: answered proved invariants {len(pairs)}; bounded check median {statistics.median(p[0] for p in pairs):.2f} s, "
          f"UAutomizer median on the same {statistics.median(p[1] for p in pairs):.2f} s")
