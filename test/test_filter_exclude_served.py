"""The served application's tests of test_filter_exclude.py.

Split from test_filter_exclude.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_exclude.py.
"""
import pytest  # noqa: F401

import test_filter_exclude as _src
from split_helpers import helpers_of
from filter_exclude_helpers import _MOVES, _graph, _saved, _spec
from test_filter_exclude import _ALL, _KEPT, _PARITY, _ordered, _served


class TestTheServedAppLeavesAnExcludedGraphAlone(helpers_of(_src.TestTheServedAppLeavesAnExcludedGraphAlone)):
    @pytest.mark.parametrize("order", ["excluded_first", "excluded_second"])
    @pytest.mark.parametrize("ftype", ["dropdown", "range", "slider"])
    def test_whatever_order_the_graphs_came_in(self, tmp_path, ftype, order):
        spec = _spec(_ordered(order), ftype, ["g1"])
        before, after = _served(tmp_path, spec, ftype, _MOVES[ftype][1])
        assert before == {"g1": _ALL, "g2": _ALL}
        assert after == {"g1": _ALL, "g2": _KEPT}

    @pytest.mark.parametrize("ftype", ["dropdown", "range", "slider"])
    def test_an_excluded_link_group_is_left_alone(self, tmp_path, ftype):
        spec = _spec([_graph("g1"), _graph("g2"), _graph("g3")], ftype,
                     ["g1", "g2"], link="g1 g2")
        _, after = _served(tmp_path, spec, ftype, _MOVES[ftype][1])
        assert after == {"g1": _ALL, "g2": _ALL, "g3": _KEPT}


class TestBothModesAgree(helpers_of(_src.TestBothModesAgree)):
    @pytest.mark.parametrize("case", sorted(_PARITY))
    def test_the_rows_after_a_move(self, tmp_path, case):
        graphs, ftype, excl, link = _PARITY[case]
        spec = _spec(graphs(), ftype, excl, link)
        value = _MOVES[ftype][1]
        s_before, s_after, _, _ = _saved(tmp_path, spec, value)
        v_before, v_after = _served(tmp_path, spec, ftype, value)
        assert s_before == v_before
        assert s_after == v_after, "saved %s, served %s" % (s_after, v_after)
