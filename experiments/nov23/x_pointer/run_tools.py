"""Run UAutomizer (via Ultimate.py, keeping the working dir with witness and log) and ESBMC.

usage:
  run_tools.py ua  <c_file> <out_dir> [--config <dir>] [--timeout S]
  run_tools.py esbmc <c_file> <out_file> [extra esbmc flags...]
  run_tools.py query <instance_id> <invariant> <out_c_file>   (build the correctness query)
Every run appends one line to runs.jsonl (tool, file, verdict, seconds, command).
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, os, shutil, signal, subprocess, sys, time

sys.path.insert(0, _REPO + "/src")
import paths

HERE = _REPO + "/experiments/nov23/x_pointer/"
LOG = HERE + "runs.jsonl"


def log(rec):
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")


def ua(c_file, out_dir, config=None, timeout=300):
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(out_dir, "prog.c")
    if os.path.abspath(c_file) != os.path.abspath(src):
        shutil.copy(c_file, src)
    cmd = ["python3", str(paths.ULTIMATE), "--spec", str(paths.PRP), "--architecture", "32bit",
           "--file", src, "--full-output", "--witness-dir", out_dir, "--witness-name", "w"]
    if config:
        cmd += ["--config", config]
    env = os.environ.copy()
    env["PATH"] = str(paths.ULTIMATE.parent) + os.pathsep + env.get("PATH", "")
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, cwd=out_dir, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        import re
        m = re.search(r"Result:\s*\n(ERROR|TRUE|FALSE|UNKNOWN)(?::\s*(.+))?", out, re.M)
        verdict = m.group(1) if m else "ERROR(no result line)"
        if m and m.group(2):
            verdict += ": " + m.group(2)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        out, verdict = "", "TIMEOUT"
    secs = round(time.monotonic() - t0, 2)
    open(os.path.join(out_dir, "stdout.txt"), "w").write(out)
    rec = {"tool": "uautomizer", "file": c_file, "out": out_dir, "config": config,
           "verdict": verdict, "seconds": secs, "cmd": cmd}
    log(rec)
    print(json.dumps(rec))


def esbmc(c_file, out_file, extra, timeout=120):
    cmd = [str(paths.ESBMC), c_file, *extra]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        v = ("ACCEPT" if "VERIFICATION SUCCESSFUL" in out else
             "REJECT" if "VERIFICATION FAILED" in out else "ERROR")
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        out, v = "", "TIMEOUT"
    secs = round(time.monotonic() - t0, 2)
    open(out_file, "w").write(" ".join(cmd) + "\n\n" + out)
    rec = {"tool": "esbmc", "file": c_file, "out": out_file, "verdict": v, "seconds": secs,
           "cmd": cmd}
    log(rec)
    print(json.dumps(rec))


def query(inst_id, inv, out_c):
    import queries
    d = {x["id"]: x for x in json.load(open(paths.DATA / "instances.json"))}[inst_id]
    q = queries.correctness_query(queries.build_program(d["original_program"]), d["marker"], inv)
    open(out_c, "w").write(q)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "ua":
        cfg = a[a.index("--config") + 1] if "--config" in a else None
        to = float(a[a.index("--timeout") + 1]) if "--timeout" in a else 300
        ua(a[1], a[2], cfg, to)
    elif a[0] == "esbmc":
        esbmc(a[1], a[2], a[3:])
    elif a[0] == "query":
        query(a[1], a[2], a[3])
