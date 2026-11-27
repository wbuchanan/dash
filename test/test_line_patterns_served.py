"""The served application's tests of test_line_patterns.py.

Split from test_line_patterns.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_line_patterns.py.
"""
import pytest  # noqa: F401

import test_line_patterns as _src
from split_helpers import helpers_of
from test_line_patterns import (  # noqa: F401
    MODES, TRUTH, _line, _lines, _period_matches)


class TestNamedPatterns(helpers_of(_src.TestNamedPatterns)):
    @pytest.mark.parametrize("w", ["vvthin", "medium", "thick", "vthick"])
    def test_the_pen_width_is_not_the_unit(self, w):
        assert TRUTH[f"pat.dash_w.{w}"]["runs_rs"] == \
            TRUTH["pat.dash_w.medium"]["runs_rs"]
        assert TRUTH["unit_rs_per_number"][w] == pytest.approx(1.0, abs=0.01)
        for mode in MODES:
            gs, _ = _lines(mode, [_line(lpattern="dash", lwidth=w)])
            assert _period_matches(list(gs[0].line_dash),
                                   TRUTH[f"pat.dash_w.{w}"]["runs_rs"])


class TestDrawn(helpers_of(_src.TestDrawn)):
    # Parametrized over both formats: written in test_line_patterns.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_formula_on_a_line = _src.TestDrawn.test_formula_on_a_line
    test_unknown_noted_once = _src.TestDrawn.test_unknown_noted_once


class TestMlpattern(helpers_of(_src.TestMlpattern)):
    # Parametrized over both formats: written in test_line_patterns.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_name_is_noted = _src.TestMlpattern.test_an_unknown_name_is_noted
    test_outline_is_twoways = _src.TestMlpattern.test_outline_is_twoways
