"""The served application's tests of test_filter_widgets_ext.py.

Split from test_filter_widgets_ext.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_widgets_ext.py.
"""
import pytest  # noqa: F401

import test_filter_widgets_ext as _src
from split_helpers import helpers_of
from filter_widgets_ext_helpers import (
    _F,
    _saved,
    _served,
    _served_filters,
    _spec)
from test_filter_widgets_ext import (
    ButtonClick,
    ColumnDataSource,
    _FOUR,
    _MASK_CASES,
    _py_mask,
    _resets,
    _saved_models,
    _saved_specs,
    dr,
    pd)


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

    def test_a_nan_in_a_text_column_is_a_missing_text(self):
        """The served mask is the page's dash_filter_mask, run through
        dash_filter_mask_bits on what the saved page holds: a float NaN or
        None in a text column is a missing text, "" -- kept by "(missing)",
        never by the value "nan" -- as the saved page reads its null."""
        import math

        class W:
            _dash_var, _dash_ftype, _dash_sentinel = "s", "dropdown", "__all__"
            _dash_missing = "__missing__"

            def __init__(self, value):
                self.value = value

        df = pd.DataFrame({"s": ["a", math.nan, None, "", "nan", "NaN"]})
        orig = {"s": ["a", None, None, "", "nan", "NaN"]}
        spec = {"varname": "s", "type": "dropdown", "sentinel": "__all__",
                "missing_sentinel": "__missing__", "numeric": False}
        for value, want in (("nan", [0, 0, 0, 0, 1, 0]),
                            ("NaN", [0, 0, 0, 0, 0, 1]),
                            ("__missing__", [0, 1, 1, 1, 0, 0]),
                            ("a", [1, 0, 0, 0, 0, 0])):
            got = dr._dash_frame_filter_mask(df, [W(value)]).tolist()
            page = dr._dash_js("dash_filter_mask", orig, [spec],
                               [{"value": value}], None)
            assert got == [bool(x) for x in want] == page, value

    def test_a_column_named_like_an_object_key_is_data(self):
        """Stata names __proto__ and constructor are columns like any
        other on their way to the page (dash_filter_mask_bits)."""
        class W:
            _dash_sentinel = "__all__"

            def __init__(self, var, kind, value):
                self._dash_var, self._dash_ftype, self.value = var, kind, value

        df = pd.DataFrame({"__proto__": ["a", "b", "a"],
                           "constructor": [1.0, 2.0, 3.0]})
        got = dr._dash_frame_filter_mask(df, [W("__proto__", "dropdown", "a")])
        assert got.tolist() == [True, False, True]
        got = dr._dash_frame_filter_mask(df, [
            W("__proto__", "dropdown", "a"),
            W("constructor", "range", (2.0, 3.0))])
        assert got.tolist() == [False, False, True]

    @pytest.mark.parametrize("unit", ["tw", "tm", "tq", "th", "ty"])
    def test_a_period_range_compares_stata_periods(self, unit):
        """A period range's column is read in Stata's periods by the page's
        dash_stata_value_of, the build's _dash_period_values
        (dash_date_units) giving the same periods: the edges of Stata's
        dates (01jan0100, 31dec9999, its noon), the epoch, a time of day,
        past the range and missing."""
        import numpy as np
        days = ["0100-01-01", "0100-12-31", "1959-12-31", "1960-01-01",
                "1960-01-07", "1960-01-08", "1999-12-31", "2000-01-01",
                "2000-07-01", "9999-01-01", "9999-12-31"]
        ms = list(pd.to_datetime(days).values.astype("datetime64[ms]")
                  .astype(np.int64).astype(float))
        ms += [ms[-1] + 43_200_000.0, ms[3] + 1.0, ms[-1] + 86_400_000.0,
               ms[0] - 1.0, float("nan")]
        per = dr._dash_period_values(np.array(ms), unit)
        fin = per[np.isfinite(per)]
        lo, hi = float(np.percentile(fin, 25)), float(np.percentile(fin, 90))

        class W:
            _dash_var, _dash_ftype, _dash_unit = "d", "range", unit
            value, start, end = (lo, hi), float(fin.min()), float(fin.max())

        got = dr._dash_frame_filter_mask(pd.DataFrame({"d": ms}), [W()])
        with np.errstate(invalid="ignore"):
            want = (per >= lo) & (per <= hi)
        assert got.tolist() == want.tolist()
        assert 0 < int(want.sum()) < len(ms)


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
