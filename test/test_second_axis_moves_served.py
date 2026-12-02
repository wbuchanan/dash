"""The served application's tests of test_second_axis_moves.py.

Split from test_second_axis_moves.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_second_axis_moves.py.
"""
import pytest  # noqa: F401

import test_second_axis_moves as _src
from split_helpers import helpers_of
from second_axis_moves_helpers import _served_moved
from test_second_axis_moves import (
    _MOVES,
    _RANGE,
    _X2,
    _Y2,
    _close,
    _oracle,
    _spec)


class TestTheRangeFollowsAMove(helpers_of(_src.TestTheRangeFollowsAMove)):
    def test_y2_served(self):
        spec = _spec(_Y2, {"filter": _MOVES[0][1]})
        _close(_served_moved(spec, _MOVES[0][2]),
               _oracle(spec, _MOVES[0][3]), 1e-5)

    def test_x2_served(self):
        spec = _spec(_X2, {"filter": _RANGE[1]})
        _close(_served_moved(spec, _RANGE[2]), _oracle(spec, _RANGE[3]),
               1e-5)

    # Parametrized over both formats: written in test_second_axis_moves.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_panels = _src.TestTheRangeFollowsAMove.test_by_panels
    test_identity_move = _src.TestTheRangeFollowsAMove.test_identity_move
    test_y3 = _src.TestTheRangeFollowsAMove.test_y3


class TestFirstUsed(helpers_of(_src.TestFirstUsed)):
    # Parametrized over both formats: written in test_second_axis_moves.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_one_first_is_unchanged = _src.TestFirstUsed.test_axis_one_first_is_unchanged
    test_axis_one_second = _src.TestFirstUsed.test_axis_one_second
    test_options_follow_their_layer = _src.TestFirstUsed.test_options_follow_their_layer
    test_sides = _src.TestFirstUsed.test_sides


class TestHorizontalTitle(helpers_of(_src.TestHorizontalTitle)):
    # Parametrized over both formats: written in test_second_axis_moves.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_control = _src.TestHorizontalTitle.test_control
    test_two_layers = _src.TestHorizontalTitle.test_two_layers
    test_y2 = _src.TestHorizontalTitle.test_y2
