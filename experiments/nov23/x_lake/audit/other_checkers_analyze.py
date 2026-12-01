"""Join other_checkers_all.jsonl with UAutomizer verdicts and the bound-10 check (run from experiments/nov23).
Per distinct (loop, invariant) pair of the three base models. UAutomizer class uses the main pass, then the 2x rerun."""
import json, collections
J = lambda p: [json.loads(l) for l in open(p)]
ua, b10 = {}, {}
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"x_lake/results/full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(f"x_lake/results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"x_lake/results/cand_{tag}.jsonl"):
        if not c["valid"]: continue
        k = (c["instance"], c["invariant"]); v = full.get(k)
        if v not in ("TRUE", "FALSE") and f2.get(k) in ("TRUE", "FALSE"): v = f2[k]
        ua[k] = {"TRUE": "proved", "FALSE": "wrong"}.get(v, "undecided"); b10[k] = cheap[c["cid"]].get(10)
R = collections.defaultdict(dict)
for r in J("x_lake/audit/other_checkers_all.jsonl"): R[r["mode"]][(r["instance"], r["invariant"])] = r
out = {"pairs": len(ua), "ua": dict(collections.Counter(ua.values()))}
def simple(v): return {"ACCEPT": "accepted", "REJECT": "rejected"}.get(v, "no answer")
print("distinct pairs", len(ua), dict(collections.Counter(ua.values())))
print("bound-10 check by UAutomizer class:")
t = collections.Counter((ua[k], simple(b10[k])) for k in ua); out["bound10"] = {f"{a}|{b}": n for (a, b), n in t.items()}
for g in ("proved", "wrong", "undecided"): print("  ", g, {o: t[(g, o)] for o in ("accepted", "rejected", "no answer")})
for mode in ("Cump", "kind10"):
    d = R[mode]; print(f"\n{mode}: ran {len(d)} of {len(ua)}; raw verdicts", dict(collections.Counter(r['verdict'] for r in d.values())))
    names = {"ACCEPT": "accepted" if mode == "Cump" else "proved", "REJECT": "rejected" if mode == "Cump" else "violation found",
             "UNKNOWN": "unknown", "TIMEOUT": "timeout", "ERROR": "error", "BUILD_ERROR": "build error"}
    t = collections.Counter((ua[k], names[r["verdict"]]) for k, r in d.items())
    out[mode] = {f"{a}|{b}": n for (a, b), n in t.items()}; out[mode + "_ran"] = len(d)
    for g in ("proved", "wrong", "undecided"): print("  ", g, sum(v for (a, _), v in t.items() if a == g), {o: v for (a, o), v in sorted(t.items()) if a == g})
    secs = sorted(r["seconds"] for r in d.values()); print("   seconds: median", secs[len(secs) // 2] if secs else None, "total h", round(sum(secs) / 3600, 2))
    if mode == "Cump":
        # which claim fails, for UAutomizer-proved pairs that reading C rejects
        def st(r, word):
            x = [s for s, txt in r["claims"] if word in txt]; return x[0] if x else None
        c = collections.Counter()
        for k, r in d.items():
            if ua[k] != "proved" or r["verdict"] != "REJECT": continue
            base, step, prog = st(r, "base case"), st(r, "inductive step"), st(r, "reach_error")
            c["fails base case" if base == "FAILED" else "fails inductive step" if step == "FAILED" else
              "passes base and step, fails only the program assertion" if (base == "PASSED" and step == "PASSED" and prog == "FAILED") else "other"] += 1
        print("   proved but rejected, by claim:", dict(c)); out["Cump_proved_rejected"] = dict(c)
        wa = [k for k, r in d.items() if ua[k] == "wrong" and r["verdict"] == "ACCEPT"]
        print("   wrong and accepted:", len(wa)); out["Cump_wrong_accepted"] = [list(k) for k in wa]
        for k in wa: print("     ", k[0], "|", k[1][:70], "| bound-10:", b10[k])
    else:
        wp = [k for k, r in d.items() if ua[k] == "wrong" and r["verdict"] == "ACCEPT"]
        print("   wrong and proved by k-induction:", len(wp)); out["kind_wrong_proved"] = [list(k) for k in wp]
        pv = [k for k, r in d.items() if ua[k] == "proved" and r["verdict"] == "REJECT"]
        print("   UAutomizer-proved with a k-induction violation:", len(pv), dict(collections.Counter(b10[k] for k in pv)))
json.dump(out, open("x_lake/audit/other_checkers_summary.json", "w"), indent=1)
