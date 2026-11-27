"""The served application's tests of test_ci_plot_index.py.

Split from test_ci_plot_index.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_ci_plot_index.py.
"""
import pytest  # noqa: F401

import test_ci_plot_index as _src
from test_ci_plot_index import (  # noqa: F401  (fixtures of the reused tests)
    wd)
from split_helpers import helpers_of


class TestBothModes(helpers_of(_src.TestBothModes)):
    # Parametrized over both formats: written in test_ci_plot_index.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_layer_takes_statas_plot_index = _src.TestBothModes.test_each_layer_takes_statas_plot_index
    test_order_counts_a_ci_layer_as_two_keys = _src.TestBothModes.test_order_counts_a_ci_layer_as_two_keys
    test_order_counts_nofit_as_one = _src.TestBothModes.test_order_counts_nofit_as_one
    test_s1mono_symbols_follow_the_index = _src.TestBothModes.test_s1mono_symbols_follow_the_index
    test_the_legend_keeps_its_keys_in_order = _src.TestBothModes.test_the_legend_keeps_its_keys_in_order
    test_the_line_widths_follow_the_index = _src.TestBothModes.test_the_line_widths_follow_the_index
