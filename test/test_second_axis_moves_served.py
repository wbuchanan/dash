"""The served application's tests of test_second_axis_moves.py.

Split from test_second_axis_moves.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_second_axis_moves.py.
"""
import pytest  # noqa: F401

import test_second_axis_moves as _src
from split_helpers import helpers_of
from test_second_axis_moves import (  # noqa: F401
    _MOVES, _RANGE, _X2, _Y2, _close, _oracle, _served_moved, _spec)


class TestTheRangeFollowsAMove(helpers_of(_src.TestTheRangeFollowsAMove)):
    def test_y2_served(self):
        spec = _spec(_Y2, {"filter": _MOVES[0][1]})
        _close(_served_moved(spec, _MOVES[0][2]),
               _oracle(spec, _MOVES[0][3]), 1e-5)

    def test_x2_served(self):
        spec = _spec(_X2, {"filter": _RANGE[1]})
        _close(_served_moved(spec, _RANGE[2]), _oracle(spec, _RANGE[3]),
               1e-5)
