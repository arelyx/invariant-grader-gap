"""Bound table for every model on several sets of loops, and the pick-one-of-8 table.
AI-drafted working script (30 November). Loads data exactly as nov23/x_lake/audit/combined.py does.
Wrong = UAutomizer FALSE in the main pass or the longer-limit rerun. The 23 pointer comparisons
(x_pointer/the23.jsonl) are set aside unless stated.
Loop sets:
  all        362 loops
  nocap      259 loops whose program has no `counter++ < N` guard (the rule in pull request 1)
  cap<=10    77 counter-capped loops with N <= 10
  cap>=20    26 counter-capped loops with N >= 20
  more       155 loops that can make more than 10 trips (x_trips/trips_final.json, both tools)
  never      196 loops proved never to make more than 10 trips
  unknown    11 loops neither tool could classify
Run from experiments/nov30:  python loopsets.py"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, glob, collections, re
N23 = _REPO + "/experiments/nov23"
REPO = _REPO
K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]
inst = {i["id"]: i for i in json.load(open(f"{REPO}/data/instances.json"))}
CAP = re.compile(r"counter\s*\+\+\s*\)?\s*<\s*(\d+)")   # same expression as pull request 1
def cap(i):
    c = {int(n) for n in CAP.findall(inst[i]["original_program"])}
    assert len(c) <= 1
    return c.pop() if c else None
caps = {i: cap(i) for i in inst}
trips = {k: v["10"] for k, v in json.load(open(f"{N23}/x_trips/trips_final.json")).items()}
SETS = collections.OrderedDict([
    ("all", lambda i: True), ("nocap", lambda i: caps[i] is None),
    ("cap<=10", lambda i: caps[i] is not None and caps[i] <= 10), ("cap>=20", lambda i: caps[i] is not None and caps[i] >= 20),
    ("more", lambda i: trips[i] == "more"), ("never", lambda i: trips[i] not in ("more", "unknown")), ("unknown", lambda i: trips[i] == "unknown")])
models = collections.OrderedDict()
cand = [r for p in sorted(glob.glob(f"{REPO}/data/candidates*.jsonl")) for r in J(p)]
full = {}
for p in sorted(glob.glob(f"{REPO}/results/full_*.jsonl")):
    for r in J(p): full[(r["instance"], r["invariant"])] = r["full_correct"]
cheap = collections.defaultdict(dict)
for p in sorted(glob.glob(f"{REPO}/results/cheap_*.jsonl")):
    for r in J(p): cheap[r["cid"]][r["k"]] = r["verdict"]
retry = {(r["instance"], r["invariant"]): r["retry_verdict"] for r in J(f"{N23}/x_undecided/retry.jsonl")}
ptr = {r["cid"] for r in J(f"{N23}/x_pointer/the23.jsonl")}
SHORT = {"Qwen/Qwen3-0.6B": "Qwen3-0.6B", "Qwen/Qwen3-1.7B": "Qwen3-1.7B (11 Nov)", "Qwen/Qwen3-4B-Instruct-2507": "Qwen3-4B",
         "idopinto/Wonda-Qwen3-4B-Instruct-2507-V2-gt2-e2": "Wonda Qwen3-4B", "llama32_1b_f16": "Llama-3.2-1B",
         "qwen25coder15_f16": "Qwen2.5-Coder-1.5B", "qwen3_17b_f16": "Qwen3-1.7B (lake)"}
for c in cand:
    if not c["valid"]: continue
    k = (c["instance"], c["invariant"])
    models.setdefault(SHORT[c["model"]], []).append(dict(c, v1=c.get("full_correct") or full.get(k), v2=retry.get(k), cheap=cheap[c["cid"]], ptr=c["cid"] in ptr))
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"{N23}/x_lake/results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"{N23}/x_lake/results/full2x_{tag}.jsonl")}
    ch = collections.defaultdict(dict)
    for r in J(f"{N23}/x_lake/results/cheap_{tag}.jsonl"): ch[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"{N23}/x_lake/results/cand_{tag}.jsonl"):
        if not c["valid"]: continue
        k = (c["instance"], c["invariant"])
        models.setdefault(SHORT[tag], []).append(dict(c, v1=full.get(k), v2=f2.get(k), cheap=ch[c["cid"]], ptr=False))
def final(r):
    for v in (r["v1"], r["v2"]):
        if v in ("TRUE", "FALSE"): return v
    return "none"
print("loops per set:", {s: sum(f(i) for i in inst) for s, f in SETS.items()})
print("nocap loops by trip class:", dict(collections.Counter(trips[i] for i in inst if caps[i] is None)))
print("cap>=20 loops by trip class:", dict(collections.Counter(trips[i] for i in inst if caps[i] and caps[i] >= 20)))
print("cap<=10 loops by trip class:", dict(collections.Counter(trips[i] for i in inst if caps[i] and caps[i] <= 10)))
GROUPS = collections.OrderedDict([(m, [m]) for m in models])
GROUPS["earlier four (11 Nov data)"] = list(models)[:4]
GROUPS["three Loop-R1 base models"] = list(models)[4:]
GROUPS["all seven"] = list(models)
out = {}
for g, ms in GROUPS.items():
    rows = [r for m in ms for r in models[m] if not r["ptr"]]
    out[g] = {}
    print(f"\n## {g}  (pointer cases set aside)")
    print("| loop set | usable | proved | wrong | undecided | wrong accepted at 1 | 2 | 5 | 10 | 20 | 50 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for s, f in SETS.items():
        rs = [r for r in rows if f(r["instance"])]
        c = collections.Counter(final(r) for r in rs)
        w = [r for r in rs if final(r) == "FALSE"]
        acc = [sum(r["cheap"].get(k) == "ACCEPT" for r in w) for k in K]
        out[g][s] = dict(usable=len(rs), proved=c["TRUE"], wrong=len(w), undecided=c["none"], accepted=dict(zip(K, acc)))
        pct = lambda a: f"{a} ({100*a/len(w):.1f}%)" if w else "0"
        print(f"| {s} | {len(rs)} | {c['TRUE']} | {len(w)} | {c['none']} | " + " | ".join(pct(a) for a in acc) + " |")
# as first reported (pointer cases included, main pass only), on the nocap set: should match pull request 1 (27/1408)
rows = [r for m in list(models)[:4] for r in models[m]]
w = [r for r in rows if r["v1"] == "FALSE" and caps[r["instance"]] is None]
print("\ncheck against pull request 1 (earlier four, pointer cases in, main pass only, nocap):",
      sum(r["cheap"].get(10) == "ACCEPT" for r in w), "of", len(w))
# ---- pick one of the 8 samples per loop ----
print("\n## Picking one of 8 samples per loop (models with 8 samples per loop; pointer cases NOT set aside here)")
print("A pick is good if UAutomizer proves it, bad if UAutomizer refutes it.")
pick = {}
for m in list(models)[3:]:
    by = collections.defaultdict(list)
    for r in models[m]: by[r["instance"]].append(r)
    for i in by: by[i].sort(key=lambda r: r["sample"])
    for s in ("all", "more"):
        loops = [i for i in inst if SETS[s](i)]
        res = {"loops": len(loops), "with a usable answer": sum(i in by for i in loops)}
        res["first"] = sum(final(by[i][0]) == "TRUE" for i in loops if i in by)
        for k in (1, 2, 10, 50):
            ch = [next((r for r in by[i] if r["cheap"].get(k) == "ACCEPT"), None) for i in loops if i in by]
            res[f"k{k}"] = dict(good=sum(final(r) == "TRUE" for r in ch if r), bad=sum(final(r) == "FALSE" for r in ch if r),
                                undecided=sum(final(r) == "none" for r in ch if r), nothing_accepted=sum(r is None for r in ch))
        res["any proved"] = sum(any(final(r) == "TRUE" for r in by[i]) for i in loops if i in by)
        pick[f"{m} | {s}"] = res
        print(f"{m} | loops: {s} ({len(loops)}) | first sample proved {res['first']} | "
              + " | ".join(f"first accepted at {k}: good {res[f'k{k}']['good']}, bad {res[f'k{k}']['bad']}, undecided {res[f'k{k}']['undecided']}, none accepted {res[f'k{k}']['nothing_accepted']}" for k in (1, 2, 10, 50))
              + f" | any sample proved {res['any proved']}")
json.dump({"sets": out, "pick": pick}, open("loopsets.json", "w"), indent=1)
# how many of Wonda's refuted picks at bound 10 are the set-aside pointer comparisons
m = "Wonda Qwen3-4B"; by = collections.defaultdict(list)
for r in models[m]: by[r["instance"]].append(r)
bad = [x for x in (next((r for r in sorted(by[i], key=lambda r: r["sample"]) if r["cheap"].get(10) == "ACCEPT"), None) for i in by) if x and final(x) == "FALSE"]
print("\nWonda refuted picks at bound 10:", len(bad), "| pointer cases among them:", sum(r["ptr"] for r in bad), "|", sorted({r["instance"].split("::")[0] for r in bad}))
