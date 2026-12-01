"""Fooled loops for the small open models after the longer-limit rerun (full2x_<tag>.jsonl from lake:
60 s easy / 240 s hard, only for answers UAutomizer timed out on). usage: python summary_open_2x.py <tag> ..."""
import json, sys, collections
J = lambda p: [json.loads(l) for l in open(p)]
for tag in sys.argv[1:]:
    G = J(f"gen_{tag}.jsonl")
    C = collections.defaultdict(dict)
    for r in J(f"cheap_{tag}.jsonl"): C[r["cid"]][r["k"]] = r["verdict"]
    F = {(r["instance"], r["invariant"]): r["full_correct"] for r in J(f"full_{tag}.jsonl")}
    try: F2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in J(f"full2x_{tag}.jsonl")}
    except FileNotFoundError: F2 = {}
    to = [k for k, v in F.items() if v == "TIMEOUT"]
    print(f"== {tag}: timeouts in the first pass {len(to)}, rerun {sum(k in F2 for k in to)}, 2x verdicts", dict(collections.Counter(F2.get(k, 'not rerun') for k in to)))
    def fooled(sub, use2x):
        out = set()
        for r in sub:
            if not r["valid"] or r["none"] or C[r["cid"]].get(10) != "ACCEPT": continue
            k = (r["instance"], r["invariant"]); v = F.get(k)
            if v == "TIMEOUT" and use2x and F2.get(k) in ("TRUE", "FALSE"): v = F2[k]
            if v == "FALSE": out.add(r["instance"])
        return out
    for name, sub in (("first 2 answers", [r for r in G if r["sample"] < 2]), ("all 8 answers", G)):
        a, b = fooled(sub, False), fooled(sub, True)
        print(f"   {name}: loops fooled {len(a)} -> {len(b)} with the rerun; new: {sorted(b - a)}")
    und = sum(1 for r in G if r["valid"] and not r["none"] and C[r["cid"]].get(10) == "ACCEPT" and
              (F2.get((r["instance"], r["invariant"])) if F.get((r["instance"], r["invariant"])) == "TIMEOUT" and F2.get((r["instance"], r["invariant"])) in ("TRUE", "FALSE") else F.get((r["instance"], r["invariant"]))) not in ("TRUE", "FALSE"))
    print("   accepted answers still undecided:", und)
