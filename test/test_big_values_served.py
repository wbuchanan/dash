"""The served application's tests of test_big_values.py.

Split from test_big_values.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_big_values.py.
"""
import pytest  # noqa: F401

import test_big_values as _src
from split_helpers import helpers_of
from test_big_values import (  # noqa: F401
    T, _CLASS, _saved, plot_for, tov)


class TestTheRenderer(helpers_of(_src.TestTheRenderer)):
    @pytest.mark.parametrize("value", sorted(_CLASS))
    def test_a_marker_label_position_is_noted_and_drawn_at_12(self, value):
        # dash.ado passes mlabposition() through as typed; twoway notes it
        # once in its clockdir sentence and draws the labels at 12
        # (big_values_truth.json mlabposition: equal_to 12), in both modes.
        assert "12" in T["mlabposition"][value]["equal_to"]
        assert len(T["mlabposition"][value]["notes"]) == 1
        lab = {"mlabel": "make"}
        fp_ref, _ = _saved([plot_for("scatter", dict(lab, mlabposition="12"))],
                           None)
        fp, _ = _saved([plot_for("scatter", dict(lab, mlabposition=value))],
                       None)
        assert fp == fp_ref
        _, _, std_w, srv_w = tov._both(
            [plot_for("scatter", dict(lab, mlabposition=value))])
        for warns in (std_w, srv_w):
            assert tov._class_count(warns, value, "clockdir") == 1, warns


class TestTheLegendClock(helpers_of(_src.TestTheLegendClock)):
    # Parametrized over both formats: written in test_big_values.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unread_position_is_drawn_at_12 = _src.TestTheLegendClock.test_an_unread_position_is_drawn_at_12


class TestTheMsizeBound(helpers_of(_src.TestTheMsizeBound)):
    # Parametrized over both formats: written in test_big_values.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_as_msize_0_in_silence = _src.TestTheMsizeBound.test_drawn_as_msize_0_in_silence
