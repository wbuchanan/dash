"""The served application's tests of test_axisn_alternate.py.

Split from test_axisn_alternate.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axisn_alternate.py.
"""
import pytest  # noqa: F401

import test_axisn_alternate as _src
from split_helpers import helpers_of


class TestTheSecondAxesAlternate(helpers_of(_src.TestTheSecondAxesAlternate)):
    # Parametrized over both formats: written in test_axisn_alternate.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_altgap_as_axis_one = _src.TestTheSecondAxesAlternate.test_altgap_as_axis_one
    test_axis_one_is_left_alone = _src.TestTheSecondAxesAlternate.test_axis_one_is_left_alone
    test_x2 = _src.TestTheSecondAxesAlternate.test_x2
    test_y2 = _src.TestTheSecondAxesAlternate.test_y2
    test_y3 = _src.TestTheSecondAxesAlternate.test_y3
