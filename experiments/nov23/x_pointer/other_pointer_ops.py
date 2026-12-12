"""Step 6 helper: (a) bound curve with the pointer-relational invariants set aside;
(b) scan every valid invariant for other pointer operations whose meaning depends on the
memory model: pointer subtraction, pointer cast to an integer type, pointer ==/!= a nonzero
integer constant, pointer used in arithmetic with < etc. (already counted)."""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import json, sys
from collections import Counter
sys.path.insert(0, _REPO + "/experiments/nov23/x_pointer")
import importlib.util
spec = importlib.util.spec_from_file_location("f", _REPO + "/experiments/nov23/x_pointer/find_pointer_cmp.py")
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
from pycparser import c_parser, c_ast
rows = f.rows
w = [r for r in rows if r["graded_both"] and r["full"] == "FALSE"]
wp = [r for r in w if r["ptr_rel"]]
w23 = [r for r in w if r["ptr_rel"] and r["cheap"]["10"] == "ACCEPT"]
print("wrong:", len(w), " pointer-relational wrong:", len(wp), " the 23:", len(w23))
print("| k | wrong & accepted (all) | of 2016 | without the 23 (of %d) | without all %d pointer-relational (of %d) |" % (len(w)-len(w23), len(wp), len(w)-len(wp)))
for k in f.BOUNDS:
    a = [r for r in w if r["cheap"][str(k)] == "ACCEPT"]
    a23 = [r for r in a if r not in w23]
    ap = [r for r in a if not r["ptr_rel"]]
    print(f"| {k} | {len(a)} | {100*len(a)/len(w):.1f}% | {len(a23)} ({100*len(a23)/(len(w)-len(w23)):.2f}%) | {len(ap)} ({100*len(ap)/(len(w)-len(wp)):.2f}%) |")
print("non-pointer wrong&accepted at k=20:", [(r['file'], r['invariant'][:40]) for r in w if r['cheap']['20']=='ACCEPT' and not r['ptr_rel']])
print("pointer-relational wrong NOT accepted at k=10:", [(r['file'], r['invariant'], r['cheap']['10']) for r in wp if r['cheap']['10']!='ACCEPT'])

# (b) other pointer ops
hits = Counter(); ex = {}
for r in rows:
    names, fields, ok = f.pointer_names(r["file"])
    try:
        ast = c_parser.CParser().parse(f"int __f(void) {{ return ({r['invariant']}); }}")
    except Exception:
        continue
    isp = lambda e: f.is_ptr(e, names, fields)
    found = set()
    class V(c_ast.NodeVisitor):
        def visit_BinaryOp(self, n):
            if n.op == "-" and isp(n.left) and isp(n.right): found.add("ptr - ptr")
            if n.op in ("+", "-", "*", "/", "%") and (isp(n.left) or isp(n.right)) and not (n.op=="-" and isp(n.left) and isp(n.right)): found.add("ptr arithmetic " + n.op)
            if n.op in ("==", "!=") and (isp(n.left) or isp(n.right)):
                o = n.right if isp(n.left) else n.left
                if isinstance(o, c_ast.Constant) and o.value not in ("0",): found.add("ptr ==/!= nonzero const")
            self.generic_visit(n)
        def visit_Cast(self, n):
            if not isinstance(n.to_type.type, c_ast.PtrDecl) and isp(n.expr): found.add("ptr cast to integer")
            self.generic_visit(n)
    V().visit(ast)
    for h in found:
        hits[(h, r["full"], r["cheap"]["10"])] += 1
        ex.setdefault(h, []).append((r["file"], r["invariant"][:60]))
print("\nother pointer operations over all", len(rows), "valid candidates (op, UA verdict, ESBMC k10):")
for k, v in sorted(hits.items()): print(" ", k, v)
for h, l in ex.items(): print(" example", h, l[:3])
