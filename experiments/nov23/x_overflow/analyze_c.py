"""Task C analysis: original UAutomizer answer (Ultimate.py, Default first) vs one bit-precise pass."""
import json
from collections import Counter

rs = [json.loads(l) for l in open("task_c.jsonl")]
print("rows", len(rs), "of 300 (random sample, seed 0)")
for orig in ("proved", "wrong"):
    sub = [r for r in rs if r["orig"] == orig]
    c = Counter(r["decision"] for r in sub)
    print(orig, len(sub), dict(c))
    bad = [r for r in sub if r["decision"] not in ("TRUE", "FALSE", "TIMEOUT")]
    for r in bad[:5]:
        print("   ", r["decision"], r["detail"][:120], r["instance"])
    flip = [r for r in sub if r["decision"] == ("FALSE" if orig == "proved" else "TRUE")]
    for r in flip:
        print("   FLIP", r["instance"], "|", r["invariant"], "|", r["decision"], r["seconds"])
settings = Counter(r["settings"] for r in rs if r["decision"] in ("TRUE", "FALSE"))
print("settings used by answered runs:", dict(settings))
