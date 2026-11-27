"""The served application's tests of test_axisn_dates.py.

Split from test_axisn_dates.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axisn_dates.py.
"""
import pytest  # noqa: F401

import test_axisn_dates as _src
from split_helpers import helpers_of


class TestADateOnAxisThree(helpers_of(_src.TestADateOnAxisThree)):
    # Parametrized over both formats: written in test_axisn_dates.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_number_axis_three_is_unchanged = _src.TestADateOnAxisThree.test_a_number_axis_three_is_unchanged
    test_the_axis_options_read_dates = _src.TestADateOnAxisThree.test_the_axis_options_read_dates
    test_x3_is_a_date_axis = _src.TestADateOnAxisThree.test_x3_is_a_date_axis
    test_y3_is_a_date_axis = _src.TestADateOnAxisThree.test_y3_is_a_date_axis
