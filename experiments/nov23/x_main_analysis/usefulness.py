"""Of the invariants each grader accepts, how many are any use?

Only the first batch (three plain Qwen3 models, one sample per loop, 1,086 answers) has a second
UAutomizer verdict stored: 'sufficient' = with the invariant assumed at the loop head, UAutomizer
proves the program's own assertion. The file also marks answers that just restate that assertion.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, re, sys
from collections import Counter
sys.path.insert(0, _REPO + "/src")
import paths

cands = [json.loads(l) for l in open(paths.DATA / "candidates.jsonl")]
cheap = {}
for l in open(paths.RESULTS / "cheap_single.jsonl"):
    r = json.loads(l)
    cheap.setdefault(r["cid"], {})[r["k"]] = r["verdict"]
base = json.load(open(paths.DATA / "baseline_no_invariant.json"))
valid = [c for c in cands if c["valid"] and len(cheap.get(c["cid"], {})) == 6]
print("answers", len(cands), "valid and graded", len(valid))


def trivial(inv):
    """Plainly content-free: a constant, or the same text on both sides of == / <= / >=."""
    s = inv.replace(" ", "")
    if s in ("1", "true", "(1)", "1==1", "0==0"):
        return True
    m = re.fullmatch(r"\(?([A-Za-z_]\w*)\)?(==|<=|>=)\(?([A-Za-z_]\w*)\)?", s)
    return bool(m and m.group(1) == m.group(3))


def kind(c):
    if c["full_correct"] == "FALSE":
        return "wrong"
    if c["full_correct"] != "TRUE":
        return "correctness undecided"
    if trivial(c["invariant"]):
        return "correct, content-free"
    if c.get("restates_target") not in (None, "none"):
        return "correct, restates the program's assertion"
    if c["full_sufficient"] == "TRUE":
        return "correct, and UAutomizer proves the assertion with it"
    if c["full_sufficient"] == "FALSE":
        return "correct, but not enough to prove the assertion"
    return "correct, sufficiency undecided"


for name, group in (("all valid answers", valid),
                    ("accepted by the bounded check at bound 10", [c for c in valid if cheap[c["cid"]][10] == "ACCEPT"]),
                    ("proved by UAutomizer", [c for c in valid if c["full_correct"] == "TRUE"])):
    cnt = Counter(kind(c) for c in group)
    print(f"\n{name}: {len(group)}")
    for k, v in cnt.most_common():
        print(f"  {v:4d}  {100*v/len(group):5.1f}%  {k}")

# Does the program need an invariant at all? baseline = UAutomizer on the untouched program.
dec = Counter(b["decision"] for b in base.values())
print("\nUAutomizer on the 219 programs with no invariant given:", dict(dec))
print("content-free examples:", [c["invariant"] for c in valid if c["full_correct"] == "TRUE" and trivial(c["invariant"])][:8])
print("restates_target field values:", Counter(str(c.get("restates_target")) for c in valid))
