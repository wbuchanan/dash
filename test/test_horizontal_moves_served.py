"""The served application's tests of test_horizontal_moves.py.

Split from test_horizontal_moves.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_horizontal_moves.py.
"""
import pytest  # noqa: F401

import test_horizontal_moves as _src
from split_helpers import helpers_of
from test_horizontal_moves import (  # noqa: F401
    MODES, _H, _all_turned, _figs, _kept, _mismatches, _moved,
    _turned_classes, plot_for, sf, tp)

pytestmark = pytest.mark.batch


class TestAfterASavedMove(helpers_of(_src.TestAfterASavedMove)):
    def test_turned_bars_keep_their_ends_on_the_axis(self):
        """Guard (TR-55.2): after a saved dropdown move the y range covers
        every kept bar's y +- height/2 and equals the served re-finish."""
        spec = tp._spec([plot_for("bar", _H)],
                        {"filter": sf._MOVES[0][1]})
        figs = {m: _moved(spec, sf._MOVES[0][2], m) for m in MODES}
        f = figs["saved"][0]
        [hb] = [r for r in f.renderers if type(r.glyph).__name__ == "HBar"]
        h = float(hb.glyph.height)
        ys = [float(y) for y in hb.data_source.data[hb.glyph.y]]
        lo, hi = sorted((f.y_range.start, f.y_range.end))
        assert ys and lo <= min(ys) - h / 2 and hi >= max(ys) + h / 2
        s = figs["served"][0]
        assert (f.y_range.start, f.y_range.end) == pytest.approx(
            (s.y_range.start, s.y_range.end))


class TestAfterAServedMove(helpers_of(_src.TestAfterAServedMove)):
    def test_a_turned_layer_stays_turned(self):
        """Guard: each of the 24 turned types after a served dropdown move
        equals a fresh served build on the kept rows, and keeps its turned
        glyph classes."""
        label, filt, action, oracle = sf._MOVES[0]
        spec = _all_turned(filt)
        before = _turned_classes(_figs(spec, "served"))
        after = _moved(spec, action, "served")
        bad = _mismatches(after, _kept(spec, oracle, "served"), label)
        assert _turned_classes(after) == before
        assert not bad, bad
