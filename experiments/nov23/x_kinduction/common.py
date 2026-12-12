"""Shared loading and the k-induction runner. Reuses the repo's loading logic (analyze.py) read-only."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob, json, os, re, signal, subprocess, sys, tempfile, time
from collections import defaultdict
sys.path.insert(0, _REPO + "/src")
import paths, queries  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "tmp")
ESBMC = str(paths.ESBMC)
FLAGS = ["--32", "--no-pointer-check", "--no-bounds-check", "--no-div-by-zero-check",
         "--force-malloc-success", "--k-induction"]
PRELUDE = "#ifndef NULL\n#define NULL ((void *)0)\n#endif\n"


def load():
    cands = []
    for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))):
        cands += [json.loads(l) for l in open(p)]
    full = {}
    for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            full[(r["instance"], r["invariant"])] = r
    cheap = defaultdict(dict); cheap_secs = defaultdict(dict)
    for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
        for l in open(p):
            r = json.loads(l)
            cheap[r["cid"]][r["k"]] = r["verdict"]
            if not r.get("carried"):
                cheap_secs[r["cid"]][r["k"]] = r["seconds"]
    inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
    return cands, full, cheap, cheap_secs, inst


def full_class(d):
    return {"TRUE": "proved", "FALSE": "wrong"}.get(d, "no answer")


def build_query(inst, instance, invariant):
    i = inst[instance]
    return queries.correctness_query(queries.build_program(i["original_program"]), i["marker"], invariant)


def parse(out):
    """Outcome from ESBMC --k-induction output. Only the final VERIFICATION line counts."""
    lines = out.splitlines()
    finals = [l.strip() for l in lines if l.strip().startswith("VERIFICATION ")]
    last = finals[-1] if finals else ""
    if last == "VERIFICATION SUCCESSFUL":
        outcome = "proved"
    elif last == "VERIFICATION FAILED":
        outcome = "violation"
    elif last == "VERIFICATION UNKNOWN":
        outcome = "unknown"
    else:
        outcome = "error"
    # which step and k concluded: the last "Checking <step>, k = N" header before the verdict
    k = None; step = None
    for l in lines:
        m = re.match(r"Checking (base case|forward condition|inductive step), k = (\d+)", l.strip())
        if m:
            step, k = m.group(1), int(m.group(2))
    if outcome == "proved":
        m = [l for l in lines if l.startswith("Solution found by the")]
        if m:
            step = re.sub(r"^Solution found by the ", "", m[-1]).split(";")[0].split(" (")[0].strip()
            mk = re.search(r"k = (\d+)", m[-1])
            if mk: k = int(mk.group(1))
        else:
            step = "unlabelled"
    return outcome, k, step


def kind_check(c_code, max_k, timeout, keep_raw=None):
    os.makedirs(TMP, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".c", dir=TMP, delete=False) as f:
        f.write(PRELUDE + c_code); src = f.name
    cmd = [ESBMC, src, *FLAGS, "--max-k-step", str(max_k)]
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True, cwd=TMP)
    try:
        out, _ = p.communicate(timeout=timeout)
        outcome, k, step = parse(out)
        rc = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        _, k, step = parse(out or "")
        outcome, rc = "timeout", None
    secs = round(time.monotonic() - t0, 2)
    os.unlink(src)
    if keep_raw:
        open(keep_raw, "w").write(out or "")
    return {"outcome": outcome, "k": k, "step": step, "seconds": secs, "rc": rc,
            "indstep_disabled": "Disabling inductive step" in (out or ""),
            "n_final_lines": sum(1 for l in (out or "").splitlines() if l.strip().startswith("VERIFICATION ")),
            "tail": (out or "")[-400:] if outcome in ("error",) else ""}
