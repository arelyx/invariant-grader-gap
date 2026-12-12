"""Shared helpers: build the trip-counter file, run ESBMC / UAutomizer, keep raw output."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

REPO = _REPO
sys.path.insert(0, f"{REPO}/src")
import paths  # noqa: E402
import queries  # noqa: E402
from cheap_grader import FLAGS, PRELUDE  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, "tmp")
os.makedirs(TMP, exist_ok=True)
ESBMC = str(paths.ESBMC)
RESULT_RE = re.compile(r"Result:\s*\n(ERROR|TRUE|FALSE|UNKNOWN)(?::\s*(.+))?", re.M)

INST = {i["id"]: i for i in json.load(open(f"{REPO}/data/instances.json"))}
_progs = {}


def prog(iid):
    if iid not in _progs:
        _progs[iid] = queries.build_program(INST[iid]["original_program"])
    return _progs[iid]


def trips_query(iid, K):
    """Original program, target assert removed, `assert(++__trips <= K)` at top of the loop body."""
    q = queries.correctness_query(prog(iid), INST[iid]["marker"], f"++__trips <= {K}")
    return "int __trips = 0;\n" + q


def trips_query_per_entry(iid, K):
    """Like trips_query, but `__trips = 0;` is put right before the loop statement, so the
    counter counts trips of one entry of the loop (matters only for inner loops)."""
    from pycparser import c_ast, c_parser, c_generator
    gen = c_generator.CGenerator()
    ast = c_parser.CParser().parse(trips_query(iid, K))
    loops = (c_ast.For, c_ast.While, c_ast.DoWhile)
    best = []

    def walk(node, stack):
        if isinstance(node, c_ast.FuncCall) and gen.visit(node.name) == "assert" and "__trips" in gen.visit(node):
            best.append(list(stack))
        for _, ch in node.children():
            walk(ch, stack + [node])
    walk(ast, [])
    path = best[0]
    li = max(i for i, n in enumerate(path) if isinstance(n, loops))
    loop, parent = path[li], path[li - 1]
    reset = c_ast.Assignment("=", c_ast.ID("__trips"), c_ast.Constant("int", "0"))
    assert isinstance(parent, c_ast.Compound), type(parent)
    idx = next(i for i, s in enumerate(parent.block_items) if s is loop)
    parent.block_items.insert(idx, reset)
    return gen.visit(ast)


def trips_exit_query(iid, T):
    """Counter incremented at the top of the loop body (assert that is always true), and right
    after the loop statement `assert(!(1 <= __trips && __trips <= T))`. A violation is a run that
    leaves the loop normally (condition false or break) after 1..T trips in total."""
    from pycparser import c_ast, c_parser, c_generator
    gen = c_generator.CGenerator()
    q = queries.correctness_query(prog(iid), INST[iid]["marker"], "(++__trips) || 1")
    ast = c_parser.CParser().parse("int __trips = 0;\n" + q)
    loops = (c_ast.For, c_ast.While, c_ast.DoWhile)
    found = []

    def walk(node, stack):
        if isinstance(node, c_ast.FuncCall) and gen.visit(node.name) == "assert" and "__trips" in gen.visit(node):
            found.append(list(stack))
        for _, ch in node.children():
            walk(ch, stack + [node])
    walk(ast, [])
    path = found[0]
    li = max(i for i, n in enumerate(path) if isinstance(n, loops))
    loop, parent = path[li], path[li - 1]
    chk = c_parser.CParser().parse(
        f"void f(void) {{ assert(!((1 <= __trips) && (__trips <= {T}))); }}").ext[0].body.block_items[0]
    if isinstance(parent, c_ast.Compound):
        idx = next(i for i, s in enumerate(parent.block_items) if s is loop)
        parent.block_items.insert(idx + 1, chk)
    else:   # loop is a label's or an if's direct statement: replace it by `{ loop; check; }`
        slot = next(a for a in ("stmt", "iftrue", "iffalse") if getattr(parent, a, None) is loop)
        setattr(parent, slot, c_ast.Compound([loop, chk]))
    return gen.visit(ast)


def inv_query(iid, inv):
    return queries.correctness_query(prog(iid), INST[iid]["marker"], inv)


def run(cmd, timeout, cwd=None, env=None):
    t0 = time.monotonic()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         start_new_session=True, cwd=cwd, env=env)
    try:
        out, _ = p.communicate(timeout=timeout)
        to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
        to = True
    return out or "", to, round(time.monotonic() - t0, 2)


def esbmc(c_code, unwind, unwinding_assertions=False, timeout=30.0):
    """Returns verdict SUCCESSFUL / FAILED / FAILED_UNWIND (only an unwinding assertion
    failed) / TIMEOUT / ERROR, seconds, output tail."""
    fd, src = tempfile.mkstemp(suffix=".c", dir=TMP)
    with os.fdopen(fd, "w") as f:
        f.write(PRELUDE + c_code)
    flags = [f for f in FLAGS if not (unwinding_assertions and f == "--no-unwinding-assertions")]
    out, to, secs = run([ESBMC, src, "--unwind", str(unwind), *flags], timeout)
    if os.path.exists(src):
        os.unlink(src)
    if to:
        v = "TIMEOUT"
    elif "VERIFICATION SUCCESSFUL" in out:
        v = "SUCCESSFUL"
    elif "VERIFICATION FAILED" in out:
        v = "FAILED_UNWIND" if "unwinding assertion" in out else "FAILED"
    else:
        v = "ERROR"
    return {"verdict": v, "seconds": secs, "tail": out[-1200:]}


def uautomizer(c_code, timeout=60.0):
    wd = tempfile.mkdtemp(prefix="ua_", dir=TMP)
    src = os.path.join(wd, "prog.c")
    with open(src, "w") as f:
        f.write(c_code)
    env = os.environ.copy()
    env["PATH"] = str(paths.ULTIMATE.parent) + os.pathsep + env.get("PATH", "")
    cmd = ["python3", str(paths.ULTIMATE), "--spec", str(paths.PRP), "--architecture", "32bit",
           "--file", src, "--full-output", "--witness-dir", wd, "--witness-name", "w"]
    out, to, secs = run(cmd, timeout, cwd=wd, env=env)
    shutil.rmtree(wd, ignore_errors=True)
    if to:
        v = "TIMEOUT"
    else:
        m = RESULT_RE.search(out)
        v = m.group(1) if m else "ERROR"
    return {"verdict": v, "seconds": secs, "tail": out[-1500:]}
