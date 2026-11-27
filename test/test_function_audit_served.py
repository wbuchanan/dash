"""The served application's tests of test_function_audit.py.

Split from test_function_audit.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_function_audit.py.
"""
import pytest  # noqa: F401

import test_function_audit as _src
from test_function_audit import (  # noqa: F401  (fixtures of the reused tests)
    mode_ns)
from split_helpers import helpers_of
from test_function_audit import (  # noqa: F401
    Document, Plot, _DASH, _LE, _Q, _STATA_QUALIFIER_TRUTH, _app,
    _epoch_ms, _kpi, _renderers, _rows_of, _saved, _saved_cards,
    _served, _served_cards, _spec, cb, math, pd, warnings)


class TestQualifierFunctionsSelectStatasRows(helpers_of(_src.TestQualifierFunctionsSelectStatasRows)):
    @pytest.mark.parametrize("expr,keep", _STATA_QUALIFIER_TRUTH)
    def test_the_served_card_counts_statas_rows(self, tmp_path, expr, keep):
        want = sum(_Q["w"][i] for i in _rows_of(keep))
        spec = _spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
                     kpis=[_kpi("k1", "sum", "w", if_expr=expr)])
        doc, _w = _served(tmp_path, spec, _Q)
        assert _served_cards(doc)["k1"] == f"{want:g}", expr

    def test_a_served_graph_draws_the_rows_inlist_keeps(self, tmp_path):
        spec = _spec([{"type": "scatter", "yvar": "w", "xvar": "weight",
                       "options": {}}], if_expr="inlist(x, 1, 4)")
        doc, _w = _served(tmp_path, spec, _Q)
        (rend,) = _renderers(doc.select({"type": Plot}))
        drawn = sorted(rend.data_source.data["w"])
        assert drawn == sorted(_Q["w"][i] for i in _rows_of({1.0, 4.0}))

    def test_string_arguments_are_data_in_both_modes(self, tmp_path):
        df = _Q.copy()
        df["make"] = ["AMC", "BMW", "Buick, Inc", "AMC", "Ford"] * 2
        spec = _spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
                     kpis=[_kpi("k1", "sum", "w",
                                if_expr='inlist(make, "AMC", "Buick, Inc")')])
        want = sum(df["w"][i] for i in range(10)
                   if df["make"][i] in ("AMC", "Buick, Inc"))
        r, _w = _saved(tmp_path, spec, df, strings=("make",))
        doc, _w2 = _served(tmp_path, spec, df, strings=("make",))
        assert _saved_cards(r)["k1"] == f"{want:g}"
        assert _served_cards(doc)["k1"] == f"{want:g}"

    def test_a_call_inside_the_arguments_runs_in_neither_mode(self, tmp_path):
        """Adversarial, injection: the rewrite happens BEFORE the whitelist,
        so a call smuggled into an argument must still be refused -- and
        refused means not run: the file it would create must not exist."""
        canary = tmp_path / "pwned"
        expr = "inlist(x, 1, open(%r, 'w'))" % str(canary)
        spec = _spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
                     kpis=[_kpi("k1", "sum", "w", if_expr=expr)])
        r, sw = _saved(tmp_path, spec, _Q)
        doc, vw = _served(tmp_path, spec, _Q)
        assert not canary.exists()
        # Refused, the qualifier is not applied, and the user is told.
        everything = f"{_Q['w'].sum():g}"
        assert _saved_cards(r)["k1"] == everything
        assert _served_cards(doc)["k1"] == everything
        for ws in (sw, vw):
            assert any("if_expr filter skipped" in w for w in ws), ws

    def test_an_enormous_inlist_is_refused_not_recursed(self, tmp_path):
        """Adversarial, exhaustion: a hand-written spec can carry an
        inlist() of any length, and its rewrite is an OR chain as deep as
        the list is long.  It must be refused quickly, in both modes, not
        crash pandas' recursive evaluator."""
        import time
        expr = "inlist(x, %s)" % ", ".join(["1"] * 5000)
        spec = _spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
                     kpis=[_kpi("k1", "sum", "w", if_expr=expr)])
        t0 = time.monotonic()
        r, sw = _saved(tmp_path, spec, _Q)
        doc, vw = _served(tmp_path, spec, _Q)
        assert time.monotonic() - t0 < 60
        everything = f"{_Q['w'].sum():g}"
        assert _saved_cards(r)["k1"] == everything
        assert _served_cards(doc)["k1"] == everything


class TestColorCutsPutEachPointInItsLabelledBin(helpers_of(_src.TestColorCutsPutEachPointInItsLabelledBin)):
    def test_the_served_scatter_colours_the_same_bins(self, tmp_path):
        df = pd.DataFrame({"mpg": [12.0, 20.0, 20.5, 30.0, 35.0],
                           "weight": [1.0, 2.0, 3.0, 4.0, 5.0]})
        plot = {"type": "scatter", "yvar": "weight", "xvar": "mpg",
                "options": {"colorvar": "mpg", "colorcuts": "20 30"}}
        doc, _w = _served(tmp_path, _spec([plot]), df)
        # WP-29 P0.16: the missing sentinel is None / the colour column is named under __dash_cvar.
        (rend,) = cb.colour_renderers(doc)
        data = rend.data_source.data
        pairs = sorted(zip(data["mpg"], data[cb.colour_field(rend)]))
        assert pairs == [(12.0, f"{_LE}20"), (20.0, f"{_LE}20"),
                         (20.5, f"20{_DASH}30"), (30.0, f"20{_DASH}30"),
                         (35.0, ">30")]


class TestColorLevelsPutEachPointInItsLabelledBin(helpers_of(_src.TestColorLevelsPutEachPointInItsLabelledBin)):
    def test_the_served_scatter_colours_the_same_bins(self, tmp_path):
        df = pd.DataFrame({"mpg": [10.0, 14.0, 15.0, 16.0, 20.0],
                           "weight": [1.0, 2.0, 3.0, 4.0, 5.0]})
        plot = {"type": "scatter", "yvar": "weight", "xvar": "mpg",
                "options": {"colorvar": "mpg", "colornlevels": "2"}}
        doc, _w = _served(tmp_path, _spec([plot]), df)
        # WP-29 P0.16: the missing sentinel is None / the colour column is named under __dash_cvar.
        (rend,) = cb.colour_renderers(doc)
        data = rend.data_source.data
        a, b = f"10{_DASH}15", f"15{_DASH}20"
        assert sorted(zip(data["mpg"], data[cb.colour_field(rend)])) == [
            (10.0, a), (14.0, a), (15.0, a), (16.0, b), (20.0, b)]


class TestTheServedDownloadWritesCalendarDates(helpers_of(_src.TestTheServedDownloadWritesCalendarDates)):
    _CASES = _src.TestTheServedDownloadWritesCalendarDates._CASES

    @pytest.mark.parametrize("fmt,values,dates", _CASES)
    def test_each_period_is_its_first_day(self, tmp_path, fmt, values,
                                          dates):
        got = self._download(tmp_path, fmt, values)
        assert got == [_epoch_ms(y, m) for y, m in dates]

    def test_a_week_is_counted_from_the_first_of_january(self, tmp_path):
        # Stata's weeks restart every year: 1960w2 is 8 January, and
        # 1961w1 (value 52) is 1 January 1961.
        got = self._download(tmp_path, "%tw", [1.0, 52.0])
        assert got == [_epoch_ms(1960, 1, 8), _epoch_ms(1961, 1, 1)]

    def test_a_missing_or_absurd_date_is_empty_not_an_error(self, tmp_path):
        """Hostile data: a missing month and one far past pandas' range
        convert to nothing, and the download still works."""
        got = self._download(tmp_path, "%tm", [0.0, float("nan"), 1e15])
        assert got[0] == _epoch_ms(1960, 1)
        assert all(v is None or (isinstance(v, float) and math.isnan(v))
                   for v in got[1:]), got


class TestAnUnknownFilterTypeIsNamedInBothModes:
    """``_dash_warn_filter_type``.

    Audit: never served -- the app calls it for a filter whose type() it
    cannot build, and no test had given the app one.  Mutation: body
    skipped (no warning; the widget is still left out)."""

    def _spec(self, ftype):
        return _spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
                     build_options={"filters": [{"varname": "mpg",
                                                 "type": ftype}]})

    def test_both_modes_say_so_in_the_same_words(self, tmp_path):
        _r, sw = _saved(tmp_path, self._spec("checkbox"), _Q)
        _doc, vw = _served(tmp_path, self._spec("checkbox"), _Q)
        # Flipped (WP-31 H2f): the three types were the list until
        # type(multi).
        want = ("dash: filter(mpg, type(checkbox)): type() must be one of "
                "dropdown, range, slider, multi; no widget was built.")
        assert want in sw
        assert want in vw

    def test_no_widget_is_served_for_it(self, tmp_path):
        from bokeh.models import Select, Slider, RangeSlider
        doc, _w = _served(tmp_path, self._spec("checkbox"), _Q)
        assert not list(doc.select({"type": Select}))
        assert not list(doc.select({"type": Slider}))
        assert not list(doc.select({"type": RangeSlider}))

    def test_markup_in_the_type_is_not_echoed_raw(self, tmp_path):
        """Hostile: the type is echoed into a warning the Stata log shows;
        a control character or a newline must not reach it as written."""
        _doc, vw = _served(tmp_path, self._spec("x\nFAKE LINE\x1b[31m"), _Q)
        hits = [w for w in vw if "type() must be one of" in w]
        assert hits, vw
        assert all("\n" not in w and "\x1b" not in w for w in hits), hits


class TestAMalformedImmediateRecordIsRefusedServedToo(helpers_of(_src.TestAMalformedImmediateRecordIsRefusedServedToo)):
    @pytest.mark.parametrize("ptype,values,why", [
        ("scatteri", [[1.0, "a"]], "has a coordinate that is not a number"),
        ("scatteri", [[1.0, 2.0, "label", 3, "extra"]], "is not one"),
        ("scatteri", [[True, 2.0]], "has a coordinate that is not a number"),
        ("pcarrowi", [[0.0, 0.0, 1.0]], "is not one"),
        ("pci", [["0; import os", 0.0, 1.0, 1.0]],
         "has a coordinate that is not a number"),
    ])
    def test_both_modes_refuse_it_in_the_same_words(self, tmp_path, ptype,
                                                    values, why):
        names = "y, x" if ptype == "scatteri" else "y1, x1, y2, x2"
        want = (f"dash: {ptype} records are [{names}], then an optional "
                f"label and clock position; ")
        spec = _spec([{"type": ptype, "values": values, "options": {}}])
        with pytest.raises(RuntimeError) as saved:
            _saved(tmp_path, spec, _Q)
        ns, _w = _app(tmp_path, spec, _Q)
        with pytest.raises(ValueError) as served:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ns["make_document"](Document())
        for msg in (str(saved.value), str(served.value)):
            assert want in msg, msg
            assert why in msg, msg

    def test_a_control_character_is_not_echoed_raw(self, tmp_path):
        """Hostile: the refused record is echoed into the error the Stata
        log shows; an escape sequence or a newline must not reach it."""
        spec = _spec([{"type": "scatteri",
                       "values": [[1.0, "\x1b[31m\nFAKE", 3, 4, 5]],
                       "options": {}}])
        ns, _w = _app(tmp_path, spec, _Q)
        with pytest.raises(ValueError) as served:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ns["make_document"](Document())
        msg = str(served.value)
        assert "\x1b" not in msg and "\n" not in msg, msg


class TestAColourKeyDoesNotWidenTheFirstAxis(helpers_of(_src.TestAColourKeyDoesNotWidenTheFirstAxis)):
    # Parametrized over both formats: written in test_function_audit.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colour_key_swatch_is_not_ranged_over = _src.TestAColourKeyDoesNotWidenTheFirstAxis.test_a_colour_key_swatch_is_not_ranged_over


class TestARangeReadsAsARange(helpers_of(_src.TestARangeReadsAsARange)):
    # Parametrized over both formats: written in test_function_audit.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_source_short_of_y2_is_not_a_range = _src.TestARangeReadsAsARange.test_a_source_short_of_y2_is_not_a_range
    test_three_rows_x_then_the_bounds = _src.TestARangeReadsAsARange.test_three_rows_x_then_the_bounds
    test_unnamed_variables_fall_back_to_the_role = _src.TestARangeReadsAsARange.test_unnamed_variables_fall_back_to_the_role


class TestTooltipPrecisionFollowsTheSpread(helpers_of(_src.TestTooltipPrecisionFollowsTheSpread)):
    # Parametrized over both formats: written in test_function_audit.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bins_tooltip_carries_it = _src.TestTooltipPrecisionFollowsTheSpread.test_a_bins_tooltip_carries_it
    test_a_constant_column_is_read_against_its_value = _src.TestTooltipPrecisionFollowsTheSpread.test_a_constant_column_is_read_against_its_value
    test_about_four_significant_figures = _src.TestTooltipPrecisionFollowsTheSpread.test_about_four_significant_figures
    test_nothing_finite_to_spread_over = _src.TestTooltipPrecisionFollowsTheSpread.test_nothing_finite_to_spread_over
