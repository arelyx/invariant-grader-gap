"""For each loop: is it nested inside another loop, how many loops the program has, and the
text of its loop condition. Writes loop_shape.json."""
import json
import re

from pycparser import c_ast, c_parser, c_generator

import tools

LOOPS = (c_ast.For, c_ast.While, c_ast.DoWhile)
gen = c_generator.CGenerator()


class Finder(c_ast.NodeVisitor):
    def __init__(self):
        self.stack, self.found, self.nloops = [], None, 0

    def generic_visit(self, node):
        is_loop = isinstance(node, LOOPS)
        if is_loop:
            self.nloops += 1
            self.stack.append(node)
        if isinstance(node, c_ast.FuncCall) and "__trips" in gen.visit(node) and gen.visit(node.name) == "assert":
            self.found = (list(self.stack))
        for _, ch in node.children():
            self.visit(ch)
        if is_loop:
            self.stack.pop()


res = {}
for iid in tools.INST:
    q = tools.trips_query(iid, 7)
    # pycparser needs no preprocessor here; strip nothing else
    ast = c_parser.CParser().parse(q)
    f = Finder()
    f.visit(ast)
    loop = f.found[-1]
    cond = gen.visit(loop.cond) if loop.cond is not None else ""
    res[iid] = {"nested_in_loop": len(f.found) > 1, "depth": len(f.found),
                "loops_in_program": f.nloops, "cond": cond,
                "cap": (int(m.group(1)) if (m := re.search(r"_unwindbound(\d+)", tools.INST[iid]["file"])) else None)}
json.dump(res, open(f"{tools.HERE}/loop_shape.json", "w"), indent=0)
print("nested", sum(r["nested_in_loop"] for r in res.values()), "of", len(res))
print("in programs with >1 loop", sum(r["loops_in_program"] > 1 for r in res.values()))
