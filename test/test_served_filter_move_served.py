"""The served application's tests of test_served_filter_move.py.

Split from test_served_filter_move.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_filter_move.py.
"""
import pytest  # noqa: F401

import test_served_filter_move as _src
from split_helpers import helpers_of
from served_filter_move_helpers import (
    _drawn_source,
    _figures,
    _move,
    _saved_selection,
    _served_cards)
from test_served_filter_move import (
    ColumnDataSource,
    _DROPDOWN,
    _MLABEL_REP,
    _MLABEL_X,
    _PRICE_RANGE,
    _RANGE,
    _SELECTIONS,
    _layer_source,
    _missing_foreign,
    _sc,
    _served_selection,
    _served_source,
    _vbar_widths,
    dr,
    np,
    pd,
    plot_for,
    time,
    tp,
    warnings)


class TestTheUnlinkedRefresh(helpers_of(_src.TestTheUnlinkedRefresh)):
    def test_it_writes_the_rows_of_its_own_that_the_move_keeps(self):
        df, src, snap = _layer_source()
        frame = df[df["foreign"] == 1]            # labels 1, 3, 5, 7, 9
        out = dr._dash_refresh_unlinked(src, frame, snap)
        data = dict(src.data)
        assert data == out
        assert list(data["index"]) == [3, 5, 7]
        assert list(data["weight"]) == [1800.0, 3100.0, 2010.0]
        assert list(data["mpg"]) == [30.0, 19.0, 28.0]
        # The derived column keeps each row's own value: rep 5, 3, 4.
        assert list(data[_MLABEL_REP]) == ["r5", "r3", "r4"]

    def test_a_row_the_source_never_held_is_not_added(self):
        """A row dropped at the first draw -- its x missing -- stays out
        after a move, as on the saved page, and every column keeps one
        value per row."""
        df, _, _ = _layer_source()
        df.loc[4, "weight"] = np.nan
        clean = df.iloc[2:8].dropna(subset=["weight"])
        src = ColumnDataSource(clean[["weight", "mpg"]])
        snap = {c: list(v) for c, v in src.data.items()}
        dr._dash_refresh_unlinked(src, df, snap)
        assert list(src.data["index"]) == [2, 3, 5, 6, 7]
        assert {len(v) for v in src.data.values()} == {5}

    def test_a_source_without_row_labels_takes_the_frames_rows(self):
        """A graph's placeholder -- the dataset's columns, no ``index`` --
        is written with the frame's rows, as it always was."""
        df = tp._DF.copy()
        src = ColumnDataSource({"weight": df["weight"].tolist(),
                                "mpg": df["mpg"].tolist()})
        snap = {c: list(v) for c, v in src.data.items()}
        frame = df[df["foreign"] == 0]
        dr._dash_refresh_unlinked(src, frame, snap)
        assert list(src.data["weight"]) == frame["weight"].tolist()
        assert "index" not in src.data

    def test_a_move_that_keeps_nothing_empties_every_column(self):
        df, src, snap = _layer_source()
        dr._dash_refresh_unlinked(src, df.iloc[0:0], snap)
        assert {k: len(v) for k, v in src.data.items()} == {
            k: 0 for k in snap}


class TestTheReportedCase(helpers_of(_src.TestTheReportedCase)):
    def test_the_served_scatter_keeps_its_in_after_the_move(self):
        doc, _ = tp._served(self._SPEC)
        (fig,) = _figures(doc)
        before, _ = self._observations(tp._figure_profile(fig))
        assert before == list(range(40, 61))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _move(doc, "Select", "Foreign")
        obs, ends = self._observations(tp._figure_profile(fig))
        assert obs == list(range(53, 61)), obs
        assert ends == ((2020.0, 2830.0), (27.1737, 19.352)), ends


class TestTheTotalPanelAfterAMove:
    """by(foreign, total), observation 10's foreign missing, a price range
    of 4500-11385.  Stata, 24sep2026: ``twoway scatter mpg weight if price
    >= 4500 & price <= 11385, by(foreign, total)`` leaves sersets of 2, 3
    and 5 observations -- the Total panel never holds the missing value
    (``count if ... & !missing(foreign)`` is 5, without it 6) -- and
    ``regress mpg weight`` on those 5 gives 29.5622 at weight 1800 and
    13.1101 at 4080.  The served move handed the Total panel every row the
    range kept, observation 10 included."""

    @pytest.fixture(autouse=True)
    def _with_a_missing_group(self, monkeypatch):
        monkeypatch.setattr(tp, "_DF", _missing_foreign())

    @staticmethod
    def _spec(ptype):
        return tp._spec([plot_for(ptype)], {"filter": _RANGE},
                        {"by": "foreign, total"})

    @staticmethod
    def _served(spec):
        doc, _ = tp._served(spec)
        figs = _figures(doc)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _move(doc, "RangeSlider", _PRICE_RANGE)
        return [tp._figure_profile(f) for f in figs]

    @staticmethod
    def _saved(spec):
        std, _ = tp._saved_with_qualifier(
            spec, "price >= 4500 & price <= 11385")
        return std

    def test_each_panels_scatter_holds_statas_rows(self):
        spec = self._spec("scatter")
        for mode, profs in (("served", self._served(spec)),
                            ("saved", self._saved(spec))):
            rows = [p["glyphs"][0]["rows"] for p in profs]
            assert rows == [2, 3, 5], (mode, rows)

    def test_the_total_panels_fit_is_statas(self):
        spec = self._spec("lfit")
        for mode, profs in (("served", self._served(spec)),
                            ("saved", self._saved(spec))):
            c = profs[2]["glyphs"][0]["coords"]
            ends = ((c["x"][1][0], c["x"][1][-1]),
                    (c["y"][1][0], c["y"][1][-1]))
            assert ends == ((1800.0, 4080.0), (29.5622, 13.1101)), (mode,
                                                                    ends)


@pytest.mark.parametrize("name,spec,figure,rows,move,stata", _SELECTIONS,
                         ids=[s[0] for s in _SELECTIONS])
class TestASelectionAfterAMove:
    """Brush, then move a filter: the served selection is cleared and the
    card reads the saved page's number, which is Stata's."""

    def test_the_card_is_the_saved_pages_and_statas(self, name, spec, figure,
                                                    rows, move, stata):
        _, srv_after, _ = _served_selection(spec, figure, rows, ["move"],
                                            move)
        _, std_after, _ = _saved_selection(spec, figure, rows, ["move"],
                                           move)
        assert std_after == {"k1": stata}, (name, std_after)
        assert srv_after == std_after, (
            f"{name}: after the move the served card reads {srv_after}, "
            f"the saved page's {std_after}")

    def test_the_selection_is_cleared(self, name, spec, figure, rows, move,
                                      stata):
        """A selection names positions, and the move put other rows there:
        kept, it lights up observations nobody brushed."""
        _, _, srv_sel = _served_selection(spec, figure, rows, ["move"], move)
        _, _, std_sel = _saved_selection(spec, figure, rows, ["move"], move)
        assert std_sel == [] and srv_sel == [], (name, std_sel, srv_sel)

    def test_the_brush_itself_changed_the_card(self, name, spec, figure, rows,
                                               move, stata):
        """Guards the guard: the brush moved the card off the move's
        number, so the number after the move is the move's doing."""
        brushed, _, _ = _served_selection(spec, figure, rows, [], move)
        assert brushed.get("k1") not in (None, stata), (name, brushed)


class TestAClearedBrushCountsTheGraphsRows:
    """No move: brush, then clear.  The saved page's brush script counts
    its brushed source whole when nothing is selected -- the graph's rows --
    and the served one counted every row of the data.  A graph ``if
    foreign == 1``: Stata's ``summarize mpg if foreign == 1`` is 23.4, and
    of all ten 21.5."""

    _SPEC = tp._spec([_sc()], kpis=[tp._kpi(update="brush")],
                     if_expr="foreign == 1")

    def test_both_modes_read_the_graphs_rows(self):
        _, srv, _ = _served_selection(self._SPEC, 0, [0, 1], [[]])
        _, std, _ = _saved_selection(self._SPEC, 0, [0, 1], [[]])
        assert std == {"k1": "23.4"}, std
        assert srv == std, (srv, std)

    def test_a_graph_of_every_row_still_reads_every_row(self):
        spec = tp._spec([_sc()], kpis=[tp._kpi(update="brush")])
        _, srv, _ = _served_selection(spec, 0, [0, 1], [[]])
        assert srv == {"k1": "21.5"}, srv


class TestAdversarialFilterMoves(helpers_of(_src.TestAdversarialFilterMoves)):
    def test_no_widget_value_widens_a_layers_own_rows(self):
        """Bypass: every value the Select admits -- its "All" sentinel, a
        value outside its options, the empty string, NUL, a very long one,
        another spelling of a code -- leaves each layer inside its own rows
        (labels 2-7 for in 3/8; mpg > 18 for the if)."""
        own_in = set(range(2, 8))
        own_if = set(tp._DF.index[tp._DF["mpg"] > 18])
        for v in ("__all__", "not-an-option", "", "\x00", "9" * 100000,
                  "1.0"):
            a, b = self._after(v)
            assert set(a) <= own_in and set(b) <= own_if, (v, a, b)
        # Back at "All" after Foreign, each layer draws its own rows whole.
        assert self._after("1", "__all__") == [sorted(own_in),
                                               sorted(own_if)]

    def test_a_selection_cannot_outlive_the_rows_it_named(self):
        """Bypass: indices past the end, negative and huge, brushed before a
        move, are gone after it; none is carried onto the new rows."""
        spec = tp._spec([plot_for("scatter", in_expr="3/8")],
                        {"filter": _DROPDOWN},
                        kpis=[tp._kpi(update="brush")])
        doc, _ = tp._served(spec)
        (fig,) = _figures(doc)
        src = _drawn_source(fig)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            src.selected.indices = [-1, 0, 5, 10 ** 12, 2 ** 31 - 1]
            _move(doc, "Select", "Foreign")
        assert list(src.selected.indices) == []
        # Stata: summarize mpg if foreign == 1 in 3/8 -- the rows the graph
        # draws, as the saved page's cleared brush counts them.  Flipped
        # (WP-29 P0.11): 23.4 counted foreign rows outside the layer's in.
        assert _served_cards(doc) == {"k1": "25.66667"}

    def test_a_value_is_data_not_a_qualifier(self, tmp_path):
        """Injection: a Select value written as code, as a qualifier, or as
        markup is compared as a value -- it selects nothing, runs nothing,
        and the layers' own qualifiers are not rebuilt from it."""
        mark = tmp_path / "evaluated"
        for v in ("__import__('os').system('touch %s')" % mark,
                  "1 | 1", "foreign == 1 | foreign == 0",
                  "<img src=x onerror=alert(1)>", "index"):
            assert self._after(v) == [[], []], v
        assert not mark.exists()

    def test_a_move_over_many_rows_is_linear(self):
        """Exhaustion: the refresh matches rows by a hash, not by a search
        per row -- 300,000 rows kept from a 600,000-row snapshot in well
        under the time a quadratic match would need (hours)."""
        n = 600_000
        ids = np.arange(n)
        src = ColumnDataSource({"index": ids, "x": ids.astype(float),
                                _MLABEL_X: ["%d" % i for i in ids]})
        snap = {c: list(v) for c, v in src.data.items()}
        frame = pd.DataFrame({"x": ids[::2].astype(float)}, index=ids[::2])
        t0 = time.monotonic()
        dr._dash_refresh_unlinked(src, frame, snap)
        took = time.monotonic() - t0
        assert len(src.data["index"]) == n // 2
        assert src.data[_MLABEL_X][-1] == "%d" % (n - 2)
        assert took < 20, took


class TestTheRedrawGeometry(helpers_of(_src.TestTheRedrawGeometry)):
    def test_a_bar_takes_the_redraws_width(self):
        """Flipped (WP-30 P1.17a): the live width 168 was wrong because
        twoway draws a bar one x unit wide and caps as long as a marker of its msize (P1.17a)."""
        spec = tp._spec([plot_for("bar")], {"filter": _DROPDOWN})
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        widths = _vbar_widths(figs)
        assert widths and all(w == ("value", 1.0) for w in widths), widths
        assert not hasattr(dr, "_dash_copy_redraw_geometry")
        assert "_dash_copy_redraw_geometry" not in _served_source(spec)

    def test_extra_glyphs_are_zipped_to_the_shorter(self):
        """A graph with a bar and an rbar keeps both widths after a served
        move.

        Flipped (WP-30 P1.17a): the zip of spacing glyphs is gone because
        twoway draws a bar one x unit wide and caps as long as a marker of its msize (P1.17a).
        """
        spec = tp._spec([plot_for("bar"), plot_for("rbar")],
                        {"filter": _DROPDOWN})
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        widths = _vbar_widths(figs)
        assert widths == [("value", 1.0), ("value", 1.0)], widths

    # Parametrized over both formats: written in test_served_filter_move.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_non_finite_or_non_positive_width_is_ignored = _src.TestTheRedrawGeometry.test_a_non_finite_or_non_positive_width_is_ignored
    test_a_zero_width_is_drawn = _src.TestTheRedrawGeometry.test_a_zero_width_is_drawn
    test_an_untagged_source_is_left_alone = _src.TestTheRedrawGeometry.test_an_untagged_source_is_left_alone


class TestTheServedBarAfterAMove:

    @pytest.mark.parametrize("t", ["bar", "rbar"])
    def test_the_served_width_is_the_kept_rows_spacing(self, t):
        """Flipped (WP-30 P1.17a): 168 was wrong because twoway draws a bar one x unit wide and caps as long as a marker of its msize (P1.17a)."""
        spec = tp._spec([plot_for(t)], {"filter": "foreign, type(dropdown)"})
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        widths = [g["coords"].get("width") for f in figs for g in f["glyphs"]
                  if g["type"] == "VBar"]
        assert widths and all(w == ("value", 1.0) for w in widths), widths
