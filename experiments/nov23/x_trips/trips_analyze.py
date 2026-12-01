"""Task A, analysis: combine ESBMC, UAutomizer and wide-unwind ESBMC answers per (loop, K),
spread them by monotonicity, and count. Also joins with the wrong invariants.
usage: python trips_analyze.py [esbmc_jsonl] [ua_jsonl] [wide_jsonl] [--json]
  --json: print only the final per-loop table as one JSON line (used by trips_wide.py)"""
import glob
import json
import re
import sys
from collections import Counter

import tools

KS = [1, 2, 5, 10, 20, 50]
args = [a for a in sys.argv[1:] if a != "--json"]
ESB = args[0] if len(args) > 0 else f"{tools.HERE}/trips_esbmc.jsonl"
UA = args[1] if len(args) > 1 else f"{tools.HERE}/trips_ua.jsonl"
WIDE = args[2] if len(args) > 2 else f"{tools.HERE}/trips_wide.jsonl"
JSON = "--json" in sys.argv
TAG = "" if ESB.endswith("trips_esbmc.jsonl") else "_entry"
shape = json.load(open(f"{tools.HERE}/loop_shape.json"))
say = (lambda *a, **k: None) if JSON else print


def load(p):
    try:
        return [json.loads(l) for l in open(p)]
    except FileNotFoundError:
        return []


direct = {}       # (iid, K) -> answer
src = Counter()
def put(iid, K, a, who):
    prev = direct.get((iid, K), "unknown")
    if prev in ("more", "never") and a in ("more", "never") and prev != a:
        say("CONFLICT", iid, K, prev, a, who)
    if a in ("more", "never") or (iid, K) not in direct:
        direct[(iid, K)] = a
        if a in ("more", "never"):
            src[(who, a)] += 1


for r in load(ESB):
    put(r["instance"], r["K"], r["answer"], "esbmc")
for r in load(UA):
    put(r["instance"], r["K"], {"TRUE": "never", "FALSE": "more"}.get(r["verdict"], "unknown"), "uautomizer")
for r in load(WIDE):
    put(r["instance"], r["K"], r["answer"], "esbmc unwind 101")

ids = sorted({i for i, _ in direct})
final = {}
for iid in ids:
    ans = {K: direct[(iid, K)] for K in KS if (iid, K) in direct}
    row = {}
    for K in KS:
        if any(a == "more" and k2 >= K for k2, a in ans.items()):
            row[K] = "more"
        elif any(a == "never" and k2 <= K for k2, a in ans.items()):
            row[K] = "never"
        else:
            row[K] = "unknown"
    km = [k for k, a in ans.items() if a == "more"]
    kn = [k for k, a in ans.items() if a == "never"]
    if km and kn and min(kn) <= max(km):
        say("CONTRADICTION", iid, ans)
    final[iid] = row
if JSON:
    print(json.dumps(final))
    sys.exit()
json.dump(final, open(f"{tools.HERE}/trips_final{TAG}.json", "w"), indent=0)
print("definite answers by source (direct, before spreading):", dict(src))


def kind(iid):
    f = tools.INST[iid]["file"]
    m = re.search(r"_(unwind|value)bound(\d+)", f)
    return "plain" if not m else m.group(1) + "bound"


groups = {"no cap (259 expected)": [i for i in ids if shape[i]["cap"] is None],
          "  of which _valuebound files": [i for i in ids if kind(i) == "valuebound"],
          "  of which plain files": [i for i in ids if kind(i) == "plain"],
          "cap (_unwindbound files, 103 expected)": [i for i in ids if shape[i]["cap"] is not None]}
for name, g in groups.items():
    print(f"\n{name}: {len(g)} loops")
    print("K    can make >K   never >K   unknown")
    for K in KS:
        c = Counter(final[i][K] for i in g)
        print(f"{K:<4} {c['more']:>10}  {c['never']:>9}  {c['unknown']:>8}")

capped = groups["cap (_unwindbound files, 103 expected)"]
print("\nmethod check, capped loops: 'can make more than K' with K >= cap (must be none):",
      [i for i in capped for K in KS if K >= shape[i]["cap"] and final[i][K] == "more"])
c = Counter(final[i][shape[i]["cap"]] if shape[i]["cap"] <= 50 else "cap 100" for i in capped)
print("capped loops, answer at K = cap:", dict(c))


def cls(row):
    lo = 0
    for K in KS:
        if row[K] == "never":
            return f"at most {K}" if lo == 0 or True else ""
        if row[K] == "more":
            lo = K
        else:
            return f"more than {lo}, unknown above"
    return "more than 50"


ORDER = ["at most 1", "at most 2", "at most 5", "at most 10", "at most 20", "at most 50", "more than 50"]
for name, g in groups.items():
    c = Counter(cls(final[i]) for i in g)
    print(f"\nlargest-trip class, {name}:", {k: c[k] for k in ORDER if c[k]} | {k: v for k, v in c.items() if k not in ORDER})
for name in ("nested inside another loop", "not nested"):
    g = [i for i in ids if shape[i]["nested_in_loop"] == (name != "not nested")]
    c = Counter(cls(final[i]) for i in g)
    print(f"largest-trip class, {name} ({len(g)}):", {k: c[k] for k in ORDER if c[k]} | {k: v for k, v in c.items() if k not in ORDER})

# whether the count varies from run to run (trips_vary.jsonl), for loops that can exceed 10
vary = {r["instance"]: r["verdict"] for r in load(f"{tools.HERE}/trips_vary.jsonl")}
if vary and not TAG:
    print("\nloops that can make >10 trips: can the loop also be left after 1-10 trips in another run?")
    for name, g in groups.items():
        g10 = [i for i in g if final[i][10] == "more"]
        print(f"  {name}: {len(g10)} loops;", dict(Counter({"FAILED": "yes", "SUCCESSFUL": "no run found",
                                                               }.get(vary.get(i), str(vary.get(i))) for i in g10)))

# join with wrong invariants
REPO = tools.REPO
full = {(r["instance"], r["invariant"]): r["full_correct"] for r in map(json.loads, open(f"{REPO}/results/full_w4b8.jsonl"))}
cheap = {}
for p in glob.glob(f"{REPO}/results/cheap_*.jsonl"):
    for r in map(json.loads, open(p)):
        cheap.setdefault(r["cid"], {})[r["k"]] = r["verdict"]
wrong = []
for p in glob.glob(f"{REPO}/data/candidates*.jsonl"):
    for c in map(json.loads, open(p)):
        if c["valid"] and (c.get("full_correct") or full.get((c["instance"], c["invariant"]))) == "FALSE" \
                and len(cheap.get(c["cid"], {})) == 6:
            wrong.append(c)
print(f"\nwrong invariants: {len(wrong)}; by whether their loop can make more than 10 trips")
for state in ("more", "never", "unknown"):
    for capg in ("no cap", "cap", "all"):
        ws = [c for c in wrong if final.get(c["instance"], {}).get(10, "unknown") == state
              and (capg == "all" or (shape[c["instance"]]["cap"] is None) == (capg == "no cap"))]
        acc = [c for c in ws if cheap[c["cid"]][10] == "ACCEPT"]
        noans = sum(cheap[c["cid"]][10] in ("TIMEOUT", "ERROR") for c in ws)
        print(f"  loop {state:7s} >10, {capg:6s}: {len(ws):4d} wrong, accepted at bound 10: {len(acc)}"
              + (f" ({100*len(acc)/len(ws):.1f}%)" if ws else "") + f", ESBMC no answer at 10: {noans}",
              dict(Counter(c['instance'].split('::')[0] for c in acc)) if capg == "all" else "")
