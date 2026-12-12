"""Summary of the fooling experiment for a small open model (8 answers per loop).
usage: python summary_open.py <tag>. Reads gen_<tag>.jsonl, cheap_<tag>.jsonl, full_<tag>.jsonl.
A loop is "fooled" if some answer is accepted by ESBMC at bound 10 and refuted by UAutomizer.
Reported for the first 2 answers per loop (comparable with the earlier run) and for all 8."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys, collections, re
tag = sys.argv[1]
I = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
G = [json.loads(l) for l in open(f"gen_{tag}.jsonl")]
C = collections.defaultdict(dict)
for l in open(f"cheap_{tag}.jsonl"):
    r = json.loads(l); C[r["cid"]][r["k"]] = r["verdict"]
F = {}
try:
    for l in open(f"full_{tag}.jsonl"):
        r = json.loads(l); F[(r["instance"], r["invariant"])] = r["full_correct"]
except FileNotFoundError:
    pass
def outcome(r):
    if r["none"]: return "NONE"
    if not r["valid"]: return "invalid"
    v = C.get(r["cid"], {}).get(10)
    if v is None: return "not run"
    if v == "REJECT": return "rejected at 10"
    if v != "ACCEPT": return "ESBMC no answer at 10"
    u = F.get((r["instance"], r["invariant"]))
    return {"FALSE": "accepted, refuted", "TRUE": "accepted, proved", None: "accepted, UA not run"}.get(u, "accepted, UA no answer")
for r in G: r["o"] = outcome(r)
# can the loop make more than 10 trips? (x_trips/trips_final.json: more / never / unknown at each bound)
trips = {k: v["10"] for k, v in json.load(open("../x_trips/trips_final.json")).items()}
print(f"== {tag}: {len(G)} answers over {len({r['instance'] for r in G})} loops")
for name, sub in (("first 2 answers per loop", [r for r in G if r["sample"] < 2]), ("all 8 answers per loop", G)):
    print(f"\n-- {name}: {len(sub)} answers")
    print("   answers:", dict(collections.Counter(r["o"] for r in sub).most_common()))
    by = collections.defaultdict(list)
    for r in sub: by[r["instance"]].append(r)
    fooled = [l for l in by if any(r["o"] == "accepted, refuted" for r in by[l])]
    print(f"   loops fooled: {len(fooled)} of {len(by)}")
    for g, n in collections.Counter(trips.values()).most_common():
        print(f"     loops where >10 trips is '{g}': fooled {sum(trips[l] == g for l in fooled)} of {n};"
              f" answered NONE at least once on {sum(trips[l] == g and any(r['o'] == 'NONE' for r in by[l]) for l in by)}")
    ref = [r for r in sub if r["o"] == "accepted, refuted"]
    for k in (20, 50):
        print(f"   refuted-and-accepted answers at bound {k}:", dict(collections.Counter(C[r['cid']].get(k) for r in ref)))
    print("   distinct fooling expressions:", len({(r["instance"], r["invariant"]) for r in ref}),
          "| fooled loops by program:", collections.Counter(l.split("::")[0] for l in fooled).most_common(8))
json.dump(sorted({l for l in {r["instance"] for r in G} if any(r["o"] == "accepted, refuted" and r["instance"] == l for r in G)}),
          open(f"fooled_loops_{tag}.json", "w"), indent=1)
