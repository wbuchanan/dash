"""The served application's tests of test_saved_filter_layers.py.

Split from test_saved_filter_layers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_saved_filter_layers.py.
"""
import pytest  # noqa: F401

import test_saved_filter_layers as _src
from split_helpers import helpers_of
from saved_filter_layers_helpers import _MOVES, _saved_after_move, _write
from test_saved_filter_layers import (
    Select,
    _DF,
    _DF_MISSING,
    _diff,
    _explain,
    _linked_layer_if_spec,
    _served_after_move,
    _served_doc,
    _spec,
    dr,
    pd,
    plot_for)

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestALinkedJitteredScatterServed(helpers_of(_src.TestALinkedJitteredScatterServed)):
    @pytest.mark.parametrize("qual,obs", [
        ({}, [1, 2, 5, 6, 7, 8, 9, 10]),
        ({"in_expr": "2/9"}, [2, 5, 6, 7, 8, 9]),
    ])
    def test_it_is_linked_and_draws_what_the_saved_page_draws(self, qual,
                                                               obs):
        t = self._T()
        doc = _served_doc(t._spec(None, qual), _DF_MISSING)
        sc = self._scatters(doc)
        assert sc["g1"].data_source is sc["g2"].data_source
        got = self._points(sc["g1"], self._rows(sc["g1"]))
        want = t._expected(obs)
        assert sorted(got) == obs
        assert all(got[o] == pytest.approx(want[o]) for o in want)

    def test_a_move_keeps_its_rows_where_they_were(self):
        from mode_parity_helpers import _fire, _widgets_of
        t = self._T()
        doc = _served_doc(t._spec({"filter": _MOVES[0][1]}), _DF_MISSING)
        g1 = self._scatters(doc)["g1"]
        before = self._points(g1, self._rows(g1))
        [w] = [w for w in _widgets_of(doc) if isinstance(w, Select)]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        g1 = self._scatters(doc)["g1"]
        after = self._points(g1, self._rows(g1))
        assert set(after) == {2, 6, 8, 10}
        assert all(after[o] == pytest.approx(before[o]) for o in after)


class TestAnUnlinkedJitteredScatterServed(helpers_of(_src.TestAnUnlinkedJitteredScatterServed)):
    def test_a_move_keeps_its_rows_where_they_were(self):
        from mode_parity_helpers import _fire, _widgets_of
        doc = _served_doc(self._spec({"filter": _MOVES[0][1]}), _DF_MISSING)
        g1 = self._S._scatters(doc)["g1"]
        before = self._S._points(g1, self._S._rows(g1))
        assert sorted(before) == [1, 2, 5, 6, 7, 8, 9, 10]
        [w] = [w for w in _widgets_of(doc) if isinstance(w, Select)]
        _fire(w, [v for v, lab in w.options if lab == "Foreign"][0])
        g1 = self._S._scatters(doc)["g1"]
        after = self._S._points(g1, self._S._rows(g1))
        assert set(after) == {2, 6, 8, 10}
        assert all(after[o] == pytest.approx(before[o]) for o in after), (
            {o: (before[o], after[o]) for o in after})


class TestTheOptionValueOfADate(helpers_of(_src.TestTheOptionValueOfADate)):
    def test_the_served_mask_still_selects_by_date(self):
        col = pd.Series(pd.to_datetime(["2001-12-31", "2002-01-01", None]))
        want = dr._dash_option_value(col[1])

        class W:
            _dash_var, _dash_ftype, _dash_sentinel = "d", "dropdown", "__all__"
            value = want

        assert list(dr._dash_frame_filter_mask(pd.DataFrame({"d": col}),
                                               [W()])) == [False, True, False]


class TestTheSavedPageAgreesWithTheServedApp(helpers_of(_src.TestTheSavedPageAgreesWithTheServedApp)):
    @pytest.mark.parametrize("layout", ["by", "graph-if"])
    def test_a_qualified_layer_in_a_linked_graph(self, layout):
        spec = _linked_layer_if_spec(layout)
        action = ("RangeSlider", (4500.0, 11385.0))
        saved = _saved_after_move(spec, action)
        served = _served_after_move(spec, action)[0]
        assert len(saved) == len(served), "figure counts differ"
        for i, (a, b) in enumerate(zip(saved, served)):
            diffs = _diff(a["glyphs"], b["glyphs"])
            assert not diffs, _explain(layout, f"figure {i} glyphs, saved "
                                               f"against served", diffs)


class TestTheTruthCheckHelpers(helpers_of(_src.TestTheTruthCheckHelpers)):
    def test_layer_rows_reads_both_modes(self):
        import filter_truth_check as ftc
        spec = _spec([plot_for("scatter")],
                     {"filter": "foreign, type(dropdown)"})
        spec["build_options"]["filters"] = [
            {"varname": "foreign", "type": "dropdown"}]
        sp, dp = _write(spec, _DF)
        assert ftc.layer_rows(sp, dp, [(0, 1.0)]) == {
            "saved": [[5]], "served": [[5]]}


class TestTheColourKeyHoldsThroughAMove(helpers_of(_src.TestTheColourKeyHoldsThroughAMove)):
    # Parametrized over both formats: written in test_saved_filter_layers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_colour_value_is_a_key_level = _src.TestTheColourKeyHoldsThroughAMove.test_every_colour_value_is_a_key_level
    test_the_colour_bar_spans_the_kept_rows = _src.TestTheColourKeyHoldsThroughAMove.test_the_colour_bar_spans_the_kept_rows
