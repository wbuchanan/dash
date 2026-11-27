"""The served application's tests of test_scheme_linewidth.py.

Split from test_scheme_linewidth.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_linewidth.py.
"""
import pytest  # noqa: F401

import test_scheme_linewidth as _src
from test_scheme_linewidth import (  # noqa: F401  (fixtures of the reused tests)
    wd)
from split_helpers import helpers_of


class TestBothModesDrawBarAndAreaOutlines(helpers_of(_src.TestBothModesDrawBarAndAreaOutlines)):
    # Parametrized over both formats: written in test_scheme_linewidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bar_outline_is_pbar = _src.TestBothModesDrawBarAndAreaOutlines.test_a_bar_outline_is_pbar
    test_an_option_still_wins_on_a_bar = _src.TestBothModesDrawBarAndAreaOutlines.test_an_option_still_wins_on_a_bar
    test_economists_area_outline_is_parea = _src.TestBothModesDrawBarAndAreaOutlines.test_economists_area_outline_is_parea


class TestBothModesDrawEachPlotsWidth(helpers_of(_src.TestBothModesDrawEachPlotsWidth)):
    # Parametrized over both formats: written in test_scheme_linewidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bar_takes_pbar_not_p1 = _src.TestBothModesDrawEachPlotsWidth.test_a_bar_takes_pbar_not_p1
    test_an_option_still_wins = _src.TestBothModesDrawEachPlotsWidth.test_an_option_still_wins
    test_economist_draws_its_pc_lines_at_linewidth_p = _src.TestBothModesDrawEachPlotsWidth.test_economist_draws_its_pc_lines_at_linewidth_p
    test_linewidth_p1_and_p2 = _src.TestBothModesDrawEachPlotsWidth.test_linewidth_p1_and_p2
    test_the_arrows_follow_the_shaft = _src.TestBothModesDrawEachPlotsWidth.test_the_arrows_follow_the_shaft
    test_the_shipped_scheme_is_unchanged = _src.TestBothModesDrawEachPlotsWidth.test_the_shipped_scheme_is_unchanged


class TestBothModesDrawMarkerOutlines(helpers_of(_src.TestBothModesDrawMarkerOutlines)):
    # Parametrized over both formats: written in test_scheme_linewidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_marker_after_a_ci_fit = _src.TestBothModesDrawMarkerOutlines.test_a_marker_after_a_ci_fit
    test_mk1_and_economist = _src.TestBothModesDrawMarkerOutlines.test_mk1_and_economist
    test_mlwidth_still_wins = _src.TestBothModesDrawMarkerOutlines.test_mlwidth_still_wins
    test_the_shipped_scheme_draws_its_line_width = _src.TestBothModesDrawMarkerOutlines.test_the_shipped_scheme_draws_its_line_width


class TestBothModesDrawVvvthick(helpers_of(_src.TestBothModesDrawVvvthick)):
    # Parametrized over both formats: written in test_scheme_linewidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lwidth_and_mlwidth = _src.TestBothModesDrawVvvthick.test_lwidth_and_mlwidth
