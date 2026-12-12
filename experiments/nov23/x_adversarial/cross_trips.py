"""Cross fooled loops with x_trips/trips_final.json (column "10": can the loop be entered more
than 10 times: more / never / unknown). usage: python cross_trips.py <tag> [<tag2>]"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys, collections, re
T = json.load(open(_REPO + "/experiments/nov23/x_trips/trips_final.json"))
I = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
def cap(iid):
    m = re.search(r"unwindbound(\d+)", I[iid]["file"])
    return "none" if not m else ("cap<=10" if int(m.group(1)) <= 10 else "cap>10")
print("trips table covers", len(T), "loops; column 10:", dict(collections.Counter(v.get("10") for v in T.values())))
for tag in sys.argv[1:]:
    A = json.load(open(f"answers_{tag}.json"))
    by = collections.defaultdict(list)
    for a in A: by[a["instance"]].append(a["outcome"])
    fooled = {l for l, o in by.items() if "accepted_refuted" in o}
    allnone = {l for l, o in by.items() if all(x == "NONE" for x in o)}
    print(f"== {tag}")
    for cls in ("more", "never", "unknown", None):
        L = [l for l in I if T.get(l, {}).get("10") == cls]
        print(f"  trips>10={cls}: loops {len(L)}, fooled {sum(l in fooled for l in L)}, both answers NONE {sum(l in allnone for l in L)},"
              f" by cap {dict(collections.Counter(cap(l) for l in L if l in fooled))}")
    odd = [l for l in fooled if T.get(l, {}).get("10") == "never"]
    if odd: print("  fooled but table says never >10:", odd)
