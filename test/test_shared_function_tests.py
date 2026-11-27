"""The active named tests of functions whose first named test exercises
the suspended served application (ARCH-1 follow-up, 27nov2026).

The saved page runs each of these functions too.  Its named test in
test/function_test_map.py compared both modes in one test, so it is
switched off with the served application (scripts/served_tests.py) and
the function was left with no named test that runs.  Each test here checks
the function on its own or through the saved page, and the map names it.
Nothing here builds, loads or draws the served application.
"""
import argparse
import json
import math
import os
import sys
import types
import warnings

import numpy as np
import pandas as pd
import pytest
from bokeh.layouts import column
from bokeh.models import (BooleanFilter, Button, CDSView, ColorBar,
                          ColumnDataSource, CustomJS, DataTable, Div,
                          GridPlot, IndexFilter, Legend, LegendItem,
                          LinearColorMapper, LogColorMapper, MultiChoice,
                          RangeSlider, Select, Slider, Tabs)
from bokeh.plotting import figure

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import make_data_json, render_models  # noqa: E402


# ---------------------------------------------------------------------------
# One saved page from a spec
# ---------------------------------------------------------------------------

def _sc(**options):
    return {"type": "scatter", "yvar": "mpg", "xvar": "weight",
            "options": dict(options)}


def _graph(name, plots, go=None, **keys):
    g = {"plots": plots, "graph_options": dict(go or {}, name=name),
         "if_expr": "", "in_expr": ""}
    g.update(keys)
    return g


def _spec(graphs, kpis=(), **build):
    bo = {"layout": "auto", "link": "", "filter": "", "title": "",
          "subtitle": "", "tabs": "", "filter_position": "top",
          "level": "95", "formats": {},
          "registry": " ".join([g["graph_options"]["name"] for g in graphs]
                               + [k["name"] for k in kpis])}
    bo.update(build)
    return {"graphs": list(graphs), "kpis": list(kpis), "build_options": bo}


def _kpi(name, stat, var):
    return {"name": name, "stat": stat, "var": var, "fmt": "", "title": name,
            "subtitle": "", "color": "", "bgcolor": "", "update": "filter",
            "if_expr": "", "in_expr": ""}


def _df(n=12):
    return pd.DataFrame({
        "mpg": np.linspace(15.0, 35.0, n),
        "weight": np.linspace(2000.0, 4000.0, n),
        "price": np.linspace(4000.0, 12000.0, n),
        "foreign": [float(i % 2) for i in range(n)],
        "rep78": [float(1 + i % 3) for i in range(n)]})


def _saved(tmp_path, spec, df, strings=(), **labels):
    """(renderer, warnings) of the saved page's models."""
    data = make_data_json(df, **labels)
    for key in ("variableIsString", "variableTypeIsString"):
        for s in strings:
            data["StataJSON"][key][s] = True
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r, [str(w.message) for w in caught]


def _raised(fn, *args, **kwargs):
    """The warnings *fn* raises, as texts, in order."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fn(*args, **kwargs)
    return [str(w.message) for w in caught]


@pytest.fixture
def notes():
    """A render's note state, empty before and after."""
    def clear():
        dr._dash_reset_notes()
        for k in ("held", "order", "panel", "plot", "y"):
            if hasattr(dr._DASH_NOTE_PLACE, k):
                delattr(dr._DASH_NOTE_PLACE, k)
    clear()
    yield
    clear()


# ---------------------------------------------------------------------------
# Numbers and text
# ---------------------------------------------------------------------------

class TestNumbersAsANoteWritesThem:

    def test_fmt_num_drops_the_float_tail_and_keeps_what_is_no_number(self):
        assert dr._fmt_num(14979.0) == "14979"
        assert dr._fmt_num("14979.50") == "14979.5"
        assert dr._fmt_num(0.1) == "0.1"
        assert dr._fmt_num(1e20) == "1e+20"
        assert dr._fmt_num("abc") == "abc"
        assert dr._fmt_num(None) == "None"

    def test_finite_numeric_reads_text_and_infinities_as_missing(self):
        out = dr._dash_finite_numeric(
            pd.Series(["1", "Infinity", "abc", "-inf", "2.5"]))
        assert out.tolist()[0] == 1.0 and out.tolist()[4] == 2.5
        assert out.isna().tolist() == [False, True, True, True, False]
        whole = dr._dash_finite_numeric(pd.Series([1, 2, 3]))
        assert whole.tolist() == [1, 2, 3]
        assert pd.api.types.is_integer_dtype(whole)


class TestThePort:

    @pytest.mark.parametrize("given, port", [
        ("5006", 5006), (" 5006 ", 5006), (1024, 1024), ("65535", 65535)])
    def test_port_value_takes_ascii_digits_in_range(self, given, port):
        assert dr._dash_port_value(given) == port

    @pytest.mark.parametrize("given", [
        "1023", "65536", "80", "5_006", "٥٠٠٦", "",
        "-5006", "+5006", "5006.0", "0x1400", None])
    def test_port_value_refuses_the_rest_naming_the_range(self, given):
        with pytest.raises(argparse.ArgumentTypeError) as err:
            dr._dash_port_value(given)
        assert "1024 to 65535" in str(err.value)

    def test_port_value_echoes_at_most_forty_characters(self):
        with pytest.raises(argparse.ArgumentTypeError) as err:
            dr._dash_port_value("9" * 500)
        assert "9" * 40 in str(err.value)
        assert "9" * 41 not in str(err.value)


class TestTheBokehVersionShown:

    def test_bokeh_shown_is_short_and_printable(self, monkeypatch):
        import bokeh
        assert dr._dash_bokeh_shown() == bokeh.__version__
        monkeypatch.setattr(bokeh, "__version__", "3.8\n\x1b[31m" + "x" * 90)
        shown = dr._dash_bokeh_shown()
        assert shown.startswith("3.8[31m") and len(shown) == 38
        monkeypatch.setattr(bokeh, "__version__", "\n\t")
        assert dr._dash_bokeh_shown() == "unknown"


# ---------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------

def _days(text):
    """Days after 01jan1960 of an ISO date."""
    return int((np.datetime64(text, "D") - np.datetime64("1960-01-01", "D"))
               .astype(np.int64))


def _ms_of(text):
    """Epoch milliseconds of an ISO date."""
    return float(np.datetime64(text, "ms").astype(np.int64))


class TestPeriodsBecomeTheirFirstDay:

    @pytest.mark.parametrize("kind, value, first_day", [
        ("tm", 0, "1960-01-01"), ("tm", 733, "2021-02-01"),
        ("tm", -1, "1959-12-01"),
        ("tq", 245, "2021-04-01"), ("th", 123, "2021-07-01"),
        ("ty", 2021, "2021-01-01"),
        ("tw", 0, "1960-01-01"), ("tw", 53, "1961-01-08")])
    def test_from_parts_dates_each_period(self, kind, value, first_day):
        out = dr._stata_dates_to_datetime(pd.Series([float(value)]), kind)
        assert out.iloc[0] == pd.Timestamp(first_day), (kind, value)

    def test_a_missing_period_stays_missing_beside_a_dated_one(self):
        out = dr._stata_dates_to_datetime(pd.Series([732.0, math.nan]), "tm")
        assert out.iloc[0] == pd.Timestamp("2021-01-01")
        assert pd.isna(out.iloc[1])


class TestANumberOnADateAxis:

    def test_axis_date_kind_reads_each_axis_of_the_figure(self):
        fig = figure()
        assert dr._dash_axis_date_kind(fig, "x") is None
        dr._dash_mark_date_axes(fig, "td", None)
        assert dr._dash_axis_date_kind(fig, "x") == "td"
        assert dr._dash_axis_date_kind(fig, "y") is None
        assert dr._dash_axis_date_kind(fig, "x2") is None
        fig._dash_date_kinds2 = (None, "tm")
        fig._dash_date_kinds_n = {"y3": "tq"}
        assert dr._dash_axis_date_kind(fig, "y2") == "tm"
        assert dr._dash_axis_date_kind(fig, "x2") is None
        assert dr._dash_axis_date_kind(fig, "y3") == "tq"
        assert dr._dash_axis_date_kind(fig, "x4") is None
        assert dr._dash_axis_date_kind(fig, "z") is None

    def test_date_axis_spec_places_dates_and_names_what_is_none(self):
        d1, d2 = _days("2001-01-02"), _days("2001-01-04")
        spec = {"mode": "explicit", "ticks": [d1, 1e9, d2],
                "labels": {str(d1): "start", "1e9": "never"}}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            out = dr._dash_date_axis_spec(spec, "td", "xlabel")
        assert out["ticks"] == [_ms_of("2001-01-02"), _ms_of("2001-01-04")]
        assert out["labels"] == {str(_ms_of("2001-01-02")): "start"}
        assert out["mode"] == "explicit" and spec["ticks"] == [d1, 1e9, d2]
        [note] = [str(w.message) for w in caught]
        assert note.startswith("dash: xlabel(): 1000000000 is not a date")
        assert "%td" in note

    def test_date_axis_spec_without_positions_is_returned_as_given(self):
        spec = {"mode": "count", "count": 4, "ticks": [], "labels": {}}
        assert dr._dash_date_axis_spec(spec, "td", "xlabel") is spec

    def test_note_not_dates_names_five_and_counts_the_rest(self):
        assert _raised(dr._dash_note_not_dates, "xline", [], "td") == []
        [one] = _raised(dr._dash_note_not_dates, "xline", ["1e9"], "tm")
        assert one == ("dash: xline(): 1e9 is not a date a %tm axis can "
                       "show (Stata's range is 01jan0100 to 31dec9999); "
                       "not drawn.")
        [many] = _raised(dr._dash_note_not_dates, "xtick",
                         [str(i) for i in range(1205)], "td")
        assert "xtick(): 0, 1, 2, 3, 4 and 1,200 more is not a date" in many
        [odd] = _raised(dr._dash_note_not_dates, "xline", ["a\nb"], "td")
        assert "a?b" in odd and "\n" not in odd


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------

_STYLE_NOTE = ("named style bogus not found in class symbol, default "
               "attributes used")


class TestByNotes:

    def test_by_notes_repeats_the_first_panels_notes_in_later_panels(
            self, notes):
        g = {"repeat_notes": [_STYLE_NOTE], "by_notes": ["legend() x"]}
        dr._dash_note_place(panel=0)
        assert _raised(dr._dash_by_notes, g, 0) == []
        dr._dash_note_place(panel=1)
        assert _raised(dr._dash_by_notes, g, 1) == ["dash: " + _STYLE_NOTE]
        # The same panel again says nothing; the next panel's copy is
        # numbered, so a channel that prints equal texts once prints it.
        assert _raised(dr._dash_by_notes, g, 1) == []
        dr._dash_note_place(panel=2)
        assert _raised(dr._dash_by_notes, g, "2") == [
            "dash twoway#2: " + _STYLE_NOTE]
        # The place the copies are ordered by is put back.
        assert getattr(dr._DASH_NOTE_PLACE, "order", None) is None

    def test_by_notes_prints_bys_own_notes_once_after_the_panels(
            self, notes):
        g = {"repeat_notes": [_STYLE_NOTE], "by_notes": ["legend() x",
                                                         "legend() y"]}
        assert _raised(dr._dash_by_notes, g, after=True) == [
            "dash: legend() x", "dash: legend() y"]
        assert _raised(dr._dash_by_notes, g, after=True) == []

    @pytest.mark.parametrize("g, panel", [
        (None, 1), ({"repeat_notes": "not a list"}, 1), ({}, 1),
        ({"repeat_notes": [_STYLE_NOTE]}, "x"),
        ({"repeat_notes": [_STYLE_NOTE]}, None)])
    def test_by_notes_says_nothing_of_a_malformed_graph_or_panel(
            self, notes, g, panel):
        assert _raised(dr._dash_by_notes, g, panel) == []

    def test_by_range_notes_names_each_rescaled_axis_with_a_range(self):
        def of(**go):
            return dr._dash_by_range_notes(
                {"graph_options": dict(go, name="g\n1")})
        [(key, text)] = of(by="foreign, yrescale", yscale="range(0 50)")
        assert key == ("by-range", "g\n1", "y")
        assert text == ("dash: graph 'g?1': by(, yrescale) draws each "
                        "panel on its own y scale; yscale(range()) is not "
                        "applied, as in twoway.")
        # The second axis's range counts; a scale with no range() does not.
        assert [k[2] for k, _ in of(by="foreign, yrescale xrescale",
                                    xscale2="range(0 1)", yscale="log")] \
            == ["x"]
        assert [k[2] for k, _ in of(by="foreign, rescale",
                                    yscale="range(0 50)",
                                    xscale="range(1 2)")] == ["y", "x"]
        # No rescale, or no by(): the range is applied and nothing is said.
        assert of(by="foreign", yscale="range(0 50)") == []
        assert of(yscale="range(0 50)") == []
        assert dr._dash_by_range_notes(None) == []
        assert dr._dash_by_range_notes({"graph_options": 3}) == []


_HELD = {"graph_options": {"name": "g1"}, "held_notes": [
    [2, 0, 0, 0, 0, "x", "after the plots"],
    [1, 1, 1, 0, 0, "x", "dash: plot one's"],
    [3, 0, 0, 0, 0, "note", "once a graph"],
    ["malformed"],
    [1, 3, 0, 0, 0, "x", "plot three's"]]}


class TestHeldNotes:

    def test_note_hold_keeps_a_note_until_its_figure_is_released(
            self, notes):
        def draw():
            dr._dash_note_hold()
            dr._dash_warn_once(("a",), "dash: drawn")
        assert _raised(draw) == []
        assert len(dr._DASH_NOTE_PLACE.held) == 1
        assert _raised(dr._dash_note_release) == ["dash: drawn"]
        assert dr._DASH_NOTE_PLACE.held == []

    def test_note_hold_nests_and_an_inner_figure_releases_into_the_outer(
            self, notes):
        def draw():
            dr._dash_note_hold()
            dr._dash_note_hold()
            dr._dash_warn_once(("c",), "dash: inner")
        assert _raised(draw) == []
        assert _raised(dr._dash_note_release) == []
        assert len(dr._DASH_NOTE_PLACE.held) == 1
        assert _raised(dr._dash_note_release) == ["dash: inner"]

    def test_note_release_prints_in_twoways_order_with_the_parsed_notes(
            self, notes):
        def draw():
            dr._dash_note_hold()
            dr._dash_warn_once(("a",), "dash: drawn outside a plot")
            dr._dash_note_place(plot=2)
            dr._dash_warn_once(("b",), "dash: plot two's")
            dr._dash_note_place(plot=None)
        assert _raised(draw) == []
        assert _raised(dr._dash_note_release, _HELD) == [
            "dash: plot one's", "dash: plot two's", "dash: plot three's",
            "dash: after the plots", "dash: once a graph",
            "dash: drawn outside a plot"]
        # Nothing is held now: a second release says nothing.
        assert _raised(dr._dash_note_release, _HELD) == []

    def test_note_release_prints_a_once_a_graph_note_in_no_later_panel(
            self, notes):
        dr._dash_note_place(panel=1)
        dr._dash_note_hold()
        assert _raised(dr._dash_note_release, _HELD) == [
            "dash: plot one's", "dash: plot three's",
            "dash: after the plots"]


class TestTextNotes:

    def test_graph_text_note_says_what_was_drawn_otherwise_once(self, notes):
        [both] = _raised(dr._dash_graph_text_note, "graph 'g1'", "title",
                         {"inline", "cut"})
        assert both == (
            "dash: graph 'g1': {bf:}, {it:} or a font tag on part of a "
            "title is drawn in that text's own style and font; an SMCL "
            "expansion past 4,000 characters in a title was cut there "
            "(help dash, Text in graphs).")
        # Once per place and kind; another kind of the graph is its own.
        assert _raised(dr._dash_graph_text_note, "graph 'g1'", "title",
                       {"level"}) == []
        [axis] = _raised(dr._dash_graph_text_note, "graph 'g1'",
                         "axis title", {"level"})
        assert "form in an axis title is drawn on the line" in axis
        assert _raised(dr._dash_graph_text_note, "graph 'g2'", "title",
                       set()) == []

    def test_mlabel_markup_reads_every_label_and_notes_a_part_style(
            self, notes, gm):
        assert gm._mlabel_markup("ml", ["plain", "x", None, 3.0]) is None
        assert _raised(gm._mlabel_markup, "ml",
                       ["plain", "{&beta}b"]) == []
        assert gm._mlabel_markup("ml", ["plain", "{&beta}b"]) == (False,
                                                                  None)
        assert gm._mlabel_markup("m2", ["{bf:all}", "plain"]) == (True, None)
        [note] = _raised(gm._mlabel_markup, "m3", ["{bf:x}y"], "key")
        assert note.startswith("dash: mlabel(m3): {bf:}, {it:} or a font "
                               "tag on part of a marker label")
        # The answer is kept under its key: other texts do not change it.
        assert gm._mlabel_markup("m3", ["plain"], "key") == (False, None)
        # A value-label column is named by its variable.
        [vl] = _raised(gm._mlabel_markup, "__dash_foreign_label",
                       ["{it:x}y"])
        assert vl.startswith("dash: foreign labels: ")


class TestFilterNotes:

    def test_warn_filter_missing_names_the_variable(self):
        assert _raised(dr._dash_warn_filter_missing, "nosuch") == [
            "dash: filter(nosuch): the variable is not in the data; no "
            "widget was built."]
        [odd] = _raised(dr._dash_warn_filter_missing, "a\x1b[31m\nb")
        assert "filter(a?[31m?b)" in odd

    def test_warn_filter_type_lists_the_types(self):
        [note] = _raised(dr._dash_warn_filter_type, "rep78", "bo\ngus")
        assert note == (
            "dash: filter(rep78, type(bo?gus)): type() must be one of "
            "dropdown, range, slider, multi; no widget was built.")
        assert tuple(dr._DASH_FILTER_TYPES) == ("dropdown", "range",
                                                "slider", "multi")


class TestAStringPlotVariable:

    def _spec_of(self, **plot):
        return {"graphs": [None, {"plots": [None, dict(
            {"type": "scatter", "yvar": "mpg", "xvar": "weight"}, **plot)]}]}

    def test_refuse_string_plot_vars_names_the_variable_and_layer(self):
        with pytest.raises(dr.DashSpecError) as err:
            dr._dash_refuse_string_plot_vars(
                self._spec_of(xvar="ma\nke"), {"ma\nke"}, "dashboard")
        text = str(err.value)
        assert text.startswith(
            "dash: this dashboard names the string variable 'ma?ke' as a "
            "plot variable of a scatter layer; twoway takes numeric "
            "variables there (r(109)).")

    def test_refuse_string_plot_vars_lets_the_other_options_take_one(self):
        ok = self._spec_of(options={"colorvar": "make", "mlabel": "make"})
        assert dr._dash_refuse_string_plot_vars(
            ok, {"make"}, "dashboard") is None
        # No string variable known, or no spec: nothing to refuse.
        assert dr._dash_refuse_string_plot_vars(
            self._spec_of(xvar="make"), set(), "dashboard") is None
        assert dr._dash_refuse_string_plot_vars(
            None, {"make"}, "dashboard") is None


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

class TestFilterHelpers:

    def test_filter_applies_unless_exclude_removes_the_target(self):
        owner = {"g1__by__0": "g1"}
        assert dr._dash_filter_applies("g2", ["g1"], owner)
        assert not dr._dash_filter_applies("g1", ["g1"], owner)
        # A by() panel answers to its graph's name.
        assert not dr._dash_filter_applies("g1__by__0", ["g1"], owner)
        assert dr._dash_filter_applies("g1", [], owner)
        # A link group is filtered unless every member is excluded, and
        # the target itself is not consulted.
        assert dr._dash_filter_applies("g1", ["g1"], owner, ["g1", "g2"])
        assert not dr._dash_filter_applies("g3", ["g1", "g2"], owner,
                                           ["g1", "g2"])

    def test_filter_reset_button_ends_a_row_that_has_a_widget(self):
        assert dr._dash_filter_reset_button([]) is None
        assert dr._dash_filter_reset_button(None) is None
        b = dr._dash_filter_reset_button([Select()])
        assert isinstance(b, Button) and b.label == "Reset filters"
        assert b.tags == ["dash_filter_reset"]
        assert b.html_attributes == {"role": "group",
                                     "aria-label": "Reset filters"}

    def test_slider_names_hook_is_one_script_over_each_slider_once(self):
        s1 = Slider(start=0, end=1, value=0, step=1)
        s2 = RangeSlider(start=0, end=1, value=(0, 1), step=1)
        [hook] = dr._dash_slider_names_hook(
            [column(s1, s2, Select()), column(s1)])
        assert isinstance(hook, CustomJS)
        assert hook.name == "dash_slider_names"
        assert hook.code == dr._DASH_SLIDER_NAMES_JS
        assert len(hook.args["sliders"]) == 2
        assert {m.id for m in hook.args["sliders"]} == {s1.id, s2.id}
        assert dr._dash_slider_names_hook([column(Select())]) == []
        assert dr._dash_slider_names_hook(None) == []

    def test_build_multi_is_a_multichoice_with_nothing_chosen(self):
        col = pd.Series([1.0, 2.0, 2.0, 3.0])
        src = ColumnDataSource({"rep": col.tolist()})
        w, cb = dr.FilterBuilder.build_multi("rep", src, column=col)
        assert isinstance(w, MultiChoice) and isinstance(cb, CustomJS)
        # One option a distinct value, no "All" entry: nothing chosen
        # keeps every row.
        assert w.options == [("1.0", "1"), ("2.0", "2"), ("3.0", "3")]
        assert w.value == [] and w.placeholder == "All"
        assert w.title == "rep"
        sel, _ = dr.FilterBuilder.build_dropdown("rep", src, column=col)
        assert isinstance(sel, Select) and sel.value == "__all__"

    def test_build_multi_writes_a_value_label_as_text(self):
        col = pd.Series([1.0, 2.0])
        w, _ = dr.FilterBuilder.build_multi(
            "rep", ColumnDataSource({"rep": col.tolist()}), column=col,
            value_labels={1: "<b>Poor</b>", 2: "Fair"}, label="Repair")
        assert w.options == [("1.0", "&lt;b&gt;Poor&lt;/b&gt;"),
                             ("2.0", "Fair")]
        assert w.title == "Repair"

    def test_view_filter_args_index_each_view_by_its_source(self):
        r = dr.DashRenderer.__new__(dr.DashRenderer)
        assert r._view_filter_args([object()]) == []
        a, b, gone = (ColumnDataSource({"x": [i]}) for i in range(3))
        fa, fb = BooleanFilter([True]), BooleanFilter([False])
        r._view_filters = [(b, fb, [7]), (gone, fa, [1]), (a, fa, [0, 2])]
        out = r._view_filter_args([a, b])
        # A view whose source is not among the callback's is left out.
        assert [(o["src_index"], o["member_ids"]) for o in out] == [
            (1, [7]), (0, [0, 2])]
        assert out[0]["filter"] is fb and out[1]["filter"] is fa


class TestTheSavedPagesFilterRow:

    def test_build_filter_widgets_reads_the_data_of_a_page_of_cards(
            self, tmp_path):
        """A dashboard of KPIs alone has no graph source: each widget is
        judged from the data, a filter that cannot be built is named and
        skipped, and the callbacks stay paired with the widgets built."""
        spec = _spec([], [_kpi("k1", "mean", "mpg")], filters=[
            {"varname": "foreign", "type": "dropdown"},
            {"varname": "nosuch", "type": "dropdown"},
            {"varname": "rep78", "type": "bogus"},
            {"varname": "mpg", "type": "range"},
            {"varname": "rep78", "type": "multi"}])
        r, notes = _saved(tmp_path, spec, _df())
        sel, rng, multi = r.filter_widgets
        assert isinstance(sel, Select) and isinstance(rng, RangeSlider) \
            and isinstance(multi, MultiChoice)
        assert sel.options == [("__all__", "All"), (0.0, "0"), (1.0, "1")]
        assert tuple(rng.value) == (15.0, 35.0)
        assert [v for v, _ in multi.options] == ["1.0", "2.0", "3.0"]
        assert len(r.filter_callbacks) == 3
        assert notes == [
            "dash: filter(nosuch): the variable is not in the data; no "
            "widget was built.",
            "dash: filter(rep78, type(bogus)): type() must be one of "
            "dropdown, range, slider, multi; no widget was built."]

    def test_a_linked_graphs_view_reaches_the_filter_script(self, tmp_path):
        """g2 draws the link group's source through its own rows' view;
        the page's filter script is handed that view, indexed by the
        source."""
        g2 = _graph("g2", [_sc()], in_expr="1/5")
        spec = _spec([_graph("g1", [_sc()]), g2], link="g1 g2",
                     filters=[{"varname": "foreign", "type": "dropdown"}])
        r, _ = _saved(tmp_path, spec, _df())
        [(src, flt, ids)] = r._view_filters
        [arg] = r._view_filter_args(list(r.sources.values()))
        assert arg["filter"] is flt and arg["member_ids"] == ids
        assert list(r.sources.values())[arg["src_index"]] is src
        assert list(ids) == [0, 1, 2, 3, 4]


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

class TestRowsDrawn:

    def test_drawn_rows_counts_what_the_view_keeps(self):
        rid = dr._dash_row_id({})
        src = ColumnDataSource({rid: list(range(30)), "y": [0.0] * 30})
        assert dr._dash_drawn_rows(src, None, rid) == 30
        assert dr._dash_drawn_rows(
            ColumnDataSource({"z": [0.0] * 40})) == 40
        assert dr._dash_drawn_rows(src, CDSView(filter=BooleanFilter(
            booleans=[True, False, True] * 10)), rid) == 20
        assert dr._dash_drawn_rows(src, CDSView(filter=IndexFilter(
            indices=[1, 4, 9])), rid) == 3
        assert dr._dash_drawn_rows(ColumnDataSource({}), None, rid) == 0
        assert dr._dash_drawn_rows(None) == 0

    def test_panel_source_rows_counts_each_source_once(self):
        assert dr._dash_panel_source_rows(figure()) is None
        f = figure()
        s = ColumnDataSource({"x": [1, 2, 3], "y": [1, 2, 3]})
        f.scatter("x", "y", source=s)
        f.line("x", "y", source=s)
        assert dr._dash_panel_source_rows(f) == 3
        # A legend swatch's source counts nothing; another layer's does.
        two = {"x": [1, 2], "y": [1, 2]}
        f.scatter("x", "y", source=ColumnDataSource(dict(two)),
                  name=dr._DASH_SWATCH_PREFIX + "a")
        assert dr._dash_panel_source_rows(f) == 3
        f.scatter("x", "y", source=ColumnDataSource(dict(two)))
        assert dr._dash_panel_source_rows(f) == 5
        f.renderers[0].data_source.data = {"x": [], "y": []}
        assert dr._dash_panel_source_rows(f) == 2

    def test_panel_source_rows_leaves_a_filtered_view_to_the_view(self):
        f = figure()
        s = ColumnDataSource({"x": [1, 2, 3], "y": [1, 2, 3]})
        f.scatter("x", "y", source=s, view=CDSView(
            filter=BooleanFilter([True, False, True])))
        assert dr._dash_panel_source_rows(f) is None


# ---------------------------------------------------------------------------
# The layout
# ---------------------------------------------------------------------------

def _panel_cells(models):
    """The (row, column) of each figure of the one grid of panels."""
    [cells] = [sorted((c[1], c[2]) for c in m.children
                      if isinstance(c[0], figure))
               for m in models
               if isinstance(m, GridPlot)
               and any(isinstance(c[0], figure) for c in m.children)]
    return cells


def _shape(cells):
    return (len({r for r, _ in cells}), len({c for _, c in cells}))


class TestAByGraphsCellHonoursCols:
    """Each layout finds a by() graph's options by the layout's key
    (its ``_gopts_of``), so by(, cols(#)) arranges the graph's panels."""

    @pytest.mark.parametrize("cols, shape", [(1, (3, 1)), (3, (1, 3))])
    def test_in_the_grid(self, tmp_path, cols, shape):
        r, _ = _saved(tmp_path, _spec([_graph("g1", [_sc()], {
            "by": "rep78, cols(%d)" % cols})]), _df())
        assert _shape(_panel_cells(r._last_layout_root.references())) \
            == shape

    @pytest.mark.parametrize("cols, shape", [(1, (3, 1)), (3, (1, 3))])
    def test_in_a_tab(self, tmp_path, cols, shape):
        r, _ = _saved(tmp_path, _spec([_graph("g1", [_sc()], {
            "by": "rep78, cols(%d)" % cols})], tabs='"A" g1'), _df())
        assert isinstance(r._last_layout_root, Tabs)
        assert _shape(_panel_cells(r._last_layout_root.references())) \
            == shape

    @pytest.mark.parametrize("cols, shape", [(1, (3, 1)), (3, (1, 3))])
    def test_in_the_bootstrap_page(self, tmp_path, cols, shape):
        r, _ = _saved(tmp_path, _spec([_graph("g1", [_sc()], {
            "by": "rep78, cols(%d)" % cols})], layout="bs"), _df())
        [[(cell, span, is_kpi)]] = r._last_bs_rows
        assert span == 12 and not is_kpi
        assert _shape(_panel_cells(cell.references())) == shape


class TestTheCellANameOwns:

    def test_layout_cell_is_the_figure_the_card_or_the_image(self):
        f, card, image = figure(), Div(text="k"), Div(text="i")
        args = ({"g1": f}, {}, {"k1": card}, lambda name: {})
        assert dr._dash_layout_cell("g1", *args) is f
        assert dr._dash_layout_cell("k1", *args) is card
        assert dr._dash_layout_cell("im", *args, {"im": image}) is image
        assert dr._dash_layout_cell("im", *args) is None
        assert dr._dash_layout_cell("zz", *args, {"im": image}) is None
        # A by() graph none of whose panels was drawn owns nothing.
        assert dr._dash_layout_cell(
            "g1", {}, {"g1": [("g1__by__0", "a")]}, {},
            lambda name: {}) is None

    def test_kpi_keys_are_the_cards_own_name_or_none(self):
        divs = {"k1": Div(), "g2__by__0": Div()}
        assert dr._dash_kpi_keys("k1", divs) == ["k1"]
        # No prefix match: graph g2 is not a card because a card is
        # named g2__by__0.
        assert dr._dash_kpi_keys("g2", divs) == []
        assert dr._dash_kpi_keys("k1", {}) == []

    def test_tab_panels_draws_the_tabs_that_have_a_cell(self):
        cells = {"g1": figure(), "k1": Div(text="x")}
        tabs, placed = dr._dash_tab_panels(
            [("A", ["g1", "k1"], None), ("B", ["zz"], None),
             ("C", ["k1", "zz"])], cells.get)
        assert isinstance(tabs, Tabs)
        assert [p.title for p in tabs.tabs] == ["A", "C"]
        assert placed == {"g1", "k1", "zz"}
        assert all(isinstance(p.child, GridPlot) for p in tabs.tabs)
        assert [c[0] for c in tabs.tabs[0].child.children] == [
            cells["g1"], cells["k1"]]
        assert tabs.html_attributes == {"role": "region",
                                        "aria-label": "Dashboard tabs"}
        assert dr._dash_tab_panels([("B", ["zz"], None)], cells.get) == (
            None, set())
        assert dr._dash_tab_panels(None, cells.get) == (None, set())


# ---------------------------------------------------------------------------
# Qualifiers
# ---------------------------------------------------------------------------

_Q = pd.DataFrame({"mpg": [10.0, 20.0, 25.0, 30.0, math.nan],
                   "rep78": [1.0, 2.0, 3.0, math.nan, 2.0]})


def _rows(expr):
    """The rows of ``_Q`` the translated qualifier keeps."""
    return _Q.index[_Q.eval(dr._stata_if_to_pandas(expr))].tolist()


class TestQualifierFunctions:

    def test_inlist_keeps_the_rows_equal_to_any_value(self):
        assert _rows("inlist(rep78, 1, 2)") == [0, 1, 4]
        assert _rows("inlist(rep78,3)") == [2]
        assert _rows("inlist(rep78, 1, 2) & mpg > 10") == [1]
        # A quoted value's comma is data, not a separator.
        assert dr._stata_if_to_pandas('inlist(make, "A,B", "C")') == (
            '((make == "A,B") | (make == "C"))')

    def test_inlist_with_no_value_is_left_for_the_validator(self):
        assert dr._stata_if_to_pandas("inlist(rep78)") == "inlist(rep78)"

    def test_inrange_keeps_the_closed_interval(self):
        assert _rows("inrange(mpg, 20, 30)") == [1, 2, 3]
        assert _rows("inrange(mpg,20,25) & inlist(rep78,3)") == [2]

    def test_inrange_reads_a_missing_bound_as_no_bound(self):
        assert _rows("inrange(mpg, ., 20)") == [0, 1]
        assert _rows("inrange(mpg, 25, .)") == [2, 3]
        # No bound at all keeps every row that has a value.
        assert _rows("inrange(mpg, ., .)") == [0, 1, 2, 3]

    def test_inrange_without_three_arguments_is_left_for_the_validator(
            self):
        assert dr._stata_if_to_pandas("inrange(mpg, 20)") == (
            "inrange(mpg, 20)")


# ---------------------------------------------------------------------------
# Immediate records
# ---------------------------------------------------------------------------

class TestAMalformedImmediateRecord:

    @pytest.mark.parametrize("ptype, values, why", [
        ("scatteri", [[1.0, "a"]], "has a coordinate that is not a number"),
        ("scatteri", [[1.0, 2.0, "label", 3, "extra"]], "is not one"),
        ("scatteri", [[True, 2.0]], "has a coordinate that is not a number"),
        ("pcarrowi", [[0.0, 0.0, 1.0]], "is not one"),
        ("pci", [["0; import os", 0.0, 1.0, 1.0]],
         "has a coordinate that is not a number")])
    def test_the_saved_page_refuses_it_naming_the_record_form(
            self, tmp_path, ptype, values, why):
        names = "y, x" if ptype == "scatteri" else "y1, x1, y2, x2"
        spec = _spec([_graph("g1", [{"type": ptype, "values": values,
                                     "options": {}}])])
        with pytest.raises(RuntimeError) as err:
            _saved(tmp_path, spec, _df())
        assert isinstance(err.value.__cause__, ValueError)
        text = str(err.value)
        assert (f"dash: {ptype} records are [{names}], then an optional "
                f"label and clock position; ") in text
        assert text.endswith(why + ".")

    def test_the_refusal_echoes_no_control_character(self, tmp_path):
        spec = _spec([_graph("g1", [{
            "type": "scatteri", "options": {},
            "values": [[1.0, "\x1b[31m\nFAKE", 3, 4, 5]]}])])
        with pytest.raises(RuntimeError) as err:
            _saved(tmp_path, spec, _df())
        text = str(err.value)
        assert "scatteri records are" in text
        assert "\x1b" not in text and "\n" not in text


# ---------------------------------------------------------------------------
# The colour key
# ---------------------------------------------------------------------------

_PAL = ["#000001", "#000002", "#000003"]


def _bar(low=10.0, high=100.0):
    mapper = LinearColorMapper(palette=list(_PAL), low=low, high=high,
                               nan_color="#ff0000")
    return ColorBar(color_mapper=mapper, title="Price"), mapper


def _z(zopts, bar=None, mapper=None, key="g1"):
    """(the mapper returned, the bar, the mapper given, the notes)."""
    if bar is None:
        bar, mapper = _bar()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        out = dr._dash_apply_z_options(figure(), bar, mapper, zopts, set(),
                                       key)
    return out, bar, mapper, [str(w.message) for w in caught]


class TestZOptions:

    def test_zscale_range_widens_and_never_narrows(self, notes):
        out, _, mapper, said = _z({"zscale": "range(0 200)"})
        assert out is mapper and (out.low, out.high) == (0.0, 200.0)
        out, _, _, _ = _z({"zscale": "range(20 50)"})
        assert (out.low, out.high) == (10.0, 100.0)
        assert said == []

    def test_zscale_log_swaps_in_a_log_mapper_of_the_same_colours(
            self, notes):
        out, _, mapper, _ = _z({"zscale": "log range(1 1000)"})
        assert isinstance(out, LogColorMapper) and out is not mapper
        assert (out.low, out.high) == (1.0, 1000.0)
        assert list(out.palette) == _PAL and out.nan_color == "#ff0000"

    def test_zscale_log_needs_a_minimum_above_zero(self, notes):
        bar, mapper = _bar(0.0, 5.0)
        out, _, _, said = _z({"zscale": "log"}, bar, mapper)
        assert out is mapper and isinstance(out, LinearColorMapper)
        assert said == ["dash: zscale(log) needs a colorvar minimum above "
                        "zero; keeping the linear colour mapper."]

    def test_zscale_reverse_flips_the_palette(self, notes):
        out, _, _, _ = _z({"zscale": "reverse"})
        assert list(out.palette) == _PAL[::-1]

    def test_ztitle_retitles_the_key_and_styles_it(self, notes):
        _, bar, _, _ = _z({"ztitle": '"Cost", color(red)'})
        assert bar.title == "Cost" and bar.title_text_color == "#ff0000"
        _, bar, _, _ = _z({"ztitle": '""'})
        assert bar.title == ""
        _, bar, mapper, said = _z({})
        assert bar.title == "Price" and (mapper.low, mapper.high) == (
            10.0, 100.0) and said == []

    def test_zlabel_ticks_the_key(self, notes):
        _, bar, _, _ = _z({"zlabel": '20 50 "fifty"'})
        assert list(bar.ticker.ticks) == [20.0, 50.0]
        assert bar.major_label_overrides == {50.0: "fifty"}
        _, bar, _, _ = _z({"zlabel": "none"})
        assert list(bar.ticker.ticks) == []

    def test_a_discrete_key_takes_a_title_and_names_a_scale_it_cannot_draw(
            self, notes):
        key = Legend(title="Origin")
        out, _, _, said = _z({"zscale": "log", "ztitle": '"Where"'}, key,
                             None)
        assert out is None and key.title == "Where"
        assert said == ["dash: zscale() sub-option(s) not implemented and "
                        "ignored: log"]
        # zscale(reverse) is drawn by the key cell: nothing to name.
        assert _z({"zscale": "reverse"}, Legend(), None, "g2")[3] == []


class TestTheKeysTicksAfterAMove:

    def test_cvar_tick_spec_names_how_the_key_is_ticked(self):
        assert dr._dash_cvar_tick_spec({}, "td", True) == {
            "mode": "auto", "minmax": True, "labels": {}, "kind": "td"}
        assert dr._dash_cvar_tick_spec(None, None, False) == {
            "mode": "auto", "minmax": False, "labels": {}, "kind": ""}
        assert dr._dash_cvar_tick_spec(
            {"zlabel": '#3 10 "ten"'}, "", False) == {
            "mode": "count", "n": 3, "extra": [10.0],
            "labels": {"10.0": "ten"}, "kind": ""}
        assert dr._dash_cvar_tick_spec({"zlabel": "minmax"}, "", True) == {
            "mode": "minmax", "labels": {}, "kind": ""}

    @pytest.mark.parametrize("zlabel", ["1 2 3", "none"])
    def test_cvar_tick_spec_is_none_for_ticks_that_do_not_move(self,
                                                               zlabel):
        assert dr._dash_cvar_tick_spec({"zlabel": zlabel}, "", True) is None


def _contour(fill_colours=None, glyph_colour=None):
    rend = types.SimpleNamespace(
        data_source=types.SimpleNamespace(
            data={} if fill_colours is None
            else {"fill_color": fill_colours}),
        glyph=types.SimpleNamespace(fill_color=glyph_colour))
    return types.SimpleNamespace(fill_renderer=rend)


def _label(item):
    """A legend item's label text (a value spec, or its dict form)."""
    lab = item.label
    return lab["value"] if isinstance(lab, dict) else getattr(lab, "value",
                                                              lab)


def _transform(spec):
    """A colour spec's transform (a field spec, or its dict form)."""
    return spec.get("transform") if isinstance(spec, dict) else getattr(
        spec, "transform", None)


class TestContourKeys:

    def test_contour_band_colours_are_one_a_band_lowest_first(self):
        cr = _contour(["#111111", "#222222", "#333333"])
        assert dr._dash_contour_band_colours(cr, 3) == [
            "#111111", "#222222", "#333333"]
        assert dr._dash_contour_band_colours(cr, 2) == ["#111111", "#222222"]
        # More bands than colours: the last colour is repeated.
        assert dr._dash_contour_band_colours(cr, 5)[2:] == ["#333333"] * 3
        assert dr._dash_contour_band_colours(cr, 0) == []

    def test_contour_band_colours_fall_back_on_the_glyph_then_grey(self):
        assert dr._dash_contour_band_colours(
            _contour(None, "#abcdef"), 2) == ["#abcdef", "#abcdef"]
        assert dr._dash_contour_band_colours(_contour(), 2) == [
            "#808080", "#808080"]
        assert dr._dash_contour_band_colours(object(), 1) == ["#808080"]

    def _legend(self):
        f = figure()
        lines = [f.line([0, 1], [i, i]) for i in range(3)]
        pool = [LegendItem(label="old%d" % i, renderers=[lines[i]])
                for i in range(3)]
        return pool, Legend(items=list(pool))

    def test_contourline_legend_follow_keys_the_cuts_highest_first(self):
        pool, legend = self._legend()
        rec = {"pool": pool, "legend": legend, "fmt": "%9.0g"}
        dr._dash_contourline_legend_follow(
            rec, [10.0, 2500.5], ["#ff0000", "#00ff00", "#0000ff"], [2])
        assert list(legend.items) == [pool[1], pool[0]]
        assert [_label(it) for it in legend.items] == ["2500.5", "10"]
        assert [it.renderers[0].glyph.line_color for it in legend.items] \
            == ["#00ff00", "#ff0000"]
        assert [it.renderers[0].glyph.line_width for it in legend.items] \
            == [2.0, 2.0]

    def test_contourline_legend_follow_takes_clabels_and_the_format(self):
        pool, legend = self._legend()
        rec = {"pool": pool, "legend": legend, "fmt": "%9.2f",
               "labs": ["low"]}
        # More cuts than keys in the pool: the pool's three are keyed.
        dr._dash_contourline_legend_follow(rec, [1, 2, 3, 4, 5], [], [])
        assert [_label(it) for it in legend.items] == [
            "3.00", "2.00", "low"]

    def test_contourline_legend_follow_never_raises(self):
        pool, legend = self._legend()
        assert dr._dash_contourline_legend_follow({}, [1.0], [], []) is None
        assert dr._dash_contourline_legend_follow(None, [1.0], [], []) \
            is None
        assert list(legend.items) == pool


class TestColorvarPlans:

    def _plan(self, tmp_path, df, strings=(), **options):
        r, _ = _saved(tmp_path, _spec([_graph("g1", [_sc(**options)])]),
                      df, strings=strings)
        [plan] = dr._dash_cvar_plans([r._last_layout_root])
        return r, plan

    def test_a_plan_carries_every_colour_row_with_its_identity(
            self, tmp_path):
        """``_cv_rows``: the rows a move recolours over, a missing colour
        value among them as None; the saved page's plan names no graph."""
        df = _df()
        df.loc[2, "price"] = math.nan
        _, plan = self._plan(tmp_path, df, colorvar="price")
        rows = plan["rows"].data
        assert list(rows["id"]) == list(range(12))
        assert rows["v"][2] is None
        assert [v for i, v in enumerate(rows["v"]) if i != 2] == [
            v for i, v in enumerate(df["price"]) if i != 2]
        assert plan["graph"] is None

    def test_a_plan_holds_the_colours_of_each_number_of_levels(
            self, tmp_path):
        """``_cof``: the levels' colours for 2 to 12 levels, by the colour
        rule from its first colour to its last."""
        _, plan = self._plan(tmp_path, _df(), colorvar="price")
        assert sorted(plan["cols"], key=int) == [str(n)
                                                 for n in range(2, 13)]
        for n, cols in plan["cols"].items():
            assert len(cols) == int(n)
            assert (cols[0], cols[-1]) == ("#0000ff", "#ff0000")
        assert plan["cols"]["3"][1] == "#00ff00"

    def test_colorlist_colours_the_levels_and_its_last_colour_extends(
            self, tmp_path):
        _, plan = self._plan(tmp_path, _df(), colorvar="price",
                             colorlist="red blue")
        assert plan["cols"]["2"] == ["#ff0000", "#0000ff"]
        assert plan["cols"]["5"] == ["#ff0000"] + ["#0000ff"] * 4

    def test_a_string_colorvar_is_one_level_a_distinct_value(self, tmp_path):
        """``_strs``: D and F five times each are two levels, not ten; an
        empty string is Stata's missing string, drawn in colormissing()."""
        df = _df(10)
        df["brand"] = ["D", "F", "D", "F", "D", "F", "D", "F", "", "F"]
        r, plan = self._plan(tmp_path, df, ("brand",), colorvar="brand",
                             colormissing="red")
        [fig] = r.figures.values()
        [mapper] = [m for m in (_transform(getattr(rr.glyph, "fill_color",
                                                   None))
                                for rr in fig.renderers) if m is not None]
        assert list(mapper.factors) == ["D", "F"]
        assert str(mapper.nan_color).lower() == "#ff0000"
        assert plan["rows"].data["v"] == [
            "D", "F", "D", "F", "D", "F", "D", "F", None, "F"]

    def test_colorvar_bins_lines_tags_the_first_level_line(self, gm):
        f = figure()
        src = ColumnDataSource({"index": [3, 1, 2], "x": [1, 2, 3]})
        lines = [f.line("x", "y", source=ColumnDataSource(
            {"x": [1], "y": [1]})) for _ in range(3)]
        rec = {"field": "__c", "var": "price", "missing": "#ff0000"}
        gm._colorvar_bins_lines(f, lines, src, rec)
        tag = lines[0]._dash_cvar_lines
        assert tag["rec"] is rec and tag["pool"] == lines
        assert tag["inputs"] == [ln.data_source for ln in lines]
        # Each row's identity, in the order the line joins them.
        assert tag["key"] == "index" and tag["order"] == ["3", "1", "2"]
        assert (tag["field"], tag["var"], tag["missing"], tag["fig"]) == (
            "__c", "price", "#ff0000", f)
        assert not hasattr(lines[1], "_dash_cvar_lines")

    def test_colorvar_bins_lines_needs_a_record_lines_and_row_identity(
            self, gm):
        f = figure()
        ln = f.line([0, 1], [0, 1])
        rec = {"field": "__c", "var": "price"}
        src = ColumnDataSource({dr._ROW_ID_COLUMN: [5, 6]})
        gm._colorvar_bins_lines(f, [ln], src, None)
        gm._colorvar_bins_lines(f, [], src, rec)
        gm._colorvar_bins_lines(f, [ln], ColumnDataSource({"x": [1]}), rec)
        assert not hasattr(ln, "_dash_cvar_lines")
        # Without "index" the spec's row-id column is the identity.
        gm._colorvar_bins_lines(f, [ln], src, rec)
        assert ln._dash_cvar_lines["key"] == dr._ROW_ID_COLUMN
        assert ln._dash_cvar_lines["missing"] is None


# ---------------------------------------------------------------------------
# Axis titles and the data table
# ---------------------------------------------------------------------------

class TestAxisTitles:

    def test_style_axis_titles_sizes_and_colours_the_named_axis(self, notes):
        f = figure()
        f.xaxis.axis_label, f.yaxis.axis_label = "W", "M"
        before = (f.yaxis[0].axis_label_text_font_size,
                  f.yaxis[0].axis_label_text_color)
        said = _raised(dr._dash_style_axis_titles, f, {
            "xtitle": '"Weight", size(large) color(red)',
            "ytitle": '"Mileage"'})
        assert said == []
        x = f.xaxis[0]
        assert x.axis_label_text_color == "#ff0000"
        assert x.axis_label_text_font_size != before[0]
        # The text is another function's; the sub-options are kept for
        # the title's final look.
        assert x.axis_label == "W"
        assert x._dash_title_opts == {"size": "large", "color": "red"}
        assert x._dash_title_option == "xtitle"
        # A title with no sub-option, and the other axis, are untouched.
        assert (f.yaxis[0].axis_label_text_font_size,
                f.yaxis[0].axis_label_text_color) == before
        assert not hasattr(f.yaxis[0], "_dash_title_opts")

    def test_style_axis_titles_names_a_colour_it_does_not_know(self, notes):
        f = figure()
        said = _raised(dr._dash_style_axis_titles, f,
                       {"ytitle": '"M", color(bogus)'})
        assert said == ["dash: named style bogus not found in class color, "
                        "default attributes used"]

    def test_style_axis_titles_without_options_changes_nothing(self):
        f = figure()
        before = f.xaxis[0].axis_label_text_color
        dr._dash_style_axis_titles(f, None)
        dr._dash_style_axis_titles(f, {})
        assert f.xaxis[0].axis_label_text_color == before


class TestTheDataTable:

    _LABELS = dict(variable_labels={"mpg": "Mileage (mpg)"},
                   value_labels={"origin": {"0": "Domestic",
                                            "1": "Foreign"}},
                   value_label_names={"foreign": "origin"})

    def _page(self, tmp_path, **go):
        spec = _spec([_graph("g1", [_sc()], go)],
                     formats={"price": "%8.0gc", "mpg": "%4.1f"})
        return _saved(tmp_path, spec, _df(), **self._LABELS)[0]

    def test_add_table_text_writes_each_listed_variable_as_stata_shows_it(
            self, tmp_path):
        r = self._page(tmp_path, table="on", hover="foreign price")
        assert [c for c in r.df.columns if str(c).startswith("__dash_tbl_")] \
            == ["__dash_tbl_weight", "__dash_tbl_mpg", "__dash_tbl_foreign",
                "__dash_tbl_price"]
        assert list(r.df["__dash_tbl_mpg"][:2]) == ["15.0", "16.8"]
        assert list(r.df["__dash_tbl_price"][:2]) == ["4,000", "4,727.3"]
        assert list(r.df["__dash_tbl_foreign"][:2]) == ["Domestic",
                                                        "Foreign"]

    def test_add_table_text_adds_nothing_without_the_option(self, tmp_path):
        r = self._page(tmp_path, hover="foreign price")
        assert not [c for c in r.df.columns
                    if str(c).startswith("__dash_tbl_")]
        assert not [m for m in r._last_layout_root.references()
                    if isinstance(m, DataTable)]

    def test_table_columns_are_x_then_y_then_hover_titled_by_label(
            self, tmp_path):
        r = self._page(tmp_path, table="on", hover="foreign price")
        assert r._dash_table_columns(r.master_spec["graphs"][0]) == [
            ("weight", "weight"), ("mpg", "Mileage (mpg)"),
            ("foreign", "foreign"), ("price", "price")]
        [table] = [m for m in r._last_layout_root.references()
                   if isinstance(m, DataTable)]
        assert [(c.field, c.title) for c in table.columns] == [
            ("__dash_tbl_weight", "weight"),
            ("__dash_tbl_mpg", "Mileage (mpg)"),
            ("__dash_tbl_foreign", "foreign"),
            ("__dash_tbl_price", "price")]
        # A variable with no text column is not listed.
        other = {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "nosuch"}],
                 "graph_options": {"hover": "rep78 price"}}
        assert r._dash_table_columns(other) == [("mpg", "Mileage (mpg)"),
                                                ("price", "price")]
