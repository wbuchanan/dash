"""The served application's tests of test_scheme_resolution.py.

Split from test_scheme_resolution.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_resolution.py.
"""
import pytest  # noqa: F401

import test_scheme_resolution as _src
from split_helpers import helpers_of
from test_scheme_resolution import (  # noqa: F401
    ALPHA_LISTS, STTRANS_ALPHA, _alphas_by_glyph, _draw, _served, _spec,
    custom_cwd, plot_for, tp)

pytestmark = pytest.mark.batch


class TestBothModesAgreeOnTheCustomScheme(helpers_of(_src.TestBothModesAgreeOnTheCustomScheme)):
    def test_same_chrome_and_same_figure(self, custom_cwd, entry, bo, go):
        a = _draw(_spec(bo, go), "standalone")
        b = _draw(_spec(bo, go), "served")
        assert a.css == b.css, (
            f"[{entry}] the two modes' css blocks differ:\n{a.css}\n--\n"
            f"{b.css}")
        assert (a.fig.border_fill_color, a.fig.background_fill_color) == \
            (b.fig.border_fill_color, b.fig.background_fill_color)
        assert a.scheme.name == b.scheme.name == (
            "s2color" if entry.startswith("graph") else "mytheme")


class TestBothModesAgreeOnTheOpacity(helpers_of(_src.TestBothModesAgreeOnTheOpacity)):
    def test_sttrans(self):
        assert _alphas_by_glyph("sttrans", "standalone") == \
            _alphas_by_glyph("sttrans", "served")

    def test_the_served_scheme_carries_the_lists(self):
        _, mod, msgs = _served(tp._spec([plot_for("scatter")],
                                        {"scheme": "sttrans"}, {}, kpis=None))
        assert msgs == []
        for attr in ALPHA_LISTS:
            assert getattr(mod._DASH_SCHEME, attr) == pytest.approx(
                [STTRANS_ALPHA] * 15), attr
