"""The served application's tests of test_noted_drawn.py.

Split from test_noted_drawn.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_noted_drawn.py.
"""
import pytest  # noqa: F401

import test_noted_drawn as _src
from split_helpers import helpers_of


class TestContourParts(helpers_of(_src.TestContourParts)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alpattern_and_sort_dash_a_hairline = _src.TestContourParts.test_alpattern_and_sort_dash_a_hairline
    test_outlines_outlines_the_key_not_the_plot = _src.TestContourParts.test_outlines_outlines_the_key_not_the_plot


class TestHistogramMwidth(helpers_of(_src.TestHistogramMwidth)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_barwidth_is_the_marker_size = _src.TestHistogramMwidth.test_barwidth_is_the_marker_size
    test_each_bar_is_a_marker_wide_at_the_bin_start = _src.TestHistogramMwidth.test_each_bar_is_a_marker_wide_at_the_bin_start
    test_msize_changes_nothing = _src.TestHistogramMwidth.test_msize_changes_nothing


class TestHistogramMwidthHorizontal(helpers_of(_src.TestHistogramMwidthHorizontal)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_turned_bars_are_a_marker_tall = _src.TestHistogramMwidthHorizontal.test_turned_bars_are_a_marker_tall


class TestRbarBaroffset(helpers_of(_src.TestRbarBaroffset)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rbar_baroffset_is_not_named = _src.TestRbarBaroffset.test_rbar_baroffset_is_not_named
    test_rbar_moves_as_bar_moves = _src.TestRbarBaroffset.test_rbar_moves_as_bar_moves


class TestRbarMwidthBaroffset(helpers_of(_src.TestRbarMwidthBaroffset)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_bars_move_by_screen_widths = _src.TestRbarMwidthBaroffset.test_the_bars_move_by_screen_widths
    test_without_offset_the_x_is_the_variable = _src.TestRbarMwidthBaroffset.test_without_offset_the_x_is_the_variable


class TestRbarMwidthBaroffsetTurned(helpers_of(_src.TestRbarMwidthBaroffsetTurned)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_turned_bars_move_along_y = _src.TestRbarMwidthBaroffsetTurned.test_the_turned_bars_move_along_y


class TestSortOrder(helpers_of(_src.TestSortOrder)):
    # Parametrized over both formats: written in test_noted_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_in_x_order = _src.TestSortOrder.test_drawn_in_x_order
    test_the_data_order_without_sort = _src.TestSortOrder.test_the_data_order_without_sort
