"""The served application's tests of test_contour_key_moves.py.

Split from test_contour_key_moves.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_key_moves.py.
"""
import pytest  # noqa: F401

import test_contour_key_moves as _src
from split_helpers import helpers_of
from contour_key_moves_helpers import _level_legend
from test_contour_key_moves import (
    _FOLLOWING,
    _bar,
    _contour,
    _spec,
    cj,
    hm,
    sf)


class TestServed(helpers_of(_src.TestServed)):
    @pytest.mark.parametrize("rule", sorted(_FOLLOWING))
    def test_the_bar_follows_the_move(self, rule):
        opts, go = _FOLLOWING[rule]
        _l, filt, action, oracle = sf._MOVES[0]
        df = cj._page_df()
        spec = _spec("contour", opts, go, filt)
        doc, after = hm._served_moved(spec, action, df)
        kept = hm._kept(spec, oracle, "served", df=df)
        b, k = _bar(after), _bar(kept)
        cr, kcr = _contour(after), _contour(kept)
        nband = len(cr.fill_renderer.data_source.data["xs"])
        # the bar's level count matches the bands (BokehJS asserts it)
        assert len(b.levels) == nband + 1
        assert list(b.levels[1:-1]) == pytest.approx(list(k.levels[1:-1]))
        assert list(kcr.levels[1:-1]) == list(k.levels[1:-1])
        e0, e1 = b.levels[0], b.levels[-1]
        assert list(b.ticker.ticks) == [t for t in k.ticker.ticks
                                         if e0 <= t <= e1]
        assert {float(t): v for t, v in b.major_label_overrides.items()} \
            == {float(t): v for t, v in k.major_label_overrides.items()
                if e0 <= float(t) <= e1}


class TestTheLevelLegendFollows(helpers_of(_src.TestTheLevelLegendFollows)):
    def test_served(self):
        spec, action, oracle, df = self._case()
        _doc, after = hm._served_moved(spec, action, df)
        kept = hm._kept(spec, oracle, "served", df=df)
        want = _level_legend(kept)
        assert want
        assert _level_legend(after) == want


class TestTheLevelLabelsAreText(helpers_of(_src.TestTheLevelLabelsAreText)):
    # Parametrized over both formats: written in test_contour_key_moves.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_label_is_a_value = _src.TestTheLevelLabelsAreText.test_each_label_is_a_value
