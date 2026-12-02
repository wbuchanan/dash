"""The served application's tests of test_served_dates.py.

Split from test_served_dates.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_dates.py.
"""
import pytest  # noqa: F401

import test_served_dates as _src
from split_helpers import helpers_of
from served_dates_helpers import _figs, _fire, _served_fig
from test_served_dates import (
    DateRangeSlider,
    DateSlider,
    DatetimeAxis,
    Div,
    FixedTicker,
    Range1d,
    RangeSlider,
    Select,
    _COMPUTED,
    _DATES,
    _DAY,
    _HALF_GAP,
    _ISO,
    _JAN4_2001,
    _KIND_POINTS,
    _LINE,
    _LO_MS,
    _MS,
    _PAST,
    _SCATTER,
    _both,
    _bounds_for,
    _card,
    _drawn,
    _filter,
    _frame,
    _hover_formatters,
    _hover_tooltips,
    _kind_frame,
    _kpi,
    _outside,
    _plot_for,
    _saved,
    _served,
    _served_widgets,
    _spans,
    _spec,
    _spread_frame,
    _x_extents,
    dr,
    json,
    math,
    np,
    os,
    pd,
    warnings)


class TestTheServedFigureReadsTheDateAsTheSavedOne:

    def test_the_x_axis_is_a_date_axis(self, tmp_path):
        """The BUGS.md case: LinearAxis served, DatetimeAxis saved."""
        r, _w = _saved(tmp_path, _spec(_LINE), _frame())
        doc, _w = _served(tmp_path, _spec(_LINE), _frame())
        assert any(isinstance(a, DatetimeAxis) for a in r.figures["g1"].xaxis)
        fig = _served_fig(doc)
        assert [type(a).__name__ for a in fig.xaxis] == [
            type(a).__name__ for a in r.figures["g1"].xaxis]
        assert any(isinstance(a, DatetimeAxis) for a in fig.xaxis)

    def test_the_tooltip_writes_the_date(self, tmp_path):
        r, _w = _saved(tmp_path, _spec(_LINE), _frame())
        doc, _w = _served(tmp_path, _spec(_LINE), _frame())
        fig = _served_fig(doc)
        assert _hover_tooltips(fig) == _hover_tooltips(r.figures["g1"])
        # GAPS2 E3/G6, WP-28 S12: a Stata-format hover, not {%F}.
        assert any(("date", "@{date}{custom}") in t
                   for t in _hover_tooltips(fig))
        # GAPS2 E3/G6, WP-28 S12: each figure holds its own CustomJSHover
        # model, so compare what they are (type, code, args), not identity.
        def _fm(f):
            return [{k: (type(v).__name__, getattr(v, "code", v),
                         dict(getattr(v, "args", {}) or {}))
                     for k, v in d.items()} for d in _hover_formatters(f)]
        assert _fm(fig) == _fm(r.figures["g1"])

    def test_the_line_draws_every_date_the_saved_one_draws(self, tmp_path):
        """Stata's dates, 31dec9999 included, not its day numbers."""
        doc, _w = _served(tmp_path, _spec(_LINE), _frame())
        drawn = _drawn(_served_fig(doc))
        assert drawn and all(d == _ISO for d in drawn), drawn

    @pytest.mark.parametrize("kind,values,iso", [
        # `display %tdCCYY-NN-DD 14977' 2001-01-02.
        ("td", [14977.0, 14979.0], ["2001-01-02", "2001-01-04"]),
        # tc: 14979 days of milliseconds after 01jan1960.
        ("tc", [14979 * _DAY, 14980 * _DAY], ["2001-01-04", "2001-01-05"]),
        ("tw", [2132.0, 2133.0], ["2001-01-01", "2001-01-08"]),
        ("tm", [492.0, 493.0], ["2001-01-01", "2001-02-01"]),
        ("tq", [164.0, 165.0], ["2001-01-01", "2001-04-01"]),
        ("th", [82.0, 83.0], ["2001-01-01", "2001-07-01"]),
        ("ty", [2001.0, 2002.0], ["2001-01-01", "2002-01-01"]),
    ])
    def test_every_kind_is_drawn_and_labelled_as_saved(self, tmp_path, kind,
                                                       values, iso):
        spec = _spec(_LINE, formats={"date": "%" + kind})
        df = _frame(values)
        r, _w = _saved(tmp_path, spec, df)
        doc, _w = _served(tmp_path, spec, df)
        fig, sfig = _served_fig(doc), r.figures["g1"]
        assert all(d == iso for d in _drawn(fig)), _drawn(fig)
        assert any(isinstance(a, DatetimeAxis) for a in fig.xaxis)
        # The tick formatter matched to the kind, as the saved one.
        assert (fig.xaxis[0].formatter.properties_with_values()
                == sfig.xaxis[0].formatter.properties_with_values())

    def test_a_date_on_the_y_axis(self, tmp_path):
        plots = [{"type": "line", "yvar": "date", "xvar": "close",
                  "options": {}}]
        doc, _w = _served(tmp_path, _spec(plots), _frame())
        fig = _served_fig(doc)
        assert any(isinstance(a, DatetimeAxis) for a in fig.yaxis)
        assert not any(isinstance(a, DatetimeAxis) for a in fig.xaxis)

    def test_a_date_and_a_number_on_one_axis_is_no_date_axis(self, tmp_path):
        """The saved rule (_figure_date_kind): two layers disagreeing about
        the x's kind get a numeric axis, and say nothing."""
        plots = [{"type": "line", "yvar": "close", "xvar": "date",
                  "options": {}},
                 {"type": "scatter", "yvar": "close", "xvar": "close",
                  "options": {}}]
        r, _w = _saved(tmp_path, _spec(plots), _frame())
        doc, _w = _served(tmp_path, _spec(plots), _frame())
        assert [type(a).__name__ for a in _served_fig(doc).xaxis] == [
            type(a).__name__ for a in r.figures["g1"].xaxis]

    def test_xscale_log_on_a_date_axis_draws_a_log_axis(self, tmp_path):
        # Flipped (WP-44 AX-18): the note and the date axis were wrong
        # because twoway draws a log scale with date labels there.
        from bokeh.models import LogAxis
        spec = _spec(_LINE, graph_options={"xscale": "log"})
        _r, sw = _saved(tmp_path, spec, _frame())
        doc, vw = _served(tmp_path, spec, _frame())
        assert not [m for m in sw + vw if "meaningless" in m]
        assert any(isinstance(a, LogAxis) for a in _served_fig(doc).xaxis)
        assert any(isinstance(a, LogAxis) for a in _r.figures["g1"].xaxis)

    @pytest.mark.parametrize("ptype", _COMPUTED)
    def test_every_layer_is_drawn_where_the_saved_one_is(self, tmp_path,
                                                         ptype):
        """Every plot type that reads a date column: the served x extents
        are the saved page's, in milliseconds on the date axis."""
        opts = ({"mlabel": "date"} if ptype in ("rscatter", "pcscatter")
                else {})
        spec = _spec([_plot_for(ptype, opts)])
        r, _w = _saved(tmp_path, spec, _spread_frame())
        doc, _w = _served(tmp_path, spec, _spread_frame())
        served = sorted(_x_extents(_served_fig(doc)))
        saved = sorted(_x_extents(r.figures["g1"]))
        assert served == saved
        # Flipped (WP-44 AX-18): a lone lfit or kdensity is drawn at Stata's
        # day numbers on a numeric axis, as twoway labels it.
        lo, hi = _bounds_for(ptype)
        assert served and all(lo <= e[2] and e[3] <= hi for e in served)

    def test_a_by_graph_over_dates(self, tmp_path):
        df = _spread_frame()
        df["grp"] = [float(i % 2) for i in range(12)]
        spec = _spec([_plot_for("line")], graph_options={"by": "grp"})
        r, _w = _saved(tmp_path, spec, df)
        doc, _w = _served(tmp_path, spec, df)
        figs = _figs(doc)
        assert len(figs) == 2
        for fig in figs:
            assert any(isinstance(a, DatetimeAxis) for a in fig.xaxis)
        served = sorted(sorted(_x_extents(f)) for f in figs)
        saved = sorted(sorted(_x_extents(r.figures[k]))
                       for k in ("g1__by__0", "g1__by__1"))
        assert served == saved

    def test_a_hover_date_on_a_numeric_axis(self, tmp_path):
        spec = _spec([{"type": "scatter", "yvar": "close", "xvar": "close",
                       "options": {}}], graph_options={"hover": "date"})
        r, _w = _saved(tmp_path, spec, _frame())
        doc, _w = _served(tmp_path, spec, _frame())
        fig = _served_fig(doc)
        assert _hover_tooltips(fig) == _hover_tooltips(r.figures["g1"])
        # GAPS2 E3/G6, WP-28 S12: a Stata-format hover, not {%F}.
        assert any(("date", "@{date}{custom}") in t
                   for t in _hover_tooltips(fig))

    def test_a_date_past_statas_range_is_one_missing_point(self, tmp_path):
        """Alone, counted once, in the same words as the saved page."""
        df = _frame(_DATES[:4] + [_PAST])
        _r, sw = _saved(tmp_path, _spec(_SCATTER), df)
        doc, vw = _served(tmp_path, _spec(_SCATTER), df)
        assert _outside(vw) == _outside(sw) and len(_outside(vw)) == 1
        (col,) = _drawn(_served_fig(doc))
        assert col == _ISO[:4]


class TestTheServedKpiReadsTheDate:

    def test_max_and_min_are_dates(self, tmp_path):
        kpis = [_kpi("k1", "max"), _kpi("k2", "min")]
        doc, _w = _served(tmp_path, _spec(_LINE, kpis=kpis), _frame())
        texts = {d.text for d in doc.select({"type": Div})}
        cards = {n: [_card(t, n) for t in texts if _card(t, n)]
                 for n in ("k1", "k2")}
        # `display %td 2936549' 31dec9999; `display %td 14977' 02jan2001.
        assert cards == {"k1": ["31dec9999"], "k2": ["02jan2001"]}

    def test_a_sum_of_dates_is_named_as_the_saved_page_names_it(
            self, tmp_path):
        kpis = [_kpi("k1", "sum")]
        _r, sw = _saved(tmp_path, _spec(_LINE, kpis=kpis), _frame())
        _doc, vw = _served(tmp_path, _spec(_LINE, kpis=kpis), _frame())
        want = [m for m in sw if "adds up dates" in m]
        assert want and [m for m in vw if "adds up dates" in m] == want

    def test_count_of_a_date_is_a_count(self, tmp_path):
        doc, _w = _served(tmp_path, _spec(_LINE, kpis=[_kpi("k1", "count")]),
                          _frame())
        texts = [d.text for d in doc.select({"type": Div})]
        assert [_card(t, "k1") for t in texts if _card(t, "k1")] == ["5"]


class TestTheServedDateFilter(helpers_of(_src.TestTheServedDateFilter)):
    def test_a_range_is_a_date_range_over_every_date(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("range")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, DateRangeSlider)
        assert (w.start, w.end) == (_MS[0], _MS[-1])
        assert tuple(w.value) == (_MS[0], _MS[-1])

    def test_a_slider_is_a_date_slider_over_every_date(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("slider")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, DateSlider)
        assert (w.start, w.end, w.value) == (_MS[0], _MS[-1], _MS[0])

    def test_a_dropdown_lists_what_the_saved_one_lists(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("dropdown")])
        r, _w = _saved(tmp_path, spec, _frame())
        doc, _w = _served(tmp_path, spec, _frame())
        (sw,) = [w for w in r.filter_widgets if isinstance(w, Select)]
        (vw,) = _served_widgets(doc, Select)
        assert vw.options == sw.options

    def test_a_range_move_keeps_the_dates_inside_it(self, tmp_path):
        """02jan2001 to 05jan2001: four points, and the card's max is
        05jan2001, as `display %td' writes it (the saved page's callback gives the same,
        test_date_range.py)."""
        spec = _spec(_SCATTER, filters=[_filter("range")],
                     kpis=[_kpi("k1", "max")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, DateRangeSlider)
        _fire(w, (_MS[0], _MS[3]))
        assert _drawn(_served_fig(doc)) == [_ISO[:4]]
        texts = [d.text for d in doc.select({"type": Div})]
        assert [_card(t, "k1") for t in texts if _card(t, "k1")] == [
            "05jan2001"]
        _fire(w, (_MS[0], _MS[4]))
        assert _drawn(_served_fig(doc)) == [_ISO]

    def test_a_slider_move_keeps_the_dates_from_it(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("slider")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, DateSlider)
        _fire(w, _MS[2])
        assert _drawn(_served_fig(doc)) == [_ISO[2:]]

    def test_a_dropdown_move_keeps_its_one_date(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("dropdown")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, Select)
        _fire(w, w.options[2][0])
        assert _drawn(_served_fig(doc)) == [[_ISO[1]]]

    def test_a_redrawn_layer_stays_on_the_date_axis_after_a_move(
            self, tmp_path):
        """An lfit over dates, refitted from the rows the move keeps: every
        x it draws lies among them, in milliseconds."""
        spec = _spec([_plot_for("scatter"), _plot_for("lfit")],
                     filters=[_filter("range")])
        doc, _w = _served(tmp_path, spec, _spread_frame())
        (w,) = _served_widgets(doc, DateRangeSlider)
        hi = _LO_MS + 150 * _DAY
        _fire(w, (_LO_MS, hi))
        ext = _x_extents(_served_fig(doc))
        assert ext and all(_LO_MS - _HALF_GAP <= e[2] and e[3] <= hi
                           for e in ext), ext
        doc.to_json()

    def test_a_move_on_a_numeric_filter_keeps_the_dates(self, tmp_path):
        spec = _spec(_SCATTER, filters=[_filter("range", "close")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, RangeSlider)
        _fire(w, (2.0, 3.0))
        assert _drawn(_served_fig(doc)) == [_ISO[1:3]]
        doc.to_json()

    def test_a_missing_date_survives_a_move(self, tmp_path):
        """A NaT in a list failed the page's JSON (test_dates.py); the move
        writes the column as an array."""
        df = _frame(_DATES[:3] + [math.nan, _DATES[4]])
        spec = _spec([{"type": "scatter", "yvar": "close", "xvar": "close",
                       "options": {}}], filters=[_filter("range", "close")],
                     graph_options={"hover": "date"})
        doc, _w = _served(tmp_path, spec, df)
        (w,) = _served_widgets(doc, RangeSlider)
        _fire(w, (1.0, 4.0))
        doc.to_json()


class TestHostileDateFilterValues(helpers_of(_src.TestHostileDateFilterValues)):
    @pytest.mark.parametrize("value", [
        (-1e300, 1e300), (float("nan"), float("nan")), (0, 0),
        (_MS[4], _MS[0])])
    def test_a_range_value_never_raises(self, tmp_path, value):
        spec = _spec(_SCATTER, filters=[_filter("range")])
        doc, _w = _served(tmp_path, spec, _frame())
        (w,) = _served_widgets(doc, DateRangeSlider)
        w.value = value
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for cb in list(w._callbacks.get("value_throttled", [])):
                cb("value", None, value)
        doc.to_json()

    def test_an_unreadable_bound_restricts_to_nothing_drawn(self):
        df = pd.DataFrame({"d": pd.Series(
            np.array(["2001-01-02", "2001-01-03"], dtype="datetime64[ms]"))})
        w = RangeSlider(start=0, end=1, value=(0, 1), step=1)
        w._dash_var, w._dash_ftype = "d", "range"
        w.value = (float("nan"), float("nan"))
        assert list(dr._dash_frame_filter_mask(df, [w])) == [False, False]

    def test_a_date_mask_reads_datetime_and_number_bounds_alike(self):
        import datetime as _dt
        df = pd.DataFrame({"d": pd.Series(np.array(
            ["2001-01-02", "2001-01-03", "2001-01-04"],
            dtype="datetime64[ms]"))})
        w = DateRangeSlider(start=_MS[0], end=_MS[2], value=(_MS[0], _MS[2]))
        w._dash_var, w._dash_ftype = "d", "range"
        w.value = (_MS[1], _MS[2])
        by_ms = list(dr._dash_frame_filter_mask(df, [w]))
        w.value = (_dt.date(2001, 1, 3), _dt.date(2001, 1, 4))
        assert list(dr._dash_frame_filter_mask(df, [w])) == by_ms == [
            False, True, True]


class TestOneColumnReader(helpers_of(_src.TestOneColumnReader)):
    def test_the_app_loads_through_the_saved_reader(self, tmp_path):
        """The served app carries the saved loader's column reader and
        calls it, where it coerced every column with pd.to_numeric."""
        from date_range_helpers import _write
        sp, dp = _write(tmp_path, _spec(_LINE), _frame())
        ap = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        assert "def _dash_load_columns(" in src
        loader = src[src.index("def _load_spec_and_data"):]
        loader = loader[:loader.index("\n\n\n")]
        assert "_dash_load_columns(" in loader
        code = "\n".join(ln.split("#")[0] for ln in loader.splitlines())
        assert "pd.to_numeric" not in code


class TestANumberOnADateAxisIsAStataDate(helpers_of(_src.TestANumberOnADateAxisIsAStataDate)):
    def test_xline_on_a_td_axis_is_drawn_at_04jan2001(self, tmp_path):
        """The BUGS.md case: xline(14979) was 1970-01-01 00:00:14.979."""
        spec = _spec(_LINE, graph_options={"xline": "14979"})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            assert _spans(fig, "height") == [_JAN4_2001], mode

    @pytest.mark.parametrize("kind,value,ms", _KIND_POINTS)
    def test_xline_in_every_unit(self, tmp_path, kind, value, ms):
        spec = _spec(_LINE, formats={"date": "%" + kind},
                     graph_options={"xline": repr(value)})
        for mode, fig, _w in _both(tmp_path, spec, _kind_frame(kind, value)):
            assert _spans(fig, "height") == [ms], (mode, kind)

    @pytest.mark.parametrize("kind,value,ms", _KIND_POINTS)
    def test_xscale_range_in_every_unit(self, tmp_path, kind, value, ms):
        spec = _spec(_LINE, formats={"date": "%" + kind},
                     graph_options={"xscale": f"range({value!r} {value!r})"})
        # WP-28 B2: range() widens only; the data run one period either
        # side of it, so the axis spans them, padded (this pinned the
        # degenerate (ms, ms)).
        ends = []
        for mode, fig, _w in _both(tmp_path, spec, _kind_frame(kind, value)):
            assert isinstance(fig.x_range, Range1d), mode
            assert fig.x_range.start < ms < fig.x_range.end, mode
            ends.append((fig.x_range.start, fig.x_range.end))
        assert ends[0] == ends[1], ends

    def test_xscale_range_on_a_td_axis(self, tmp_path):
        """xscale(range(14977 14980)): 02jan2001 and 05jan2001 are dates,
        read in the variable's unit; range() widens only (WP-28 B2), so
        the axis spans the data's 02jan2001 to 31dec9999."""
        spec = _spec(_LINE, graph_options={"xscale": "range(14977 14980)"})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            # The hull the padded Range1d was drawn from (WP-28 B2): the
            # data's 9999-12-31 widens it far past 05jan2001.
            lo, hi = dr._dash_range_hull(fig.x_range)
            assert lo == pytest.approx(_MS[0], abs=1), mode
            assert hi == pytest.approx(_MS[4], abs=1), mode

    def test_one_range_value_inside_the_data_changes_nothing(self,
                                                              tmp_path):
        """Was test_one_range_bound_keeps_the_datas_other, which pinned the
        axis's start at 04jan2001: range() never narrows (WP-28 B2), and
        14979 is the third of the four dates, so the axis spans the data
        (02jan2001 to 05jan2001), padded, and is not narrowed to it."""
        spec = _spec(_LINE, graph_options={"xscale": "range(14979 .)"})
        df = _frame(_DATES[:4])
        for mode, fig, _w in _both(tmp_path, spec, df):
            assert isinstance(fig.x_range, Range1d), mode
            lo, hi = dr._dash_range_hull(fig.x_range)
            assert lo == pytest.approx(_MS[0], abs=1), mode
            assert hi == pytest.approx(_MS[3], abs=1), mode
            assert fig.x_range.start < _JAN4_2001, mode

    def test_xlabel_numbers_tick_at_their_dates(self, tmp_path):
        """xlabel(14977 14979): ticks at 02jan2001 and 04jan2001, written
        as dates."""
        spec = _spec(_LINE, graph_options={"xlabel": "14977 14979"})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            (ax,) = fig.xaxis
            assert isinstance(ax.ticker, FixedTicker), mode
            assert list(ax.ticker.ticks) == [_MS[0], _MS[2]], mode
            assert isinstance(ax, DatetimeAxis), mode

    def test_xlabel_text_labels_are_keyed_by_their_dates(self, tmp_path):
        spec = _spec(_LINE, graph_options={
            "xlabel": '14977 "start" 14979 "mid"'})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            (ax,) = fig.xaxis
            assert list(ax.ticker.ticks) == [_MS[0], _MS[2]], mode
            assert dict(ax.major_label_overrides) == {
                _MS[0]: "start", _MS[2]: "mid"}, mode
            assert json.loads(ax.formatter.args["labels"]) == {
                str(_MS[0]): "start", str(_MS[2]): "mid"}, mode

    def test_xtick_positions_are_dates(self, tmp_path):
        spec = _spec(_LINE, graph_options={"xtick": "14978"})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            (ax,) = fig.xaxis
            assert list(ax.ticker.args["extra"]) == [_MS[1]], mode

    @pytest.mark.parametrize("kind,value,ms", _KIND_POINTS)
    def test_yline_on_a_date_y_axis(self, tmp_path, kind, value, ms):
        plots = [{"type": "line", "yvar": "date", "xvar": "close",
                  "options": {}}]
        spec = _spec(plots, formats={"date": "%" + kind},
                     graph_options={"yline": repr(value)})
        for mode, fig, _w in _both(tmp_path, spec, _kind_frame(kind, value)):
            assert _spans(fig, "width") == [ms], (mode, kind)

    def test_a_numeric_axis_keeps_its_numbers(self, tmp_path):
        """No date variable on the axis: xline(2) is at 2."""
        spec = _spec([{"type": "line", "yvar": "date", "xvar": "close",
                       "options": {}}],
                     graph_options={"xline": "2", "xlabel": "1 3",
                                    "xscale": "range(1 4)"})
        for mode, fig, _w in _both(tmp_path, spec, _frame()):
            assert _spans(fig, "height") == [2.0], mode
            assert list(fig.xaxis[0].ticker.ticks) == [1.0, 3.0], mode
            # range() widens only (WP-28 B2): 1-4 inside close's 1-5.
            assert dr._dash_range_hull(fig.x_range) == pytest.approx(
                (1.0, 5.0)), mode

    def test_a_number_past_statas_range_is_named_and_not_drawn(
            self, tmp_path):
        """`display %td 2936550' prints the number: no date to draw at.
        Named once per option, in the same words in both modes; the lines
        that are dates are drawn."""
        spec = _spec(_LINE, graph_options={"xline": "2936550 14979 1e300"})
        got = []
        for mode, fig, w in _both(tmp_path, spec, _frame()):
            assert _spans(fig, "height") == [_JAN4_2001], mode
            notes = [m for m in w if "xline(" in m and "not a date" in m]
            assert len(notes) == 1, (mode, w)
            got.append(notes)
        assert got[0] == got[1]
