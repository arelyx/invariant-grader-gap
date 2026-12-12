"""Join answers with ESBMC and UAutomizer verdicts and print the tables (markdown) to stdout.
Also writes wrong_accepted_k10.jsonl. Counts are per answer (sample), like the invariant study."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys
from collections import Counter, defaultdict
H = _REPO + "/experiments/nov23/x_ranking"
BOUNDS = [1, 2, 5, 10, 20, 50]
stats = {r["id"]: r for r in json.load(open(f"{H}/loop_stats.json"))}
answers = []
for fn, label in [("answers_haiku.jsonl", "Haiku 5.5 (2/loop)"), ("answers_sonnet.jsonl", "Sonnet 5.5 (1/loop)")]:
    try:
        latest = {}
        for l in open(f"{H}/{fn}"):
            r = json.loads(l); latest[(r["instance"], r["sample"])] = r
        for r in latest.values():
            r["label"] = label; answers.append(r)
    except FileNotFoundError:
        pass
es = defaultdict(dict)
for l in open(f"{H}/esbmc.jsonl"):
    r = json.loads(l); es[(r["instance"], r["expr"])][r["k"]] = r["verdict"]
import os
ua = {}
for l in open(f"{H}/ua.jsonl"):
    r = json.loads(l); ua[(r["instance"], r["expr"])] = r["decision"]
# UA_MERGE=0 shows first-pass verdicts only; default: a re-run of a first-pass TIMEOUT replaces it
# (the re-run is either a definite answer or again no answer)
if os.environ.get("UA_MERGE", "1") == "1" and os.path.exists(f"{H}/ua_rerun.jsonl"):
    for l in open(f"{H}/ua_rerun.jsonl"):
        r = json.loads(l); ua[(r["instance"], r["expr"])] = r["decision"]
for a in answers:
    s = stats[a["instance"]]
    a["capped"], a["nested"] = s["capped"], s["nested"]
    key = (a["instance"], a["expr"])
    a["ua"] = ua.get(key) if a["valid"] else None
    a["es"] = es.get(key, {}) if a["valid"] else {}


def table(rows, title):
    n = len(rows); v = [r for r in rows if r["valid"]]
    graded = [r for r in v if r["ua"] is not None]
    c = Counter(r["ua"] for r in graded)
    wrong = [r for r in graded if r["ua"] == "FALSE"]
    noans = len(graded) - c["TRUE"] - c["FALSE"]
    print(f"\n**{title}**: answers {n}, valid {len(v)}, UAutomizer-graded {len(graded)} "
          f"(not yet graded {len(v) - len(graded)}); proved {c['TRUE']}, wrong {c['FALSE']}, no answer {noans} "
          f"({', '.join(f'{k} {x}' for k, x in sorted(c.items()) if k not in ('TRUE', 'FALSE'))})\n")
    if not wrong:
        return
    print("| bound | wrong accepted by ESBMC | rejected | ESBMC no answer | missing |")
    print("|---|---|---|---|---|")
    for k in BOUNDS:
        cc = Counter(r["es"].get(k, "missing") for r in wrong)
        na = cc["TIMEOUT"] + cc["ERROR"]
        print(f"| {k} | {cc['ACCEPT']} / {len(wrong)} ({100*cc['ACCEPT']/len(wrong):.1f}%) | {cc['REJECT']} | {na} | {cc['missing']} |")
    proved = [r for r in graded if r["ua"] == "TRUE"]
    if proved:
        rej = [sum(r["es"].get(k) == "REJECT" for r in proved) for k in BOUNDS]
        print(f"\nProved by UAutomizer but rejected by ESBMC, per bound {BOUNDS}: {rej} of {len(proved)}")


print("# Ranking-function pilot tables")
table(answers, "All models, all loops")
for lab in sorted({a["label"] for a in answers}):
    table([a for a in answers if a["label"] == lab], lab)
table([a for a in answers if a["capped"]], "Capped loops (unwindbound in file name)")
table([a for a in answers if not a["capped"]], "Uncapped loops")
table([a for a in answers if not a["nested"]], "Loops not nested inside another loop")
table([a for a in answers if a["nested"]], "Nested loops")
for lab in sorted({a["label"] for a in answers}):
    for cap in (True, False):
        table([a for a in answers if a["label"] == lab and a["capped"] == cap],
              f"{lab}, {'capped' if cap else 'uncapped'}")
t = [a for a in answers if a.get("terminates") is False]
print(f"\nAnswers that said terminates=false: {len(t)} of {len(answers)}; UA verdicts {Counter(a['ua'] for a in t)}")
wa = [a for a in answers if a["ua"] == "FALSE" and a["es"].get(10) == "ACCEPT"]
with open(f"{H}/wrong_accepted_k10.jsonl", "w") as f:
    for a in wa:
        f.write(json.dumps({k: a[k] for k in ("cid", "label", "instance", "expr", "terminates", "capped", "nested", "es", "ua")}) + "\n")
print(f"\nWrong but accepted at bound 10: {len(wa)} answers, {len({(a['instance'], a['expr']) for a in wa})} unique pairs, {len({a['instance'] for a in wa})} loops")

# ---- answers UAutomizer could not decide: what does ESBMC say?
print("\n## UAutomizer no answer (TIMEOUT/UNKNOWN/ERROR): ESBMC verdicts")
for title, sel in [("all", lambda a: True), ("capped", lambda a: a["capped"]), ("uncapped", lambda a: not a["capped"])]:
    na = [a for a in answers if a["valid"] and a["ua"] not in (None, "TRUE", "FALSE") and sel(a)]
    print(f"\n**{title}**: {len(na)} answers\n")
    print("| bound | ESBMC accept | reject (counterexample) | ESBMC no answer |")
    print("|---|---|---|---|")
    for k in BOUNDS:
        cc = Counter(a["es"].get(k, "missing") for a in na)
        print(f"| {k} | {cc['ACCEPT']} | {cc['REJECT']} | {cc['TIMEOUT'] + cc['ERROR'] + cc['missing']} |")
es_only = [a for a in answers if a["valid"] and a["ua"] not in (None, "TRUE", "FALSE") and a["es"].get(50) == "REJECT"]
print(f"\nWrong only by an ESBMC counterexample (UA no answer, ESBMC rejects at some bound <= 50): {len(es_only)} answers")
first = Counter(min(k for k in BOUNDS if a["es"].get(k) == "REJECT") for a in es_only)
print("first bound at which ESBMC rejects them:", dict(sorted(first.items())))
na_acc10 = [a for a in answers if a["valid"] and a["ua"] not in (None, "TRUE", "FALSE") and a["es"].get(10) == "ACCEPT"]
with open(f"{H}/noanswer_accepted_k10.jsonl", "w") as f:
    for a in na_acc10:
        f.write(json.dumps({k: a[k] for k in ("cid", "label", "instance", "expr", "terminates", "capped", "nested", "es", "ua")}) + "\n")
print(f"UA no answer and ESBMC accepts at bound 10: {len(na_acc10)} answers, of which ESBMC rejects later (20 or 50): "
      f"{sum(a['es'].get(50) == 'REJECT' for a in na_acc10)}")
pr = [a for a in answers if a["ua"] == "TRUE" and any(a["es"].get(k) == "REJECT" for k in BOUNDS)]
with open(f"{H}/proved_but_rejected.jsonl", "w") as f:
    for a in pr:
        f.write(json.dumps({k: a[k] for k in ("cid", "instance", "expr", "es", "ua")}) + "\n")
