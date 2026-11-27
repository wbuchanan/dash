"""The served application's tests of test_legend_keys_browser.py.

Split from test_legend_keys_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_keys_browser.py.
"""
import pytest  # noqa: F401

import test_legend_keys_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestKeyBoxesInChrome(helpers_of(_src.TestKeyBoxesInChrome)):
    # Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_marker_beside_a_line = _src.TestKeyBoxesInChrome.test_marker_beside_a_line


class TestKeyOrderInChrome(helpers_of(_src.TestKeyOrderInChrome)):
    # Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_textfirst_and_stacked = _src.TestKeyOrderInChrome.test_textfirst_and_stacked


class TestKeyShapesInChrome(helpers_of(_src.TestKeyShapesInChrome)):
    # Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_emptied_rcap_draws_no_key = _src.TestKeyShapesInChrome.test_emptied_rcap_draws_no_key
    test_shapes = _src.TestKeyShapesInChrome.test_shapes


class TestMarkerKeysInChrome(helpers_of(_src.TestMarkerKeysInChrome)):
    # Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_size = _src.TestMarkerKeysInChrome.test_size


class TestSymplacementInChrome(helpers_of(_src.TestSymplacementInChrome)):
    # Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_moves = _src.TestSymplacementInChrome.test_moves


# Parametrized over both formats: written in test_legend_keys_browser.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_by_click_hides_a_shaped_series = _src.test_by_click_hides_a_shaped_series
test_economist_long_texts_fit = _src.test_economist_long_texts_fit
test_economist_three_columns_fit = _src.test_economist_three_columns_fit
test_end_markers_on_the_ends = _src.test_end_markers_on_the_ends
test_grid_column_gap = _src.test_grid_column_gap
test_weighted_marker_key = _src.test_weighted_marker_key
