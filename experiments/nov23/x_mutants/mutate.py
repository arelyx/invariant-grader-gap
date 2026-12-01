"""Step 1-2: source invariants and mutants.
Writes sources.jsonl, mutants_all.jsonl (every candidate mutation), mutants.jsonl (chosen,
<=4 per source), candidates_mutants.jsonl (repo candidate format, only those not already
in the repo), reused.jsonl (mutants textually equal to a repo candidate for the same loop)."""
import copy, random, re
from collections import Counter, defaultdict
from common import *
import queries
from pycparser import c_parser, c_ast, c_generator

cands, full, cheap, inst = load_repo()
GEN = c_generator.CGenerator()

def parse(inv):
    ast = c_parser.CParser().parse(f"int __f(void) {{ return ({inv}); }}")
    return ast.ext[0].body.block_items[0].expr

def gen(e):
    return GEN.visit(e)

def norm(inv):
    try: return gen(parse(inv))
    except Exception: return None

# ---- pointer names per program (same method as x_pointer/find_pointer_cmp.py) ----
ptr_cache = {}
def pointer_names(iid):
    f = inst[iid]["file"]
    if f in ptr_cache: return ptr_cache[f]
    names, fields, tdp = set(), set(), set()
    ast = queries.build_program(inst[iid]["original_program"]).ast
    class V(c_ast.NodeVisitor):
        def visit_Decl(self, n):
            t = n.type
            while isinstance(t, c_ast.ArrayDecl): t = t.type
            if isinstance(t, c_ast.PtrDecl) and n.name: names.add(n.name)
            self.generic_visit(n)
        def visit_Struct(self, n):
            for d in n.decls or []:
                if isinstance(d.type, c_ast.PtrDecl): fields.add(d.name)
            self.generic_visit(n)
        def visit_Typedef(self, n):
            if isinstance(n.type, c_ast.PtrDecl): tdp.add(n.name)
            self.generic_visit(n)
    V().visit(ast)
    class V2(c_ast.NodeVisitor):
        def visit_Decl(self, n):
            t = n.type
            if isinstance(t, c_ast.TypeDecl) and isinstance(t.type, c_ast.IdentifierType):
                if any(x in tdp for x in t.type.names): names.add(n.name)
            self.generic_visit(n)
    V2().visit(ast)
    ptr_cache[f] = (names, fields)
    return ptr_cache[f]

def is_ptr(e, names, fields):
    if isinstance(e, c_ast.ID): return e.name in names
    if isinstance(e, c_ast.StructRef): return e.field.name in fields
    if isinstance(e, c_ast.Cast): return isinstance(e.to_type.type, c_ast.PtrDecl)
    if isinstance(e, c_ast.UnaryOp) and e.op == "&": return True
    if isinstance(e, c_ast.BinaryOp) and e.op in "+-":
        return is_ptr(e.left, names, fields) or (e.op == "+" and is_ptr(e.right, names, fields))
    return False

def has_ptr_rel(expr, iid):
    names, fields = pointer_names(iid)
    hit = []
    class V(c_ast.NodeVisitor):
        def visit_BinaryOp(self, n):
            if n.op in ("<", ">", "<=", ">=") and (is_ptr(n.left, names, fields) or is_ptr(n.right, names, fields)):
                hit.append(n.op)
            self.generic_visit(n)
    V().visit(expr)
    return bool(hit)

# ---- mutation sites ----
OPS = {"<": ["<="], "<=": ["<"], ">": [">="], ">=": [">"], "==": ["<=", ">="], "!=": ["<"]}

def nodes(e):
    """All nodes in a fixed pre-order, with their parent and the child slot name."""
    out = []
    def walk(n, parent, slot):
        out.append((n, parent, slot))
        for name, ch in n.children():
            walk(ch, n, name)
    walk(e, None, None)
    return out

def child_set(parent, slot, new):
    # slot names look like 'left', 'right', 'expr', 'exprs[0]', 'args', 'subscript', 'name'...
    m = re.match(r"(\w+)\[(\d+)\]$", slot)
    if m: getattr(parent, m.group(1))[int(m.group(2))] = new
    else: setattr(parent, slot, new)

def int_value(v):
    s = v.rstrip("uUlL"); suf = v[len(s):]
    if re.fullmatch(r"0[xX][0-9a-fA-F]+", s): return int(s, 16), suf
    if re.fullmatch(r"0[0-7]+", s): return int(s, 8), suf
    if re.fullmatch(r"[0-9]+", s): return int(s), suf
    return None, None

def variables(e):
    """Identifier names used as variables (not function names, not struct field names)."""
    skip = set()
    for n, p, slot in nodes(e):
        if isinstance(p, c_ast.FuncCall) and slot == "name": skip.add(id(n))
        if isinstance(p, c_ast.StructRef) and slot == "field": skip.add(id(n))
    vs = []
    for n, p, slot in nodes(e):
        if isinstance(n, c_ast.ID) and id(n) not in skip and n.name not in ("NULL",):
            vs.append(n)
    return vs

def mutations(expr):
    """Yield (type, description, mutated_text) for every single change."""
    base = nodes(expr)
    out = []
    def apply(i, fn):
        e2 = copy.deepcopy(expr)
        n2 = nodes(e2)
        r = fn(*n2[i])
        if r is not None:       # replacement for the root
            e2 = r
        return gen(e2)
    for i, (n, p, slot) in enumerate(base):
        if isinstance(n, c_ast.BinaryOp) and n.op in OPS:
            for new in OPS[n.op]:
                def f(n_, p_, s_, new=new): n_.op = new
                out.append(("a_operator", f"{n.op} -> {new}", apply(i, f)))
        if isinstance(n, c_ast.Constant) and n.type in ("int", "unsigned int", "long int", "unsigned long int", "long long int", "unsigned long long int"):
            val, suf = int_value(n.value)
            if val is not None:
                for d in (+1, -1):
                    nv = val + d
                    txt = (str(nv) + suf) if nv >= 0 else f"(-{-nv}{suf})"
                    def f(n_, p_, s_, txt=txt): n_.value = txt
                    out.append(("b_constant", f"{n.value} -> {txt}", apply(i, f)))
        if isinstance(n, c_ast.BinaryOp) and n.op == "||":
            for keep in ("left", "right"):
                def f(n_, p_, s_, keep=keep):
                    sub = getattr(n_, keep)
                    if p_ is None: return sub
                    child_set(p_, s_, sub)
                out.append(("c_drop_disjunct", f"keep {keep} of ||", apply(i, f)))
    vs = variables(expr)
    names = sorted({v.name for v in vs})
    if len(names) >= 2:
        vid = {id(v) for v in vs}
        for i, (n, p, slot) in enumerate(base):
            if id(n) in vid:
                for other in names:
                    if other != n.name:
                        def f(n_, p_, s_, other=other): n_.name = other
                        out.append(("d_variable", f"{n.name} -> {other}", apply(i, f)))
    return out

# ---- sources ----
excluded = {tuple(x) for x in json.load(open(HERE / "excluded_esbmc_reject.json"))}
proved = {}
for c in cands:
    if c["valid"] and full_of(c, full) == "TRUE":
        proved.setdefault((c["instance"], c["invariant"]), c)
repo_text = defaultdict(dict)   # instance -> normalized text -> list of repo candidates
for c in cands:
    if c["valid"]:
        nt = norm(c["invariant"])
        if nt is not None: repo_text[c["instance"]].setdefault(nt, []).append(c)

stats = Counter()
sources = []
for key in sorted(proved):
    iid, inv = key
    if key in excluded: stats["excluded: ESBMC rejects source"] += 1; continue
    try: e = parse(inv)
    except Exception: stats["excluded: source does not parse"] += 1; continue
    if has_ptr_rel(e, iid): stats["excluded: pointer relational comparison"] += 1; continue
    sources.append({"sid": len(sources), "instance": iid, "invariant": inv, "norm": gen(e),
                    "split": inst[iid]["split"]})
stats["sources kept"] = len(sources)

rng = random.Random(0)
all_rows, chosen = [], []
for s in sources:
    e = parse(s["invariant"])
    seen = {s["norm"]}
    by_type = defaultdict(list)
    for t, desc, txt in mutations(e):
        row = {"sid": s["sid"], "type": t, "change": desc, "mutant": txt}
        try:
            me = parse(txt)
        except Exception:
            row["status"] = "mutant does not parse"; all_rows.append(row); stats["candidate mutations: do not parse"] += 1; continue
        if txt in seen:
            row["status"] = "duplicate or same as source"; all_rows.append(row); stats["candidate mutations: duplicate/same as source"] += 1; continue
        seen.add(txt)
        if has_ptr_rel(me, s["instance"]):
            row["status"] = "introduces pointer relational comparison"; all_rows.append(row); stats["candidate mutations: introduce pointer relational comparison"] += 1; continue
        row["status"] = "candidate"; all_rows.append(row); by_type[t].append(row)
        stats["candidate mutations: usable"] += 1
    if not by_type: stats["sources with no usable mutation"] += 1
    types = sorted(by_type); rng.shuffle(types)
    for t in types: rng.shuffle(by_type[t])
    pick = []
    while len(pick) < 4 and any(by_type[t] for t in types):
        for t in types:
            if by_type[t] and len(pick) < 4: pick.append(by_type[t].pop())
    for r in pick:
        r["status"] = "chosen"
        chosen.append({**r, "instance": s["instance"], "source": s["invariant"], "split": s["split"]})

# same loop + same text from two different sources: keep one
uniq = {}
for m in chosen:
    k = (m["instance"], m["mutant"])
    if k in uniq: m["dup_of"] = uniq[k]["mid"] if "mid" in uniq[k] else None; stats["chosen mutants equal to another chosen mutant of the same loop"] += 1
    m["mid"] = len(uniq) if k not in uniq else uniq[k]["mid"]
    uniq.setdefault(k, m)
mutants = list(uniq.values())
for i, m in enumerate(mutants): m["mid"] = i
reused, newc = [], []
for m in mutants:
    hit = repo_text[m["instance"]].get(m["mutant"])
    if hit:
        m["reused_from"] = [h["cid"] for h in hit]; reused.append(m)
    else:
        newc.append({"cid": f"mut:{m['mid']}", "batch": "mutants", "model": "mutant", "instance": m["instance"],
                     "sample": 0, "split": m["split"], "valid": True, "invariant": m["mutant"]})
    m["cid"] = f"mut:{m['mid']}"
stats["chosen mutants (distinct per loop)"] = len(mutants)
stats["reused: equal to a repo candidate for the same loop"] = len(reused)
stats["new mutants to check"] = len(newc)
with open(HERE/"sources.jsonl","w") as f:
    for s in sources: f.write(json.dumps(s)+"\n")
with open(HERE/"mutants_all.jsonl","w") as f:
    for r in all_rows: f.write(json.dumps(r)+"\n")
with open(HERE/"mutants.jsonl","w") as f:
    for m in mutants: f.write(json.dumps(m)+"\n")
with open(HERE/"candidates_mutants.jsonl","w") as f:
    for c in newc: f.write(json.dumps(c)+"\n")
for k, v in stats.items(): print(f"{k}: {v}")
print("chosen by type", Counter(m["type"] for m in mutants))
print("reused by type", Counter(m["type"] for m in reused))
print("all usable by type", Counter(r["type"] for r in all_rows if r["status"] in ("candidate","chosen")))
