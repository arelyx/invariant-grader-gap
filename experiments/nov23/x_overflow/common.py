"""Shared loading and tool-call helpers for the x_overflow experiments.

Loading mirrors invariant-grader-gap/src/analyze.py: candidates from data/candidates*.jsonl,
UAutomizer verdicts from the candidate row (batch "single") or results/full_*.jsonl (keyed by
(instance, invariant)), ESBMC 32-bit verdicts from results/cheap_*.jsonl (keyed by cid).
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections import defaultdict

REPO = _REPO
sys.path.insert(0, REPO + "/src")
import paths  # noqa: E402
import queries  # noqa: E402
from cheap_grader import FLAGS, PRELUDE  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "tmp")
BOUNDS = [1, 2, 5, 10, 20, 50]
UA_DIR = str(paths.ULTIMATE.parent)


def full_class(d):
    return {"TRUE": "proved", "FALSE": "wrong"}.get(d, "no answer")


def load():
    cands = []
    for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))):
        cands += [json.loads(l) for l in open(p)]
    full = {}
    for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            full[(r["instance"], r["invariant"])] = r
    cheap = defaultdict(dict)
    for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            cheap[r["cid"]][r["k"]] = r["verdict"]
    rows = []
    for c in cands:
        if not c["valid"]:
            continue
        fc = c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
        if fc is None or len(cheap.get(c["cid"], {})) < len(BOUNDS):
            continue
        rows.append({**c, "full": full_class(fc), "full_raw": fc, "cheap": cheap[c["cid"]]})
    return cands, rows


def instances():
    return {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}


def query(inst, iid, inv):
    i = inst[iid]
    return queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], inv)


def esbmc(c_code, k, extra=(), timeout=30.0, keep=None):
    """Run ESBMC with the repo's flags plus `extra`. Returns verdict, seconds, output tail.
    keep: path to save the full output to (optional)."""
    os.makedirs(TMP, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=TMP, delete=False) as f:
        f.write(PRELUDE + c_code)
        src = f.name
    cmd = [str(paths.ESBMC), src, "--unwind", str(k), *FLAGS, *extra]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        succ, fail = "VERIFICATION SUCCESSFUL" in out, "VERIFICATION FAILED" in out
        if succ and not fail:
            verdict = "ACCEPT"
        elif fail and not succ:
            verdict = "REJECT"
        else:
            verdict = "ERROR"
        rc = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        out, verdict, rc = "", "TIMEOUT", None
    os.unlink(src)
    if keep:
        open(keep, "w").write(" ".join(cmd) + "\n\n" + out)
    warn = [l for l in out.splitlines()
            if re.search(r"warning|error|unsupported|not supported", l.replace("reach_error", ""), re.I)
            and "the unwinding bound cut a loop short" not in l]
    return {"verdict": verdict, "seconds": round(time.monotonic() - t0, 2), "rc": rc,
            "warn": warn[:5], "tail": out[-400:]}


UA_RESULT_RE = re.compile(r"Result:\s*\n(ERROR|TRUE|FALSE|UNKNOWN)(?::\s*(.+))?", re.M)
UA_SETTINGS = {
    "bitvector": UA_DIR + "/config/svcomp-Reach-32bit-Automizer_Bitvector.epf",
    "default": UA_DIR + "/config/svcomp-Reach-32bit-Automizer_Default.epf",
}


def uautomizer_direct(c_code, settings="bitvector", timeout=120.0, keep=None):
    """One UAutomizer pass with one settings file and no fallback (ua_single_pass.py).
    keep: directory to copy the full stdout and Ultimate.log into (optional)."""
    os.makedirs(TMP, exist_ok=True)
    wd = tempfile.mkdtemp(prefix="ua_", dir=TMP)
    src = os.path.join(wd, "prog.c")
    open(src, "w").write(c_code)
    cmd = ["python3", os.path.join(HERE, "ua_single_pass.py"), settings,
           "--spec", str(paths.PRP), "--architecture", "32bit", "--file", src,
           "--full-output", "--witness-dir", wd, "--witness-name", "w"]
    env = os.environ.copy()
    env["PATH"] = UA_DIR + os.pathsep + env.get("PATH", "")
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=wd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        m = UA_RESULT_RE.search(out)
        decision = m.group(1) if m else "ERROR"
        detail = (m.group(2) or "") if m else out[-300:]
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        out, decision, detail = "", "TIMEOUT", ""
    secs = round(time.monotonic() - t0, 2)
    used = re.search(r"SETTINGS_FILE (\S+)", out)
    if keep:
        os.makedirs(keep, exist_ok=True)
        open(os.path.join(keep, "stdout.txt"), "w").write(" ".join(cmd) + "\n\n" + out)
        for f in ("Ultimate.log", "UltimateCounterExample.errorpath", "prog.c"):
            if os.path.exists(os.path.join(wd, f)):
                shutil.copy(os.path.join(wd, f), keep)
    shutil.rmtree(wd, ignore_errors=True)
    return {"decision": decision, "detail": detail, "seconds": secs,
            "settings": os.path.basename(used.group(1)) if used else None}
