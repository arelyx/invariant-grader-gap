"""Summary of firsttrip_lake.jsonl -> firsttrip_lake_summary.json (run from experiments/nov23)."""
import json, collections
R = [json.loads(l) for l in open("x_lake/audit/firsttrip_lake.jsonl")]
ok = [r for r in R if r["status"] == "ok"]
def band(t): return "1" if t == 1 else "2" if t == 2 else "3" if t == 3 else "4" if t == 4 else "5 to 10" if t <= 10 else "11 or later"
pairs = collections.Counter(band(r["trip"]) for r in ok)
answers = collections.Counter()
for r in ok: answers[band(r["trip"])] += sum(r["models"].values())
late = sorted(collections.Counter(r["trip"] for r in ok if r["trip"] > 10).items())
out = dict(total=len(R), ok=len(ok), other=dict(collections.Counter(r["status"] for r in R if r["status"] != "ok")), pairs=dict(pairs), answers=dict(answers),
           late_trips=late, runs=sum(r["runs"] for r in R),
           bound_gt_trip=sum(r["s"] > r["trip"] for r in ok), inner_hidden=sum(r["s"] > 10 and r["trip"] <= 10 for r in ok))
json.dump(out, open("x_lake/audit/firsttrip_lake_summary.json", "w"), indent=1); print(out)
