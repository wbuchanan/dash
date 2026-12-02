"""The served application's tests of test_colorvar_forms.py.

Split from test_colorvar_forms.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_forms.py.
"""
import pytest  # noqa: F401

import test_colorvar_forms as _src
from split_helpers import helpers_of
from colorvar_forms_helpers import _both, _colorbar
from test_colorvar_forms import (
    ColumnDataSource,
    CustomJS,
    FixedTicker,
    LinearColorMapper,
    _bins_plans,
    _colorvar_legend,
    _fire_range,
    _saved_root,
    cb,
    dr,
    figure,
    json,
    make_data_json,
    np,
    pd)
import mode_parity_helpers as tp  # noqa: E402


class TestZOptions(helpers_of(_src.TestZOptions)):
    def test_ztitle_titles_the_discrete_key(self):
        plots = [tp.plot_for("scatter", {"colorvar": "rep",
                                         "colordiscrete": "colordiscrete"})]
        r, doc, std_w, srv_w = _both(go={"ztitle": "Repair"}, plots=plots)
        std_fig = list(r.figures.values())[0]
        std_leg = _colorvar_legend(std_fig)
        srv_leg = _colorvar_legend(doc)
        assert std_leg is not None and std_leg.title == "Repair"
        assert srv_leg is not None and srv_leg.title == "Repair"
        assert not any("ztitle" in w for w in std_w + srv_w)

    def test_ztitle_titles_the_colour_bar(self):
        plots = [tp.plot_for("scatter", {"colorvar": "price"})]
        r, doc, std_w, srv_w = _both(go={"ztitle": "Repair"}, plots=plots)
        std_fig = list(r.figures.values())[0]
        assert _colorbar(std_fig).title == "Repair"
        assert _colorbar(doc).title == "Repair"
        assert not any("ztitle" in w for w in std_w + srv_w)

    def test_zlabel_ticks_the_colour_bar(self):
        plots = [tp.plot_for("scatter", {"colorvar": "price"})]

        r, _doc, _sw, _rw = _both(go={"zlabel": "4000(4000)16000"},
                                  plots=plots)
        bar = _colorbar(list(r.figures.values())[0])
        assert isinstance(bar.ticker, FixedTicker)
        assert sorted(bar.ticker.ticks) == [4000.0, 8000.0, 12000.0,
                                            16000.0]

        r2, _doc2, _sw2, _rw2 = _both(go={"zlabel": "#3"}, plots=plots)
        bar2 = _colorbar(list(r2.figures.values())[0])
        # WP-30 P1.23b: zlabel(#3) as Bokeh's BasicTicker was wrong
        # because twoway places #N key ticks by its natscale rule (15,000
        # 15,200 15,400 for sp500's dates).
        assert isinstance(bar2.ticker, FixedTicker)
        assert list(bar2.ticker.ticks) == [5000.0, 10000.0, 15000.0]
        assert [bar2.major_label_overrides[t] for t in bar2.ticker.ticks] \
            == ["5,000", "10,000", "15,000"]

        r3, _doc3, _sw3, _rw3 = _both(go={"zlabel": "none"}, plots=plots)
        bar3 = _colorbar(list(r3.figures.values())[0])
        assert isinstance(bar3.ticker, FixedTicker)
        assert list(bar3.ticker.ticks) == []

    def test_zscale_range_widens_log_switches_reverse_flips(self):
        plots = [tp.plot_for("scatter", {"colorvar": "price"})]

        r, _d, _sw, _rw = _both(go={"zscale": "range(0 20000)"}, plots=plots)
        bar = _colorbar(list(r.figures.values())[0])
        assert bar.color_mapper.low == 0.0
        assert bar.color_mapper.high == 20000.0

        lo0, hi0 = float(tp._DF["price"].min()), float(tp._DF["price"].max())
        r2, _d2, _sw2, _rw2 = _both(go={"zscale": "range(5000 6000)"},
                                    plots=plots)
        bar2 = _colorbar(list(r2.figures.values())[0])
        # range() widens only: a narrower request leaves the bar as it is.
        # Flipped (WP-42 CV-8): the continuous key was a 256-step gradient; twoway bins at its z ticks (CV-8); the stepped bar over 3,799 ..
        # 11,385 (ticks 4,000 .. 12,000 by 2,000).
        assert lo0 == 3799.0 and hi0 == 11385.0
        # Flipped (WP-42 CV-3): dash's colour key was a ColorBar; twoway
        # draws swatches beside a z axis (CV-3), its line from the lower of
        # the minimum and the first tick to the higher of the maximum and
        # the last (colorvar_key_truth.json K_cont).
        assert bar2.color_mapper.low == 3799.0
        assert bar2.color_mapper.high == 12000.0

        from bokeh.models import LogColorMapper
        r3, _d3, _sw3, _rw3 = _both(go={"zscale": "log"}, plots=plots)
        bar3 = _colorbar(list(r3.figures.values())[0])
        # Flipped (WP-42 CV-3): the key cell's z axis is a log axis.
        from bokeh.models import LogAxis
        assert LogColorMapper is not None
        assert isinstance(bar3.axis, LogAxis)

        r4, _d4, _sw4, _rw4 = _both(plots=plots)
        default_bar = _colorbar(list(r4.figures.values())[0])
        r5, _d5, _sw5, _rw5 = _both(go={"zscale": "reverse"}, plots=plots)
        rev_bar = _colorbar(list(r5.figures.values())[0])
        # Flipped (WP-42 CV-8): reversing the palette was wrong because
        # twoway colours the levels as without reverse (colorvar_truth.json
        # zscale_rev, colorvar_steps_truth.json); only its key is upside
        # down, the key cell's (42-03).
        # Flipped (WP-42 CV-3): the key cell's swatches are the levels'
        # colours, the same with and without reverse.
        _sw = (lambda b: list(b.axis.ticker.ticks))
        assert _sw(rev_bar) == _sw(default_bar)

    def test_a_z_option_on_a_discrete_key_is_named_once(self):
        plots = [tp.plot_for("scatter", {"colorvar": "rep",
                                         "colordiscrete": "colordiscrete"})]
        # Flipped (WP-42 CV-15): zlabel(1(1)5) was named, the discrete key
        # having no axis; twoway draws it on the key's z axis (C24), and
        # so does the key cell, in silence.  What the cell does not draw
        # (angle()) is named once.
        r, _d, std_w, srv_w = _both(go={"zlabel": "1(1)5"}, plots=plots)
        assert not [w for w in std_w + srv_w if "zlabel" in w]
        (cell,) = cb.axis_key_cells(r._last_layout_root)
        assert cb.axis_key_texts(cell) == ["5", "4", "3", "2", "1"]
        _r1, _d1, std_w1, srv_w1 = _both(go={"zlabel": "1(1)5, angle(45)"},
                                         plots=plots)
        assert len([w for w in std_w1 if "zlabel" in w]) == 1
        assert len([w for w in srv_w1 if "zlabel" in w]) == 1

        plots_by = [tp.plot_for("scatter", {"colorvar": "rep",
                                            "colordiscrete": "colordiscrete"})]
        _r2, _d2, std_w2, _srv_w2 = _both(
            go={"zlabel": "1(1)5, angle(45)", "by": "foreign"},
            plots=plots_by)
        assert len([w for w in std_w2 if "zlabel" in w]) == 1

    def test_an_unknown_z_sub_option_is_named(self):
        plots = [tp.plot_for("scatter", {"colorvar": "price"})]

        _r, _d, std_w, _sw = _both(
            go={"ztitle": '"Repair", orientation(vertical)'}, plots=plots)
        assert any("orientation(vertical)" in w for w in std_w)

        _r2, _d2, std_w2, _sw2 = _both(go={"zscale": "alt"}, plots=plots)
        assert any("alt" in w for w in std_w2)

        _r3, _d3, std_w3, _sw3 = _both(
            go={"zlabel": "4000(4000)12000, format(%9.2f)"}, plots=plots)
        # WP-30 P1.23b: naming format(%9.2f) was wrong because twoway
        # writes the key in it (0.00 5000.00 ...).
        assert not any("format(%9.2f)" in w for w in std_w3)
        bar3 = _colorbar(list(_r3.figures.values())[0])
        assert [bar3.major_label_overrides[t] for t in bar3.ticker.ticks] \
            == ["4000.00", "8000.00", "12000.00"]

    def test_ztitle_suboptions_keep_the_key_title(self):
        """WP-29 P0.4: ztitle() with only sub-options keeps the colour
        variable's title and styles it, as twoway draws it (f1, f2); a typed
        "" still removes it (f3).  It emptied the key's title."""
        # WP-30 P1.12a: _textbox_size returns the CSS string; twoway's
        # size(large) is 14 pt ('14pt').
        large = dr._textbox_size({'size': 'large'}, None)
        bar_plots = [tp.plot_for("scatter", {"colorvar": "price"})]
        r, doc, _sw, _rw = _both(go={"ztitle": ", size(large)"},
                                 plots=bar_plots)
        for bar in (_colorbar(list(r.figures.values())[0]), _colorbar(doc)):
            assert bar.title == "price"
            # Flipped (WP-42 CV-3): the key cell's z title.
            assert bar.label.text_font_size == large
        disc = [tp.plot_for("scatter", {"colorvar": "rep",
                                        "colordiscrete": "colordiscrete"})]
        r, doc, _sw, _rw = _both(go={"ztitle": ", color(red)"}, plots=disc)
        for leg in (_colorvar_legend(list(r.figures.values())[0]),
                    _colorvar_legend(doc)):
            assert leg is not None and leg.title == "rep"
            # Flipped (WP-42 CV-3): the key cell's z title's colour.
            assert leg.label.text_color == "#ff0000"
        for raw, want in ((",", "price"), ('"extra", suffix', "price\nextra"),
                          ('""', "")):
            r, doc, _sw, _rw = _both(go={"ztitle": raw}, plots=bar_plots)
            assert _colorbar(list(r.figures.values())[0]).title == want, raw
            assert _colorbar(doc).title == want, raw


class TestBothModes:
    """The saved and served mapper draw the same factors (BR-16.8)."""

    @pytest.mark.parametrize("opts", [
        {"colorvar": "rep", "colordiscrete": "colordiscrete",
         "colorcuts": "2 4"},
        {"colorvar": "rep", "colorcuts": "0 2 4"},
        {"colorvar": "price", "colorlevels": "4"},
    ])
    def test_both_modes_draw_the_same_bins(self, opts):
        plots = [tp.plot_for("scatter", opts)]
        r, doc, _sw, _rw = _both(plots=plots)
        std_fig = list(r.figures.values())[0]
        # WP-29 P0.16: the missing sentinel is None / the colour column is named under __dash_cvar.

        def _bin_column(fig_or_doc):
            rends = cb.colour_renderers(fig_or_doc)
            return cb.colour_values(rends[0]) if rends else None

        std_binned = _bin_column(std_fig)
        srv_binned = _bin_column(doc)
        assert std_binned is not None and srv_binned is not None
        assert std_binned == srv_binned

    def test_both_modes_draw_the_same_minmax_ticks(self):
        # colorvarminmax alone (no cuts/levels) draws the continuous
        # ColorBar, not a binned column: the saved and served mapper must
        # still agree on its ticks.
        plots = [tp.plot_for("scatter", {"colorvar": "price",
                                         "colorvarminmax": "colorvarminmax"})]
        r, doc, _sw, _rw = _both(plots=plots)
        std_bar = _colorbar(list(r.figures.values())[0])
        srv_bar = _colorbar(doc)
        assert sorted(std_bar.ticker.ticks) == sorted(srv_bar.ticker.ticks)


class TestZTitleIsData:
    def test_ztitle_text_is_data_not_markup(self):
        payload = "<b>x</b> & y"
        plots = [tp.plot_for("scatter", {"colorvar": "price"})]
        r, doc, _sw, _rw = _both(go={"ztitle": '"%s"' % payload},
                                 plots=plots)
        std_fig = list(r.figures.values())[0]
        assert _colorbar(std_fig).title == payload
        assert _colorbar(doc).title == payload
        for m in doc.select({"type": CustomJS}):
            code = getattr(m, "code", "") or ""
            assert payload not in code


class TestTheColourBinsHelpers(helpers_of(_src.TestTheColourBinsHelpers)):
    def test_colour_keys_reads_both_modes(self, tmp_path):
        import filter_truth_check as ftc
        spec = tp._spec([tp.plot_for("scatter", {"colorvar": "price"})])
        sp, dp = str(tmp_path / "s.json"), str(tmp_path / "d.json")
        with open(sp, "w") as fh:
            json.dump(spec, fh)
        with open(dp, "w") as fh:
            json.dump(make_data_json(tp._DF, tp._VALUE_LABELS,
                                     tp._LABEL_NAMES), fh)
        got = ftc.colour_keys(sp, dp)
        r, root = _saved_root(spec)
        doc, _ = tp._served(spec)
        assert [f["bars"] for f in got["saved"]] == [
            [list(b) for b in cb.colour_bars(f)]
            for f in cb._figures(root)]
        assert [f["bars"] for f in got["served"]] == [
            [list(b) for b in cb.colour_bars(f)]
            for f in cb._figures(doc)]
        # Flipped (WP-42 CV-8): the continuous key was a 256-step gradient; twoway bins at its z ticks (CV-8).
        # Flipped (WP-42 CV-3): dash's colour key was a ColorBar; twoway
        # draws swatches beside a z axis (CV-3), its line from the lower of
        # the minimum and the first tick to the higher of the maximum and
        # the last (colorvar_key_truth.json K_cont).
        assert got["saved"][0]["bars"] == [[3799.0, 12000.0]]


class TestTheServedRedrawTakesTheKeptRowsBins(helpers_of(_src.TestTheServedRedrawTakesTheKeptRowsBins)):
    def test_a_redrawn_copy_takes_the_kept_rows_bins(self):
        """Flipped (WP-32, BUGS.md "colorlevels() and colorcuts() keep the
        build's bins after a filter move"; it was
        TestTheServedRedrawKeepsTheBuildDomain::test_a_redrawn_copy_keeps_
        the_build_bins, amendment 6 / WP-29 BR-07.4, which the maintainer's
        ruling overrides): twoway cuts colorlevels() over the rows it draws
        (measured 19oct2026: colorlevels(4) over mpg 12-41 cuts at 19.25
        26.5 33.75, over 12-24 at 15 18 21), so after a move both ends of
        an rconnected layer, its markers and every level line, carry the
        kept rows' bins, each one a factor of both ends' mappers."""
        spec = tp._spec([tp.plot_for("rconnected", {
            "colorvar": "price", "colorlevels": "3"})],
            {"filter": "price, type(range)"})
        doc, _ = tp._served(spec)
        rends = cb.colour_renderers(doc)
        before = {tuple(cb.colour_mapper(r).factors) for r in rends}
        fields = {cb.colour_field(r) for r in rends}
        _fire_range(doc, (4500.0, 11385.0))
        after = {tuple(cb.colour_mapper(r).factors) for r in rends}
        assert len(after) == 1 and after != before, (before, after)
        (factors,) = after
        assert factors == ("4,749\u20136,961", "6,961\u20139,173",
                           "9,173\u201311,385"), factors
        bad = {}
        for m in doc.select({"type": ColumnDataSource}):
            for f in fields:
                for v in m.data.get(f, []):
                    if v is not None and v not in factors:
                        bad.setdefault(f, set()).add(v)
        assert not bad, f"values outside the kept rows' factors: {bad}"


class TestTheBinsPlan(helpers_of(_src.TestTheBinsPlan)):
    @pytest.mark.parametrize("kind,dom,copies,lines", [
        ("scatter", "source", 0, 0), ("line", "lines", 0, 1),
        ("connected", "source", 0, 1), ("rconnected", "source", 1, 2)])
    def test_one_plan_a_layer(self, kind, dom, copies, lines):
        doc, _ = tp._served(tp._spec([tp.plot_for(kind, {
            "colorvar": "price", "colorlevels": "3"})],
            {"filter": "price, type(range)"}))
        (plan,) = _bins_plans(doc)
        assert plan["dom"] == dom
        assert len(plan["copies"]) == copies
        assert len(plan["lines"]) == lines
        assert "source" not in plan
        assert all("rec" not in ln for ln in plan["lines"])
        # Its renderer is drawn: the plan adds no model to the page.
        assert plan["renderer"] in list(doc.select({"type": type(
            plan["renderer"])}))

    def test_each_by_panel_has_its_own(self):
        doc, _ = tp._served(tp._spec([tp.plot_for("scatter", {
            "colorvar": "mpg", "colorlevels": "4"})],
            {"filter": "price, type(range)"}, {"by": "foreign, clegend(on)"}))
        plans = _bins_plans(doc)
        assert len(plans) == 2
        assert plans[0]["renderer"].data_source \
            is not plans[1]["renderer"].data_source
        # by()'s key follows one panel's plan, the first's.
        # Flipped (WP-42 CV-3): by()'s key is panel 1's key cell, on panel
        # 1's plan alone (the Legend's key records are gone).
        assert sorted(p.get("keycell") is not None for p in plans) == [
            False, True]

    def test_the_rows_of_level_lines(self):
        a = ColumnDataSource({"index": [2, 0], "v": [20.0, 0.0]})
        b = ColumnDataSource({"index": [1], "v": [10.0]})
        ids, rows = dr._dash_js_on_models(
            "dash_cvar_bin_rows", [a, b], "index", ["0", "1", "9"],
            ["index", "v"])
        assert ids == ["0", "1", "2"]
        assert rows["2"] == {"index": 2.0, "v": 20.0}


class TestTheKeptColourRows(helpers_of(_src.TestTheKeptColourRows)):
    def test_the_values_of_the_rows_kept(self):
        plan = {"rows": ColumnDataSource({"id": [1, 2, 3],
                                          "v": [30.0, None, 14.0]})}
        kept = lambda pl, keep: dr._dash_js_on_models(  # noqa: E731
            "dash_cvar_kept", pl, keep)
        assert kept(plan, {1, 3}) == [30.0, 14.0]
        assert kept(plan, False) is None
        assert kept({}, {1}) is None

    def test_the_served_kept_identities(self):
        frame = pd.DataFrame({"mpg": [1.0, 2.0, 3.0]}, index=[5, 6, 7])
        masks = {"g1": np.array([True, False, True])}
        assert dr._dash_cvar_kept_ids({"graph": "g1"}, masks, frame) \
            == {5, 7}
        assert dr._dash_cvar_kept_ids({"graph": "g2"}, masks, frame) is None
        assert dr._dash_cvar_kept_ids({}, masks, frame) is None

    def test_a_continuous_key_reads_the_kept_rows(self):
        """_dash_cvar_relevel given the kept identities ranges the key over
        the colour rows kept, a row its source does not hold included."""
        from bokeh.models import LinearColorMapper
        fig = figure()
        src = ColumnDataSource({"mpg": [17.0, 21.0]})
        r = fig.scatter("mpg", "mpg", source=src)
        m = LinearColorMapper(low=10.0, high=40.0)
        plan = {"renderer": r, "field": "mpg", "kind": "range", "mapper": m,
                "rows": ColumnDataSource({"id": [2, 4, 5, 7],
                                          "v": [17.0, 30.0, 21.0, 14.0]})}
        dr._dash_cvar_relevel(plan, {2, 4, 5, 7})
        assert (m.low, m.high) == (14.0, 30.0)
        dr._dash_cvar_relevel(plan)
        assert (m.low, m.high) == (17.0, 21.0)

    def test_a_plan_carries_its_colour_rows(self, monkeypatch):
        """Each mode's plan holds every colour row with its identity and
        value, the rows with no weight included, and the served plan its
        graph's name."""
        monkeypatch.setattr(tp, "_DF", tp._MISSING_X_DF)
        spec = tp._spec([tp._sc(colorvar="mpg")],
                        {"filter": "price, type(range)"})
        r, _ = tp._standalone(spec)
        plans = dr._dash_cvar_plans([r._last_layout_root])
        assert len(plans) == 1
        rows = plans[0]["rows"].data
        assert len(rows["id"]) == 10 and plans[0]["graph"] is None
        assert sorted(rows["v"]) == sorted(tp._MISSING_X_DF["mpg"])
        doc, _ = tp._served(spec)
        (plan,) = dr._dash_cvar_plans(doc.roots)
        assert plan["graph"] == "g1"
        assert sorted(plan["rows"].data["id"]) == list(range(10))


class TestAValueLabelCalledMissing(helpers_of(_src.TestAValueLabelCalledMissing)):
    # Parametrized over both formats: written in test_colorvar_forms.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_label_is_a_level_and_missing_is_missing = _src.TestAValueLabelCalledMissing.test_a_label_is_a_level_and_missing_is_missing


class TestOneKeyPerLayer(helpers_of(_src.TestOneKeyPerLayer)):
    # Parametrized over both formats: written in test_colorvar_forms.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rconnected_draws_one_key = _src.TestOneKeyPerLayer.test_rconnected_draws_one_key


class TestTheColourFieldName(helpers_of(_src.TestTheColourFieldName)):
    # Parametrized over both formats: written in test_colorvar_forms.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_user_variable_named_like_the_old_field_is_untouched = _src.TestTheColourFieldName.test_a_user_variable_named_like_the_old_field_is_untouched
    test_two_colorvar_layers_on_one_graph_keep_their_own_bins = _src.TestTheColourFieldName.test_two_colorvar_layers_on_one_graph_keep_their_own_bins
    test_two_linked_graphs_keep_their_own_bins = _src.TestTheColourFieldName.test_two_linked_graphs_keep_their_own_bins


class TestTheDomainIsReset(helpers_of(_src.TestTheDomainIsReset)):
    # Parametrized over both formats: written in test_colorvar_forms.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_later_layer_is_not_restricted = _src.TestTheDomainIsReset.test_a_later_layer_is_not_restricted
    test_the_attribute_is_none_after_a_layer_raises = _src.TestTheDomainIsReset.test_the_attribute_is_none_after_a_layer_raises
    test_the_attribute_is_none_after_the_render = _src.TestTheDomainIsReset.test_the_attribute_is_none_after_the_render
