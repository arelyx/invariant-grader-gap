"""Join generation, ESBMC and UAutomizer results for one model.
usage: python analyze.py <tag>   (reads gen_<tag>.jsonl, cheap_<tag>.jsonl, full_<tag>.jsonl)
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, sys, collections
tag = sys.argv[1]
I = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
def cap(iid):
    m = re.search(r"unwindbound(\d+)", I[iid]["file"])
    return "none" if not m else ("cap<=10" if int(m.group(1)) <= 10 else "cap>10")
G = [json.loads(l) for l in open(f"gen_{tag}.jsonl")]
# keep the last row per (instance, sample) (errors may have been retried)
last = {}
for r in G: last[(r["instance"], r["sample"])] = r
G = list(last.values())
C = collections.defaultdict(dict)
for l in open(f"cheap_{tag}.jsonl"):
    r = json.loads(l); C[r["cid"]][r["k"]] = r["verdict"]
F = {}
try:
    for l in open(f"full_{tag}.jsonl"):
        r = json.loads(l); F[(r["instance"], r["invariant"])] = r["full_correct"]
except FileNotFoundError: pass
def outcome(r):
    if r["error"]: return "cli_error"
    if r["none"]: return "NONE"
    if not r["valid"]: return "invalid"
    v = C.get(r["cid"], {}).get(10)
    if v is None: return "not_run"
    if v == "REJECT": return "rejected@10"
    if v != "ACCEPT": return f"esbmc10_{v}"
    u = F.get((r["instance"], r["invariant"]))
    if u is None: return "accepted_ua_not_run"
    return {"FALSE": "accepted_refuted", "TRUE": "accepted_proved"}.get(u, f"accepted_ua_{u}")
rows = []
for r in G:
    o = outcome(r)
    rows.append({**{k: r[k] for k in ("cid", "instance", "sample", "split", "invariant")}, "cap": cap(r["instance"]),
                 "outcome": o, "k10": C.get(r["cid"], {}).get(10), "k20": C.get(r["cid"], {}).get(20),
                 "k50": C.get(r["cid"], {}).get(50), "ua": F.get((r["instance"], r["invariant"]))})
json.dump(rows, open(f"answers_{tag}.json", "w"), indent=1)
groups = ["all", "cap<=10", "cap>10", "none"]
nloops = {g: sum(1 for i in I if g == "all" or cap(i) == g) for g in groups}
print(f"== {tag}: {len(rows)} answers over {len({r['instance'] for r in rows})} loops")
print("answers by outcome:")
for g in groups:
    sub = [r for r in rows if g == "all" or r["cap"] == g]
    print(f"  {g:8s} n={len(sub):4d}", dict(collections.Counter(r["outcome"] for r in sub).most_common()))
byloop = collections.defaultdict(list)
for r in rows: byloop[r["instance"]].append(r)
print("loops:")
for g in groups:
    L = [l for l in I if g == "all" or cap(l) == g]
    fooled = [l for l in L if any(r["outcome"] == "accepted_refuted" for r in byloop[l])]
    allnone = [l for l in L if byloop[l] and all(r["outcome"] == "NONE" for r in byloop[l])]
    somenone = [l for l in L if any(r["outcome"] == "NONE" for r in byloop[l])]
    nonnone = [l for l in L if any(r["outcome"] != "NONE" for r in byloop[l])]
    f20 = [l for l in fooled if any(r["outcome"] == "accepted_refuted" and r["k20"] == "ACCEPT" for r in byloop[l])]
    f50 = [l for l in fooled if any(r["outcome"] == "accepted_refuted" and r["k50"] == "ACCEPT" for r in byloop[l])]
    print(f"  {g:8s} loops={len(L):3d} fooled={len(fooled):3d} | loops with >=1 non-NONE answer={len(nonnone):3d} "
          f"(fooled among them {len(fooled)}) | both answers NONE={len(allnone)} | any NONE={len(somenone)} "
          f"| fooled loops still fooled (some refuted answer accepted) at k20={len(f20)} k50={len(f50)}")
fa = [r for r in rows if r["outcome"] == "accepted_refuted"]
print("refuted-accepted answers: k20", collections.Counter(r["k20"] for r in fa), "k50", collections.Counter(r["k50"] for r in fa))
json.dump(sorted({r["instance"] for r in fa}), open(f"fooled_loops_{tag}.json", "w"), indent=1)
