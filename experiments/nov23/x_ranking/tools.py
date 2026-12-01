"""ESBMC and UAutomizer runners for the ranking pilot.

Same command lines as the repo's cheap_grader.bounded_check and full_grader.run_uautomizer
(flags and prelude imported from there); the only addition is that the raw tool output can be
saved to a file for auditing. Temp files go to this folder's tmp/.
"""
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time

import rank_query  # noqa: F401  (sets sys.path for the repo)
import cheap_grader
import full_grader
import paths

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "tmp")
os.makedirs(TMP, exist_ok=True)


def _run(cmd, timeout, cwd=None, env=None):
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        to = True
    return out or "", to, round(time.monotonic() - t0, 2)


def esbmc(c_code, k, timeout=30.0, save=None):
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=TMP, delete=False) as f:
        f.write(cheap_grader.PRELUDE + c_code)
        src = f.name
    cmd = [str(paths.ESBMC), src, "--unwind", str(k), *cheap_grader.FLAGS]
    out, to, sec = _run(cmd, timeout)
    if to:
        v = "TIMEOUT"
    elif "VERIFICATION SUCCESSFUL" in out:
        v = "ACCEPT"
    elif "VERIFICATION FAILED" in out:
        v = "REJECT"
    else:
        v = "ERROR"
    if save:
        with open(save, "w") as g:
            g.write(f"# cmd: {' '.join(cmd)}\n# verdict {v} seconds {sec}\n" + out)
    os.unlink(src)
    return {"verdict": v, "seconds": sec, "tail": out[-300:] if v == "ERROR" else ""}


def uautomizer(c_code, timeout=120.0, save=None, spec=None):
    wd = tempfile.mkdtemp(prefix="ua_", dir=TMP)
    src = os.path.join(wd, "prog.c")
    with open(src, "w") as f:
        f.write(c_code)
    cmd = ["python3", str(paths.ULTIMATE), "--spec", str(spec or paths.PRP), "--architecture", "32bit",
           "--file", src, "--full-output", "--witness-dir", wd, "--witness-name", "w"]
    env = os.environ.copy()
    env["PATH"] = str(paths.ULTIMATE.parent) + os.pathsep + env.get("PATH", "")
    out, to, sec = _run(cmd, timeout, cwd=wd, env=env)
    if to:
        d = "TIMEOUT"
    else:
        m = full_grader.RESULT_RE.search(out)
        d = m.group(1) if m else "ERROR"
    if save:
        with open(save, "w") as g:
            g.write(f"# cmd: {' '.join(cmd)}\n# decision {d} seconds {sec}\n" + out[-20000:])
    shutil.rmtree(wd, ignore_errors=True)
    return {"decision": d, "seconds": sec}
