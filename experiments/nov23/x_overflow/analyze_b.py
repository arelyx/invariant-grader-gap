"""Task B analysis: rebuild the main table with ESBMC --ir verdicts and compare with the 32-bit run.

Main table unit = candidate (all 3,935 valid samples graded by both tools, as in analyze.py's
"all" block). --ir verdicts are per distinct (loop, invariant) pair and copied to every sample.
Writes task_b_summary.json and prints markdown tables.
"""
import json
from collections import Counter, defaultdict

from common import BOUNDS, load

_, rows = load()
ir = defaultdict(dict)
irrow = {}
for l in open("ir_all.jsonl"):
    r = json.loads(l)
    ir[(r["instance"], r["invariant"])][r["k"]] = r["verdict"]
    irrow[(r["instance"], r["invariant"], r["k"])] = r
cov = [r for r in rows if len(ir.get((r["instance"], r["invariant"]), {})) == len(BOUNDS)]
uniq = {}
for r in cov:
    uniq.setdefault((r["instance"], r["invariant"]), r)
print(f"candidates graded by both: {len(rows)}; with all six --ir bounds: {len(cov)}")
print(f"distinct pairs with all six --ir bounds: {len(uniq)}")
out = {"n_candidates": len(cov), "n_pairs": len(uniq)}


def table(rs, name):
    wrong = [r for r in rs if r["full"] == "wrong"]
    proved = [r for r in rs if r["full"] == "proved"]
    noans = [r for r in rs if r["full"] == "no answer"]
    print(f"\n### {name}: {len(rs)} ({len(proved)} proved, {len(wrong)} wrong, {len(noans)} no answer)\n")
    print("| k | wrong accepted, 32-bit | wrong accepted, --ir | wrong: --ir no answer (TIMEOUT/ERROR) | "
          "proved rejected, 32-bit | proved rejected, --ir | proved: --ir no answer |")
    print("|---|---|---|---|---|---|---|")
    res = {}
    for k in BOUNDS:
        ir_ = lambda r: ir[(r["instance"], r["invariant"])][k]
        a32 = sum(r["cheap"][k] == "ACCEPT" for r in wrong)
        air = sum(ir_(r) == "ACCEPT" for r in wrong)
        nw = sum(ir_(r) in ("TIMEOUT", "ERROR") for r in wrong)
        r32 = sum(r["cheap"][k] == "REJECT" for r in proved)
        rir = sum(ir_(r) == "REJECT" for r in proved)
        npv = sum(ir_(r) in ("TIMEOUT", "ERROR") for r in proved)
        p = lambda x, n: f"{x}/{n} ({100 * x / n:.1f}%)"
        print(f"| {k} | {p(a32, len(wrong))} | {p(air, len(wrong))} | {nw} | {p(r32, len(proved))} | "
              f"{p(rir, len(proved))} | {npv} |")
        res[k] = {"wrong_acc_32": a32, "wrong_acc_ir": air, "wrong_ir_noans": nw,
                  "proved_rej_32": r32, "proved_rej_ir": rir, "proved_ir_noans": npv,
                  "n_wrong": len(wrong), "n_proved": len(proved)}
    return res


out["candidates"] = table(cov, "candidates (main table unit)")
out["pairs"] = table(list(uniq.values()), "distinct (loop, invariant) pairs")

print("\n### verdict changes 32-bit -> --ir, distinct pairs\n")
out["changes"] = {}
for k in BOUNDS:
    c = Counter((r["cheap"][k], ir[(r["instance"], r["invariant"])][k]) for r in uniq.values())
    out["changes"][k] = {f"{a}->{b}": n for (a, b), n in sorted(c.items()) if a != b}
    print(k, out["changes"][k])

print("\n### changes by UAutomizer class, distinct pairs, k=10\n")
for cls in ("proved", "wrong", "no answer"):
    c = Counter((r["cheap"][10], ir[(r["instance"], r["invariant"])][10]) for r in uniq.values() if r["full"] == cls)
    print(cls, {f"{a}->{b}": n for (a, b), n in sorted(c.items()) if a != b})

# ERRORs: which programs, and is the error new with --ir
print("\n### --ir ERROR rows (non-carried, distinct pairs)\n")
err = [(key, k) for key in uniq for k in BOUNDS if ir[key][k] == "ERROR"]
errpairs = {key for key, _ in err}
new = {key for key in errpairs if any(uniq[key]["cheap"][k] != "ERROR" and ir[key][k] == "ERROR" for k in BOUNDS)}
byprog = Counter(key[0].split("::")[0] for key in errpairs)
newprog = Counter(key[0].split("::")[0] for key in new)
msgs = Counter()
for key in new:
    for k in BOUNDS:
        if ir[key][k] == "ERROR":
            r = irrow[(*key, k)]
            msgs[(r["warn"][-1] if r["warn"] else r["tail"][-120:]).split("tmp/")[-1][:150]] += 1
print("pairs with an --ir ERROR at some bound:", len(errpairs), "programs:", dict(byprog))
print("pairs where --ir gives ERROR but 32-bit did not (at some bound):", len(new), dict(newprog))
for m, n in msgs.most_common(10):
    print(n, m)
out["ir_error_pairs"] = len(errpairs)
out["ir_error_programs"] = dict(byprog)
out["ir_new_error_pairs"] = len(new)
out["ir_new_error_programs"] = dict(newprog)
err32 = {key for key in uniq if any(uniq[key]["cheap"][k] == "ERROR" for k in BOUNDS)}
out["err32_pairs"] = len(err32)
print("pairs with a 32-bit ERROR at some bound:", len(err32))

# ACCEPT rows that print any warning other than the bound warning
wacc = [r for r in irrow.values() if r["verdict"] == "ACCEPT" and r["warn"]]
print("\n--ir ACCEPT rows with a warning/error line:", len(wacc))
for w, n in Counter(x for r in wacc for x in r["warn"]).most_common(10):
    print(n, w[:160])
json.dump(out, open("task_b_summary.json", "w"), indent=1)

# ---- classify the ACCEPT<->REJECT changes by program features -------------------------------
import re  # noqa: E402

from common import instances, query  # noqa: E402

inst = instances()


def features(iid, inv):
    # the instrumented program both tools check (no library prototypes in it)
    src = query(inst, iid, inv)
    f = []
    if re.search(r"\bunsigned\b", src):
        f.append("unsigned")
    if re.search(r"\b(float|double)\b", src):
        f.append("float")
    if re.search(r"<<|>>|(?<![&|])[&|](?![&|=])|\^|~", src.replace("&&", "").replace("||", "")):
        f.append("bitops")
    return "+".join(f) or "plain signed int"


flip = {}
for key, r in uniq.items():
    ks = [k for k in BOUNDS if {r["cheap"][k], ir[key][k]} == {"ACCEPT", "REJECT"}]
    if ks:
        flip[key] = (r["cheap"][ks[0]], ir[key][ks[0]], ks, r["full"])
print("\n### pairs whose verdict flips ACCEPT<->REJECT at some bound:", len(flip))
cnt = Counter((a + "->" + b, features(*key), full) for key, (a, b, ks, full) in flip.items())
for (d, f, full), n in sorted(cnt.items()):
    print(f"{n:4d}  {d:16s} program: {f:22s} UAutomizer: {full}")
out["flips"] = [{"instance": k[0], "invariant": k[1], "from": a, "to": b, "bounds": ks, "ua": full,
                 "features": features(*k)} for k, (a, b, ks, full) in flip.items()]
json.dump(out, open("task_b_summary.json", "w"), indent=1)
