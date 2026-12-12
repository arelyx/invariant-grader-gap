"""Final tables for notes.md. Reads only out/*.jsonl and the repo data; runs no tool.
usage: python src/final.py > out/final_tables.md"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import contextlib
import io
import json
import random
import statistics
import sys
from collections import Counter

HERE = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, HERE + "/src")
with contextlib.redirect_stdout(io.StringIO()):
    import analyze as A   # loads data; its report is discarded

uniq, rows, inst = A.uniq, A.rows, A.inst
GROUPS = ("wrong", "proved", "no answer")
ALLN = {g: sum(r["full"] == g for r in rows) for g in GROUPS}
DN = {g: sum(u["full"] == g for u in uniq.values()) for g in GROUPS}


def classify(r):
    v = r["verdict"]
    if v == "ACCEPT":
        return "accepted"
    if v in ("TIMEOUT", "ERROR", "UNKNOWN", "BUILD_ERROR"):
        return "no answer: " + v
    b, s = A.claim_of(r, "base case"), A.claim_of(r, "inductive step")
    if b == "FAILED":
        return "rejected: base case, marked loop"
    if s == "FAILED":
        return "rejected: inductive step, marked loop"
    lb, ls = A.claim_of(r, "base case", False), A.claim_of(r, "inductive step", False)
    if "FAILED" in (lb, ls):
        return "rejected: same invariant on a later loop"
    if any(c["status"] == "FAILED" and "unwinding assertion" in c["text"] for c in r["claims"]):
        return "rejected: unwinding assertion"
    if A.other_failed(r):
        if b == "PASSED" and s == "PASSED":
            return "rejected: program assertion (base and step passed)"
        return "rejected: program assertion (base/step not both checked)"
    return "rejected: claim not identified"


def table(name, d, cls=classify):
    P = print
    P(f"\n### {name}\n")
    P(f"Ran {len(d)} of {len(uniq)} distinct pairs. Raw verdicts: {dict(Counter(r['verdict'] for r in d.values()))}. "
      f"Time per check: {A.timing(d.values())}.\n")
    c = {k: cls(r) for k, r in d.items()}
    outs = sorted(set(c.values()))
    P("| outcome | " + " | ".join(f"{g}: distinct | {g}: samples" for g in GROUPS) + " |")
    P("|---|" + "---|---|" * len(GROUPS))
    for o in outs + ["(not run)"]:
        cells = []
        for g in GROUPS:
            dk = [k for k in uniq if uniq[k]["full"] == g]
            sk = [(r["instance"], r["invariant"]) for r in rows if r["full"] == g]
            if o == "(not run)":
                x, y = sum(k not in d for k in dk), sum(k not in d for k in sk)
            else:
                x, y = sum(c.get(k) == o for k in dk), sum(c.get(k) == o for k in sk)
            cells += [f"{x}/{DN[g]}", f"{y}/{ALLN[g]}"]
        P(f"| {o} | " + " | ".join(cells) + " |")
    return c


def load(n):
    return A.load(n)


# ---------- B / B2 ----------
print("## Readings B and B2\n")
keys = sorted(uniq)
rej = [k for k in keys if uniq[k]["A"].get(1) == "REJECT"]
prv = [k for k in keys if uniq[k]["full"] == "proved"]
rnd = random.Random(0)
s1 = rnd.sample(rej, 300)
s2 = rnd.sample([k for k in prv if k not in set(s1)], 100)
print(f"Sample: {len(s1)} of {len(rej)} distinct pairs that reading A rejects at k=1 (UAutomizer: "
      f"{dict(Counter(uniq[k]['full'] for k in s1))}), plus {len(s2)} of {len(prv)} UAutomizer-proved pairs.\n")
for m in ("B", "B2"):
    d = load(m)
    base = {k[0]: r["verdict"] for k, r in load(m + "_baseline").items()}
    print(f"- {m} baseline (219 programs, no candidate): {dict(Counter(base.values()))}; "
          f"time {A.timing(load(m + '_baseline').values())}")
    for nm, ks in (("A-rejected@1 sample", s1), ("proved sample", s2)):
        v = Counter(d[k]["verdict"] for k in ks)
        both = [k for k in ks if d[k]["verdict"] in ("ACCEPT", "REJECT")
                and base[inst[k[0]]["file"]] in ("ACCEPT", "REJECT")]
        same = sum(d[k]["verdict"] == base[inst[k[0]]["file"]] for k in both)
        print(f"- {m}, {nm}: {dict(v)}; both this run and the no-candidate run answered on {len(both)}, "
              f"same verdict on {same} of {len(both)}")
    w = [k for k in s1 if uniq[k]["full"] == "wrong"]
    print(f"- {m}: UAutomizer-wrong pairs in the A-rejected sample accepted: "
          f"{sum(d[k]['verdict'] == 'ACCEPT' for k in w)} of {len(w)}")
    print(f"- {m} time per check: {A.timing([d[k] for k in s1 + s2])}\n")

# ---------- C family ----------
print("## Readings with the loop-invariant flags\n")
res = {}
for m, title in (("C", "C: --loop-invariant-check (no --unwind); stopped at 2190 of 2846"),
                 ("Cu", "Cu: --loop-invariant-check --unwind 10 --no-unwinding-assertions"),
                 ("Cump", "Cump: Cu plus --multi-property (all claims reported)"),
                 ("C2", "C2: --loop-invariant --unwind 10 --no-unwinding-assertions, random 500 (seed 0)")):
    d = load(m)
    res[m] = (d, table(title, d))

print("\n## Wrong invariants accepted\n")
for m in ("C", "Cu", "Cump", "C2"):
    d = res[m][0]
    w = sorted(k for k in d if uniq[k]["full"] == "wrong" and d[k]["verdict"] == "ACCEPT")
    nd = sum(uniq[k]["full"] == "wrong" for k in d)
    ns = sum(1 for r in rows if r["full"] == "wrong" and (r["instance"], r["invariant"]) in set(w))
    print(f"- {m}: {len(w)} distinct of {nd} wrong pairs run ({ns} samples)")
    for k in w:
        print(f"  - `{k[0]}` : `{k[1][:120]}` (A@1 {uniq[k]['A'].get(1)}, A@10 {uniq[k]['A'].get(10)})")

# ---------- per-claim tables from Cump ----------
print("\n## Per-claim results under Cump (every claim reported)\n")
d = res["Cump"][0]


def cat_status(r, cat):
    inv = A.inv_claims(r)
    ml = A.marked_line(r)
    if cat == "base case (marked loop)":
        st = [c["status"] for c in inv if "base case" in c["text"] and c["line"] == ml]
    elif cat == "inductive step (marked loop)":
        st = [c["status"] for c in inv if "inductive step" in c["text"] and c["line"] == ml]
    elif cat == "program assertion":
        st = [c["status"] for c in r["claims"] if not c["text"].startswith("loop invariant")
              and "unwinding assertion" not in c["text"]]
    else:  # later loops
        st = [c["status"] for c in inv if c["line"] != ml]
    if not st:
        return "not printed (" + r["verdict"] + ")"
    for s_ in ("FAILED", "UNKNOWN", "NOT CHECKED", "PASSED"):
        if s_ in st:
            return s_
    return st[0]


for cat in ("base case (marked loop)", "inductive step (marked loop)", "program assertion",
            "invariant applied to later loops"):
    print(f"\n### {cat}\n")
    cs = {k: cat_status(r, cat) for k, r in d.items()}
    outs = sorted(set(cs.values()))
    print("| status | " + " | ".join(f"{g}: distinct | {g}: samples" for g in GROUPS) + " |")
    print("|---|" + "---|---|" * len(GROUPS))
    for o in outs:
        cells = []
        for g in GROUPS:
            x = sum(cs[k] == o for k in d if uniq[k]["full"] == g)
            y = sum(1 for r in rows if r["full"] == g and cs.get((r["instance"], r["invariant"])) == o)
            cells += [f"{x}/{DN[g]}", f"{y}/{ALLN[g]}"]
        print(f"| {o} | " + " | ".join(cells) + " |")

later = [k for k, r in d.items() if any(c["line"] != A.marked_line(r) for c in A.inv_claims(r))]
print(f"\nPairs where ESBMC attached the invariant to at least one later loop (Cump claims on a second "
      f"line): {len(later)} of {len(d)} distinct pairs, on {len({k[0] for k in later})} of "
      f"{len({k[0] for k in d})} loops.")
lf = [k for k in later if cat_status(d[k], 'later') == 'FAILED']
print(f"Of those, the later-loop claim FAILED on {len(lf)}; UAutomizer class of those: "
      f"{dict(Counter(uniq[k]['full'] for k in lf))}.")

# ---------- consistency Cu vs Cump, C2 vs Cu on same pairs ----------
print("\n## Consistency\n")
cu, cm, c2, c = res["Cu"][0], res["Cump"][0], res["C2"][0], res["C"][0]
print("- Cu vs Cump verdict pairs:", dict(Counter((cu[k]["verdict"], cm[k]["verdict"]) for k in cu if k in cm)))
print("- C2 vs Cu on the 500:", dict(Counter((c2[k]["verdict"], cu[k]["verdict"]) for k in c2)))
print("- C (unbounded) vs Cu on 2190:", dict(Counter((c[k]["verdict"], cu[k]["verdict"]) for k in c)))
print("- C2 outcome vs Cu outcome on the 500 (proved only):",
      dict(Counter((res['C2'][1][k], res['Cu'][1][k]) for k in c2 if uniq[k]['full'] == 'proved').most_common(12)))
