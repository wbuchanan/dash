"""The served application's tests of test_join_order.py.

Split from test_join_order.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_join_order.py.
"""
import pytest  # noqa: F401

import test_join_order as _src
from split_helpers import helpers_of
from join_order_helpers import (
    _FOREIGN,
    _saved,
    _saved_figs,
    _served,
    _served_figs,
    _served_module,
    _served_move)
from test_join_order import (
    HoverTool,
    _A,
    _FOREIGN_BY_PRICE,
    _FOREIGN_DATA,
    _JOIN,
    _joined,
    _key_spec,
    _move_spec,
    _obs,
    _orders_cases,
    _record_case,
    _truth,
    _with,
    json,
    tp)

pytestmark = pytest.mark.batch


class TestTakingTheSortColumnsOut(helpers_of(_src.TestTakingTheSortColumnsOut)):
    def test_labels_and_formats_lose_the_column(self):
        df = _with(_A, __dashs1=range(1, 9))
        spec = _key_spec()
        spec["build_options"]["formats"] = {"__dashs1": "%9.0g"}
        r = _saved(spec, df)
        for where in (list(r.df.columns), list(r.variable_labels),
                      list(r.value_label_names), list(r.formats),
                      list(r.numeric_formats), list(r.storage_types),
                      list(r.string_vars)):
            assert not [c for c in where if str(c).startswith("__dashs")]
        mod, _ = _served_module(spec, df)
        _sp, sdf, meta = mod._load_spec_and_data()
        assert not [c for c in sdf.columns if str(c).startswith("__dashs")]
        for k in ("var_labels", "val_label_names", "type_is_str",
                  "date_vars", "storage_types"):
            assert not [c for c in (meta.get(k) or {})
                        if str(c).startswith("__dashs")], k
        assert list(meta["sort_keys"]) == ["__dashs1"]


class TestBothModesJoinAsTwowayDoes(helpers_of(_src.TestBothModesJoinAsTwowayDoes)):
    @pytest.mark.parametrize("rec", _orders_cases())
    def test_saved_and_served_match_twoway(self, rec):
        if rec is None:
            _truth()
        spec, df, xvar = _record_case(rec)
        saved = [_obs(xs, _A, xvar) for f in _saved_figs(_saved(spec, df))
                 for xs in _joined(f, xvar)]
        served = [_obs(xs, _A, xvar) for f in _served_figs(_served(spec, df))
                  for xs in _joined(f, xvar)]
        assert saved and served
        for got in saved:
            assert got == rec["obs"], ("saved", got, rec["obs"])
        assert saved == served


class TestAFilterMoveKeepsTheJoinOrder(helpers_of(_src.TestAFilterMoveKeepsTheJoinOrder)):
    @pytest.mark.parametrize("keyed", [False, True], ids=["data", "key"])
    @pytest.mark.parametrize("ptype", _JOIN)
    def test_served_app(self, ptype, keyed):
        spec, df = _move_spec(ptype, keyed)
        doc, _ = _served_move(spec, df, _FOREIGN)
        got = [xs for f in _served_figs(doc) for xs in _joined(f, "weight")]
        assert got
        want = _FOREIGN_BY_PRICE if keyed else _FOREIGN_DATA
        for xs in got:
            assert xs == want, (ptype, xs)


class TestTheSortColumnsNeverReachTheUser(helpers_of(_src.TestTheSortColumnsNeverReachTheUser)):
    def test_not_in_a_tooltip(self):
        r = _saved(self._spec(), self._df(), labels=True)
        doc = _served(self._spec(), self._df(), labels=True)
        tips = []
        for fig in _saved_figs(r) + _served_figs(doc):
            for t in fig.select({"type": HoverTool}):
                tips.append(json.dumps(t.tooltips, default=str))
        assert tips
        assert not [t for t in tips if "__dashs" in t]

    def test_not_among_a_filters_choices(self):
        doc = _served(self._spec(), self._df(), labels=True)
        wid = tp._widgets_of(doc)
        assert wid
        for w in wid:
            assert "__dashs" not in json.dumps(
                getattr(w, "options", []), default=str)
            assert not str(getattr(w, "_dash_var", "")).startswith("__dashs")

    def test_not_in_the_served_document_at_all(self):
        doc = _served(self._spec(), self._df(), labels=True)
        text = json.dumps(doc.to_json(), default=str)
        assert "__dashs" not in text

    def test_not_in_a_note_or_axis(self):
        _r, msgs, _p = _saved(self._spec(), self._df(), labels=True,
                              page=True)
        doc, smsgs = _served(self._spec(), self._df(), labels=True,
                             msgs=True)
        assert not [m for m in msgs + smsgs if "__dashs" in m]
        for fig in _saved_figs(_r) + _served_figs(doc):
            for ax in list(fig.xaxis) + list(fig.yaxis):
                assert "__dashs" not in str(ax.axis_label or "")


class TestByPanelsJoinInDataOrder(helpers_of(_src.TestByPanelsJoinInDataOrder)):
    # Parametrized over both formats: written in test_join_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by = _src.TestByPanelsJoinInDataOrder.test_by
    test_by_total = _src.TestByPanelsJoinInDataOrder.test_by_total
    test_by_total_missing = _src.TestByPanelsJoinInDataOrder.test_by_total_missing


class TestRangeBoundsKeepTheirOwnRows(helpers_of(_src.TestRangeBoundsKeepTheirOwnRows)):
    # Parametrized over both formats: written in test_join_order.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_move_that_empties_one_bound = _src.TestRangeBoundsKeepTheirOwnRows.test_a_move_that_empties_one_bound
    test_rline_bounds = _src.TestRangeBoundsKeepTheirOwnRows.test_rline_bounds
