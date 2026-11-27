"""The served application's tests of test_axis_order_d9b.py.

Split from test_axis_order_d9b.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_order_d9b.py.
"""
import pytest  # noqa: F401

import test_axis_order_d9b as _src
from split_helpers import helpers_of


class TestTextFollowsItsAxis(helpers_of(_src.TestTextFollowsItsAxis)):
    # Parametrized over both formats: written in test_axis_order_d9b.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_on_its_axis = _src.TestTextFollowsItsAxis.test_drawn_on_its_axis


class TestThreeOrMoreAxes(helpers_of(_src.TestThreeOrMoreAxes)):
    # Parametrized over both formats: written in test_axis_order_d9b.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_kept_after_a_move = _src.TestThreeOrMoreAxes.test_kept_after_a_move
    test_number_order = _src.TestThreeOrMoreAxes.test_number_order
