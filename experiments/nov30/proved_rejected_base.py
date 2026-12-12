"""The base models' invariants that UAutomizer proved and the bound-10 check rejects (10 distinct
pairs, 16 answers): is the cause signed overflow, as it was for the 34 in the 11 November data?
For each pair, at the smallest rejecting bound: 32-bit again, the same with --ir (unbounded
integers), and 32-bit with ESBMC's overflow checks on. AI-drafted working script.
Run from experiments/nov30 with the repo's venv python."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../.."))
import json, os, sys, collections
sys.path.insert(0, _REPO + "/experiments/nov23/x_overflow")
import common
common.TMP = os.path.abspath("tmp"); os.makedirs("raw_pr", exist_ok=True)
inst = common.instances()
N23 = _REPO + "/experiments/nov23"
J = lambda p: [json.loads(l) for l in open(p)]
first = {}
for tag in ("llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"):
    ch = collections.defaultdict(dict)
    for r in J(f"{N23}/x_lake/results/cheap_{tag}.jsonl"): ch[r["cid"]][r["k"]] = r["verdict"]
    for c in J(f"{N23}/x_lake/results/cand_{tag}.jsonl"):
        k = (c["instance"], c["invariant"])
        rej = [b for b in common.BOUNDS if ch[c["cid"]].get(b) == "REJECT"]
        if rej: first[k] = min(rej)
out = open("proved_rejected_base.jsonl", "w")
for n, (ins, inv) in enumerate(json.load(open("proved_rejected_pairs.json"))):
    k = first[(ins, inv)]; q = common.query(inst, ins, inv)
    a = common.esbmc(q, k, keep=f"raw_pr/{n}_32.txt")
    b = common.esbmc(q, k, ("--ir",), keep=f"raw_pr/{n}_ir.txt")
    c = common.esbmc(q, k, ("--overflow-check", "--unsigned-overflow-check", "--multi-property"), timeout=60, keep=f"raw_pr/{n}_ovf.txt")
    txt = open(f"raw_pr/{n}_ovf.txt").read()
    ovf = sorted({l.strip() for l in txt.splitlines() if "overflow" in l.lower() and ("FAILED" in l or "arithmetic" in l.lower())})
    progtxt = inst[ins]["original_program"]
    rec = dict(n=n, instance=ins, invariant=inv, k=k, bit32=a["verdict"], ir=b["verdict"], ovf_run=c["verdict"], overflow_lines=ovf[:6],
               has_unsigned="unsigned" in progtxt, has_float=("double" in progtxt or "float" in progtxt))
    out.write(json.dumps(rec) + "\n"); out.flush()
    print(n, ins.replace(".c::INVARIANT_MARKER_", "#"), "|", inv[:60], "| k", k, "| 32-bit", a["verdict"], "| --ir", b["verdict"], "| unsigned in program:", rec["has_unsigned"], "| float:", rec["has_float"], "|", ovf[:3], flush=True)
