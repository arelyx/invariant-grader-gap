"""Run ESBMC on one check file in one reading; parse verdict and per-claim lines."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import os, re, signal, subprocess, tempfile, time
E = _REPO + "/third_party/esbmc/release/bin/esbmc"
BASE = ["--32", "--no-pointer-check", "--no-bounds-check", "--no-div-by-zero-check",
        "--force-malloc-success"]
MODES = {
    "A_none": ["--unwind", "10", "--no-unwinding-assertions"],   # used for the no-marker baseline
    "B":  ["--unwind", "10", "--no-unwinding-assertions"],
    "B2": ["--k-induction", "--max-k-step", "10"],
    "C":  ["--loop-invariant-check"],
    "C2": ["--loop-invariant", "--unwind", "10", "--no-unwinding-assertions"],
}
PRELUDE = "#ifndef NULL\n#define NULL ((void *)0)\n#endif\n"
TMP = _REPO + "/experiments/nov23/x_loopinv_form/tmp"

CLAIM = re.compile(r"^\s*(PASSED|FAILED|UNKNOWN|NOT CHECKED|VACUOUS\w*|SKIPPED|[A-Z][A-Z ]+?)\s+\[([^\]]+)\]\s+line\s+(\d+)\s+(.*)$", re.M)


def parse(out):
    if "VERIFICATION SUCCESSFUL" in out:
        v = "ACCEPT"
    elif "VERIFICATION FAILED" in out:
        v = "REJECT"
    elif "VERIFICATION UNKNOWN" in out:
        v = "UNKNOWN"
    else:
        v = "ERROR"
    claims = [{"status": m.group(1), "id": m.group(2), "line": int(m.group(3)), "text": m.group(4).strip()}
              for m in CLAIM.finditer(out)]
    # the violated property block of a counterexample
    viol = re.findall(r"Violated property:\n\s+file .*?line (\d+).*\n\s+(.+)", out)
    return v, claims, [{"line": int(a), "text": b.strip()} for a, b in viol]


def run(code, mode, timeout=30.0, keep=None):
    os.makedirs(TMP, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=TMP, delete=False) as f:
        f.write(PRELUDE + code); src = f.name
    cmd = [E, src, *BASE, *MODES[mode]]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout); to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); out, _ = p.communicate(); to = True
    secs = round(time.monotonic() - t0, 2)
    v, claims, viol = parse(out)
    if to:
        v = "TIMEOUT"
    if keep:
        with open(keep, "w") as g:
            g.write("// cmd: " + " ".join(cmd) + f"\n// seconds: {secs} rc: {p.returncode}\n")
            g.write(PRELUDE + code + "\n/* ===== OUTPUT =====\n" + out.replace("*/", "* /") + "\n*/\n")
    os.unlink(src)
    return {"verdict": v, "seconds": secs, "rc": p.returncode, "claims": claims, "violated": viol,
            "tail": out[-400:] if v in ("ERROR", "UNKNOWN") else ""}
