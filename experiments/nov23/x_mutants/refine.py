"""Tighter bias range. A change that only weakens a comparison that sits in positive position
(reached from the root through && and || only, no !, no ?:) gives a formula implied by the
source, so it is true wherever the source is true. Such undecided mutants cannot be wrong."""
from common import *
from pycparser import c_parser, c_ast
WEAK = {"== -> <=", "== -> >=", "< -> <=", "> -> >="}
def all_positive(src, op):
    e = c_parser.CParser().parse(f"int __f(void) {{ return ({src}); }}").ext[0].body.block_items[0].expr
    ok = True
    def walk(n, pos):
        nonlocal ok
        if isinstance(n, c_ast.BinaryOp) and n.op == op and not pos: ok = False
        for _, ch in n.children():
            walk(ch, pos and isinstance(n, c_ast.BinaryOp) and n.op in ("&&", "||"))
    walk(e, True)
    return ok
R = [json.loads(l) for l in open(HERE / "per_mutant.jsonl")]
def implied(r):
    return r["type"] == "a_operator" and r["change"] in WEAK and all_positive(r["source"], r["change"].split(" ->")[0])
out = []
for grp in ("undecided", "ESBMC no answer"):
    rs = [r for r in R if r["status"].startswith(grp)]
    out.append(f"{grp}: {len(rs)}, of which implied by the source (weakening in positive position): {sum(map(implied, rs))}")
W = [r for r in R if r["status"].startswith("wrong")]
U = [r for r in R if r["status"].startswith("undecided") and not implied(r)]
out.append(f"undecided and not implied: {len(U)}: " + "; ".join(f"{r['instance']} `{r['mutant']}`" for r in U))
for k in BOUNDS:
    x = sum(r["cheap"][str(k)] == "ACCEPT" for r in W); ux = sum(r["cheap"][str(k)] == "ACCEPT" for r in U)
    out.append(f"k={k}: {x}/{len(W)} ({100*x/len(W):.1f}%) to {x+ux}/{len(W)+len(U)} ({100*(x+ux)/(len(W)+len(U)):.1f}%)")
sc = [r for r in R if r["status"].startswith("still")]
out.append(f"still correct: {len(sc)}, of which weakening in positive position: {sum(map(implied, sc))}")
open(HERE / "refine.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
