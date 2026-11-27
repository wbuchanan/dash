"""The served application's tests of test_server_dispatch.py.

Split from test_server_dispatch.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_dispatch.py.
"""
import pytest  # noqa: F401

import test_server_dispatch as _src
from split_helpers import helpers_of
from test_server_dispatch import (  # noqa: F401
    _APP_OWN_TYPE_TESTS, _DISPATCH, _own_type_tests, _renderer_defs,
    _top_level_defs, ast, collections, dr, trees)


class TestTheAppHasNoDispatchOfItsOwn(helpers_of(_src.TestTheAppHasNoDispatchOfItsOwn)):
    def test_its_own_code_tests_plot_types_only_where_pinned(self, trees):
        app, ren = trees
        got = _own_type_tests(app, _renderer_defs(ren),
                              set(dr._dash_plot_type_names()))
        assert dict(got) == _APP_OWN_TYPE_TESTS, (
            "the served app's own code compares plot types other than as "
            "pinned (a per-type branch outside the shared dispatch?): "
            "only in the app %s; only in the pin %s" % (
                sorted(set(got.items()) - set(_APP_OWN_TYPE_TESTS.items())),
                sorted(set(_APP_OWN_TYPE_TESTS.items()) - set(got.items()))))

    @pytest.mark.parametrize("name", _DISPATCH)
    def test_the_dispatch_is_the_renderers_own_code(self, trees, name):
        app, ren = trees
        assert _top_level_defs(app)[name] == 1, name
        copy = next(n for n in app.body if getattr(n, "name", "") == name)
        assert ast.dump(copy) in _renderer_defs(ren)[name], (
            "%s in the app is not the renderer's definition" % name)

    def test_one_layer_drawer(self, trees):
        """The hand count it replaces: ``src.count("def _dash_draw_layer(")``
        was 1, which a second drawer named otherwise passed."""
        app, _ren = trees
        names = collections.Counter(
            n.name for n in ast.walk(app)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        assert names["_dash_draw_layer"] == 1, names["_dash_draw_layer"]
