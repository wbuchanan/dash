"""The served application's tests of test_rarea_gap.py.

Split from test_rarea_gap.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_rarea_gap.py.
"""
import pytest  # noqa: F401

import test_rarea_gap as _src
from split_helpers import helpers_of
from test_rarea_gap import (  # noqa: F401
    _SUBSET, _TOL, _dash_cover, _move_spec, _same_strokes, _served_figs,
    _served_move, _twoway_cover)


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    @pytest.mark.parametrize("pid", sorted(_SUBSET))
    def test_served_app(self, pid):
        rec, spec, df = _move_spec(pid)
        doc, _ = _served_move(spec, df, ("Select", "Foreign"))
        [fig] = _served_figs(doc)[:1]
        off = int((_dash_cover(fig) != _twoway_cover(rec)).sum())
        assert off <= _TOL, (pid, off)
        _same_strokes(fig, rec, pid)


class TestTheZeroAreaSpike(helpers_of(_src.TestTheZeroAreaSpike)):
    def test_a_move_that_makes_the_corner_served(self):
        """The served app's redraw leaves it out too."""
        rec, spec, df = self._corner_move_spec()
        doc, _w = _served_move(spec, df, ("Select", "Foreign"))
        [fig] = _served_figs(doc)[:1]
        self._check_inside(fig, rec, "R06", "served")

    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_center_and_outside_draw_it = _src.TestTheZeroAreaSpike.test_center_and_outside_draw_it
    test_inside_strokes_none_of_it = _src.TestTheZeroAreaSpike.test_inside_strokes_none_of_it


class TestTheClipTwin(helpers_of(_src.TestTheClipTwin)):
    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_layer_clips_inside_only = _src.TestTheClipTwin.test_the_layer_clips_inside_only


class TestTheClosingEdges(helpers_of(_src.TestTheClosingEdges)):
    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_twoway_s_closing_edges_are_drawn = _src.TestTheClosingEdges.test_twoway_s_closing_edges_are_drawn


class TestTheFill(helpers_of(_src.TestTheFill)):
    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_fill_is_twoway_s = _src.TestTheFill.test_the_fill_is_twoway_s


class TestTheOutline(helpers_of(_src.TestTheOutline)):
    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_outline_follows_the_polygon = _src.TestTheOutline.test_the_outline_follows_the_polygon


class TestTheStrokes(helpers_of(_src.TestTheStrokes)):
    # Parametrized over both formats: written in test_rarea_gap.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_strokes_are_twoway_s = _src.TestTheStrokes.test_the_strokes_are_twoway_s
