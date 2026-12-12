"""Seven-model table (coordinator's own code). Wrong = refuted by UAutomizer in the main pass or in the
longer-limit rerun. The 23 invalid pointer comparisons of x_pointer/the23.jsonl are set aside.
Run from experiments/nov23:  python x_lake/audit/combined.py"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, glob, collections
REPO = _REPO
K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]
trips = {k: v["10"] for k, v in json.load(open("x_trips/trips_final.json")).items()}
models = collections.OrderedDict()
# ---- earlier data (11 November) ----
cand = [r for p in sorted(glob.glob(f"{REPO}/data/candidates*.jsonl")) for r in J(p)]
full = {}
for p in sorted(glob.glob(f"{REPO}/results/full_*.jsonl")):
    for r in J(p): full[(r["instance"], r["invariant"])] = r["full_correct"]
cheap = collections.defaultdict(dict)
for p in sorted(glob.glob(f"{REPO}/results/cheap_*.jsonl")):
    for r in J(p): cheap[r["cid"]][r["k"]] = r["verdict"]
retry = {(r["instance"], r["invariant"]): r["retry_verdict"] for r in J("x_undecided/retry.jsonl")}
the23 = J("x_pointer/the23.jsonl")
the23_cids = {r["cid"] for r in the23} if "cid" in the23[0] else None
for c in cand:
    if not c["valid"]: continue
    v1 = c.get("full_correct") or full.get((c["instance"], c["invariant"]))
    v2 = retry.get((c["instance"], c["invariant"]))
    models.setdefault(c["model"], []).append(dict(c, v1=v1, v2=v2, cheap=cheap[c["cid"]], ptr=(c["cid"] in the23_cids) if the23_cids else None))
# ---- lake ----
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"x_lake/results/full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(f"x_lake/results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"x_lake/results/cand_{tag}.jsonl"):
        if not c["valid"]: continue
        key = (c["instance"], c["invariant"])
        models.setdefault(tag, []).append(dict(c, v1=full.get(key), v2=f2.get(key), cheap=cheap[c["cid"]], ptr=False))
def final(r):
    if r["v1"] in ("TRUE", "FALSE"): return r["v1"]
    if r["v2"] in ("TRUE", "FALSE"): return r["v2"]
    return "none"
tot = collections.Counter(); out = {}
print("model | usable | proved | wrong | undecided | set aside | wrong accepted at 1,2,5,10,20,50 | at 10 by kind | wrong on loops that can pass 10 trips: accepted/total | loops with an accepted wrong answer")
allrows = []
for m, rows in models.items():
    aside = [r for r in rows if r["ptr"]]
    keep = [r for r in rows if not r["ptr"]]
    f = collections.Counter(final(r) for r in keep)
    wrong = [r for r in keep if final(r) == "FALSE"]
    acc = {k: sum(r["cheap"].get(k) == "ACCEPT" for r in wrong) for k in K}
    a10 = [r for r in wrong if r["cheap"].get(10) == "ACCEPT"]
    kind = collections.Counter("inner-loop program" if r["instance"].startswith("nested_delay") else "late failure elsewhere" for r in a10)
    more = [r for r in wrong if trips[r["instance"]] == "more"]
    print(f"{m} | {len(rows)} | {f['TRUE']} | {f['FALSE']} | {f['none']} | {len(aside)} | {[acc[k] for k in K]} | {dict(kind)} | "
          f"{sum(r['cheap'].get(10)=='ACCEPT' for r in more)}/{len(more)} | {len({r['instance'] for r in a10})} loops, {len({(r['instance'], r['invariant']) for r in a10})} distinct")
    for r in a10: r["_m"] = m
    allrows += a10
    A = [r for r in keep if r["cheap"].get(10) == "ACCEPT"]; Am = [r for r in A if trips[r["instance"]] == "more"]
    extra = dict(a10_loops=len({r["instance"] for r in a10}), a10_distinct=len({(r["instance"], r["invariant"]) for r in a10}),
                 a10_programs=len({r["instance"].split("::")[0] for r in a10}),
                 late_loops=sorted({r["instance"] for r in a10 if not r["instance"].startswith("nested_delay")}),
                 late_distinct=len({(r["instance"], r["invariant"]) for r in a10 if not r["instance"].startswith("nested_delay")}),
                 accepted10=len(A), accepted10_by=dict(collections.Counter(final(r) for r in A)),
                 accepted10_more=len(Am), accepted10_more_by=dict(collections.Counter(final(r) for r in Am)))
    out[m] = dict(usable=len(rows), proved=f["TRUE"], wrong=f["FALSE"], undecided=f["none"], aside=len(aside), acc=acc,
                  kind=dict(kind), more=[sum(r['cheap'].get(10)=='ACCEPT' for r in more), len(more)],
                  mainpass_wrong=sum(r["v1"] == "FALSE" for r in keep), mainpass_acc10=sum(r["v1"] == "FALSE" and r["cheap"].get(10) == "ACCEPT" for r in keep))
    out[m].update(extra)
grp = {"earlier four Qwen3 models": [m for m in models if "/" in m], "three Loop-R1 base models on lake": [m for m in models if "/" not in m], "all seven": list(models)}
for g, ms in grp.items():
    w = sum(out[m]["wrong"] for m in ms)
    print(f"{g}: wrong {w}; accepted", {k: sum(out[m]['acc'][k] for m in ms) for k in K}, "| at 10 by kind",
          dict(sum((collections.Counter(out[m]['kind']) for m in ms), collections.Counter())), "| main pass only:",
          sum(out[m]['mainpass_acc10'] for m in ms), "of", sum(out[m]['mainpass_wrong'] for m in ms))
print("\naccepted-at-10 wrong answers outside the inner-loop program:")
d = collections.Counter((r["_m"], r["instance"], r["invariant"], "".join(r["cheap"].get(k, "?")[0] for k in K)) for r in allrows if not r["instance"].startswith("nested_delay"))
for (m, i, inv, pat), n in sorted(d.items()): print(f"  {m} x{n} {pat} {i} | {inv[:100]}")
json.dump(out, open("x_lake/audit/combined.json", "w"), indent=1)

# ---- of the answers the bound-10 check accepts, how many are wrong? ----
print("\nmodel | accepted at 10 | proved | wrong | undecided | (set-aside pointer cases excluded)")
for m, rows in models.items():
    a = [r for r in rows if not r["ptr"] and r["cheap"].get(10) == "ACCEPT"]
    f = collections.Counter(final(r) for r in a)
    print(f"{m} | {len(a)} | {f['TRUE']} | {f['FALSE']} ({100*f['FALSE']/max(1,len(a)):.1f}%) | {f['none']}")
    # same on loops that can pass 10 trips
    b = [r for r in a if trips[r["instance"]] == "more"]
    g = collections.Counter(final(r) for r in b)
    print(f"      on loops that can pass 10 trips: accepted {len(b)} | proved {g['TRUE']} | wrong {g['FALSE']} ({100*g['FALSE']/max(1,len(b)):.1f}%) | undecided {g['none']}")
