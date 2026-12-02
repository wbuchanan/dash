"""The served application's tests of test_version_floor.py.

Split from test_version_floor.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_version_floor.py.
"""
import pytest  # noqa: F401

import test_version_floor as _src
from split_helpers import helpers_of
from version_floor_helpers import _ROOT, _read, _setup_ado_floor
from test_version_floor import ast, dr, os, sys


class TestTheFloorAdmitsTheServedLauncher:
    """WP-30 P1.33: dash serve starts the app as ``sys.executable -P``
    (_dash_launch_app), a flag Python 3.10 refuses ("Unknown option: -P",
    rc 2), so the declared floor may never go below 3.11."""

    def test_the_launch_flags_need_no_newer_python_than_the_floor(self):
        import importlib.util
        import inspect
        spec = importlib.util.spec_from_file_location(
            "dash_setup_lib_launch", os.path.join(_ROOT, "dash_setup_lib.py"))
        lib = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lib)
        assert '"-P"' in inspect.getsource(dr._dash_launch_app)
        floor = lib.version_tuple(_setup_ado_floor()[0])
        assert floor >= (3, 11), floor
        assert lib.safe_flags(floor) == ["-P"]


class TestTheFloorInterpretersBehaveAlike:
    """WP-30 P1.33, found by the floor matrix (the py311 and py312 legs):
    dash serve's child registers the app's handed-over source in linecache
    so a traceback shows the app's lines although the child never opens
    app.py.  Before 3.13 the default sys.excepthook is the C printer, which
    reads the line from disk and ignores linecache, so on 3.11 and 3.12 the
    traceback named the file and line but not the text.  Below 3.13 the
    bootstrap now prints uncaught exceptions with the traceback module (on
    3.13 a replaced hook would turn an uncaught KeyboardInterrupt's -SIGINT
    exit into 1, so 3.13 keeps its own).  The child is told it runs 3.12
    by replacing sys.version_info before the bootstrap starts."""

    def test_the_child_prints_tracebacks_from_the_handed_over_source(
            self, tmp_path):
        import subprocess
        src = ("import sys, traceback\n"
               "print(sys.excepthook is traceback.print_exception,"
               " flush=True)\n"
               "def f():\n"
               "    raise ValueError('boom in the floor app')\n"
               "f()\n")
        app = os.path.join(str(tmp_path), "never", "app.py")
        frame = dr._dash_app_frame(src.encode("utf-8"))
        older = "import sys; sys.version_info = (3, 12, 12, 'final', 0)\n"
        r = subprocess.run([sys.executable, "-P", "-c",
                            older + dr._DASH_BOOT, app],
                           input=frame, capture_output=True, timeout=60,
                           cwd=str(tmp_path))
        assert r.stdout.decode().split() == ["True"], r.stderr
        err = r.stderr.decode()
        assert r.returncode == 1
        assert 'File "%s", line 4, in f' % app in err, err
        assert "raise ValueError('boom in the floor app')" in err, err


class TestThePythonFloorIsOneNumber(helpers_of(_src.TestThePythonFloorIsOneNumber)):
    def test_the_renderer_and_the_app_hold_the_same_floor(self, tmp_path):
        pymin = _setup_ado_floor()[0]
        assert dr._DASH_MIN_PYTHON == tuple(int(p) for p in pymin.split("."))
        want = ("from __future__ import annotations  # dash needs Python %s "
                "or later: link a newer Python, then run dash_setup" % pymin)
        assert want in _read("dash_render.py").split("\n")
        app = TestTheGeneratedAppEvaluatesNoAnnotationAtImport()._built(tmp_path)
        assert want in app.split("\n")
        assert ("_DASH_MIN_PYTHON = (%s, %s)" % tuple(pymin.split("."))) in app


class TestTheGeneratedAppEvaluatesNoAnnotationAtImport(helpers_of(_src.TestTheGeneratedAppEvaluatesNoAnnotationAtImport)):
    def test_the_future_import_is_the_first_statement(self, tmp_path):
        src = self._built(tmp_path)
        tree = ast.parse(src)
        assert isinstance(tree.body[0], ast.Expr)  # the module docstring
        assert isinstance(tree.body[1], ast.ImportFrom), ast.dump(
            tree.body[1])
        assert tree.body[1].module == "__future__"
        assert any(a.name == "annotations" for a in tree.body[1].names)

    def test_pep585_and_pep604_annotations_are_deferred(self, tmp_path):
        src = self._built(tmp_path)
        tree = ast.parse(src)
        future_ok = (isinstance(tree.body[1], ast.ImportFrom)
                    and tree.body[1].module == "__future__"
                    and any(a.name == "annotations"
                           for a in tree.body[1].names))

        def _is_deferred_shape(node):
            if isinstance(node, ast.BinOp) and isinstance(node.op,
                                                           ast.BitOr):
                return True
            if isinstance(node, ast.Subscript):
                base = node.value
                name = getattr(base, "id", None)
                if name in ("list", "dict", "tuple", "set", "frozenset",
                           "type"):
                    return True
            return False

        found = []
        seen = 0
        for node in ast.walk(tree):
            annots = []
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                annots.append(node.returns)
                for a in (list(node.args.args)
                         + list(node.args.posonlyargs)
                         + list(node.args.kwonlyargs)):
                    annots.append(a.annotation)
            elif isinstance(node, ast.AnnAssign):
                annots.append(node.annotation)
            for a in annots:
                if a is None:
                    continue
                seen += 1
                if _is_deferred_shape(a):
                    found.append(a)
        assert seen > 20, seen  # the walker actually saw annotations
        assert found == [] or future_ok
