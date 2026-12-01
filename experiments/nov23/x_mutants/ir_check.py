"""Step 4: random 100 (seed 0) of the ESBMC-rejected mutants in the analysis set, re-run ESBMC with --ir
(unbounded integers) at the first bound where it rejected. Writes ir_check.jsonl (resumable)."""
import random, subprocess, tempfile, time, os, signal, threading
from concurrent.futures import ThreadPoolExecutor
from common import *
import queries
from cheap_grader import FLAGS, PRELUDE
inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
M = {f"mut:{m['mid']}": m for m in map(json.loads, open(HERE / "mutants.jsonl"))}
ch = defaultdict(dict)
for r in map(json.loads, open(HERE / "cheap_mutants.jsonl")): ch[r["cid"]][r["k"]] = r["verdict"]
# restricted to the analysis set: first 638 mutants (positions 0..637) of the seed-0 order
order = [json.loads(l)["cid"] for l in open(HERE / "candidates_mutants_ranked.jsonl")][:638]
rej = sorted(c for c in order if "REJECT" in ch[c].values())
pick = random.Random(0).sample(rej, min(100, len(rej)))
done = set()
if os.path.exists(HERE / "ir_check.jsonl"):
    done = {json.loads(l)["cid"] for l in open(HERE / "ir_check.jsonl")}
out = open(HERE / "ir_check.jsonl", "a"); lock = threading.Lock()
os.makedirs(HERE / "tmp", exist_ok=True)
def one(cid):
    if cid in done: return
    m = M[cid]; i = inst[m["instance"]]
    k = min(b for b in BOUNDS if ch[cid].get(b) == "REJECT")
    q = queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], m["mutant"])
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=HERE / "tmp", delete=False) as f:
        f.write(PRELUDE + q); src = f.name
    cmd = [str(paths.ESBMC), src, "--unwind", str(k), *FLAGS, "--ir"]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        o, _ = p.communicate(timeout=60)
        v = "ACCEPT" if "VERIFICATION SUCCESSFUL" in o else "REJECT" if "VERIFICATION FAILED" in o else "ERROR"
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); p.wait(); o, v = "", "TIMEOUT"
    os.unlink(src)
    with lock:
        out.write(json.dumps({"cid": cid, "k": k, "type": m["type"], "verdict_ir": v,
                              "seconds": round(time.monotonic() - t0, 2), "tail": o[-400:] if v != "REJECT" else ""}) + "\n"); out.flush()
with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex: list(ex.map(one, pick))
print("done", len(pick))
