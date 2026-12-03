"""The served application's tests of test_statistical_helpers.py.

Split from test_statistical_helpers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_statistical_helpers.py.
"""
import pytest  # noqa: F401

from test_statistical_helpers import (  # noqa: F401
    dr, os, warnings)


class TestTheServedAppCarriesEveryName:
    def test_every_module_name_glyphmapper_reads_is_defined_in_the_app(self):
        # The served app copies GlyphMapper by source; a module-level helper
        # or constant it calls and the builder does not copy is a NameError
        # on the served page at DRAW time, not at build time.  This caught
        # _qfit_design and two weight tables during the WP-18 review.
        import ast
        import builtins
        import inspect
        import json
        import tempfile
        tree = ast.parse(dr._dash_source_of(dr.GlyphMapper))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        wanted = {n for n in names if hasattr(dr, n) and not hasattr(builtins, n)
                  and not inspect.ismodule(getattr(dr, n))}
        # The set must actually have been collected: an empty or tiny
        # `wanted' makes `wanted - defined' empty and the check below pass
        # having verified nothing.  GlyphMapper references 63 module-level
        # names the app must carry (measured 24sep2026); a handful of them
        # are load-bearing and named explicitly so a broken walk cannot
        # slip through as a vacuous pass.
        assert len(wanted) >= 40, sorted(wanted)
        for critical in ("SchemeParser", "ColumnDataSource", "OptionTranslator",
                         "_dash_warn_once", "_N_BOOT_DEFAULT"):
            assert critical in wanted, (critical, sorted(wanted))
        spec = {"graphs": [{"plots": [{"type": "scatter", "yvar": "y", "xvar": "x",
                                        "options": {}}],
                            "graph_options": {"name": "g1"}}],
                "kpis": [], "build_options": {"layout": "auto", "registry": "g1"}}
        data = {"StataJSON": {"variableNames": ["x", "y"], "variableLabels": {},
                              "valueLabels": {}, "valueLabelNames": {},
                              "variableTypeIsString": {"x": False, "y": False},
                              "values": [{"x": 1.0, "y": 2.0}, {"x": 2.0, "y": 3.0}]}}
        with tempfile.TemporaryDirectory() as d:
            sp, dp, op = (os.path.join(d, f) for f in ("s.json", "d.json", "a.py"))
            with open(sp, "w") as fh:
                json.dump(spec, fh)
            with open(dp, "w") as fh:
                json.dump(data, fh)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(op)
            with open(op, encoding="utf-8") as fh:
                app = ast.parse(fh.read())
        defined = set()
        # WP-30 P1.32: the header's package imports sit inside top-level
        # `try' blocks that stop in one line naming dash_setup.
        body = []
        for node in app.body:
            body += node.body if isinstance(node, ast.Try) else [node]
        for node in body:
            if isinstance(node, ast.Assign):
                defined |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                defined.add(node.target.id)
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defined.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                defined |= {(a.asname or a.name).split(".")[0] for a in node.names}
        assert not sorted(wanted - defined), sorted(wanted - defined)

    def test_every_listed_name_exists(self):
        # WP-30 A149: _glyph_layer_lines copies each listed constant and
        # function through getattr(_mod, _name, None) and SKIPS a name
        # dash_render.py does not define, so a misspelt, renamed or deleted
        # entry fails only on the served page.  Every name in both copy
        # lists must be defined, and listed once.
        import ast
        import inspect
        import textwrap
        tree = ast.parse(textwrap.dedent(
            inspect.getsource(dr.ServerAppBuilder._glyph_layer_lines)))
        lists = {}
        for node in ast.walk(tree):
            if (isinstance(node, ast.For)
                    and isinstance(node.target, ast.Name)
                    and isinstance(node.iter, ast.Tuple)
                    and all(isinstance(e, ast.Constant)
                            and isinstance(e.value, str)
                            for e in node.iter.elts)):
                lists.setdefault(node.target.id, []).extend(
                    e.value for e in node.iter.elts)
        # The constants (_name) and the functions (_fn_name): 145 and 312
        # at c96facd.  A walk that finds nothing must not pass as a check.
        assert sorted(lists) == ["_fn_name", "_name"], sorted(lists)
        assert len(lists["_name"]) >= 140, len(lists["_name"])
        assert len(lists["_fn_name"]) >= 300, len(lists["_fn_name"])
        for kind, names in sorted(lists.items()):
            missing = sorted(n for n in set(names) if not hasattr(dr, n))
            assert not missing, (kind, missing)
            twice = sorted(n for n in set(names) if names.count(n) > 1)
            assert not twice, (kind, twice)
