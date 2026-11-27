"""The served application's tests of test_recast_flag.py.

Split from test_recast_flag.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_recast_flag.py.
"""
import pytest  # noqa: F401

import test_recast_flag as _src
from split_helpers import helpers_of


class TestTheArrows(helpers_of(_src.TestTheArrows)):
    # Parametrized over both formats: written in test_recast_flag.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_head_is_p1s_size = _src.TestTheArrows.test_the_head_is_p1s_size


class TestTheBars(helpers_of(_src.TestTheBars)):
    # Parametrized over both formats: written in test_recast_flag.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_axis_is_not_widened = _src.TestTheBars.test_the_axis_is_not_widened
    test_the_outline_is_p1s = _src.TestTheBars.test_the_outline_is_p1s
