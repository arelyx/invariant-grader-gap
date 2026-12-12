"""Audit: re-run selected graded cases with both tools, keep the generated C and every raw output in audit/."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools
from rank_query import queries, paths
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
UA_TO = {"easy": 30, "hard": 120}
CASES = [  # (instance, expr, why chosen)
  ("bh2017-ex-add_2.c::INVARIANT_MARKER_1", "60 - n", "UA FALSE, ESBMC accepts at 1"),
  ("dll-queue-1_4.c::INVARIANT_MARKER_1", "3 - status", "UA FALSE, ESBMC accepts at 1,2"),
  ("sll-01-2_9.c::INVARIANT_MARKER_3", "2 - len", "UA FALSE, ESBMC accepts at 1,2"),
  ("dijkstra-u_valuebound20_8.c::INVARIANT_MARKER_2", "n + 1 - q", "UA FALSE, ESBMC accepts at 1"),
  ("hard-u_5.c::INVARIANT_MARKER_1", "r - d", "UA FALSE, ESBMC accepts at 1"),
  ("nested_delay_notd2_1.c::INVARIANT_MARKER_1", "SIZE - d", "UA TIMEOUT, ESBMC accepts to 20, rejects at 50"),
  ("nested_delay_notd2_1.c::INVARIANT_MARKER_1", "last", "UA TIMEOUT, ESBMC accepts to 20, rejects at 50"),
  ("hard2_4.c::INVARIANT_MARKER_1", "(r >= d) ? (r - d + 1) : 0", "UA TRUE, ESBMC rejects at 50"),
  ("cohencu_4.c::INVARIANT_MARKER_1", "(a - n + 1 > 0) ? (a - n + 1) : 0", "UA TRUE, ESBMC rejects at 2"),
]
def run(ci):
    n, (iid, e, why) = ci
    i = inst[iid]
    code = rq.ranking_query(queries.build_program(i["original_program"]), i["marker"], e)
    open(f"audit/a{n}.c", "w").write(code)
    es = {k: tools.esbmc(code, k, 30, save=f"audit/a{n}_esbmc_k{k}.txt")["verdict"] for k in [1, 2, 5, 10, 20, 50]}
    ua = tools.uautomizer(code, UA_TO[i["split"]], save=f"audit/a{n}_ua.txt")
    return {"case": n, "instance": iid, "expr": e, "why": why, "esbmc": es, "ua": ua}
with ThreadPoolExecutor(3) as ex:
    res = list(ex.map(run, enumerate(CASES)))
with open("audit/summary.jsonl", "w") as f:
    for r in res:
        f.write(json.dumps(r) + "\n"); print(json.dumps(r))
