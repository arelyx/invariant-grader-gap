"""Step 1: join candidates with UAutomizer and ESBMC verdicts (same logic as src/analyze.py),
find invariants with a relational comparison (<, >, <=, >=) where one side is a pointer.

Pointer detection: parse the original program with pycparser (via Wonda's preprocessing in
queries.build_program is not needed; we parse the correctness query text), collect every
declared identifier and struct field whose declared type is a pointer, then parse the
invariant and look at both operands of each relational BinaryOp. An operand counts as a
pointer if it is an ID declared as pointer, a StructRef whose field is a pointer field,
a cast to a pointer type, or an expression with a pointer at top level of +/- arithmetic.
Writes pointer_cmp_all.jsonl and the23.jsonl.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import glob, json, sys, re
from collections import Counter, defaultdict
sys.path.insert(0, _REPO + "/src")
import paths
from pycparser import c_parser, c_ast

OUT = _REPO + "/experiments/nov23/x_pointer/"
BOUNDS = [1, 2, 5, 10, 20, 50]

cands = []
for p in sorted(glob.glob(str(paths.DATA / "candidates*.jsonl"))):
    cands += [json.loads(l) for l in open(p)]
full = {}
for p in sorted(glob.glob(str(paths.RESULTS / "full_*.jsonl"))):
    for l in open(p):
        r = json.loads(l)
        full[(r["instance"], r["invariant"])] = r
cheap = defaultdict(dict)
for p in sorted(glob.glob(str(paths.RESULTS / "cheap_*.jsonl"))):
    for l in open(p):
        r = json.loads(l)
        cheap[r["cid"]][r["k"]] = r["verdict"]
inst = {d["id"]: d for d in json.load(open(paths.DATA / "instances.json"))}


def strip_pp(code):
    # pycparser cannot handle preprocessor lines / some builtins; drop them
    lines = []
    for ln in code.splitlines():
        if ln.lstrip().startswith("#"):
            continue
        lines.append(ln)
    return "\n".join(lines)


ptr_cache = {}


def pointer_names(file):
    """Return (pointer identifiers, pointer struct fields) declared in the program."""
    if file in ptr_cache:
        return ptr_cache[file]
    d = next(v for v in inst.values() if v["file"] == file)
    code = d["original_program"]
    names, fields = set(), set()
    try:
        import queries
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
        typedef_ptrs = set()
        V().visit(ast)
        # second pass: variables declared with a pointer typedef
        class V2(c_ast.NodeVisitor):
            def visit_Decl(self, n):
                t = n.type
                if isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.IdentifierType):
                    if any(x in typedef_ptrs for x in t.type.names):
                        names.add(n.name)
                self.generic_visit(n)
        V2().visit(ast)
        ok = True
    except Exception as e:
        ok = f"parse error: {e}"
    ptr_cache[file] = (names, fields, ok)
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


def rel_ptr_cmps(inv, names, fields):
    try:
        ast = c_parser.CParser().parse(f"int __f(void) {{ return ({inv}); }}")
    except Exception:
        return None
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
                    hits.append({"op": n.op, "left": kind(n.left, l), "right": kind(n.right, r)})
            self.generic_visit(n)
    V().visit(ast)
    return hits


rows, parse_err = [], set()
for c in cands:
    if not c["valid"]:
        continue
    fc = c.get("full_correct") or full.get((c["instance"], c["invariant"]), {}).get("full_correct")
    ch = cheap.get(c["cid"], {})
    d = inst[c["instance"]]
    names, fields, ok = pointer_names(d["file"])
    if ok is not True:
        parse_err.add(d["file"])
    hits = rel_ptr_cmps(c["invariant"], names, fields)
    rows.append({"cid": c["cid"], "instance": c["instance"], "file": d["file"],
                 "marker": d["marker"], "invariant": c["invariant"], "full": fc,
                 "cheap": {str(k): ch.get(k) for k in BOUNDS}, "ptr_rel": hits or [],
                 "graded_both": fc is not None and len(ch) == len(BOUNDS)})

print("valid candidates:", len(rows), " graded by both:", sum(r["graded_both"] for r in rows))
print("program files that pycparser could not parse:", len(parse_err), sorted(parse_err))

pr = [r for r in rows if r["ptr_rel"]]
with open(OUT + "pointer_cmp_all.jsonl", "w") as f:
    for r in pr:
        f.write(json.dumps(r) + "\n")
print("\nvalid candidates with a relational comparison on a pointer:", len(pr))
print("  distinct programs:", len({r['file'] for r in pr}))
print("  operand kinds:", Counter(tuple(sorted((h['left'], h['right']))) for r in pr for h in r["ptr_rel"]))
print("  UAutomizer verdict:", Counter(r["full"] for r in pr))
for k in BOUNDS:
    print(f"  ESBMC k={k}:", Counter(r["cheap"][str(k)] for r in pr))
print("  joint (UA, ESBMC k=10):", Counter((r["full"], r["cheap"]["10"]) for r in pr))

# the 27 and the 23
gb = [r for r in rows if r["graded_both"]]
w = [r for r in gb if r["full"] == "FALSE"]
print("\ngraded-by-both wrong (UA FALSE):", len(w))
w10 = [r for r in w if r["cheap"]["10"] == "ACCEPT"]
print("wrong and ESBMC ACCEPT at k=10:", len(w10))
t23 = [r for r in w10 if r["ptr_rel"]]
print("  of these, with pointer relational comparison:", len(t23))
with open(OUT + "the23.jsonl", "w") as f:
    for r in t23:
        f.write(json.dumps(r) + "\n")
for r in t23:
    print(f"  {r['file']} {r['marker']} | {r['invariant']} | k:", " ".join(f"{k}={r['cheap'][str(k)][0]}" for k in BOUNDS))
print("  the other ones:")
for r in w10:
    if not r["ptr_rel"]:
        print(f"  {r['file']} {r['marker']} | {r['invariant']}")
# among all 2016 wrong: how many have a pointer relational comparison, and ESBMC accept per bound
wp = [r for r in w if r["ptr_rel"]]
print("\nwrong (UA FALSE, graded by both) with pointer relational comparison:", len(wp))
for k in BOUNDS:
    print(f"  ESBMC k={k}:", Counter(r["cheap"][str(k)] for r in wp))
# wrong-and-accepted at each bound, with and without pointer comparisons
for k in BOUNDS:
    a = [r for r in w if r["cheap"][str(k)] == "ACCEPT"]
    print(f"  k={k}: wrong&accepted {len(a)}, of which pointer-relational {sum(bool(r['ptr_rel']) for r in a)}")
