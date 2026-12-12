import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import json, sys, collections
sys.path.insert(0, "src")
import build
from pycparser import c_ast
inst = json.load(open(_REPO + "/data/instances.json"))
kinds = collections.Counter(); where = collections.Counter(); bad = []
progs = {}
for i in inst:
    p = progs.get(i["file"]) or build.build_program(i["original_program"]); progs[i["file"]] = p
    class V(c_ast.NodeVisitor):
        def __init__(s): s.k=None; s.depth=0; s.d=None
        def g(s, n):
            if build._loop_has_marker(n, i["marker"]): s.k=type(n).__name__; s.d=s.depth
            s.depth+=1; s.generic_visit(n); s.depth-=1
        visit_While=visit_For=visit_DoWhile=g
    v=V(); v.visit(p.marked_ast)
    try:
        code, w = build.check_file(p, i["marker"], "1 == 1")
        where[w]+=1
    except Exception as e:
        bad.append((i["id"], repr(e)))
    kinds[(v.k, "nested" if v.d else "top", p.num_loops)] += 1
print(kinds); print(where); print(bad); print(len(progs))
