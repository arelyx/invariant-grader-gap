"""Trap checks: (a) answers whose expression uses a variable declared unsigned or long long
(where the long long temporary or 32-bit wraparound can matter); (b) loops for which no answer was
proved, by loop type. Prints markdown."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, sys
from collections import Counter, defaultdict
H = _REPO + "/experiments/nov23/x_ranking"
inst = {i["id"]: i for i in json.load(open(_REPO + "/data/instances.json"))}
stats = {r["id"]: r for r in json.load(open(f"{H}/loop_stats.json"))}
ua = {}
for fn in ("ua.jsonl", "ua_rerun.jsonl"):
    try:
        for l in open(f"{H}/{fn}"):
            r = json.loads(l); k = (r["instance"], r["expr"])
            # a definite answer from either run counts; otherwise keep the no-answer label
            if k not in ua or r["decision"] in ("TRUE", "FALSE"):
                ua[k] = r["decision"]
    except FileNotFoundError:
        pass
es = defaultdict(dict)
for l in open(f"{H}/esbmc.jsonl"):
    r = json.loads(l); es[(r["instance"], r["expr"])][r["k"]] = r["verdict"]
ans = []
for fn in ("answers_haiku.jsonl", "answers_sonnet.jsonl"):
    L = {}
    for l in open(f"{H}/{fn}"):
        r = json.loads(l); L[(r["instance"], r["sample"])] = r
    ans += [r for r in L.values() if r["valid"]]


def typed_vars(code):
    out = {}
    for m in re.finditer(r"^\s*((?:unsigned\s+)?(?:long\s+long|long|int|short|char|unsigned))\s+(\w+)\s*(?:=[^;]*)?;", code, re.M):
        out[m.group(2)] = m.group(1)
    return out


rows = []
for a in ans:
    tv = typed_vars(inst[a["instance"]]["llm_code"])
    ids = set(re.findall(r"[A-Za-z_]\w*", a["expr"]))
    kinds = {tv[i] for i in ids if i in tv}
    a["unsigned"] = any("unsigned" in k for k in kinds)
    a["longlong"] = any("long long" in k for k in kinds)
    a["ua"] = ua.get((a["instance"], a["expr"]))
    a["es"] = es.get((a["instance"], a["expr"]), {})
for flag in ("unsigned", "longlong"):
    sel = [a for a in ans if a[flag]]
    c = Counter(a["ua"] for a in sel)
    dis = [a for a in sel if (a["ua"] == "TRUE" and "REJECT" in a["es"].values()) or (a["ua"] == "FALSE" and a["es"].get(10) == "ACCEPT")]
    print(f"- expressions using a variable declared {flag}: {len(sel)} of {len(ans)} valid answers; UA {dict(c)}; "
          f"tool disagreements (UA TRUE & ESBMC reject, or UA FALSE & ESBMC accept at 10): {len(dis)}")
    for a in dis:
        print(f"    - {a['instance']}: `{a['expr']}` UA {a['ua']} ESBMC {a['es']}")
# loops with at least one proved answer
proved = Counter()
loops = defaultdict(list)
for a in ans:
    loops[a["instance"]].append(a["ua"])
cat = Counter()
for iid, v in loops.items():
    s = stats[iid]
    key = ("capped" if s["capped"] else "uncapped")
    if "TRUE" in v:
        cat[(key, "some answer proved")] += 1
    elif "FALSE" in v:
        cat[(key, "no answer proved, some answer refuted by UA")] += 1
    else:
        cat[(key, "UA never answered TRUE/FALSE")] += 1
print("\nLoops by what UAutomizer said about the answers for them:")
for k, v in sorted(cat.items()):
    print(f"- {k[0]}: {k[1]}: {v}")
print(f"- loops with at least one valid answer: {len(loops)} of {len(stats)}")
