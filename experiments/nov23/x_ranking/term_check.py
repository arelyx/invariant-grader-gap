"""Side check: does the program terminate at all? UAutomizer with the SV-COMP termination property
on the program with the target assertion removed (the same program our ranking queries start from).
One run per uncapped program file. usage: python term_check.py [timeout=60]
Capped files (unwindbound in name) are skipped: every trip of every loop increments the global
counter and the loop exits once it passes N, so N - counter is a ranking function there."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq, tools
from rank_query import queries, paths
H = _REPO + "/experiments/nov23/x_ranking"
TO = float(sys.argv[1]) if len(sys.argv) > 1 else 60
SPEC = paths.WONDA / "data" / "properties" / "termination.prp"
inst = json.load(open(paths.DATA / "instances.json"))
files = {}
for i in inst:
    if "unwindbound" not in i["file"]:
        files.setdefault(i["file"], i)
done = set()
if os.path.exists(f"{H}/termination.jsonl"):
    done = {json.loads(l)["file"] for l in open(f"{H}/termination.jsonl")}
os.makedirs(f"{H}/term_out", exist_ok=True)
lock = threading.Lock(); out = open(f"{H}/termination.jsonl", "a")
def one(f):
    p = queries.build_program(files[f]["original_program"])
    code = p.get_program_with_assertion(None, [], for_llm=False)
    r = tools.uautomizer(code, TO, save=f"{H}/term_out/{f}.txt", spec=SPEC)
    with lock:
        out.write(json.dumps({"file": f, **r}) + "\n"); out.flush()
todo = [f for f in files if f not in done]
print("files", len(files), "todo", len(todo), flush=True)
with ThreadPoolExecutor(2) as ex:
    list(ex.map(one, todo))
print("done", flush=True)
