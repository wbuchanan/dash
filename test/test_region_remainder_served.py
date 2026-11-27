"""The served application's tests of test_region_remainder.py.

Split from test_region_remainder.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_region_remainder.py.
"""
import pytest  # noqa: F401

import test_region_remainder as _src
from split_helpers import helpers_of


#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


class TestGraphMargin(helpers_of(_src.TestGraphMargin)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_form = _src.TestGraphMargin.test_form
    test_no_margin_leaves_borders_none = _src.TestGraphMargin.test_no_margin_leaves_borders_none
    test_one_side_leaves_the_others_none = _src.TestGraphMargin.test_one_side_leaves_the_others_none


class TestInner(helpers_of(_src.TestInner)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_fill = _src.TestInner.test_fill
    test_named = _src.TestInner.test_named


class TestIntensity(helpers_of(_src.TestIntensity)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestIntensity.test_each


class TestPlotMarginonly(helpers_of(_src.TestPlotMarginonly)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_inner_box = _src.TestPlotMarginonly.test_inner_box


class TestShade(helpers_of(_src.TestShade)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_none = _src.TestShade.test_none
    test_override = _src.TestShade.test_override
    test_red_graph_shows_through = _src.TestShade.test_red_graph_shows_through
    test_s1color_unfilled = _src.TestShade.test_s1color_unfilled
    test_words = _src.TestShade.test_words


class TestSilentWhenHonoured(helpers_of(_src.TestSilentWhenHonoured)):
    # Parametrized over both formats: written in test_region_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_warning = _src.TestSilentWhenHonoured.test_no_warning
