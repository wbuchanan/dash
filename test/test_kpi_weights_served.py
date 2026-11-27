"""The served application's tests of test_kpi_weights.py.

Split from test_kpi_weights.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_kpi_weights.py.
"""
import pytest  # noqa: F401

import test_kpi_weights as _src
from split_helpers import helpers_of
from test_kpi_weights import (  # noqa: F401
    _CARD_KINDS, _frame, _stats_for, _want, _wspec, hc4, truth)


class TestTheCardsRender(helpers_of(_src.TestTheCardsRender)):
    @pytest.mark.parametrize("kind", _CARD_KINDS)
    def test_served_card_text_is_statas(self, tmp_path, truth, kind):
        stats = _stats_for(kind)
        ns = hc4._served_app(tmp_path, _wspec(kind, stats), _frame(truth))
        got = hc4._served_cards(hc4._served_session(ns))
        sc = truth[kind]["all"]
        bad = [(s, got.get(hc4._kname(s)), _want(sc, s)) for s in stats
               if not hc4._agrees(got.get(hc4._kname(s), ""), _want(sc, s))]
        assert not bad, bad

    # Parametrized over both formats: written in test_kpi_weights.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_brush_keeps_the_weights = _src.TestTheCardsRender.test_a_brush_keeps_the_weights
    test_a_filter_move_keeps_the_weights = _src.TestTheCardsRender.test_a_filter_move_keeps_the_weights
