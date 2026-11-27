"""The served application's tests of test_filter_widgets_ext.py.

Split from test_filter_widgets_ext.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_widgets_ext.py.
"""
import pytest  # noqa: F401

import test_filter_widgets_ext as _src
from split_helpers import helpers_of
from test_filter_widgets_ext import (  # noqa: F401
    ButtonClick, ColumnDataSource, _F, _FOUR, _MASK_CASES, _py_mask,
    _resets, _saved, _saved_models, _saved_specs, _served,
    _served_filters, _spec, dr, pd)


class TestMulti(helpers_of(_src.TestMulti)):
    def test_type_multi_builds_a_multichoice_in_both_modes(self, tmp_path):
        spec = _spec([{"varname": "rep", "type": "multi"}])
        r, msgs = _saved(tmp_path, spec)
        assert [type(w).__name__ for w in r.filter_widgets] == [
            "MultiChoice"], msgs
        doc = _served(tmp_path, spec)
        assert [type(w).__name__ for w in _served_filters(doc)] == [
            "MultiChoice"]
        for w in (r.filter_widgets[0], _served_filters(doc)[0]):
            assert w.value == [] and w.placeholder == "All"

    def test_options_are_labels_and_values_strings(self, tmp_path):
        spec = _spec([{"varname": "foreign", "type": "multi"}])
        r, _ = _saved(tmp_path, spec)
        doc = _served(tmp_path, spec)
        want = [("0.0", "Domestic"), ("1.0", "Foreign")]
        for w in (r.filter_widgets[0], _served_filters(doc)[0]):
            assert [tuple(o) for o in w.options] == want
        [row] = _saved_specs(r)
        assert row["type"] == "multi"
        assert row["multi_values"] == {"0.0": 0.0, "1.0": 1.0}


class TestTheServedMask(helpers_of(_src.TestTheServedMask)):
    @pytest.mark.parametrize("case", sorted(_MASK_CASES))
    def test_python_agrees_with_the_script(self, case):
        spec, value, want = _MASK_CASES[case]
        assert _py_mask(spec, value) == want


class TestDirection(helpers_of(_src.TestDirection)):
    def test_rtl_reaches_slider_and_range_in_both_modes(self, tmp_path):
        spec = _spec([{"varname": "price", "type": "slider",
                       "direction": "rtl"},
                      {"varname": "weight", "type": "range",
                       "direction": "rtl"}])
        r, _ = _saved(tmp_path, spec)
        doc = _served(tmp_path, spec)
        for ws in (r.filter_widgets, _served_filters(doc)):
            assert sorted(type(w).__name__ for w in ws) == [
                "RangeSlider", "Slider"]
            assert [w.direction for w in ws] == ["rtl", "rtl"]
        # A date slider takes it too.
        col = pd.Series(pd.to_datetime(["2001-01-02", "2001-03-01"]))
        w, _ = dr._dash_filter_widget("range", "d", col, "d",
                                      date_kind="td", direction="rtl")
        assert type(w).__name__ == "DateRangeSlider" and w.direction == "rtl"


class TestTheResetButton(helpers_of(_src.TestTheResetButton)):
    def test_present_when_a_filter_exists_absent_otherwise(self, tmp_path):
        r, _ = _saved(tmp_path, _spec(_FOUR))
        [btn] = _resets(_saved_models(r))
        assert btn.label == "Reset filters"
        doc = _served(tmp_path, _spec(_FOUR))
        [sbtn] = _resets(doc.select({"type": object}))
        assert sbtn.label == "Reset filters"
        r, _ = _saved(tmp_path, _spec([]))
        assert _resets(_saved_models(r)) == []
        doc = _served(tmp_path, _spec([]))
        assert _resets(doc.select({"type": object})) == []

    def test_served_reset_runs_one_move(self, tmp_path):
        doc = _served(tmp_path, _spec(_FOUR))
        ws = {w._dash_var: w for w in _served_filters(doc)}
        [btn] = _resets(doc.select({"type": object}))
        src = next(m for m in doc.select({"type": ColumnDataSource})
                   if "weight" in m.data and "mpg" in m.data
                   and len(m.data["mpg"]) == len(_F))
        n0 = len(src.data["mpg"])
        ws["rep"].value = 3.0
        ws["foreign"].value = ["1.0"]
        assert len(src.data["mpg"]) < n0
        writes = []
        doc.on_change(lambda ev: writes.append(ev))
        btn._trigger_event(ButtonClick(btn))
        assert ws["rep"].value == ws["rep"]._dash_initial
        assert ws["foreign"].value == []
        assert len(src.data["mpg"]) == n0
        # One recompute: the source is written once, not once per widget.
        data_writes = [e for e in writes
                       if getattr(e, "model", None) is src
                       and getattr(e, "attr", None) == "data"]
        assert len(data_writes) == 1, len(data_writes)
