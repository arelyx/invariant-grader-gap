"""Build the C file that checks "EXPR is a ranking function for the loop at MARKER".

Starts from the same Wonda AstProgram the invariant study uses (src/queries.py), so the program
text, the PATCH (assert -> reach_error) and the removal of the original target assertion are
identical. Differences from the invariant correctness query:

  * the marker statement at the top of the loop body becomes
        { long long __r = (EXPR);
          assert(__r >= 0 && (!__r_seen || __r < __r_prev));
          __r_prev = __r; __r_seen = 1; }
  * the statement `__r_seen = 0;` is put directly before the loop statement, so it runs every
    time control reaches the loop afresh (matters for nested loops, loops in functions that are
    called more than once, and loops reached by goto through a label);
  * globals `long long __r_prev; int __r_seen = 0;` are placed right after the PATCH.

Soundness argument: if the assertion can never fail, then along any single entry of the loop the
values of EXPR at the start of successive trips form a strictly decreasing sequence of
non-negative integers, which is finite, so that entry of the loop ends.
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import copy
import sys

sys.path.insert(0, _REPO + "/src")
import paths  # noqa: F401,E402
import queries  # noqa: E402
from pycparser import c_ast, c_generator, c_parser  # noqa: E402
from wonda.core.ast_program import PATCH  # noqa: E402

PH = "__RANK_EXPR_PLACEHOLDER__"
GLOBALS = "long long __r_prev;\nint __r_seen = 0;\n"
LOOPS = (c_ast.While, c_ast.For, c_ast.DoWhile)

_parser = c_parser.CParser()


def _block():
    src = ("void __f(void) { { long long __r = %s; "
           "assert(__r >= 0 && (!__r_seen || __r < __r_prev)); "
           "__r_prev = __r; __r_seen = 1; } __r_seen = 0; }" % PH)
    # a fresh parser per call: pycparser parsers are not safe to share between threads
    body = c_parser.CParser().parse(src).ext[0].body.block_items
    return body[0], body[1]          # (check block, reset statement)


def _is_marker(stmt, marker):
    if isinstance(stmt, c_ast.Label):
        stmt = stmt.stmt
    return (isinstance(stmt, c_ast.FuncCall) and isinstance(stmt.name, c_ast.ID)
            and stmt.name.name == marker)


def _find_loop(ast, marker):
    """Return (loop, parent, list-or-attr, ancestors_are_loops)."""
    found = []

    def walk(node, parent, slot, depth_loops):
        if isinstance(node, LOOPS):
            body = node.stmt
            if isinstance(body, c_ast.Compound) and body.block_items and \
                    _is_marker(body.block_items[0], marker):
                found.append((node, parent, slot, depth_loops))
        for attr in node.__slots__:
            if attr in ("coord", "__weakref__"):
                continue
            v = getattr(node, attr, None)
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, c_ast.Node):
                        walk(x, node, attr, depth_loops + isinstance(node, LOOPS))
            elif isinstance(v, c_ast.Node):
                walk(v, node, attr, depth_loops + isinstance(node, LOOPS))

    walk(ast, None, None, 0)
    if len(found) != 1:
        raise ValueError(f"expected one loop with {marker}, found {len(found)}")
    return found[0]


def loop_info(prog, marker):
    """nested: the loop lies inside another loop of the same function."""
    loop, parent, slot, depth = _find_loop(prog.marked_ast, marker)
    return {"nested": depth > 0, "kind": type(loop).__name__}


def ranking_query(prog, marker, expr):
    ast = copy.deepcopy(prog.marked_ast)
    loop, parent, slot, _ = _find_loop(ast, marker)
    check, reset = _block()
    loop.stmt.block_items[0] = check if not isinstance(loop.stmt.block_items[0], c_ast.Label) \
        else c_ast.Label(loop.stmt.block_items[0].name, check)
    v = getattr(parent, slot)
    if isinstance(v, list):
        idx = next(j for j, x in enumerate(v) if x is loop)
        v.insert(idx, reset)
    else:
        setattr(parent, slot, c_ast.Compound(block_items=[reset, loop]))
    prog._remove_unresolved_markers(ast)
    code = c_generator.CGenerator().visit(ast).strip()
    assert code.count(PH) == 1
    code = code.replace(PH, f"({expr})")
    return PATCH + GLOBALS + code


if __name__ == "__main__":
    import json
    inst = json.load(open(paths.DATA / "instances.json"))
    by = {i["id"]: i for i in inst}
    i = by[sys.argv[1]]
    p = queries.build_program(i["original_program"])
    print(ranking_query(p, i["marker"], sys.argv[2]))
