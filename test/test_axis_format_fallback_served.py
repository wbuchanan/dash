"""The served application's tests of test_axis_format_fallback.py.

Split from test_axis_format_fallback.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_format_fallback.py.
"""
import pytest  # noqa: F401

import test_axis_format_fallback as _src
from split_helpers import helpers_of
from test_axis_format_fallback import (  # noqa: F401
    CustomJSTickFormatter, RangeSlider, _STORE, _figs, _fire, _fmts,
    _frame, _graph, _sc, _writer, build, spec_of)

pytestmark = pytest.mark.batch


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_formatters_survive_a_move(self):
        graphs = [_graph("g", [_sc("mpg", "weight"),
                               _sc("price", "weight", yaxis="2")])]
        spec = spec_of(graphs, filters="weight, type(range)",
                       formats=_fmts())
        b = build("served", spec, df=_frame(), storage=_STORE)
        (fig,) = _figs(b)
        before = {s: dict(_writer(fig, s).args) for s in ("x", "y", "y2")}
        ws = [m for m in b.models if isinstance(m, RangeSlider)]
        assert ws, "no range slider"
        _fire(ws[0], (2000.0, 3000.0))
        figs = [m for r in b.obj.roots for m in r.references()
                if type(m).__name__ == "figure"]
        for f in figs:
            assert {s: dict(_writer(f, s).args)
                    for s in ("x", "y", "y2")} == before
        saved = build("standalone", spec, df=_frame(), storage=_STORE)
        for m in saved.models:
            code = getattr(m, "code", None)
            if isinstance(code, str) and not isinstance(
                    m, CustomJSTickFormatter):
                assert ".formatter" not in code, type(m).__name__
