"""Per-model tables for the lake models and the existing models.

usage: python analyze_lake.py   (run with the repo venv; reads results/ in this folder)
Writes analysis.json, analysis.md, slip_k5.jsonl (every wrong invariant accepted at k>=5).

Definitions (same as src/analyze.py):
  wrong   = UAutomizer FALSE on the correctness query (main pass: 30 s easy, 120 s hard)
  proved  = UAutomizer TRUE; no answer = anything else
  accept@k = ESBMC VERIFICATION SUCCESSFUL with --unwind k
Pointer set-aside: a candidate is set aside if it contains <, >, <=, >= with a pointer on one side
and the literal 0 or NULL on the other (detector copied from x_pointer/find_pointer_cmp.py). It is
removed from both numerator and denominator.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, _REPO + "/src")
import paths  # noqa
import queries  # noqa
from pycparser import c_ast, c_parser  # noqa
from load_existing import BOUNDS, existing, load, full_class  # noqa

TAGS = ["llama32_1b_f16", "qwen25coder15_f16", "qwen3_17b_f16"]
R = os.path.join(HERE, "results")
inst = {d["id"]: d for d in json.load(open(paths.DATA / "instances.json"))}

# ---- pointer detector (from x_pointer/find_pointer_cmp.py) --------------------------------
ptr_cache = {}


def pointer_names(file):
    if file in ptr_cache:
        return ptr_cache[file]
    code = next(v for v in inst.values() if v["file"] == file)["original_program"]
    names, fields, typedef_ptrs = set(), set(), set()
    ast = queries.build_program(code).ast

    class V(c_ast.NodeVisitor):
        def visit_Decl(self, n):
            t = n.type
            while isinstance(t, c_ast.ArrayDecl):
                t = t.type
            if isinstance(t, c_ast.PtrDecl) and n.name:
                names.add(n.name)
            self.generic_visit(n)

        def visit_Struct(self, n):
            for dcl in n.decls or []:
                if isinstance(dcl.type, c_ast.PtrDecl):
                    fields.add(dcl.name)
            self.generic_visit(n)

        def visit_Typedef(self, n):
            if isinstance(n.type, c_ast.PtrDecl):
                typedef_ptrs.add(n.name)
            self.generic_visit(n)
    V().visit(ast)

    class V2(c_ast.NodeVisitor):
        def visit_Decl(self, n):
            t = n.type
            if isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.IdentifierType):
                if any(x in typedef_ptrs for x in t.type.names):
                    names.add(n.name)
            self.generic_visit(n)
    V2().visit(ast)
    ptr_cache[file] = (names, fields)
    return ptr_cache[file]


def is_ptr(e, names, fields):
    if isinstance(e, c_ast.ID):
        return e.name in names
    if isinstance(e, c_ast.StructRef):
        return e.field.name in fields
    if isinstance(e, c_ast.Cast):
        return isinstance(e.to_type.type, c_ast.PtrDecl)
    if isinstance(e, c_ast.UnaryOp) and e.op == "&":
        return True
    if isinstance(e, c_ast.BinaryOp) and e.op in "+-":
        return is_ptr(e.left, names, fields) or (e.op == "+" and is_ptr(e.right, names, fields))
    return False


def ptr_rel(inv, iid):
    names, fields = pointer_names(inst[iid]["file"])
    try:
        ast = c_parser.CParser().parse(f"int __f(void) {{ return ({inv}); }}")
    except Exception:
        return []
    hits = []

    class V(c_ast.NodeVisitor):
        def visit_BinaryOp(self, n):
            if n.op in ("<", ">", "<=", ">="):
                l, r = is_ptr(n.left, names, fields), is_ptr(n.right, names, fields)
                if l or r:
                    def kind(x, p):
                        if p:
                            return "ptr"
                        if isinstance(x, c_ast.Constant) and x.value in ("0", "0U", "0u"):
                            return "zero"
                        if isinstance(x, c_ast.ID) and x.name == "NULL":
                            return "NULL"
                        return "other"
                    hits.append((kind(n.left, l), kind(n.right, r)))
            self.generic_visit(n)
    V().visit(ast)
    return hits


def ptr_zero(inv, iid):
    return any(set(h) & {"zero", "NULL"} and "ptr" in h for h in ptr_rel(inv, iid))


def frac(x, n):
    return f"{x}/{n} ({100 * x / n:.1f}%)" if n else f"{x}/0"


# ---- load ------------------------------------------------------------------------------
_, old_rows = existing()
models = {}
for m in sorted({r["model"] for r in old_rows}):
    models[m] = {"rows": [r for r in old_rows if r["model"] == m], "family": "existing"}
gen_stats = {}
full2x = {}
for t in TAGS:
    cp = f"{R}/cand_{t}.jsonl"
    if not os.path.exists(cp):
        continue
    cands, rows = load([cp], [f"{R}/full_{t}.jsonl"] if os.path.exists(f"{R}/full_{t}.jsonl") else [],
                       [f"{R}/cheap_{t}.jsonl"] if os.path.exists(f"{R}/cheap_{t}.jsonl") else [])
    for p in glob.glob(f"{R}/full2x_{t}.jsonl"):
        for r in map(json.loads, open(p)):
            full2x[(r["instance"], r["invariant"])] = r
    ct = sum(c["completion_tokens"] or 0 for c in cands)
    ms = sum(c["predicted_ms"] or 0 for c in cands)
    gen_stats[t] = {"file": cands[0]["model"] + ".gguf", "samples": len(cands), "loops": len({c["instance"] for c in cands}),
                    "valid": sum(c["valid"] for c in cands),
                    "out_of_tokens": sum(c["finish_reason"] == "length" for c in cands),
                    "reasoning_text_in_raw": sum(bool(re.search(r"<think>(.*?)</think>", c["raw"] or "", re.S)) and
                                             bool(re.search(r"<think>(.*?)</think>", c["raw"] or "", re.S).group(1).strip()) for c in cands),
                    "median_completion_tokens": sorted(c["completion_tokens"] or 0 for c in cands)[len(cands) // 2],
                    "decode_tok_per_s_per_request": round(ct / (ms / 1000), 1) if ms else None,
                    "valid_samples_graded_by_both": len(rows)}
    models[t] = {"rows": rows, "family": "lake", "cands": cands}

# ---- per-model block --------------------------------------------------------------------
out = {"gen": gen_stats, "models": {}}
slip5 = []
for m, d in models.items():
    rows = d["rows"]
    if not rows:
        continue
    for r in rows:
        r["pz"] = ptr_zero(r["invariant"], r["instance"])
    cls = Counter(r["cls"] for r in rows)
    wrong = [r for r in rows if r["cls"] == "wrong"]
    wrong_np = [r for r in wrong if not r["pz"]]
    proved = [r for r in rows if r["cls"] == "proved"]
    b = {"graded": len(rows), "proved": cls["proved"], "wrong": cls["wrong"], "no_answer": cls["no answer"],
         "ua_raw": dict(Counter(r["full"] for r in rows)),
         "wrong_ptr_zero": len(wrong) - len(wrong_np),
         "acc": {k: [sum(r["cheap"][k] == "ACCEPT" for r in wrong), len(wrong)] for k in BOUNDS},
         "acc_np": {k: [sum(r["cheap"][k] == "ACCEPT" for r in wrong_np), len(wrong_np)] for k in BOUNDS},
         "wrong_cheap_noanswer": {k: sum(r["cheap"][k] in ("TIMEOUT", "ERROR") for r in wrong) for k in BOUNDS},
         "proved_rejected_any_k": sum(any(v == "REJECT" for v in r["cheap"].values()) for r in proved),
         "proved_rejected_k10": sum(r["cheap"][10] == "REJECT" for r in proved),
         "n_proved": len(proved)}
    if d["family"] == "lake":
        tos = [r for r in rows if r["full"] == "TIMEOUT"]
        b["ua_timeouts"] = len(tos)
        b["ua_timeouts_rerun"] = sum((r["instance"], r["invariant"]) in full2x for r in tos)
        b["ua_2x"] = dict(Counter(full2x[(r["instance"], r["invariant"])]["full_correct_2x"]
                                  for r in tos if (r["instance"], r["invariant"]) in full2x))
        # second view: a TIMEOUT that answered at 2x counts with its 2x verdict
        w2 = wrong + [r for r in tos if full2x.get((r["instance"], r["invariant"]), {}).get("full_correct_2x") == "FALSE"]
        w2np = [r for r in w2 if not r["pz"]]
        b["acc_np_with2x"] = {k: [sum(r["cheap"][k] == "ACCEPT" for r in w2np), len(w2np)] for k in BOUNDS}
    out["models"][m] = b
    for r in wrong:
        if r["cheap"][5] == "ACCEPT" or r["cheap"][10] == "ACCEPT":
            slip5.append({"model": m, "instance": r["instance"], "invariant": r["invariant"], "pz": r["pz"],
                          "ptr_rel": ptr_rel(r["invariant"], r["instance"]),
                          "cheap": "".join(r["cheap"][k][0] for k in BOUNDS), "split": r["split"]})

json.dump(out, open(f"{HERE}/analysis.json", "w"), indent=1)
with open(f"{HERE}/slip_k5.jsonl", "w") as f:
    for s in slip5:
        f.write(json.dumps(s) + "\n")

# ---- markdown -----------------------------------------------------------------------------
md = ["# Tables (generated by analyze_lake.py)", "", "## Generation", "",
      "| tag | file | loops | samples | valid | out of tokens (1024) | median output tokens | decode tok/s per request |",
      "|---|---|---|---|---|---|---|---|"]
for t, g in gen_stats.items():
    md.append(f"| {t} | {g['file']} | {g['loops']} | {g['samples']} | {frac(g['valid'], g['samples'])} | "
              f"{g['out_of_tokens']} | {g['median_completion_tokens']} | {g['decode_tok_per_s_per_request']} |")
md += ["", "## UAutomizer verdicts (main pass, 30 s easy / 120 s hard)", "",
       "| model | graded (valid, both tools) | proved | wrong | no answer | proved but ESBMC rejects (any k) |", "|---|---|---|---|---|---|"]
for m, b in out["models"].items():
    md.append(f"| {m} | {b['graded']} | {b['proved']} | {b['wrong']} | {b['no_answer']} | {b['proved_rejected_any_k']}/{b['n_proved']} |")
for key, title in (("acc", "Wrong invariants accepted by ESBMC at bound k (all wrong)"),
                   ("acc_np", "Same, with ordered pointer-vs-0/NULL comparisons set aside")):
    md += ["", f"## {title}", "", "| model | " + " | ".join(f"k={k}" for k in BOUNDS) + " |",
           "|---|" + "---|" * len(BOUNDS)]
    for m, b in out["models"].items():
        md.append(f"| {m} | " + " | ".join(frac(*b[key][k]) for k in BOUNDS) + " |")
    # pooled
    for fam in ("existing", "lake"):
        ms = [m for m in out["models"] if models[m]["family"] == fam]
        if ms:
            md.append(f"| **all {fam}** | " + " | ".join(
                frac(sum(out["models"][m][key][k][0] for m in ms), sum(out["models"][m][key][k][1] for m in ms)) for k in BOUNDS) + " |")
md += ["", "## UAutomizer timeouts re-run at double limit (lake models)", ""]
for m, b in out["models"].items():
    if "ua_timeouts" in b:
        md.append(f"- {m}: {b['ua_timeouts']} TIMEOUT in main pass, {b['ua_timeouts_rerun']} re-run, 2x verdicts {b['ua_2x']}; "
                  f"pointer-set-aside acceptance with 2x FALSE added: " +
                  ", ".join(f"k={k} {frac(*b['acc_np_with2x'][k])}" for k in BOUNDS))
md += ["", "## Wrong invariants accepted at k=5 or k=10", "", "| model | loop | invariant | ESBMC k=1,2,5,10,20,50 | ptr-vs-0 |", "|---|---|---|---|---|"]
for s in slip5:
    md.append(f"| {s['model']} | {s['instance']} | `{s['invariant']}` | {s['cheap']} | {s['pz']} |")
open(f"{HERE}/analysis.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))

# ---- calibration: Qwen3-1.7B on lake (llama.cpp, F16, 8/loop) vs earlier run (vLLM, 1/loop) ------------
import math  # noqa: E402


def wil(x, n, z=1.96):
    if not n:
        return (0, 0)
    p = x / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * (c - h), 100 * (c + h))


def cell(x, n):
    lo, hi = wil(x, n)
    return f"{x}/{n} ({100 * x / n:.1f}%, {lo:.1f}-{hi:.1f})" if n else "0/0"


def ztest(x1, n1, x2, n2):
    if not (n1 and n2):
        return None
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) or 1e-9
    return round((x1 / n1 - x2 / n2) / se, 2)


if "qwen3_17b_f16" in models:
    old_c = [json.loads(l) for l in open(paths.DATA / "candidates.jsonl")]
    old_c = [c for c in old_c if c["model"] == "Qwen/Qwen3-1.7B"]
    new_c = models["qwen3_17b_f16"]["cands"]
    views = {"earlier (vLLM, 1 per loop)": (old_c, models["Qwen/Qwen3-1.7B"]["rows"]),
             "lake, all 8 samples": (new_c, models["qwen3_17b_f16"]["rows"]),
             "lake, sample 0 only": ([c for c in new_c if c["sample"] == 0],
                                     [r for r in models["qwen3_17b_f16"]["rows"] if r["sample"] == 0])}
    md2 = ["", "## Calibration: Qwen3-1.7B, earlier run vs lake run", "",
           "Cells: count/denominator (percent, 95% Wilson interval). The 8 lake samples of one loop are not",
           "independent, so the sample-0 row is the fair one for a test; z = two-proportion z, sample 0 vs earlier.", "",
           "| run | valid / samples | proved / graded | wrong / graded | no answer / graded | " +
           " | ".join(f"wrong accepted k={k}" for k in (1, 2, 5, 10)) + " |", "|---|---|---|---|---|---|---|---|---|"]
    stats = {}
    for name, (cs, rs) in views.items():
        w = [r for r in rs if r["cls"] == "wrong"]
        s = {"valid": (sum(c["valid"] for c in cs), len(cs)),
             "proved": (sum(r["cls"] == "proved" for r in rs), len(rs)),
             "wrong": (len(w), len(rs)),
             "noans": (sum(r["cls"] == "no answer" for r in rs), len(rs))}
        for k in (1, 2, 5, 10):
            s[f"acc{k}"] = (sum(r["cheap"][k] == "ACCEPT" for r in w), len(w))
        stats[name] = s
        md2.append(f"| {name} | " + " | ".join(cell(*s[key]) for key in s) + " |")
    a, b = stats["lake, sample 0 only"], stats["earlier (vLLM, 1 per loop)"]
    md2.append("| z (sample 0 vs earlier) | " + " | ".join(str(ztest(*a[key], *b[key])) for key in a) + " |")
    out["calibration"] = stats
    json.dump(out, open(f"{HERE}/analysis.json", "w"), indent=1)
    open(f"{HERE}/analysis.md", "a").write("\n".join(md2) + "\n")
    print("\n".join(md2))
