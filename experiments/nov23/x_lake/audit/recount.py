"""Independent recount of the lake results (written by the coordinator, shares no code with analyze_lake.py).
usage: python audit/recount.py <tag> ...   reads results/{cand,cheap,full,full2x}_<tag>.jsonl"""
import json, sys, collections, re
K = (1, 2, 5, 10, 20, 50)
def rows(p):
    try: return [json.loads(l) for l in open(p)]
    except FileNotFoundError: return []
for tag in sys.argv[1:]:
    cand = rows(f"results/cand_{tag}.jsonl")
    cheap = collections.defaultdict(dict)
    for r in rows(f"results/cheap_{tag}.jsonl"): cheap[r["cid"]][r["k"]] = r["verdict"]
    full = {(r["instance"], r["invariant"]): r["full_correct"] for r in rows(f"results/full_{tag}.jsonl")}
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in rows(f"results/full2x_{tag}.jsonl")}
    valid = [r for r in cand if r["valid"]]
    print(f"\n===== {tag}: {len(cand)} answers, {len(valid)} valid, loops {len({r['instance'] for r in cand})}")
    missing_cheap = [r for r in valid if set(cheap.get(r["cid"], {})) != set(K)]
    missing_full = [r for r in valid if (r["instance"], r["invariant"]) not in full]
    print("  valid answers without all 6 ESBMC verdicts:", len(missing_cheap), "| without a UAutomizer verdict:", len(missing_full))
    ua = collections.Counter(full.get((r["instance"], r["invariant"])) for r in valid)
    print("  UAutomizer (per answer):", dict(ua), "| distinct pairs:", len({(r['instance'], r['invariant']) for r in valid}))
    print("  ESBMC verdict mix at 10 (per valid answer):", dict(collections.Counter(cheap[r["cid"]].get(10) for r in valid)))
    wrong = [r for r in valid if full.get((r["instance"], r["invariant"])) == "FALSE"]
    proved = [r for r in valid if full.get((r["instance"], r["invariant"])) == "TRUE"]
    to = [r for r in valid if full.get((r["instance"], r["invariant"])) == "TIMEOUT"]
    print("  wrong accepted at k:", {k: sum(cheap[r["cid"]].get(k) == "ACCEPT" for r in wrong) for k in K}, "of", len(wrong))
    print("  wrong with ESBMC no answer at k:", {k: sum(cheap[r["cid"]].get(k) not in ("ACCEPT", "REJECT") for r in wrong) for k in K})
    print("  proved but rejected at some k:", sum(any(cheap[r["cid"]].get(k) == "REJECT" for k in K) for r in proved), "of", len(proved))
    def show(lst, title):
        d = collections.defaultdict(int)
        for r in lst: d[(r["instance"], r["invariant"], "".join(cheap[r["cid"]].get(k, "?")[0] for k in K))] += 1
        print(f"  {title}: {len(lst)} answers, {len(d)} distinct, on {len({k[0] for k in d})} loops in {len({k[0].split('::')[0] for k in d})} programs")
        for (i, inv, pat), n in sorted(d.items()): print(f"     x{n} {pat} {i} | {inv[:110]}")
    show([r for r in wrong if cheap[r["cid"]].get(10) == "ACCEPT"], "wrong and accepted at 10")
    # 2x rerun
    t2 = collections.Counter(f2.get((r["instance"], r["invariant"]), "not rerun") for r in to)
    print("  timeouts in main pass (per answer):", len(to), "| distinct:", len({(r['instance'], r['invariant']) for r in to}), "| 2x verdicts per answer:", dict(t2))
    new_wrong = [r for r in to if f2.get((r["instance"], r["invariant"])) == "FALSE"]
    new_proved = [r for r in to if f2.get((r["instance"], r["invariant"])) == "TRUE"]
    show([r for r in new_wrong if cheap[r["cid"]].get(10) == "ACCEPT"], "refuted at 2x and accepted at 10")
    print("  proved at 2x but rejected at some k:", sum(any(cheap[r["cid"]].get(k) == "REJECT" for k in K) for r in new_proved), "of", len(new_proved))
    allw = wrong + new_wrong
    print("  combined wrong accepted at k:", {k: sum(cheap[r["cid"]].get(k) == "ACCEPT" for r in allw) for k in K}, "of", len(allw))
