"""The served application's tests of test_legend_column.py.

Split from test_legend_column.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_column.py.
"""
import pytest  # noqa: F401

import test_legend_column as _src
from split_helpers import helpers_of


class TestDrawn(helpers_of(_src.TestDrawn)):
    # Parametrized over both formats: written in test_legend_column.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_legend_that_fits = _src.TestDrawn.test_a_legend_that_fits
    test_both_sides = _src.TestDrawn.test_both_sides
    test_scale_2 = _src.TestDrawn.test_scale_2


class TestTheReach(helpers_of(_src.TestTheReach)):
    # Parametrized over both formats: written in test_legend_column.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_legend_that_fits_reaches_nothing = _src.TestTheReach.test_a_legend_that_fits_reaches_nothing
    test_the_canvas_reaches_past_its_region = _src.TestTheReach.test_the_canvas_reaches_past_its_region
    test_the_right_side_keeps_its_room = _src.TestTheReach.test_the_right_side_keeps_its_room
    test_two_axes_on_the_left = _src.TestTheReach.test_two_axes_on_the_left


class TestTheTitleInChrome(helpers_of(_src.TestTheTitleInChrome)):
    # Parametrized over both formats: written in test_legend_column.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_title_moves_out = _src.TestTheTitleInChrome.test_the_title_moves_out
