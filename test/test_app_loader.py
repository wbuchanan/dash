"""Generated server apps are compiled once per block of text (WP-30 A3).

``conftest.load_app`` and ``conftest.exec_app`` run a generated app's exact
text, compiled in blocks that each process compiles once: an app differs
from the next in its embedded spec and data lines, and compiling all
26,000 lines of every app was a third of a served render in the tests.
These pin that the blocks are the file -- every function and class code
object equal to the whole compile's, the module the one ``exec_module``
makes -- that a second app compiles only what differs, that the texts the
blocks cannot carry are compiled whole as before, that a traceback names
the file and line, and that the caches are bounded.
"""
import importlib.util
import os
import sys
import traceback
import types
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import conftest as C  # noqa: E402
import test_mode_parity as tp  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402


def _built(tmp_path, plots, name):
    """(path, text) of the app built for a one-graph spec of *plots*."""
    spec = tp._spec(plots)
    _tag, sp, dp = tp._write(spec)
    path = str(tmp_path / (name + ".py"))
    import dash_render as dr
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(path)
    with open(path, encoding="utf-8") as fh:
        return path, fh.read()


def _codes(codes):
    """Every code object nested in *codes*, in a stable order."""
    out = []

    def walk(code):
        for c in code.co_consts:
            if isinstance(c, types.CodeType):
                out.append(c)
                walk(c)

    for code in codes:
        walk(code)
    return sorted(out, key=lambda c: (c.co_firstlineno, c.co_qualname))


def _run(codes, filename):
    ns = {"__name__": "_loader_probe", "__file__": filename}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for code in codes:
            exec(code, ns)
    return ns


def _public(ns):
    return [k for k in ns if k != "__builtins__"]


# Python 3.12 made an invalid escape a SyntaxWarning; 3.11, the floor, says
# DeprecationWarning (GitHub's runner, 15nov2026).
_ESCAPE_WARNING = (SyntaxWarning if sys.version_info >= (3, 12)
                   else DeprecationWarning)


def _class_lines(cls):
    """Where a class sits in its file: ``__firstlineno__`` (Python 3.13+,
    else None) and its methods' first lines (every version)."""
    return (getattr(cls, "__firstlineno__", None),
            sorted(f.__code__.co_firstlineno for f in vars(cls).values()
                   if isinstance(f, types.FunctionType)))


_AWKWARD = '''"""The module's docstring."""
from __future__ import annotations

import os.path as osp

LIMIT: int = 3


def dec(fn):
    return fn


@dec
def f(x: int) -> str:
    return osp.join(str(x), "a")


try:
    import json
except ImportError:
    json = None
else:
    LOADED = True
finally:
    DONE = 1

if DONE:
    BRANCH = "if"
elif LOADED:
    BRANCH = "elif"
else:
    BRANCH = "else"

TEXT = """
name = 1
@not_a_decorator
def not_a_function():
"""
r"a raw string, not the module's docstring"


@dec
class K:
    """A class."""
    value: int = 3

    def g(self):
        return json.dumps([self.value])


TOTAL = len(TEXT)
'''


class TestTheFilenameRewrite:
    """11nov2026: each block's nested code objects are walked once (a plan
    kept per block) and each load only puts its own file name on them."""

    SRC = ("def f():\n    def g():\n        return [x for x in (1, 2)]\n"
           "    return g\n\nclass K:\n    def m(self):\n"
           "        return lambda: 3\n")

    def _all(self, code):
        out = [code]
        for c in code.co_consts:
            if isinstance(c, types.CodeType):
                out += self._all(c)
        return out

    def test_every_nested_code_object_gets_the_file_name(self):
        code = compile(self.SRC, C._APP_PLACEHOLDER, "exec")
        for fn in ("/a/app_1.py", "/b/app_2.py"):
            got = C._app_code_in(code, fn)
            want = compile(self.SRC, fn, "exec")
            assert [c.co_filename for c in self._all(got)] == \
                [fn] * len(self._all(want))
            assert [c.co_name for c in self._all(got)] == \
                [c.co_name for c in self._all(want)]
            assert got == want

    def test_the_plan_is_walked_once_per_block(self):
        code = compile(self.SRC, C._APP_PLACEHOLDER, "exec")
        plan = C._app_code_plan(code)
        assert C._app_code_plan(code) is plan
        # Children before parents; the block itself last.
        assert plan[-1][0] is code
        assert len(plan) == len(self._all(code))

