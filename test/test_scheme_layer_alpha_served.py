"""The served application's tests of test_scheme_layer_alpha.py.

Split from test_scheme_layer_alpha.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_layer_alpha.py.
"""
import pytest  # noqa: F401

import test_scheme_layer_alpha as _src
from split_helpers import helpers_of

from test_scheme_layer_alpha import (  # noqa: F401
    Select, _alphas, plot_for, tp)


class TestAfterAFilterMove:
    def test_the_served_glyphs_keep_their_opacity(self):
        spec = tp._spec([plot_for("lfit"), plot_for("rspike"),
                         plot_for("pcarrow")],
                        {"scheme": "sttrans",
                         "filter": "foreign, type(dropdown)"})
        doc, _ = tp._served(spec)
        sel = [w for w in tp._widgets_of(doc) if isinstance(w, Select)][0]
        tp._fire(sel, [v for v, lab in sel.options if lab == "Foreign"][0])
        figs = [m for m in tp._walk_models(doc)
                if type(m).__name__ in ("figure", "Figure")]
        assert figs
        assert _alphas(figs[0]) == {0.2}


class TestSttransReachesEveryLayer(helpers_of(_src.TestSttransReachesEveryLayer)):
    # Parametrized over both formats: written in test_scheme_layer_alpha.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_type = _src.TestSttransReachesEveryLayer.test_each_type
    test_the_arrow_heads = _src.TestSttransReachesEveryLayer.test_the_arrow_heads
    test_the_empty_fit_line = _src.TestSttransReachesEveryLayer.test_the_empty_fit_line


class TestTheCiLineRestyle(helpers_of(_src.TestTheCiLineRestyle)):
    # Parametrized over both formats: written in test_scheme_layer_alpha.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_pstyle_sets_the_lines_opacity = _src.TestTheCiLineRestyle.test_pstyle_sets_the_lines_opacity


class TestTwowaysOpacity(helpers_of(_src.TestTwowaysOpacity)):
    # Parametrized over both formats: written in test_scheme_layer_alpha.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestTwowaysOpacity.test_each_probe


class TestUserColoursUnderSttrans(helpers_of(_src.TestUserColoursUnderSttrans)):
    # Parametrized over both formats: written in test_scheme_layer_alpha.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colour_without_pct_keeps_the_scheme_opacity = _src.TestUserColoursUnderSttrans.test_a_colour_without_pct_keeps_the_scheme_opacity
