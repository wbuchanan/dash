"""The served application's tests of test_natscale_axes.py.

Split from test_natscale_axes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_natscale_axes.py.
"""
import pytest  # noqa: F401

import test_natscale_axes as _src
from split_helpers import helpers_of


class TestBothModesTickLogAndDateAxes(helpers_of(_src.TestBothModesTickLogAndDateAxes)):
    # Parametrized over both formats: written in test_natscale_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_log_axis = _src.TestBothModesTickLogAndDateAxes.test_log_axis
    test_tc_axis = _src.TestBothModesTickLogAndDateAxes.test_tc_axis
    test_td_axis = _src.TestBothModesTickLogAndDateAxes.test_td_axis
    test_tm_axis = _src.TestBothModesTickLogAndDateAxes.test_tm_axis


class TestByPanelsShareOneScale(helpers_of(_src.TestByPanelsShareOneScale)):
    # Parametrized over both formats: written in test_natscale_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_panel_with_no_values_takes_the_common_ticks = _src.TestByPanelsShareOneScale.test_a_panel_with_no_values_takes_the_common_ticks
    test_both_axes = _src.TestByPanelsShareOneScale.test_both_axes
    test_without_by_a_graph_keeps_its_own = _src.TestByPanelsShareOneScale.test_without_by_a_graph_keeps_its_own
    test_ylabel_count = _src.TestByPanelsShareOneScale.test_ylabel_count
