"""Hand check of the instrumentation on five programs. Writes the generated C and raw tool output
to handcheck/ and a summary to handcheck/summary.jsonl."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools
from rank_query import queries, paths
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
CASES = [
  ("sqrt1-ll_unwindbound50_5.c::INVARIANT_MARKER_1", "50 - counter", "correct: counter is t at trip t, t<=50"),
  ("sqrt1-ll_unwindbound50_5.c::INVARIANT_MARKER_1", "20 - counter", "wrong late: negative at trip 21"),
  ("condmf_1.c::INVARIANT_MARKER_1", "N - i", "correct"),
  ("nested_delay_notd2_1.c::INVARIANT_MARKER_2", "SIZE - c", "correct for inner loop, needs the reset"),
  ("nested_delay_notd2_1.c::INVARIANT_MARKER_1", "100 - a", "outer while(1) has no exit: no ranking exists"),
  ("sqrt1-ll_valuebound50_5.c::INVARIANT_MARKER_1", "n - a + 1", "correct (a <= sqrt(n) at every trip start)"),
  ("sqrt1-ll_valuebound50_5.c::INVARIANT_MARKER_1", "n - s", "wrong: negative on the exiting trip"),
]
BOUNDS = [1, 2, 5, 10, 20, 21, 50]
def run(ci):
    n, (iid, e, note) = ci
    i = inst[iid]
    code = rq.ranking_query(queries.build_program(i["original_program"]), i["marker"], e)
    open(f"handcheck/case{n}.c", "w").write(code)
    es = {k: tools.esbmc(code, k, 30, save=f"handcheck/case{n}_esbmc_k{k}.txt")["verdict"] for k in BOUNDS}
    ua = tools.uautomizer(code, 120, save=f"handcheck/case{n}_ua.txt")
    return {"case": n, "instance": iid, "expr": e, "note": note, "esbmc": es, "ua": ua}
# extra: the inner-loop case without the reset statement
def noreset():
    code = open("handcheck/case3.c").read()
    assert code.count("__r_seen = 0;\n") == 1
    code = code.replace("__r_seen = 0;\n", "/* reset removed */\n", 1)
    open("handcheck/case3_noreset.c", "w").write(code)
    es = {k: tools.esbmc(code, k, 30, save=f"handcheck/case3_noreset_esbmc_k{k}.txt")["verdict"] for k in BOUNDS}
    ua = tools.uautomizer(code, 120, save="handcheck/case3_noreset_ua.txt")
    return {"case": "3_noreset", "expr": "SIZE - c", "note": "reset removed: must fail on 2nd entry", "esbmc": es, "ua": ua}
with ThreadPoolExecutor(2) as ex:
    res = list(ex.map(run, enumerate(CASES)))
res.append(noreset())
with open("handcheck/summary.jsonl", "w") as f:
    for r in res:
        print(json.dumps(r)); f.write(json.dumps(r) + "\n")
