"""Final tables: every model, every bound, from the raw result files in this repository.

usage: python src/final_tables.py            (writes results/final/summary.md, summary.json, tables.tex)

AI-drafted (4 December 2026). It replaces no earlier script; analyze.py and the experiments/
scripts still produce their own outputs. Conventions, the same for every model:

- One row per model run. Runs with different numbers of answers per loop are never added up.
- An answer is "usable" if it parsed as a C expression (field `valid`).
- UAutomizer verdict of an answer = the first TRUE or FALSE among: the main pass (30 s easy /
  120 s hard), the double-limit rerun of its timeouts (60 s / 240 s, base models and Wonda 0.6B),
  and the 300 s retry of what was still undecided. "wrong" = FALSE, "proved" = TRUE, everything
  else is "undecided" and is never counted as right or wrong.
- Pointer comparisons with 0 or NULL (`0 < head`) are undefined C; the two tools disagree on them
  at every bound. They are removed from numerator and denominator, using the detector of
  experiments/nov23/x_pointer (copied below). Counts with them left in are in summary.json.
- ESBMC verdicts per bound come from run_cheap.py; TIMEOUT and ERROR are "no answer".
- Loop sets: all 362 loops, and the 155 loops that some run enters more than 10 times
  (experiments/nov23/x_trips/trips_final.json).
- 95% intervals resample whole programs (5,000 resamples, seed 0), because answers on the same
  program are not independent.
"""
import collections
import glob
import json
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import queries  # noqa: E402
from pycparser import c_ast, c_parser  # noqa: E402

REPO = paths.ROOT if hasattr(paths, "ROOT") else paths.DATA.parent
EXP = REPO / "experiments"
OUT = REPO / "results" / "final"
K = (1, 2, 5, 10, 20, 50)
J = lambda p: [json.loads(l) for l in open(p)]  # noqa: E731

inst = {i["id"]: i for i in json.load(open(paths.DATA / "instances.json"))}
trips = {k: v["10"] for k, v in json.load(open(EXP / "nov23/x_trips/trips_final.json")).items()}
MORE = {i for i in inst if trips[i] == "more"}


def load_opt(p):
    return J(p) if os.path.exists(p) else []


# ---------------------------------------------------------------- the model runs
# (label, answers per loop, candidate rows, {(loop, inv): [verdicts in order]}, {cid: {k: verdict}})
RUNS = []

# 11 November data: batch "single" (three Qwen3 models, 1 answer per loop, verdicts on the rows)
# and batch "w4b8" (Wonda Qwen3-4B, 8 answers per loop, verdicts in results/full_w4b8.jsonl)
old_cand = [r for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))) for r in J(p)]
old_full = {}
for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
    for r in J(p):
        old_full[(r["instance"], r["invariant"])] = r["full_correct"]
old_retry = {(r["instance"], r["invariant"]): r["retry_verdict"] for r in J(EXP / "nov23/x_undecided/retry.jsonl")}
old_cheap = collections.defaultdict(dict)
for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
    for r in J(p):
        old_cheap[r["cid"]][r["k"]] = r["verdict"]
OLD = [("Qwen/Qwen3-0.6B", "Qwen3-0.6B", 1), ("Qwen/Qwen3-1.7B", "Qwen3-1.7B (1 per loop)", 1),
       ("Qwen/Qwen3-4B-Instruct-2507", "Qwen3-4B", 1),
       ("idopinto/Wonda-Qwen3-4B-Instruct-2507-V2-gt2-e2", "Wonda Qwen3-4B", 8)]
for model, label, n in OLD:
    rows = [c for c in old_cand if c["model"] == model]
    verdicts = {}
    for c in rows:
        key = (c["instance"], c["invariant"])
        verdicts[key] = [c.get("full_correct") or old_full.get(key), old_retry.get(key)]
    RUNS.append((label, n, rows, verdicts, old_cheap, "11 Nov, insight"))

# base models of Loop-R1 (graded on lake, 23 Nov) and Wonda Qwen3-0.6B (lake, 30 Nov and 4 Dec)
base_retry = {(r["instance"], r["invariant"]): r["retry_verdict"]
              for r in load_opt(EXP / "dec04/retry_base.jsonl")}
LAKE = [("llama32_1b_f16", "Llama-3.2-1B", EXP / "nov23/x_lake/results", "23 Nov, lake"),
        ("qwen25coder15_f16", "Qwen2.5-Coder-1.5B", EXP / "nov23/x_lake/results", "23 Nov, lake"),
        ("qwen3_17b_f16", "Qwen3-1.7B (8 per loop)", EXP / "nov23/x_lake/results", "23 Nov, lake"),
        ("wonda06_f16", "Wonda Qwen3-0.6B", EXP / "nov30/x_wonda_small/results", "30 Nov + 4 Dec, lake")]
for tag, label, d, when in LAKE:
    full = collections.defaultdict(list)
    for r in load_opt(d / f"full_{tag}.jsonl"):   # a pair run twice keeps its decided verdict
        full[(r["instance"], r["invariant"])].append(r["full_correct"])
    f2 = {(r["instance"], r["invariant"]): r["full_correct_2x"] for r in load_opt(d / f"full2x_{tag}.jsonl")}
    cheap = collections.defaultdict(dict)
    for r in J(d / f"cheap_{tag}.jsonl"):
        cheap[r["cid"]][r["k"]] = r["verdict"]
    rows = J(d / f"cand_{tag}.jsonl")
    verdicts = {}
    for c in rows:
        key = (c["instance"], c["invariant"])
        main = full.get(key, [])
        decided = [v for v in main if v in ("TRUE", "FALSE")]
        verdicts[key] = [decided[0] if decided else (main[0] if main else None), f2.get(key), base_retry.get(key)]
    RUNS.append((label, 8, rows, verdicts, cheap, when))


def final(vs):
    for v in vs:
        if v in ("TRUE", "FALSE"):
            return v
    return "none" if any(vs) else "not run"


# ---------------------------------------------------------------- pointer detector
# copied from experiments/nov23/x_lake/analyze_lake.py (itself from x_pointer/find_pointer_cmp.py)
_ptr = {}


def pointer_names(file):
    if file in _ptr:
        return _ptr[file]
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
    _ptr[file] = (names, fields)
    return _ptr[file]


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


_pz = {}


def ptr_zero(inv, iid):
    key = (inv, inst[iid]["file"])
    if key in _pz:
        return _pz[key]
    names, fields = pointer_names(inst[iid]["file"])
    try:
        ast = c_parser.CParser().parse(f"int __f(void) {{ return ({inv}); }}")
    except Exception:
        _pz[key] = False
        return False
    hits = []

    class V(c_ast.NodeVisitor):
        def visit_BinaryOp(self, n):
            if n.op in ("<", ">", "<=", ">="):
                lp, rp = is_ptr(n.left, names, fields), is_ptr(n.right, names, fields)
                if lp or rp:
                    def kind(x, p):
                        if p:
                            return "ptr"
                        if isinstance(x, c_ast.Constant) and x.value in ("0", "0U", "0u"):
                            return "zero"
                        if isinstance(x, c_ast.ID) and x.name == "NULL":
                            return "NULL"
                        return "other"
                    hits.append((kind(n.left, lp), kind(n.right, rp)))
            self.generic_visit(n)
    V().visit(ast)
    _pz[key] = any(set(h) & {"zero", "NULL"} and "ptr" in h for h in hits)
    return _pz[key]


# ---------------------------------------------------------------- counting
def nonlinear(inv):
    """product of two non-constant terms, % or / (same test as experiments/nov30/esbmc_timeouts_analyze.py)"""
    return bool(re.search(r"[A-Za-z_\)]\s*\*\s*[A-Za-z_\(]", inv)) or "%" in inv or "/" in inv


def program(iid):
    return inst[iid]["file"]


def cluster_ci(rows_num, rows_den, n=5000, seed=0):
    """95% interval of sum(num)/sum(den) when whole programs are resampled with replacement."""
    progs = sorted({program(r["instance"]) for r in rows_den})
    if not progs:
        return None
    num, den = collections.Counter(), collections.Counter()
    for r in rows_num:
        num[program(r["instance"])] += 1
    for r in rows_den:
        den[program(r["instance"])] += 1
    rng = random.Random(seed)
    rates = []
    for _ in range(n):
        s = [rng.choice(progs) for _ in progs]
        d = sum(den[p] for p in s)
        rates.append(sum(num[p] for p in s) / d if d else 0.0)
    rates.sort()
    return rates[int(0.025 * n)], rates[int(0.975 * n) - 1]


summary = {"runs": []}
for label, per_loop, rows, verdicts, cheap, when in RUNS:
    usable = [c for c in rows if c["valid"]]
    for c in usable:
        c["_v"] = final(verdicts[(c["instance"], c["invariant"])])
        c["_ptr"] = ptr_zero(c["invariant"], c["instance"])
        c["_ch"] = cheap.get(c["cid"], {})
    run = {"model": label, "graded": when, "answers per loop": per_loop, "loops": 362,
           "answers": len(rows), "usable": len(usable),
           "pointer comparisons set aside": sum(c["_ptr"] for c in usable)}
    kept = [c for c in usable if not c["_ptr"]]
    for name, sel in (("all", lambda c: True), ("more", lambda c: c["instance"] in MORE)):
        rs = [c for c in kept if sel(c)]
        wrong = [c for c in rs if c["_v"] == "FALSE"]
        proved = [c for c in rs if c["_v"] == "TRUE"]
        block = {"usable": len(rs), "proved": len(proved), "wrong": len(wrong),
                 "undecided": sum(c["_v"] == "none" for c in rs),
                 "not run": sum(c["_v"] == "not run" for c in rs),
                 "esbmc missing at some bound": sum(any(k not in c["_ch"] for k in K) for c in rs),
                 "wrong accepted": {k: sum(c["_ch"].get(k) == "ACCEPT" for c in wrong) for k in K},
                 "proved rejected": {k: sum(c["_ch"].get(k) == "REJECT" for c in proved) for k in K},
                 "proved no answer": {k: sum(c["_ch"].get(k) in ("TIMEOUT", "ERROR") for c in proved) for k in K}}
        for lab, test in (("nonlinear", nonlinear), ("linear", lambda x: not nonlinear(x))):
            pr = [c for c in proved if test(c["invariant"])]
            block[f"proved {lab}"] = len(pr)
            block[f"proved {lab}, no answer at 10"] = sum(c["_ch"].get(10) in ("TIMEOUT", "ERROR") for c in pr)
        acc10 = [c for c in wrong if c["_ch"].get(10) == "ACCEPT"]
        block["wrong accepted at 10, interval"] = cluster_ci(acc10, wrong)
        block["programs holding wrong accepted at 10"] = len({program(c["instance"]) for c in acc10})
        block["programs with a wrong answer"] = len({program(c["instance"]) for c in wrong})
        block["wrong accepted at 10, list"] = sorted(collections.Counter(
            (c["instance"], c["invariant"]) for c in acc10).items())
        run[name] = block
    # pointer cases left in, all loops, for comparison with earlier notes
    wrong_all = [c for c in usable if c["_v"] == "FALSE"]
    run["with pointer cases: wrong, accepted at 10"] = (
        len(wrong_all), sum(c["_ch"].get(10) == "ACCEPT" for c in wrong_all))
    # pick one of the answers per loop (8-answer runs only)
    if per_loop == 8:
        by = collections.defaultdict(list)
        for c in usable:
            by[c["instance"]].append(c)
        for i in by:
            by[i].sort(key=lambda c: c["sample"])
        pick = {"loops with a usable answer": len(by),
                "first answer proved": sum(by[i][0]["_v"] == "TRUE" for i in by),
                "some answer proved": sum(any(c["_v"] == "TRUE" for c in by[i]) for i in by)}
        for k in (1, 2, 10, 50):
            ch = [next((c for c in by[i] if c["_ch"].get(k) == "ACCEPT"), None) for i in by]
            pick[f"first accepted at {k}"] = {
                "proved": sum(1 for c in ch if c and c["_v"] == "TRUE"),
                "wrong": sum(1 for c in ch if c and c["_v"] == "FALSE"),
                "wrong, pointer comparison": sum(1 for c in ch if c and c["_v"] == "FALSE" and c["_ptr"]),
                "undecided": sum(1 for c in ch if c and c["_v"] not in ("TRUE", "FALSE")),
                "none accepted": sum(c is None for c in ch)}
        run["pick"] = pick
    summary["runs"].append(run)


# ---------------------------------------------------------------- output
def pct(a, b):
    return f"{a} of {b} ({100 * a / b:.1f}%)" if b else f"{a} of 0"


def ci(t):
    return f"{100 * t[0]:.2f}% to {100 * t[1]:.2f}%" if t else "-"


OUT.mkdir(parents=True, exist_ok=True)
L = ["# Final tables (all models)", "",
     "Generated by `src/final_tables.py`; read its docstring for the conventions. AI-drafted working output,",
     "not report text. Wrong = UAutomizer FALSE. Pointer comparisons with 0 or NULL are set aside.", ""]
L += ["## How each row's answers are counted", "",
      "| model | graded | answers per loop x loops = answers | usable | pointer comparisons set aside |",
      "|---|---|---|---|---|"]
for r in summary["runs"]:
    L.append(f"| {r['model']} | {r['graded']} | {r['answers per loop']} x {r['loops']} = {r['answers per loop'] * r['loops']} "
             f"(file has {r['answers']}) | {r['usable']} | {r['pointer comparisons set aside']} |")
for name, title in (("all", "all 362 loops"), ("more", "the 155 loops that can make more than 10 trips")):
    L += ["", f"## Wrong invariants the bounded check accepts, {title}", "",
          "| model | usable | proved | wrong | undecided | k=1 | k=2 | k=5 | k=10 | k=20 | k=50 | 95% interval at k=10 | programs |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in summary["runs"]:
        b = r[name]
        acc = " | ".join(pct(b["wrong accepted"][k], b["wrong"]) for k in K)
        und = b["undecided"] + b["not run"]
        L.append(f"| {r['model']} | {b['usable']} | {b['proved']} | {b['wrong']} | {und} | {acc} | "
                 f"{ci(b['wrong accepted at 10, interval'])} | {b['programs holding wrong accepted at 10']} of "
                 f"{b['programs with a wrong answer']} |")
L += ["", "## Proved invariants the bounded check rejects or does not answer, all loops", "",
      "| model | proved | rejected at k=1 | k=10 | k=50 | no answer at k=10 | no answer at k=50 |", "|---|---|---|---|---|---|---|"]
for r in summary["runs"]:
    b = r["all"]
    L.append(f"| {r['model']} | {b['proved']} | {pct(b['proved rejected'][1], b['proved'])} | "
             f"{pct(b['proved rejected'][10], b['proved'])} | {pct(b['proved rejected'][50], b['proved'])} | "
             f"{pct(b['proved no answer'][10], b['proved'])} | {pct(b['proved no answer'][50], b['proved'])} |")
L += ["", "## Proved invariants with no answer at k=10, by shape (product of variables, % or / against the rest), all loops", "",
      "| model | with product, % or / | without |", "|---|---|---|"]
for r in summary["runs"]:
    b = r["all"]
    L.append(f"| {r['model']} | {pct(b['proved nonlinear, no answer at 10'], b['proved nonlinear'])} | "
             f"{pct(b['proved linear, no answer at 10'], b['proved linear'])} |")
L += ["", "## Picking one of 8 answers per loop (pointer cases not set aside)", "",
      "| model | loops with an answer | first answer proved | first accepted at k=10: proved / wrong / undecided / none accepted | some answer proved |",
      "|---|---|---|---|---|"]
for r in summary["runs"]:
    if "pick" in r:
        p, q = r["pick"], r["pick"]["first accepted at 10"]
        L.append(f"| {r['model']} | {p['loops with a usable answer']} | {p['first answer proved']} | "
                 f"{q['proved']} / {q['wrong']} ({q['wrong, pointer comparison']} pointer) / {q['undecided']} / {q['none accepted']} | "
                 f"{p['some answer proved']} |")
L += ["", "## Coverage", "", "| model | UAutomizer not run | ESBMC missing at some bound |", "|---|---|---|"]
for r in summary["runs"]:
    L.append(f"| {r['model']} | {r['all']['not run']} | {r['all']['esbmc missing at some bound']} |")
L += ["", "## Wrong invariants accepted at k=10, all loops (each distinct pair, with its number of answers)", ""]
for r in summary["runs"]:
    lst = r["all"]["wrong accepted at 10, list"]
    if lst:
        L.append(f"- {r['model']}:")
        L += [f"    - x{n} `{i}`: `{inv}`" for (i, inv), n in lst]
open(OUT / "summary.md", "w").write("\n".join(L) + "\n")


def tex_pct(a, b):
    return f"{a}/{b} ({100 * a / b:.1f}\\%)" if b else "--"


T = ["% generated by src/final_tables.py; wrong invariants accepted by the bounded check",
     "\\begin{tabular}{lrrrrrr}", "\\toprule",
     "model & wrong & $k=1$ & $k=2$ & $k=5$ & $k=10$ & $k=50$ \\\\", "\\midrule"]
for r in summary["runs"]:
    b = r["all"]
    T.append(f"{r['model']} & {b['wrong']} & " + " & ".join(tex_pct(b['wrong accepted'][k], b['wrong']) for k in (1, 2, 5, 10, 50)) + " \\\\")
T += ["\\bottomrule", "\\end{tabular}"]
open(OUT / "tables.tex", "w").write("\n".join(T) + "\n")
for r in summary["runs"]:
    for name in ("all", "more"):
        r[name]["wrong accepted at 10, list"] = [[i, inv, n] for (i, inv), n in r[name]["wrong accepted at 10, list"]]
json.dump(summary, open(OUT / "summary.json", "w"), indent=1)
print(open(OUT / "summary.md").read())
