"""The served application's tests of test_edge_title_placement.py.

Split from test_edge_title_placement.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_edge_title_placement.py.
"""
import pytest  # noqa: F401

import test_edge_title_placement as _src
from split_helpers import helpers_of


class TestPosition(helpers_of(_src.TestPosition)):
    # Parametrized over both formats: written in test_edge_title_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clock = _src.TestPosition.test_clock
    test_position0_is_inside = _src.TestPosition.test_position0_is_inside


class TestRing(helpers_of(_src.TestRing)):
    # Parametrized over both formats: written in test_edge_title_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_left_title_by_ring = _src.TestRing.test_a_left_title_by_ring
    test_outside_the_title = _src.TestRing.test_outside_the_title
    test_ring0_stays_on_its_side = _src.TestRing.test_ring0_stays_on_its_side
