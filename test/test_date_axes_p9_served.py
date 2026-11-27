"""The served application's tests of test_date_axes_p9.py.

Split from test_date_axes_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_axes_p9.py.
"""
import pytest  # noqa: F401

import test_date_axes_p9 as _src
from split_helpers import helpers_of


class TestLogDate(helpers_of(_src.TestLogDate)):
    # Parametrized over both formats: written in test_date_axes_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_layer_in_units = _src.TestLogDate.test_every_layer_in_units
    test_log_with_date_labels = _src.TestLogDate.test_log_with_date_labels
    test_move = _src.TestLogDate.test_move
    test_second_axis_log = _src.TestLogDate.test_second_axis_log


class TestNumberFirst(helpers_of(_src.TestNumberFirst)):
    # Parametrized over both formats: written in test_date_axes_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_type = _src.TestNumberFirst.test_each_type
    test_scatter_first_keeps_dates = _src.TestNumberFirst.test_scatter_first_keeps_dates
    test_second_axis = _src.TestNumberFirst.test_second_axis


class TestTcTicks(helpers_of(_src.TestTcTicks)):
    # Parametrized over both formats: written in test_date_axes_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_move = _src.TestTcTicks.test_after_a_move
    test_labels_equal_twoway = _src.TestTcTicks.test_labels_equal_twoway
