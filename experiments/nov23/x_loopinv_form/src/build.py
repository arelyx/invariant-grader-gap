"""Build check files with the candidate given to ESBMC as __ESBMC_loop_invariant(cand);
placed immediately before the loop statement whose body holds the INVARIANT_MARKER_n.

Everything else matches the repo's correctness query (src/queries.py -> Wonda AstProgram
.get_program_with_assertion): same preprocessing, same PATCH (assert/assume definitions),
other loop markers removed (EmptyStatement). Differences, on purpose:
  - the program's target assertion is KEPT (assert(target) at its original place);
    the repo's correctness query drops it.
  - no assert(candidate) in the loop body.
The marker call of the chosen loop is also removed.

mode="marker": invariant marker before the loop, target kept.
mode="none":   no candidate at all, target kept (baseline: the program's own assertion only).
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../../.."))
import copy
import sys

sys.path.insert(0, _REPO + "/src")
import paths  # noqa: F401,E402
from pycparser import c_ast  # noqa: E402
from wonda.core.ast_program import (AstProgram, PATCH, TARGET_ASSERT_MARKER,  # noqa: E402
                                    INVARIANT_MARKER_PREFIX)

PLACE = "__LOOPINV_PLACEHOLDER__"
TPLACE = "__TARGET_PLACEHOLDER__"
LOOPS = (c_ast.While, c_ast.For, c_ast.DoWhile)


class Unhandled(Exception):
    pass


def build_program(text):
    p = AstProgram().from_code(text)
    p.process(print_ast=False)
    return p


def _is_marker(stmt, name=None):
    return (isinstance(stmt, c_ast.FuncCall) and isinstance(stmt.name, c_ast.ID)
            and (stmt.name.name == name if name else
                 stmt.name.name.startswith(INVARIANT_MARKER_PREFIX)))


def _loop_has_marker(node, marker):
    return (isinstance(node, LOOPS) and isinstance(node.stmt, c_ast.Compound)
            and node.stmt.block_items and _is_marker(node.stmt.block_items[0], marker))


def _insert_before_loop(ast, marker):
    """Find the loop whose body starts with `marker`; insert the invariant call right before it.
    Returns a description of the parent kind. Raises Unhandled if the parent is not a block."""
    found = []
    seen = set()

    def call():
        return c_ast.FuncCall(name=c_ast.ID("__ESBMC_loop_invariant"),
                              args=c_ast.ExprList(exprs=[c_ast.ID(PLACE)]))

    class V(c_ast.NodeVisitor):
        def visit_Compound(self, node):
            items = node.block_items or []
            new = []
            for it in items:
                if _loop_has_marker(it, marker) and id(it) not in seen:
                    seen.add(id(it))
                    new += [call(), it]
                    found.append("block")
                elif (isinstance(it, c_ast.Label) and _loop_has_marker(it.stmt, marker)
                      and id(it.stmt) not in seen):
                    seen.add(id(it.stmt))
                    # `L: while(...)`: keep the label on the invariant so a goto L still
                    # passes through it
                    it.stmt = c_ast.Compound(block_items=[call(), it.stmt])
                    new.append(it)
                    found.append("label")
                else:
                    new.append(it)
            node.block_items = new
            self.generic_visit(node)

        def visit_If(self, node):
            for attr in ("iftrue", "iffalse"):
                s = getattr(node, attr)
                if _loop_has_marker(s, marker) and id(s) not in seen:
                    seen.add(id(s))
                    setattr(node, attr, c_ast.Compound(block_items=[call(), s]))
                    found.append("if-branch")
            self.generic_visit(node)

    V().visit(ast)
    if len(found) != 1:
        raise Unhandled(f"loop for {marker} found {len(found)} times")
    return found[0]


def _clean_markers(ast):
    class C(c_ast.NodeVisitor):
        def visit_Compound(self, node):
            if node.block_items:
                node.block_items = [c_ast.EmptyStatement() if _is_marker(it) else it
                                    for it in node.block_items]
            self.generic_visit(node)
    C().visit(ast)


def check_file(prog, marker, invariant, mode="marker"):
    ast = copy.deepcopy(prog.marked_ast)
    where = None
    if mode == "marker":
        where = _insert_before_loop(ast, marker)
    # target assertion back in place (string placeholder keeps its formatting, as Wonda does)
    prog._replace_marker_with_call(ast, marker_name=TARGET_ASSERT_MARKER, call_name="assert",
                                   property_content=TPLACE)
    _clean_markers(ast)
    code = prog.generator.visit(ast).strip()
    code = code.replace(TPLACE, prog.get_target_assert().content)
    if mode == "marker":
        assert code.count(PLACE) == 1
        code = code.replace(PLACE, invariant)
    return PATCH + code, where
