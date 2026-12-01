"""Join k-induction results with UAutomizer and bounded-check verdicts.
usage: python analyze_kind.py kind_k10.jsonl [label]   -> prints markdown, writes analysis_<label>.json
"""
import json, statistics, sys
from collections import Counter, defaultdict
import common

kpath = sys.argv[1]; label = sys.argv[2] if len(sys.argv) > 2 else "k10"
cands, full, cheap, cheap_secs, inst = common.load()
kind = {}
for l in open(kpath):
    r = json.loads(l)
    if r["step"]:
        r["step"] = r["step"].split(" (")[0]   # "inductive step (k = 2)" -> "inductive step"
    kind[(r["instance"], r["invariant"])] = r
rows = []
for c in cands:
    if not c["valid"]:
        continue
    fc = c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
    if fc is None or len(cheap.get(c["cid"], {})) < 6:
        continue
    key = (c["instance"], c["invariant"])
    rows.append({**c, "ua": common.full_class(fc), "bmc": cheap[c["cid"]], "kind": kind.get(key)})
uniq = {}
for r in rows:
    uniq.setdefault((r["instance"], r["invariant"]), r)
P = list(uniq.values())
ko = lambda r: r["kind"]["outcome"] if r["kind"] else "not run"
OUT = ["proved", "violation", "unknown", "timeout", "error", "not run"]
UA = ["proved", "wrong", "no answer"]
md = [f"# k-induction ({label}) joined with UAutomizer and bounded check", "",
      f"Samples graded by UAutomizer and bounded check: {len(rows)}; distinct pairs: {len(P)}; "
      f"distinct pairs with a k-induction result: {sum(r['kind'] is not None for r in P)}.", ""]
res = {}
for name, rs in (("per sample", rows), ("per distinct pair", P)):
    ct = Counter((ko(r), r["ua"]) for r in rs)
    res[name] = {f"{a}|{b}": ct[(a, b)] for a in OUT for b in UA}
    md += [f"## k-induction outcome vs UAutomizer, {name} (n={len(rs)})", "",
           "| k-induction \\ UAutomizer | proved | wrong | no answer | total |", "|---|---|---|---|---|"]
    for a in OUT:
        if any(ct[(a, b)] for b in UA):
            md.append(f"| {a} | " + " | ".join(str(ct[(a, b)]) for b in UA) + f" | {sum(ct[(a, b)] for b in UA)} |")
    md.append("| total | " + " | ".join(str(sum(ct[(a, b)] for a in OUT)) for b in UA) + f" | {len(rs)} |")
    md.append("")
# step at which proofs concluded
for name, rs in (("per distinct pair", P),):
    st = Counter((ko(r), r["kind"]["step"] if r["kind"] else None) for r in rs)
    md += ["## Concluding step (per distinct pair)", "", "| outcome | step | count |", "|---|---|---|"]
    for (a, s), n in sorted(st.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
        md.append(f"| {a} | {s} | {n} |")
    md.append("")
    kp = Counter(r["kind"]["k"] for r in rs if ko(r) == "proved")
    md += [f"k at which proofs concluded (distinct pairs): {dict(sorted(kp.items()))}", ""]
    dis = Counter((ko(r), r["ua"]) for r in rs if r["kind"] and r["kind"].get("indstep_disabled"))
    md += [f"Pairs where ESBMC printed 'Disabling inductive step' (loop writes through a pointer): "
           f"{sum(dis.values())} of {len(rs)}; by (outcome, UAutomizer): {dict(dis)}", ""]
# wrong invariants proved
wp = [r for r in P if r["ua"] == "wrong" and ko(r) == "proved"]
wps = [r for r in rows if r["ua"] == "wrong" and ko(r) == "proved"]
md += [f"## Wrong invariants (UAutomizer FALSE) that k-induction proved: {len(wp)} distinct pairs, {len(wps)} samples", ""]
for r in wp:
    md.append(f"- {r['instance']}: `{r['invariant']}` (step {r['kind']['step']}, k={r['kind']['k']}, bmc@10 {r['bmc'][10]}, bmc@50 {r['bmc'][50]}, n={r['kind']['n']})")
md.append("")
# UA proved: kind vs bmc@10
for name, rs in (("per sample", rows), ("per distinct pair", P)):
    pr = [r for r in rs if r["ua"] == "proved"]
    ct = Counter((ko(r), r["bmc"][10]) for r in pr)
    B = ["ACCEPT", "REJECT", "TIMEOUT", "ERROR"]
    md += [f"## UAutomizer-proved invariants, {name} (n={len(pr)}): k-induction vs bounded check at bound 10", "",
           "| k-induction \\ bounded@10 | " + " | ".join(B) + " | total |", "|---|---|---|---|---|---|"]
    for a in OUT:
        if any(ct[(a, b)] for b in B):
            md.append(f"| {a} | " + " | ".join(str(ct[(a, b)]) for b in B) + f" | {sum(ct[(a, b)] for b in B)} |")
    md.append("| total | " + " | ".join(str(sum(ct[(a, b)] for a in OUT)) for b in B) + f" | {len(pr)} |")
    md.append("")
    res[f"ua_proved {name}"] = {f"{a}|{b}": ct[(a, b)] for a in OUT for b in B}
# UA proved, k-induction violation (list)
pv = [r for r in P if r["ua"] == "proved" and ko(r) == "violation"]
md += [f"UAutomizer-proved pairs where k-induction found a violation: {len(pv)} distinct; bounded@10 on them: {dict(Counter(r['bmc'][10] for r in pv))}", ""]
for r in pv:
    md.append(f"- {r['instance']}: `{r['invariant']}` (k={r['kind']['k']}, bmc@10 {r['bmc'][10]})")
md.append("")
# time
def stats(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median": round(statistics.median(xs), 2), "mean": round(statistics.mean(xs), 2),
            "p90": round(xs[int(0.9 * (len(xs) - 1))], 2), "max": round(xs[-1], 2)}
kt = [r["kind"]["seconds"] for r in P if r["kind"]]
bt = [cheap_secs[r["cid"]][10] for r in P if 10 in cheap_secs[r["cid"]]]
bt_all = [cheap_secs[r["cid"]].get(10, 0.0) for r in P]
md += ["## Seconds per check (distinct pairs, wall clock on a shared machine)", "",
       "| checker | n | median | mean | p90 | max |", "|---|---|---|---|---|---|"]
for nm, xs in ((f"k-induction {label}", kt), ("bounded@10, pairs where k=10 actually ran", bt),
               ("bounded@10, carried rows counted as 0 s", bt_all),
               (f"k-induction {label}, same pairs where bounded k=10 actually ran",
                [r["kind"]["seconds"] for r in P if r["kind"] and 10 in cheap_secs[r["cid"]]])):
    s = stats(xs); md.append(f"| {nm} | {s['n']} | {s['median']} | {s['mean']} | {s['p90']} | {s['max']} |")
md.append("")
# by outcome
md += ["k-induction seconds by outcome (distinct pairs): " + ", ".join(
    f"{o}: median {stats([r['kind']['seconds'] for r in P if ko(r)==o])['median']} (n={sum(ko(r)==o for r in P)})"
    for o in OUT[:5] if any(ko(r) == o for r in P)), ""]
# selection
by = defaultdict(list)
for r in rows:
    if r["batch"] != "single":
        by[r["instance"]].append(r)
n = len(by); hits = Counter()
for v in by.values():
    v = sorted(v, key=lambda r: r["sample"])
    acc = [r for r in v if r["bmc"][10] == "ACCEPT"]
    hits["bmc10"] += (acc[0] if acc else v[0])["ua"] == "proved"
    bnr = [r for r in v if r["bmc"][10] != "REJECT"]
    hits["bmc10_fair"] += (acc[0] if acc else (bnr[0] if bnr else v[0]))["ua"] == "proved"
    pr = [r for r in v if ko(r) == "proved"]
    nr = [r for r in v if ko(r) not in ("violation",)]
    pick = pr[0] if pr else (nr[0] if nr else v[0])
    hits["kind"] += pick["ua"] == "proved"
    nr2 = [r for r in v if ko(r) in ("unknown",)]
    pick = pr[0] if pr else (nr2[0] if nr2 else v[0])
    hits["kind_strict"] += pick["ua"] == "proved"
    hits["first"] += v[0]["ua"] == "proved"
    hits["oracle"] += any(r["ua"] == "proved" for r in v)
    hits["loops_with_a_kind_proof"] += bool(pr)
    pick = pr[0] if pr else (acc[0] if acc else v[0])
    hits["kind_then_bmc10"] += pick["ua"] == "proved"
md += [f"## Picking one of 8 samples per loop (batch w4b8, {n} loops; good = UAutomizer proves the pick)", "",
       f"- first sample: {hits['first']}/{n}",
       f"- first sample the bounded check accepts at bound 10, else first sample: {hits['bmc10']}/{n}",
       f"- first sample the bounded check accepts at bound 10, else first it does not reject (timeout/error), else first sample: {hits['bmc10_fair']}/{n}",
       f"- first sample k-induction proves, else first it does not refute (unknown/timeout/error), else first sample: {hits['kind']}/{n}",
       f"- same, but 'does not refute' counts only 'unknown' (not timeout/error): {hits['kind_strict']}/{n}",
       f"- first k-induction proof, else first bounded@10 accept, else first sample: {hits['kind_then_bmc10']}/{n}",
       f"- loops where at least one sample is k-induction proved: {hits['loops_with_a_kind_proof']}/{n}",
       f"- best possible (any sample UAutomizer-proved): {hits['oracle']}/{n}", ""]
res["selection"] = dict(hits, n=n)
open(f"analysis_{label}.json", "w").write(json.dumps(res, indent=1))
open(f"analysis_{label}.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
