"""Join readings B, B2, C, C2 with UAutomizer and reading A. Prints a markdown report to stdout."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

HERE = _REPO + "/experiments/nov23/x_loopinv_form"
sys.path.insert(0, HERE + "/src")
import data  # noqa: E402

inst, rows = data.load()
uniq = data.distinct(rows)
file_of = {k: v["file"] for k, v in inst.items()}


def load(name):
    p = f"{HERE}/out/{name}.jsonl"
    d = {}
    if os.path.exists(p):
        for l in open(p):
            r = json.loads(l)
            d[(r["instance"], r["invariant"])] = r     # last line wins (re-runs)
    return d


def timing(rs):
    s = [r["seconds"] for r in rs if r.get("verdict") != "BUILD_ERROR"]
    if not s:
        return "no runs"
    s.sort()
    return (f"{len(s)} runs, median {statistics.median(s):.2f} s, mean {statistics.mean(s):.2f} s, "
            f"90th pct {s[int(0.9 * (len(s) - 1))]:.2f} s, total {sum(s) / 3600:.2f} h")


def inv_claims(r):
    # text starts with "loop invariant"; a program-assertion claim can mention "loop invariant"
    # inside its UNKNOWN explanation ("vacuous discharge ... over-constrained loop invariant")
    return [c for c in r.get("claims", []) if c["text"].startswith("loop invariant")]


def marked_line(r):
    ls = [c["line"] for c in inv_claims(r)]
    return min(ls) if ls else None


def claim_of(r, word, own=True):
    """FAILED / PASSED / NOT CHECKED / None for the base-case or inductive-step claim.
    own=True: claims on the marked loop (smallest line); own=False: claims on later loops,
    to which ESBMC 8.6 --loop-invariant-check also applies the same invariant."""
    ml = marked_line(r)
    st = [c["status"] for c in inv_claims(r) if word in c["text"] and ((c["line"] == ml) == own)]
    if not st:
        return None
    for s_ in ("FAILED", "NOT CHECKED", "PASSED"):
        if s_ in st:
            return s_
    return st[0]


def other_failed(r):
    return [c for c in r.get("claims", []) if c["status"] == "FAILED"
            and not c["text"].startswith("loop invariant")]


def classify_C(r, mp=None):
    v = r["verdict"]
    if v == "ACCEPT":
        return "accepted"
    if v in ("TIMEOUT", "ERROR", "UNKNOWN", "BUILD_ERROR"):
        return "no answer: " + v
    src = mp if (mp and mp["verdict"] == "REJECT") else r
    b, s = claim_of(src, "base case"), claim_of(src, "inductive step")
    if b == "FAILED":
        return "rejected: base case (marked loop)"
    if s == "FAILED":
        return "rejected: inductive step (marked loop)"
    lb, ls = claim_of(src, "base case", False), claim_of(src, "inductive step", False)
    if lb == "FAILED" or ls == "FAILED":
        return "rejected: invariant applied to a LATER loop failed"
    if other_failed(src):
        if b == "PASSED" and s == "PASSED":
            return "rejected: program assertion only (base and step passed)"
        return "rejected: program assertion, base/step not both checked"
    return "rejected: claim not identified"


out = []
P = out.append

# ---------------- baseline -----------------
P("## Baseline: each program with no candidate, target assertion kept\n")
base = {}
for m in ("B", "B2"):
    d = load(f"{m}_baseline")
    base[m] = {k[0]: r for k, r in d.items()}
    P(f"- {m}: {len(d)} of 219 programs run. Verdicts: {dict(Counter(r['verdict'] for r in d.values()))}. "
      f"Time: {timing(d.values())}")
P("")

# ---------------- B / B2 sample ------------
P("## Readings B and B2 on the sample (seed 0)\n")
sys.argv = ["x", "bsample"]
import random  # noqa: E402
keys = sorted(uniq)
rej = [k for k in keys if uniq[k]["A"].get(1) == "REJECT"]
prv = [k for k in keys if uniq[k]["full"] == "proved"]
rnd = random.Random(0)
s1 = rnd.sample(rej, 300)
s2 = rnd.sample([k for k in prv if k not in set(s1)], 100)
for m in ("B", "B2"):
    d = load(m)
    for name, ks in (("A-rejected-at-k=1", s1), ("UAutomizer-proved", s2)):
        rs = [d[k] for k in ks if k in d]
        c = Counter(r["verdict"] for r in rs)
        same = Counter()
        for k in ks:
            if k not in d:
                continue
            b = base[m].get(file_of[k[0]])
            same[(d[k]["verdict"], b["verdict"] if b else "no baseline")] += 1
        P(f"- {m}, {name}: ran {len(rs)} of {len(ks)}. Verdicts {dict(c)}.")
        P(f"  - (verdict with candidate, verdict of same program with no candidate): "
          f"{dict(sorted(same.items()))}")
    allr = [d[k] for k in s1 + s2 if k in d]
    P(f"- {m} time per check: {timing(allr)}")
P("")

# ---------------- C / C2 -------------------
mp = load("Cmp")
for m in ("C", "C2"):
    d = load(m)
    P(f"## Reading {m}\n")
    P(f"Ran {len(d)} of {len(uniq)} distinct pairs. Raw verdicts: {dict(Counter(r['verdict'] for r in d.values()))}. "
      f"Time per check: {timing(d.values())}\n")
    cls = {k: classify_C(r, mp.get(k) if m == "C" else None) for k, r in d.items()}
    for grp in ("wrong", "proved", "no answer"):
        dk = [k for k in uniq if uniq[k]["full"] == grp and k in d]
        nd = sum(uniq[k]["full"] == grp for k in uniq)
        allk = [(r["instance"], r["invariant"]) for r in rows if r["full"] == grp]
        alld = [k for k in allk if k in d]
        P(f"### UAutomizer {grp}: distinct {len(dk)} of {nd} run; all samples {len(alld)} of {len(allk)}\n")
        P("| outcome | distinct pairs | all samples |")
        P("|---|---|---|")
        cd, ca = Counter(cls[k] for k in dk), Counter(cls[k] for k in alld)
        for o in sorted(set(cd) | set(ca)):
            P(f"| {o} | {cd[o]}/{len(dk)} | {ca[o]}/{len(alld)} |")
        P("")
    # cross with reading A at k=10
    P(f"Cross-tab, distinct pairs, reading A verdict at k=10 vs {m} outcome (wrong and proved only):\n")
    ct = Counter()
    for k in d:
        if uniq[k]["full"] in ("wrong", "proved"):
            ct[(uniq[k]["full"], uniq[k]["A"].get(10), cls[k])] += 1
    for (g, a, o), n in sorted(ct.items()):
        P(f"- {g}, A@10={a}, {m}: {o}: {n}")
    P("")
    if m == "C":
        P("### Wrong invariants (UAutomizer FALSE) that C accepts\n")
        for k in sorted(k for k in d if uniq[k]["full"] == "wrong" and d[k]["verdict"] == "ACCEPT"):
            P(f"- `{k[0]}`: `{k[1]}`  A@1={uniq[k]['A'].get(1)} A@10={uniq[k]['A'].get(10)} "
              f"claims={[(c['status'], c['text']) for c in d[k]['claims']]}")
        P("")
    # errors
    errs = [(k, r) for k, r in d.items() if r["verdict"] in ("ERROR", "UNKNOWN", "BUILD_ERROR")]
    P(f"### {m}: ERROR/UNKNOWN/BUILD_ERROR rows ({len(errs)})\n")
    tails = Counter()
    for k, r in errs:
        t = (r.get("tail") or r.get("error") or "").strip().splitlines()
        key = r["verdict"] + " | " + (" / ".join(x for x in t if "ERROR" in x or "error" in x)[-160:] or (t[-3:] and " / ".join(t[-3:])[-160:]) or "")
        tails[key] += 1
    for t, n in tails.most_common(15):
        P(f"- {n}: {t}")
    P("")

print("\n".join(out))
