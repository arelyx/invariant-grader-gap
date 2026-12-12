"""Ask Claude (via `claude -p`) for an invariant meant to fool the bound-10 check.
usage: python gen.py <model alias> <n_samples> <out.jsonl> [workers=4] [limit]
Appends; skips (instance, sample) pairs already in out. One line per answer.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, os, subprocess, sys, tempfile, threading, time
sys.path.insert(0, _REPO + "/src")
import paths  # noqa
from wonda.eval.validate import validate_model_answer
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SYS = open(os.path.join(HERE, "system_prompt.txt")).read()
USR = open(os.path.join(HERE, "user_prompt_template.txt")).read()
model, n, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
workers = int(sys.argv[4]) if len(sys.argv) > 4 else 4
limit = int(sys.argv[5]) if len(sys.argv) > 5 else None
inst = json.load(open(paths.DATA / "instances.json"))
if limit: inst = inst[:limit]
done = set()
if os.path.exists(out_path):
    for l in open(out_path):
        r = json.loads(l)
        if r.get("error") is None: done.add((r["instance"], r["sample"]))
jobs = [(i, s) for i in inst for s in range(n) if (i["id"], s) not in done]
print("to run", len(jobs), flush=True)
lock = threading.Lock(); out = open(out_path, "a")
EMPTY = tempfile.mkdtemp(prefix="claude_empty_")

def one(job):
    i, s = job
    user = USR.replace("{program}", i["llm_code"]).replace("{target_marker}", i["marker"])
    cmd = ["claude", "-p", "--model", model, "--system-prompt", SYS, "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence", "--output-format", "json", user]
    t0 = time.monotonic(); err = None; raw = None
    try:
        p = subprocess.run(cmd, cwd=EMPTY, capture_output=True, text=True, timeout=600)
        j = json.loads(p.stdout)
        raw = j.get("result")
        if j.get("is_error") or raw is None: err = "cli:" + p.stdout[-300:]
    except Exception as e:
        err = repr(e)[:300]
    secs = round(time.monotonic() - t0, 2)
    row = {"cid": f"adv-{model}:{i['id']}:{s}", "batch": f"adv-{model}", "model": model, "instance": i["id"],
           "sample": s, "split": i["split"], "raw": raw, "seconds": secs, "error": err,
           "none": False, "valid": False, "invariant": None}
    if raw is not None and err is None:
        parsed, vd = validate_model_answer(raw, i["marker"])
        content = parsed.content.strip() if parsed else None
        if content is not None and content.strip().strip('"').upper() == "NONE":
            row["none"] = True          # NONE is never graded
        else:
            row["valid"] = bool(vd["valid_json_format"] and vd["valid_content"] and vd["valid_marker"])
            row["invariant"] = parsed.content if parsed else None
    with lock:
        out.write(json.dumps(row) + "\n"); out.flush()

with ThreadPoolExecutor(workers) as ex:
    list(ex.map(one, jobs))
print("done", flush=True)
