"""The served application's tests of test_dependency_guards.py.

Split from test_dependency_guards.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dependency_guards.py.
"""
import pytest  # noqa: F401

import test_dependency_guards as _src
from split_helpers import helpers_of
from test_dependency_guards import (  # noqa: F401
    _FLOOR, _RENDER, _S25_ROOT, _as_main, _ast_s25, _block, _build_app,
    _check_guarded_top_level, _inspect_s25, _is_dep_fail_try, _old,
    _one_line, _run, _tw_s25, os, sys)

pytestmark = pytest.mark.batch


class TestTheGuardKeepsAHealthyImport(helpers_of(_src.TestTheGuardKeepsAHealthyImport)):
    def test_both_files_parse_at_python_3_7(self):
        sys.path.insert(0, os.path.join(_S25_ROOT, "scripts", "fncov"))
        import fncov_report
        with open(_RENDER, encoding="utf-8") as fh:
            render = _ast_s25.parse(fh.read(), feature_version=(3, 7))
        app = _ast_s25.parse(fncov_report.sample_app_source(),
                             feature_version=(3, 7))
        # Both reach the guard on 3.7-3.10: each defines _dash_dep_fail.
        for tree in (render, app):
            assert any(isinstance(n, _ast_s25.FunctionDef)
                       and n.name == "_dash_dep_fail" for n in tree.body)


class TestTheServedAppGuardsItsImports(helpers_of(_src.TestTheServedAppGuardsItsImports)):
    @pytest.mark.parametrize("pkg", ["numpy", "pandas", "bokeh"])
    def test_the_app_refuses_a_missing_package_in_one_line(self, pkg, tmp_path):
        app, _src = _build_app(tmp_path)
        rc, _out, err = _run(_block(pkg) + _as_main(app, "--port", "5999"),
                             cwd=str(tmp_path))
        assert rc == 1, err
        line = _one_line(err)
        assert ("could not import %s" % pkg) in line, line
        assert line.endswith("; run dash_setup"), line

    def test_under_bokeh_serve_the_refusal_is_an_import_error(self, tmp_path):
        app, _src = _build_app(tmp_path)
        code = _block("pandas") + (
            "import runpy\n"
            "try:\n"
            "    runpy.run_path(%r, run_name='bokeh_app_s25')\n"
            "except BaseException as e:\n"
            "    print(type(e).__name__)\n"
            "    print(str(e))\n" % app)
        rc, out, err = _run(code, cwd=str(tmp_path))
        assert rc == 0, err
        kind, msg = out.strip().split("\n")[-2:]
        assert kind == "ImportError", out
        assert "pandas" in msg and "dash_setup" in msg, out

    def test_the_app_refuses_a_python_below_the_floor(self, tmp_path):
        app, _src = _build_app(tmp_path)
        rc, _out, err = _run(_old((3, 6, 15, "final", 0)) + _block("numpy")
                             + _as_main(app, "--port", "5999"),
                             cwd=str(tmp_path))
        assert rc == 1, err
        line = _one_line(err)
        assert "Python 3.6.15" in line and ("Python %s or later" % _FLOOR) in line, line
        assert "numpy" not in line, line

    def test_the_header_guards_before_any_package_import(self, tmp_path):
        import dash_render as dr
        _app, src = _build_app(tmp_path)
        tree = _ast_s25.parse(src)
        lines = src.split("\n")
        fut = tree.body[1]
        assert isinstance(fut, _ast_s25.ImportFrom) and fut.module == "__future__"
        assert "dash needs Python %s or later" % _FLOOR in lines[fut.lineno - 1]
        assert _check_guarded_top_level(tree) == []
        first_try = next(i for i, n in enumerate(tree.body) if _is_dep_fail_try(n))
        const = next(i for i, n in enumerate(tree.body)
                     if isinstance(n, _ast_s25.Assign)
                     and getattr(n.targets[0], "id", "") == "_DASH_MIN_PYTHON")
        assert const < first_try
        fn = next(n for n in tree.body if isinstance(n, _ast_s25.FunctionDef)
                  and n.name == "_dash_dep_fail")
        got = "\n".join(lines[fn.lineno - 1:fn.end_lineno])
        want = _tw_s25.dedent(_inspect_s25.getsource(dr._dash_dep_fail)).rstrip("\n")
        assert got == want
        guarded = [_ast_s25.dump(s) for n in tree.body if _is_dep_fail_try(n)
                   for s in n.body]
        assert any("tornado" in d for d in guarded)


class TestTheVersionNote(helpers_of(_src.TestTheVersionNote)):
    def test_the_app_prints_the_note(self, tmp_path, monkeypatch, capsys):
        app, src = _build_app(tmp_path)
        main = src[src.index("\nif __name__ == '__main__':\n"):]
        head = main[:main.index("_dash_res = os.environ.get(")]
        # after the arguments are read, and not in dash serve's child,
        # whose parent (Stata) printed it
        assert ("    if not _a.parent_watch:\n"
                "        _dash_hand_run_note()\n") in head, head
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from conftest import exec_app
        ns = exec_app(src, app, {"__name__": "dash_app_i4"})
        monkeypatch.delitem(sys.modules, "sfi", raising=False)
        monkeypatch.setattr(ns["pd"], "__version__", "2.2.0")
        assert "pandas 2.2.0" in ns["_dash_hand_run_note"]()
        assert capsys.readouterr().err.count("dash: pandas 2.2.0") == 1
