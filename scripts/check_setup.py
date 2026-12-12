"""Check the setup end to end: grade three invariants of one loop with both tools.

usage: .venv/bin/python scripts/check_setup.py        (about 15 s on a laptop)

The loop is fermat2-ll_unwindbound20_1.c::INVARIANT_MARKER_1, whose counter goes up to 20.
`counter < 20` is the project's point in one line: it is false (the 20th trip violates it), but a
bounded check with k=10 explores too few trips to see that and accepts it.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import paths  # noqa: E402  (raises with a hint if the Wonda submodule is missing)

LOOP = "fermat2-ll_unwindbound20_1.c::INVARIANT_MARKER_1"
# invariant -> expected (ESBMC at k=2, k=10, k=20, UAutomizer)
CASES = {
    "counter <= 20": ("ACCEPT", "ACCEPT", "ACCEPT", "TRUE"),    # correct: both agree
    "counter < 2":   ("REJECT", "REJECT", "REJECT", "FALSE"),   # wrong, caught early
    "counter < 20":  ("ACCEPT", "ACCEPT", "REJECT", "FALSE"),   # wrong, caught only with k >= 20
}

problems = []
if not paths.ESBMC.exists():
    problems.append(f"ESBMC missing at {paths.ESBMC}: run scripts/setup.sh")
if not paths.ULTIMATE.exists():
    problems.append(f"UAutomizer missing at {paths.ULTIMATE}: run scripts/setup.sh")
java = shutil.which("java")
if not java:
    problems.append("java not on PATH; UAutomizer needs Java 21 (sudo apt install openjdk-21-jre-headless)")
else:
    v = subprocess.run([java, "-version"], capture_output=True, text=True).stderr.split("\n")[0]
    print("java:", v)
if problems:
    sys.exit("setup incomplete:\n  " + "\n  ".join(problems))

import queries  # noqa: E402
from cheap_grader import bounded_check  # noqa: E402
from full_grader import run_uautomizer  # noqa: E402

inst = {d["id"]: d for d in json.load(open(paths.DATA / "instances.json"))}[LOOP]
prog = queries.build_program(inst["original_program"])
failed = 0
print(f"loop {LOOP}\n{'invariant':16} {'k=2':8} {'k=10':8} {'k=20':8} UAutomizer")
for inv, want in CASES.items():
    q = queries.correctness_query(prog, inst["marker"], inv)
    got = tuple(bounded_check(q, k)["verdict"] for k in (2, 10, 20)) + (run_uautomizer(q, 120)["decision"],)
    ok = got == want
    failed += not ok
    print(f"{inv:16} " + " ".join(f"{g:8}" for g in got[:3]) + f" {got[3]:8} " +
          ("ok" if ok else f"EXPECTED {' '.join(want)}"))
if failed:
    sys.exit(f"{failed} of {len(CASES)} cases differ. A TIMEOUT or ERROR from UAutomizer usually means "
             "Java is missing or older than 21; run the tool by hand with scripts/demo_one.py to see.")
print("setup ok: both verifiers run and agree with the recorded verdicts")
