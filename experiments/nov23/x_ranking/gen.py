"""Ask a Claude model (claude CLI) for one ranking function per loop and sample.

usage: python gen.py <alias haiku|sonnet> <n_samples> <out.jsonl>
Appends one line per (instance, sample); skips finished ones. At most 4 calls in flight.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import threading
sys.path.insert(0, _REPO + "/experiments/nov23/x_ranking")
import rank_query as rq
from rank_query import queries, paths
from pycparser import c_parser

HERE = _REPO + "/experiments/nov23/x_ranking"
SYS = open(f"{HERE}/prompt_system.txt").read().strip()
USR = open(f"{HERE}/prompt_user.txt").read()
alias, n, out_path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
inst = json.load(open(paths.DATA / "instances.json"))
done = set()
try:
    for l in open(out_path):
        r = json.loads(l)
        if r.get("call_ok"):
            done.add((r["instance"], r["sample"]))
except FileNotFoundError:
    pass
lock = threading.Lock()
out = open(out_path, "a")


def parse(raw):
    """Return (expr or None, terminates flag or None, reason)."""
    if raw is None:
        return None, None, "no reply"
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        return None, None, "no json object"
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return None, None, "json parse error"
    e = obj.get("ranking_function")
    if not isinstance(e, str) or not e.strip():
        return None, obj.get("terminates"), "no ranking_function string"
    try:
        c_parser.CParser().parse(f"long long __f(void) {{ return ({e}); }}")
    except Exception:
        return None, obj.get("terminates"), "not a C expression"
    return e.strip(), obj.get("terminates"), "ok"


def call(job):
    i, s = job
    user = USR.format(program=i["llm_code"], marker=i["marker"])
    cmd = ["claude", "-p", "--model", alias, "--system-prompt", SYS, "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence", "--output-format", "json", user]
    t0 = time.monotonic()
    raw, model_id, ok, err = None, None, False, ""
    for attempt in range(3):
        try:
            p = subprocess.run(cmd, cwd=f"{HERE}/empty_cwd", capture_output=True, text=True, timeout=300)
            j = json.loads(p.stdout)
            if j.get("is_error"):
                err = str(j.get("result"))[:200]
                time.sleep(5)
                continue
            raw = j["result"]
            model_id = ",".join(j.get("modelUsage", {}).keys())
            ok = True
            break
        except Exception as ex:
            err = repr(ex)[:200]
            time.sleep(5)
    expr, term, why = parse(raw)
    valid = expr is not None
    if valid:
        # the instrumented file must also build (e.g. pycparser must accept the expression in context)
        try:
            rq.ranking_query(queries.build_program(i["original_program"]), i["marker"], expr)
        except Exception as ex:
            valid, why = False, "instrumentation failed: " + repr(ex)[:100]
    row = {"cid": f"{alias}:{i['id']}:{s}", "model": alias, "model_id": model_id, "instance": i["id"],
           "sample": s, "split": i["split"], "raw": raw, "call_ok": ok, "call_error": err,
           "valid": valid, "why": why, "expr": expr, "terminates": term,
           "seconds": round(time.monotonic() - t0, 2)}
    with lock:
        out.write(json.dumps(row) + "\n"); out.flush()


jobs = [(i, s) for i in inst for s in range(n) if (i["id"], s) not in done]
print("jobs", len(jobs), flush=True)
with ThreadPoolExecutor(4) as ex:
    list(ex.map(call, jobs))
print("done", flush=True)
