"""The served application's tests of test_mode_parity.py.

Split from test_mode_parity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mode_parity.py.
"""
import pytest  # noqa: F401

import test_mode_parity as _src
import mode_parity_helpers as _src_h  # noqa: E402
from test_mode_parity import (  # noqa: F401
    DATE_CORPUS, pytest)
from split_helpers import helpers_of
import page_calls  # noqa: E402
from mode_parity_helpers import (
    CORPUS,
    MOVE_CORPUS,
    _DF,
    _MOVES,
    _P123A_MOVE_SPECS,
    _P123A_W,
    _allowed,
    _arrows_of,
    _assert_heads_on_shafts,
    _diff,
    _explain,
    _figures_in,
    _fire,
    _is_stale_status,
    _layout_tree,
    _move_widget_value,
    _num,
    _render_pair,
    _saved_js_after_move,
    _saved_with_qualifier,
    _sc,
    _served,
    _served_after_move,
    _spec,
    _standalone,
    _standalone_page,
    _widgets_of)
from test_mode_parity import (
    ADO_SCHEME_CORPUS,
    HoverTool,
    Select,
    _ADO_BACKGROUND,
    _AXES_FOUND_AFTER_MOVE,
    _Agree,
    _BRUSH_MOVES,
    _BS_NARROW,
    _BY_CASES,
    _EXPORT_SPEC,
    _HOVER_HONOURED,
    _JS_ORACLE_CASES,
    _LAUNCHED,
    _MISSING_DF,
    _MISSING_X_KEYS,
    _MOVE_CORPUS_NAMES,
    _MULTI_MOVES,
    _NOTES_FOUND_AFTER_MOVE,
    _P123A_SPECS,
    _assert_each_layer_names_its_own,
    _assert_rows_align,
    _bs_saved_narrow,
    _bs_served_narrow,
    _by_keys_of,
    _colour_key_profile,
    _key_ticks_of,
    _key_truth_of,
    _labels_a_layer,
    _launched_profiles,
    _legends_of,
    _observations,
    _own_spec,
    _p123a_figs,
    _p123a_units,
    _partition,
    _saved_exports,
    _saved_js_after_moves,
    _saved_js_brush,
    _saved_notes_after_move,
    _served_after_moves,
    _served_brush,
    _served_exports,
    _served_notes_after_move,
    _t,
    _tab_contents,
    _tools_showing,
    _wire_profile,
    _without_served_cue,
    _without_stale_cue,
    copy,
    dr,
    json,
    math,
    mock,
    plot_for)

pytestmark = pytest.mark.batch


@pytest.mark.parametrize("name,spec", CORPUS)
class TestTheTwoModesAgree(_Agree):
    pass


@pytest.mark.parametrize("name,spec", DATE_CORPUS)
class TestTheTwoModesAgreeOnDates(_Agree):
    """See ``DATE_CORPUS``: once a known server gap, now held equal."""


class TestTheServedBuildNamesTheSavedNotes(helpers_of(_src.TestTheServedBuildNamesTheSavedNotes)):
    def test_the_trial_names_what_the_saved_build_names(self, name, spec):
        pair = _render_pair(name, spec)
        saved, got = pair["std"]["warnings"], pair["srv"]["trial_warnings"]
        assert got is not None, f"{name}: the served build drew no trial"
        assert got == saved, (
            f"{name}: the server build's notes differ\n  saved  {saved}"
            f"\n  server {got}")


class TestRangeLayersInALinkGroup(helpers_of(_src.TestRangeLayersInALinkGroup)):
    def test_rspike_and_rconnected_draw_the_groups_source_in_both_modes(
            self):
        entry = next(c for c in CORPUS
                    if c.id == "rspike and rconnected in a link group")
        pair = _render_pair(*entry.values)
        for mode in ("std", "srv"):
            for fig in pair[mode]["figures"]:
                for g in fig["glyphs"]:
                    if g["type"] in ("Segment", "Scatter"):
                        assert g["on_link_source"], (mode, g["type"])
                    elif g["type"] == "Line":
                        assert not g["on_link_source"], (mode, g["type"])


class TestTheBsCellsCarryOneSetOfClasses:
    """WP-28 E14: a served layout(bs) grid's children carry the saved
    page's own db-col-md-N/db-col-lg-N/db-cell-h-* classes."""

    @pytest.mark.parametrize(
        "name,spec", [c for c in CORPUS if c.id.startswith("layout(bs")])
    def test_each_bs_entry(self, name, spec):
        pair = _render_pair(name, spec)
        assert pair["std"]["cells"], name
        assert pair["std"]["cells"] == pair["srv"]["cells"], (
            name, pair["std"]["cells"], pair["srv"]["cells"])


class TestAFilterMoveAgrees(helpers_of(_src.TestAFilterMoveAgrees)):
    def test_same_glyphs_after_the_move(self, name, spec, action, oracle):
        (srv, _), (std, _) = self._moved(spec, action, oracle)
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            diffs = _diff(a["glyphs"], b["glyphs"])
            assert not diffs, _explain(name, f"figure {i} glyphs after the "
                                             f"move", diffs)

    def test_same_labels_after_the_move(self, name, spec, action, oracle):
        (srv, _), (std, _) = self._moved(spec, action, oracle)
        # zip() stops at the shorter list: a figure one mode lost would
        # have had its labels compared with nothing.
        assert len(std) == len(srv), f"{name}: figure counts differ"
        drawn = 0
        for i, (a, b) in enumerate(zip(std, srv)):
            la = [x for x in a["annotations"]
                  if x["kind"] == "MarkerLabel"]
            lb = [x for x in b["annotations"]
                  if x["kind"] == "MarkerLabel"]
            drawn += len(la)
            diffs = _diff(la, lb)
            assert not diffs, _explain(name, f"figure {i} labels after the "
                                             f"move", diffs)
        # An entry with a layer twoway labels draws labels, or the check
        # above compared [] with [] -- as every entry did (measured
        # 24sep2026: the one labelled entry labelled a line).
        if _labels_a_layer(spec):
            assert drawn, f"{name}: no marker labels drawn after the move"

    def test_same_arrowheads_after_the_move(self, name, spec, action,
                                            oracle):
        """An arrowhead is drawn where the saved renderer draws it from the
        kept rows, on the shaft it heads.  Each head was one Arrow
        annotation fixed to its row, so after a move the shaft went and
        the head stayed (BUGS.md, 24sep2026)."""
        (srv, srv_cards), (std, std_cards) = self._moved(spec, action,
                                                         oracle)
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            ha, hb = _arrows_of(a["annotations"]), _arrows_of(b["annotations"])
            assert ha == hb, (f"{name}: figure {i} arrowheads after the move"
                              f"\n  saved  {ha}\n  served {hb}")
            _assert_heads_on_shafts(name, b)

        srv, std = srv_cards, std_cards
        # One card per KPI, each a card: [] == [] passed for a KPI both
        # modes stopped drawing.
        assert None not in std and sorted(c[0] for c in std) == sorted(
            k["name"] for k in spec.get("kpis", [])), (
            f"{name}: the saved cards are {std}")
        assert std == srv, (f"{name}: KPI cards after the move\n  standalone "
                            f"{std}\n  server     {srv}")

    def test_same_extra_ranges_after_the_move(self, name, spec, action,
                                              oracle):
        """Every extra range (y2-y9, x2-x9) after the move is the one the
        saved renderer draws from the kept rows (WP-31 D9, GAPS3 H6)."""
        (srv, _), (std, _) = self._moved(spec, action, oracle)
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            ea = {k: a["axes"][k] for k in ("extra_x", "extra_y")}
            eb = {k: b["axes"][k] for k in ("extra_x", "extra_y")}
            diffs = _diff(ea, eb)
            assert not diffs, _explain(name, f"figure {i} extra ranges "
                                             f"after the move", diffs)

    def test_same_axes_after_the_move(self, name, spec, action, oracle):
        """Every axis, its ticker, formatter, label and visibility, and every
        range after the move are the saved renderer's from the kept rows
        (WP-31 H6: the move profile compared glyphs, labels, arrowheads,
        cards and extra ranges only)."""
        (srv, _), (std, _) = self._moved(spec, action, oracle)
        assert len(std) == len(srv), f"{name}: figure counts differ"
        found = [(i, _diff(a["axes"], b["axes"]))
                 for i, (a, b) in enumerate(zip(std, srv))]
        found = [(i, d) for i, d in found if d]
        if name in _AXES_FOUND_AFTER_MOVE:
            assert found, (f"{name}: the axes now agree after the move; "
                           f"delete it from _AXES_FOUND_AFTER_MOVE")
            return
        for i, diffs in found:
            assert not diffs, _explain(name, f"figure {i} axes after the "
                                             f"move", diffs)

    def test_same_chrome_after_the_move(self, name, spec, action, oracle):
        """The frame, title and legend (its items' labels and visibility)
        after the move are the saved renderer's (WP-31 H6)."""
        (srv, _), (std, _) = self._moved(spec, action, oracle)
        assert len(std) == len(srv), f"{name}: figure counts differ"
        for i, (a, b) in enumerate(zip(std, srv)):
            ca = {"chrome": a["chrome"], "legends": _legends_of(a)}
            cb = {"chrome": b["chrome"],
                  "legends": _without_served_cue(_legends_of(b))}
            diffs = _diff(ca, cb)
            assert not diffs, _explain(name, f"figure {i} chrome after the "
                                             f"move", diffs)

    def test_saved_js_agrees_with_served_after_the_move(self, name, spec,
                                                        action, oracle):
        """The saved page's OWN filter script, run under node with the
        widget at the move's value, draws the glyphs the served app draws
        after the same move (WP-31 H6: the move oracle was the saved
        renderer re-run with an ``if``, never the page's JS).  Glyph
        coordinates only: the script writes sources, not axes.  Run on
        the entries _JS_ORACLE_CASES names, one per moved layer kind."""
        if name not in _JS_ORACLE_CASES:
            assert name in _MOVE_CORPUS_NAMES
            return
        (srv, _), _ = self._moved(spec, action, oracle)
        js = self._once(_saved_js_after_move, spec, action)
        assert len(js) == len(srv), f"{name}: figure counts differ"
        found = [(i, _diff(a, b["glyphs"]))
                 for i, (a, b) in enumerate(zip(js, srv))]
        found = [(i, d) for i, d in found if d]
        for i, diffs in found:
            assert not diffs, _explain(name, f"figure {i} glyphs, saved JS "
                                             f"against served", diffs)

    def test_the_move_changed_something(self, name, spec, action, oracle):
        """Guards the guard: a move that selects every row proves nothing."""
        before, _ = _render_pair(f"move-before:{name}", spec)["srv"], None
        after, _ = self._once(_served_after_move, spec, action)
        assert _diff(before["figures"], after) or "function" in name, (
            f"{name}: the move left every figure unchanged")


@pytest.mark.parametrize("name,spec,move,picked", _BRUSH_MOVES,
                         ids=[b[0] for b in _BRUSH_MOVES])
class TestABrushAfterAMoveAgrees:
    def test_saved_js_agrees_with_served(self, name, spec, move, picked):
        """The rows each figure draws and the card's value after a move and
        a brush are the same in the saved page's own scripts and the served
        app (WP-31 H6: no brush entry before)."""
        js_rows, js_cards = _saved_js_brush(spec, move, picked)
        sv_rows, sv_cards = _served_brush(spec, move, picked)
        foreign = sorted(int(i) for i in _DF.index[_DF["foreign"] == 1])
        want = foreign[:len(picked)]
        assert js_rows == {"g1": want, "g2": want}, js_rows
        assert sv_rows == js_rows, (sv_rows, js_rows)
        mean = float(_DF["mpg"].iloc[want].mean())
        assert js_cards == pytest.approx([mean], abs=1e-3), js_cards
        assert sv_cards == pytest.approx(js_cards, abs=1e-9), sv_cards


class TestALayersOwnQualifierAfterAMove(helpers_of(_src.TestALayersOwnQualifierAfterAMove)):
    def test_the_served_app(self, entry):
        spec, action, _ = _own_spec(entry)
        srv, _ = _served_after_move(spec, action)
        self._check(srv, entry, "the served app")
        if entry["labels"] is not None:
            (lab,) = [a for a in srv[0]["annotations"]
                      if a["kind"] == "MarkerLabel"]
            assert lab["texts"] == entry["labels"], (
                f"{entry['name']}: served labels {lab['texts']}; Stata "
                f"writes {entry['labels']}")

    def test_the_move_changes_what_the_layer_draws(self, entry):
        """Guards the guard: before the move the served layers draw other
        observations, so the comparisons above are of the move's work (a
        by() panel the move leaves as it was may draw the same)."""
        spec, _, _ = _own_spec(entry)
        before = _render_pair("own-before:" + entry["name"], spec)
        same = [(fi, gi) for fi, layers in entry["truth"].items()
                for gi, want in layers.items()
                if _observations(
                    before["srv"]["figures"][fi]["glyphs"][gi]) == want]
        assert len(same) < sum(len(v) for v in entry["truth"].values()), (
            f"{entry['name']}: the move changed no layer's rows: {same}")


class TestAnAliasIsNotAPlotType(helpers_of(_src.TestAnAliasIsNotAPlotType)):
    @pytest.mark.parametrize("alias,full", [
        ("sc", "scatter"), ("li", "line"), ("hist", "histogram")])
    def test_the_same_note_and_nothing_drawn(self, alias, full):
        name = "an alias: " + alias
        layer = dict(plot_for(full), type=alias)
        pair = _render_pair(name, _spec([plot_for("scatter"), layer]))
        note = "no glyph mapper for plot type %r" % (alias,)
        for mode in ("std", "srv"):
            assert [w for w in pair[mode]["warnings"] if note in w], (
                f"{mode} did not refuse `{alias}': {pair[mode]['warnings']}")
        assert pair["std"]["warnings"] == pair["srv"]["warnings"], (
            f"warnings differ\n  standalone {pair['std']['warnings']}"
            f"\n  server     {pair['srv']['warnings']}")
        # The scatter layer is drawn, and nothing else, the same way twice.
        for mode in ("std", "srv"):
            (fig,) = pair[mode]["figures"]
            assert [g["type"] for g in fig["glyphs"]] == ["Scatter"], (
                mode, fig["glyphs"])
        diffs = _diff(pair["std"]["figures"], pair["srv"]["figures"])
        assert not diffs, _explain(name, "figures", diffs)


class TestAggregateLayersStartFromTheSameNumbers:
    """A live recompute is allowed; a different starting value is not."""

    def _served_bars(self, spec):
        doc, _ = _served(spec)
        bars = None
        seen = set()

        def visit(m):
            if isinstance(m, (list, tuple)):
                for x in m:
                    if x is not None and not isinstance(x, (int, float, str)):
                        visit(x)
                return
            if m is None or id(m) in seen:
                return
            seen.add(id(m))
            if type(m).__name__ == "figure":
                for r in m.renderers:
                    src = getattr(r, "data_source", None)
                    if src is not None and "left" in getattr(src, "data", {}):
                        nonlocal bars
                        bars = len(src.data["left"])
            for attr in ("children", "tabs", "child"):
                k = getattr(m, attr, None)
                if k is not None:
                    visit(k)

        for root in doc.roots:
            visit(root)
        return bars

    def test_histogram_bin_count_agrees(self):
        spec = _spec([plot_for("histogram")])
        edges, _ = dr.GlyphMapper._histogram_grid(
            _DF["mpg"].dropna().values.astype(float), {})
        bars = self._served_bars(spec)
        assert bars == len(edges) - 1, (
            f"standalone draws {len(edges) - 1} bars, server draws {bars}")

    def test_an_explicit_bin_option_agrees_too(self):
        spec = _spec([plot_for("histogram", {"bin": "6"})])
        edges, _ = dr.GlyphMapper._histogram_grid(
            _DF["mpg"].dropna().values.astype(float), {"bin": "6"})
        assert self._served_bars(spec) == len(edges) - 1 == 6


class TestTheCopiedHelpersBringTheirCallees(helpers_of(_src.TestTheCopiedHelpersBringTheirCallees)):
    def test_every_global_a_copied_helper_calls_is_defined(self):
        import builtins
        import dis
        import types
        mod = self._app_module()
        names = set(vars(mod))
        missing = {}
        for _n, _obj in list(vars(mod).items()):
            if not isinstance(_obj, types.FunctionType):
                continue
            if getattr(_obj, "__module__", None) != mod.__name__:
                continue
            # co_names mixes globals with ATTRIBUTE names -- `w._dash_var'
            # is in it too -- so read the bytecode and take only the names
            # loaded as globals.
            for _ins in dis.get_instructions(_obj):
                if _ins.opname not in ("LOAD_GLOBAL", "LOAD_NAME"):
                    continue
                _g = _ins.argval
                if not isinstance(_g, str):
                    continue
                if (_g not in names and not hasattr(builtins, _g)):
                    missing.setdefault(_n, set()).add(_g)
        assert not missing, (
            f"the generated app calls names it does not define: {missing}. "
            f"A helper copied by _shared_stat_lines must bring its callees.")

    def test_the_scan_found_the_copied_helpers(self):
        """Guards the guard: an app with no copied functions proves nothing.

        Read from the generated module the scan above reads, as well as
        from _shared_stat_lines' source: a name can stay in that source --
        in a comment, or in an import line it writes -- after the app stops
        carrying a copy the scan can see (the scan reads only functions the
        app itself defines)."""
        import inspect
        import types
        src = inspect.getsource(dr.ServerAppBuilder._shared_stat_lines)
        mod = self._app_module()
        for name in ("_stata_if_to_pandas", "_resolve_seed", "_bootstrap_ci",
                     "_kpi_statistic"):
            assert name in src, f"{name} is no longer copied into the app"
            fn = vars(mod).get(name)
            assert (isinstance(fn, types.FunctionType)
                    and fn.__module__ == mod.__name__), (
                f"{name} is not a function the generated app defines, so "
                f"the scan never read it: {fn!r}")


class TestTheTabsEntryBuildsTwoTabs(helpers_of(_src.TestTheTabsEntryBuildsTwoTabs)):
    def test_the_served_app_builds_two_tabs(self):
        doc, _warns = _served(self._spec())
        got = [c for root in doc.roots for c in _tab_contents(root)]
        assert got == self._WANT


class TestTheYLabelAngleEntry(helpers_of(_src.TestTheYLabelAngleEntry)):
    def test_both_modes_turn_the_y_labels_vertical(self):
        for side, axes in self._axes("ylabel(, angle(vertical))").items():
            assert [a["orientation"] for a in axes["y"]] == [
                _num(math.pi / 2)], (side, axes["y"])
            # ylabel() turns the y axis alone.
            assert [a["orientation"] for a in axes["x"]] == [
                "horizontal"], (side, axes["x"])

    def test_the_control_reads_horizontal_without_the_option(self):
        """Flipped (WP-30 P1.2a): the bare scatter, under the default
        s2color, takes the scheme's ``anglestyle vertical_tick vertical``,
        so its y labels read upwards as twoway draws them (register
        P1.2.1); the control is now the x axis, which stays horizontal.
        TestTickLabelAngle (test_scheme_chrome.py) pins the explicit
        horizontal case."""
        for side, axes in self._axes("scatter").items():
            assert [a["orientation"] for a in axes["y"]] == [
                _num(math.pi / 2)], (side, axes["y"])
            assert [a["orientation"] for a in axes["x"]] == [
                "horizontal"], (side, axes["x"])


class TestHoverReachesEveryLayerOrIsReported(helpers_of(_src.TestHoverReachesEveryLayerOrIsReported)):
    @pytest.mark.parametrize("ptype", sorted(_HOVER_HONOURED))
    def test_the_tooltip_follows_a_served_filter_move(self, ptype):
        """A served layer is redrawn after a move; the rows it keeps still
        carry their own values."""
        spec = _spec([plot_for(ptype)], {"filter": "foreign"},
                     {"hover": "rep"})
        doc, _ = _served(spec)
        sel = [w for w in _widgets_of(doc) if isinstance(w, Select)]
        assert sel, "no dropdown"
        raw = [v for v, lab in sel[0].options if lab == "Foreign"]
        _fire(sel[0], raw[0])
        from bokeh.plotting import figure as _fig
        fig = [f for root in doc.roots for f in root.select({"type": _fig})][0]
        _assert_rows_align(fig)
        for t in _tools_showing(fig, "rep"):
            for r in t.renderers:
                ws = [w for w in r.data_source.data["weight"]
                      if w is not None and not (isinstance(w, float)
                                                and math.isnan(w))]
                assert ws and all(
                    _DF.loc[_DF["weight"] == float(w), "foreign"].iloc[0]
                    == 1.0 for w in ws), (ptype, ws)

    @pytest.mark.parametrize("second", ["scatter", "bar", "spike", "line",
                                        "area", "dot"])
    def test_a_second_layer_of_other_variables_has_the_same_tooltip(
            self, second):
        """The saved page draws every layer from one source holding every
        variable; a served layer source held its own.  A second layer of
        price on weight beside a scatter of mpg was in the tooltip saved
        and out of it served (measured 24sep2026 on scatter and bar), and
        carrying hover()'s columns through line and area widened that."""
        spec = _spec([_sc(), plot_for(second, yvar="price", xvar="weight")],
                     None, {"hover": "rep"})
        got = {}
        for mode in ("saved", "served"):
            figs, _ = _figures_in(mode, spec)
            got[mode] = sorted(
                (json.dumps(list(t.tooltips)),
                 sorted(type(r.glyph).__name__ for r in t.renderers))
                for t in figs[0].tools if isinstance(t, HoverTool))
            _assert_rows_align(figs[0])
            _assert_each_layer_names_its_own(figs[0], mode)
        assert got["saved"] == got["served"], got

    # Parametrized over both formats: written in test_mode_parity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_hostile_absent_hover_name_is_shown_bounded = _src.TestHoverReachesEveryLayerOrIsReported.test_a_hostile_absent_hover_name_is_shown_bounded
    test_a_hostile_graph_name_is_quoted_not_obeyed = _src.TestHoverReachesEveryLayerOrIsReported.test_a_hostile_graph_name_is_quoted_not_obeyed
    test_a_hover_variable_not_in_the_data_is_named = _src.TestHoverReachesEveryLayerOrIsReported.test_a_hover_variable_not_in_the_data_is_named
    test_a_huge_hover_list_is_one_note = _src.TestHoverReachesEveryLayerOrIsReported.test_a_huge_hover_list_is_one_note
    test_a_markup_column_never_becomes_a_field = _src.TestHoverReachesEveryLayerOrIsReported.test_a_markup_column_never_becomes_a_field
    test_a_mixed_graph_shows_it_on_the_points_and_names_the_fit = _src.TestHoverReachesEveryLayerOrIsReported.test_a_mixed_graph_shows_it_on_the_points_and_names_the_fit
    test_by_panels_name_a_missing_variable_once = _src.TestHoverReachesEveryLayerOrIsReported.test_by_panels_name_a_missing_variable_once
    test_by_panels_report_it_once = _src.TestHoverReachesEveryLayerOrIsReported.test_by_panels_report_it_once
    test_each_layers_tooltip_names_its_own_variables = _src.TestHoverReachesEveryLayerOrIsReported.test_each_layers_tooltip_names_its_own_variables
    test_honoured_or_reported = _src.TestHoverReachesEveryLayerOrIsReported.test_honoured_or_reported
    test_missing_hover_names_are_one_bounded_note = _src.TestHoverReachesEveryLayerOrIsReported.test_missing_hover_names_are_one_bounded_note
    test_no_hover_no_note = _src.TestHoverReachesEveryLayerOrIsReported.test_no_hover_no_note


class TestByPanelsShareInBothModes:
    @pytest.mark.parametrize("name,spec", _BY_CASES)
    def test_the_sharing_partition_agrees(self, name, spec):
        from bokeh.plotting import figure as _Fig
        r, _ = _standalone(spec)
        saved = [f for f in r.figures.values() if isinstance(f, _Fig)]
        doc, _ = _served(spec)
        served = [m for root in doc.roots for m in root.references()
                  if isinstance(m, _Fig)]
        for attr in ("x_range", "y_range"):
            assert _partition(saved, attr) == _partition(served, attr), attr


class TestTheServedAppHasNoStaleCue:
    """WP-29 P0.17: the served app refits every layer after a move and
    carries no cue model and no muted renderer (decision M3)."""

    @pytest.mark.parametrize("t,filt,move,go", [
        ("lfit", "foreign, type(dropdown)", ("Select", "Foreign"), None),
        ("histogram", "price, type(range)",
         ("RangeSlider", (4500.0, 11385.0)), {"by": "foreign"}),
        ("lfitci", "price, type(slider)", ("Slider", 4500.0), None),
    ], ids=["lfit dropdown", "histogram by() range", "lfitci slider"])
    def test_no_model_tagged_dash_stale(self, t, filt, move, go):
        from server_layer_defects_helpers import plot_for
        spec = _spec([_sc(), plot_for(t)], {"filter": filt}, go)
        doc, _ = _served(spec)
        kind, want = move
        w = [x for x in _widgets_of(doc) if type(x).__name__ == kind][0]
        if isinstance(w, Select):
            want = [v for v, lab in w.options if lab == want][0]
        _fire(w, want)
        tagged = [m for m in doc.models
                  if any(str(tg).startswith("dash_stale")
                         for tg in (getattr(m, "tags", None) or []))]
        assert tagged == []
        assert not any(getattr(m, "muted", False) for m in doc.models
                       if type(m).__name__ == "GlyphRenderer")


class TestTheStaleStatusSkip(helpers_of(_src.TestTheStaleStatusSkip)):
    def test_a_saved_page_with_a_fit_and_a_filter_compares_equal_to_its_served_twin(
            self):
        from server_layer_defects_helpers import plot_for
        # fpfit recast(line): a fit the saved page still marks (lfit is
        # refitted since WP-31 F1a and fpfit since F1g, and their pages have
        # no status Div; a recast fit is not refitted, GAPS3 C16).
        spec = _spec([_sc(), plot_for("fpfit", {"recast": "line"})],
                     {"filter": "foreign, type(dropdown)"})
        r, _ = _standalone(spec)
        assert any(_is_stale_status(m)
                   for m in r._last_layout_root.references())
        pair = _render_pair("fpfit recast(line) with a dropdown", spec)
        assert pair["std"]["tree"] == pair["srv"]["tree"]


@pytest.mark.parametrize("name", [n for n, _p, _g in _P123A_SPECS]
                         + [n for n, _p, _g in _P123A_MOVE_SPECS])
class TestTheTwoModesAgreeOnDateUnits:

    def test_the_same_properties_carry_the_same_units(self, name):
        specs = {n: (p, g, False) for n, p, g in _P123A_SPECS}
        specs.update({n: (p, g, True) for n, p, g in _P123A_MOVE_SPECS})
        plots, go, move = specs[name]
        _, filt, action, oracle = _MOVES[1]
        bo = dict(_P123A_W, filter=filt) if move else dict(_P123A_W)
        spec = _spec(plots, bo, go)
        doc, _w = _served(spec)
        if move:
            w = [x for x in _widgets_of(doc)
                 if type(x).__name__ == action[0]][0]
            _fire(w, action[1])
            q = json.loads(json.dumps(spec))
            q["build_options"]["filter"] = ""
            for g in q["graphs"]:
                g["if_expr"] = oracle
            r, _ = _standalone(q)
        else:
            r, _ = _standalone(spec)
        srv = _p123a_units(_p123a_figs(doc.roots))
        std = _p123a_units(_p123a_figs([r._last_layout_root]))
        assert std == srv, (name, [x for x in std if x not in srv],
                            [x for x in srv if x not in std])
        if "a date beside a number" in name:
            assert any(k == "td" for _t, _p, k in std), std


class TestAMissingDropdownMoveAgrees:
    """The served document after "(missing)" is chosen is the saved
    document drawn from ``if missing(rep)``."""

    @pytest.fixture
    def moved(self, monkeypatch):
        monkeypatch.setattr(_src_h, "_DF", _MISSING_DF)
        spec = _spec([plot_for("scatter")],
                     {"filter": "rep, type(dropdown)"}, None, None, None, "")
        before = _served_after_move(spec, ("Select", "All"))
        srv = _served_after_move(spec, ("Select", "(missing)"))
        std = _saved_with_qualifier(spec, "missing(rep)")
        return before, srv, std

    def test_same_glyphs_after_the_move(self, moved):
        _before, (srv, _), (std, _) = moved
        assert len(std) == len(srv) == 1
        diffs = _diff(std[0]["glyphs"], srv[0]["glyphs"])
        assert not diffs, _explain("dropdown to (missing)", "glyphs", diffs)

    def test_the_move_changed_something(self, moved):
        (before, _), (srv, _), _std = moved
        assert _diff(before, srv), "the move left every figure unchanged"


@pytest.mark.parametrize("name,spec,moves,oracles", _MULTI_MOVES)
class TestASequenceOfMovesAgrees:
    """After EACH move of a sequence the served document is the saved
    renderer given the rows every widget then leaves, and the saved page's
    own script, carried from move to move, draws the served glyphs (WP-32:
    every move entry before was one move from the build)."""

    _RENDERED = {}

    @classmethod
    def _once(cls, render, spec, moves):
        key = (render.__name__, json.dumps(spec, sort_keys=True),
               json.dumps(moves))
        if key not in cls._RENDERED:
            cls._RENDERED[key] = render(spec, moves)
        return copy.deepcopy(cls._RENDERED[key])

    def test_same_figures_after_each_move(self, name, spec, moves, oracles):
        served = self._once(_served_after_moves, spec, moves)
        assert len(served) == len(oracles) >= 2
        for step, ((srv, srv_cards), oracle) in enumerate(zip(served,
                                                              oracles)):
            std, std_cards = _saved_with_qualifier(spec, oracle)
            assert len(std) == len(srv), f"{name}: figure counts differ"
            for i, (a, b) in enumerate(zip(std, srv)):
                for key in ("glyphs", "axes", "chrome", "annotations"):
                    diffs = _diff(a[key], b[key])
                    assert not diffs, _explain(
                        name, f"move {step + 1}, figure {i} {key}", diffs)
            assert std_cards == srv_cards, (name, step, std_cards, srv_cards)

    def test_saved_js_agrees_with_served_after_each_move(self, name, spec,
                                                         moves, oracles):
        served = self._once(_served_after_moves, spec, moves)
        js = self._once(_saved_js_after_moves, spec, moves)
        assert len(js) == len(served) == len(moves)
        for step, (glyphs, (srv, _)) in enumerate(zip(js, served)):
            assert len(glyphs) == len(srv), f"{name}: figure counts differ"
            for i, (a, b) in enumerate(zip(glyphs, srv)):
                diffs = _diff(a, b["glyphs"])
                assert not diffs, _explain(
                    name, f"move {step + 1}, figure {i} glyphs, saved JS "
                          f"against served", diffs)

    def test_each_move_changed_something(self, name, spec, moves, oracles):
        """Guards the guard: a step that leaves the page as the one before
        it compares one state twice."""
        served = self._once(_served_after_moves, spec, moves)
        for step in range(1, len(served)):
            assert _diff(served[step - 1][0], served[step][0]), (
                f"{name}: move {step + 1} left every figure unchanged")


class TestTheRuntimeNotesAgree(helpers_of(_src.TestTheRuntimeNotesAgree)):
    def test_same_notes_after_the_move(self, name, spec, action, oracle):
        """The titles, labels, status lines and legend keys the page shows
        after a move are the same in both modes, and the served app's
        callbacks report nothing the page does not show (WP-32: notes
        were compared at build only, TestTheTwoModesAgree's warnings).

        The saved page's stale cue is ``_allowed("aggregate layers
        recompute live")`` where the served app refits the layer -- and
        only there: a layer the served app does not refit either is the
        same stale layer in both modes, and then the cue is a note one
        page shows and the other does not."""
        srv, srv_said = _served_notes_after_move(spec, action)
        std = _saved_notes_after_move(spec, action)
        # The served page marks a layer it does not refit with the same
        # cue, its status line worded for dash serve (WP-32): that line is
        # compared as the saved one, and a served page showing no cue is
        # one that refits.
        srv = sorted([(k, dr._DASH_STALE_STATUS_HTML
                       if (k, t) == ("Div", dr._DASH_STALE_SERVED_HTML)
                       else t) for k, t in srv], key=repr)
        refits = srv == _without_stale_cue(srv)
        if refits and std != _without_stale_cue(std):
            _allowed("aggregate layers recompute live")
            std = _without_stale_cue(std)
        if name in _NOTES_FOUND_AFTER_MOVE:
            assert std != srv and srv_said, (
                f"{name}: the notes now agree after the move; delete it "
                f"from _NOTES_FOUND_AFTER_MOVE")
            return
        assert (std, []) == (srv, srv_said), (
            f"{name}: the notes after the move differ\n  saved  {std}\n"
            f"  served {srv}\n  served callbacks said {srv_said}")


@pytest.mark.parametrize("width", sorted(_BS_NARROW))
@pytest.mark.parametrize(
    "name,spec", [c for c in CORPUS if c.id.startswith("layout(bs")])
class TestTheBsGridBelow992Agrees:
    def test_same_cells_at_the_narrow_width(self, name, spec, width):
        """Below 992 px each grid cell is on the same line, at the same
        column and span, holding the same content, on both pages (WP-32:
        ALLOWED's "layout(bs) is standalone markup" compared the large
        breakpoint only).  Read from what each page carries -- the saved
        markup's db-col-md-N classes and _DASH_GRID_CSS, the served
        GridBox's children's classes and its stylesheets -- and placed by
        one flex-wrap rule, which both stylesheets are asserted to say;
        no browser is run."""
        with mock.patch.object(dr, "components",
                               wraps=dr.components) as handed:
            r, _w, page = _standalone_page(spec)
        embedded = {m.id: m for call in handed.call_args_list
                    for m in call.args[0]}
        doc, _ = _served(spec)
        px = _BS_NARROW[width]
        std = _bs_saved_narrow(page, embedded, px)
        srv = _bs_served_narrow(doc, px)
        assert std, f"{name}: no grid cell read from the saved page"
        diffs = _diff(std, srv)
        assert not diffs, _explain(name, f"bs grid at {px} px", diffs)
        if width == "phone":
            assert [c[1] for c in std] == [0] * len(std), std


class TestTheExportsAgree(helpers_of(_src.TestTheExportsAgree)):
    def test_same_csv_bytes(self, state, moves):
        saved, _ = _saved_exports(_EXPORT_SPEC, moves)
        served, _ = _served_exports(_EXPORT_SPEC, moves)
        assert saved.count("\r\n") >= 2, saved
        assert saved == served, (state, saved, served)

    def test_same_composite_png_layout_and_svg(self, state, moves):
        _, saved = _saved_exports(_EXPORT_SPEC, moves)
        _, served = _served_exports(_EXPORT_SPEC, moves)
        assert saved and any(i["kind"] == "text" and i["text"] == "Cars & co"
                             for i in saved[0][0]["items"]), saved
        diffs = _diff(saved, served)
        assert not diffs, _explain(state, "composite exports", diffs)


@pytest.mark.parametrize("name,spec", ADO_SCHEME_CORPUS)
class TestTheTwoModesAgreeOnAnAdoPathScheme(_Agree):
    """Every comparison of TestTheTwoModesAgree, for a scheme read from the
    ado-path (WP-32: the corpus drew shipped schemes only)."""

    def test_the_scheme_was_read(self, name, spec):
        """Guards the guard: two modes falling back to s2color agree."""
        pair = _render_pair(name, spec)
        bo = spec["build_options"]
        names = [(g["graph_options"].get("scheme") or bo.get("scheme")
                  or bo.get("session_scheme")) for g in spec["graphs"]]
        got = [f["chrome"]["border_fill_color"].lower()
               for f in pair["std"]["figures"]]
        assert got == [_ADO_BACKGROUND[n] for n in names], (name, got)
        said = [w for w in pair["std"]["warnings"] if "scheme" in w]
        if names == ["wp32none"]:
            assert len(said) == 1 and "'wp32none'" in said[0], said
        else:
            assert not said, said


@pytest.mark.serve
@pytest.mark.parametrize("name,spec,moves", _LAUNCHED,
                         ids=[x[0] for x in _LAUNCHED])
class TestTheLaunchedAppAgrees:
    def test_the_launched_document_is_the_built_one(self, name, spec, moves):
        """The launched app's document, at build and after each move made
        through its websocket, is the one ``make_document`` builds and its
        callbacks move in process -- which TestTheTwoModesAgree and the
        move entries compare with the saved page (WP-32: nothing compared
        a launched process)."""
        launched = _launched_profiles(spec, moves)
        doc, _ = _served(spec)
        local = [_wire_profile(doc)]
        for kind, want in moves:
            [w] = [m for m in _widgets_of(doc) if type(m).__name__ == kind]
            _fire(w, _move_widget_value(w, kind, want))
            local.append(_wire_profile(doc))
        assert len(launched) == len(local) == len(moves) + 1
        for step, (a, b) in enumerate(zip(local, launched)):
            diffs = _diff(a, b)
            assert not diffs, _explain(name, f"launched app, state {step}",
                                       diffs)
        for step in range(1, len(launched)):
            assert _diff(launched[step - 1]["figures"],
                         launched[step]["figures"]), (
                f"{name}: move {step} changed nothing in the launched app")


class TestTheByColourKeyAfterAMove(helpers_of(_src.TestTheByColourKeyAfterAMove)):
    def test_the_key_follows_the_first_panel(self):
        import js_runner
        case = [c for c in MOVE_CORPUS if c.values[0]
                == "by(foreign) colordiscrete clegend, rep dropdown to 3"][0]
        _name, spec, action, oracle = case.values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        want = _by_keys_of(r0._last_layout_root.references())
        # Flipped (WP-42 CV-3): by()'s key is panel 1's key cell, its one
        # level (3) on its z axis, ticked by natscale about it (2 4); the
        # served app and the saved script draw the same cell.
        assert want == [["2", "4"]], want
        doc, _ = _served(spec)
        w = [x for x in _widgets_of(doc) if type(x).__name__ == "Select"][0]
        _fire(w, _move_widget_value(w, "Select", "3"))
        assert _by_keys_of([m for root in doc.roots
                            for m in root.references()]) == want
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == "Select"][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, _move_widget_value(w, "Select", "3"))
        session.run(cb)
        assert _by_keys_of(r._last_layout_root.references()) == want


class TestTheColourKeyTicksAfterAMove(helpers_of(_src.TestTheColourKeyTicksAfterAMove)):
    def test_the_key_is_ticked_over_the_kept_rows(self, name):
        import js_runner
        case = [c for c in MOVE_CORPUS if c.values[0] == name][0]
        _name, spec, action, oracle = case.values
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        want = _key_ticks_of(r0._last_layout_root.references())
        before, _ = _standalone(spec)
        assert want and want != _key_ticks_of(
            before._last_layout_root.references())
        doc, _ = _served(spec)
        kind, label = action
        w = [x for x in _widgets_of(doc) if type(x).__name__ == kind][0]
        _fire(w, _move_widget_value(w, kind, label))
        assert _key_ticks_of([m for root in doc.roots
                              for m in root.references()]) == want
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        session.set(w, _move_widget_value(w, kind, label))
        session.run(cb)
        assert _key_ticks_of(r._last_layout_root.references()) == want


def test_the_colour_keys_ticks_over_a_range():
    """The page's dash_cvar_ticks: natscale #5 over the range, as the build ticks the
    key (mpg 16-25: 16(2)26), with the minimum and maximum added under
    colorvarminmax."""
    assert page_calls.cvar_ticks(16.0, 25.0, {"mode": "auto"}) == [
        16.0, 18.0, 20.0, 22.0, 24.0, 26.0]
    assert page_calls.cvar_ticks(16.0, 25.0, {"mode": "auto",
                                            "minmax": True}) == [
        16.0, 18.0, 20.0, 22.0, 24.0, 25.0, 26.0]
    # zlabel(#3) and zlabel(minmax) (measured 19oct2026: #3 over mpg 12-24
    # is 10(5)25; minmax 12 24).
    assert page_calls.cvar_ticks(12.0, 24.0, {"mode": "count", "n": 3}) == [
        10.0, 15.0, 20.0, 25.0]
    assert page_calls.cvar_ticks(12.0, 24.0, {"mode": "minmax"}) == [12.0,
                                                                   24.0]


@pytest.mark.parametrize("name,spec,move,oracle,truth,df", _MISSING_X_KEYS)
class TestAColourKeyCountsTheKeptRowsMissingXOrY:
    """After a move the served app's and the saved page's colour key (its
    range, ticks, levels and bins) are the saved renderer's over the kept
    rows, which counts a kept row whose x or y is missing as twoway does;
    a colorvarminmax key may draw one bin more than the build, and a layer
    drawn through its own view is cut again too."""

    _DONE = {}

    def _three(self, monkeypatch, spec, move, oracle, df):
        import js_runner
        key = json.dumps([spec, move, oracle], sort_keys=True) + str(id(df))
        if key in self._DONE:
            return self._DONE[key]
        monkeypatch.setattr(_src_h, "_DF", df)
        q = json.loads(json.dumps(spec))
        q["build_options"]["filter"] = ""
        for g in q["graphs"]:
            g["if_expr"] = oracle
        r0, _ = _standalone(q)
        figs0 = []
        _layout_tree(r0._last_layout_root, figs0)
        want = _colour_key_profile(figs0,
                                   r0._last_layout_root.references())
        doc, _ = _served(spec)
        kind, value = move
        w = [x for x in _widgets_of(doc) if type(x).__name__ == kind][0]
        _fire(w, _move_widget_value(w, kind, value))
        figs1 = []
        _layout_tree(doc.roots[0], figs1)
        srv = _colour_key_profile(figs1, [m for root in doc.roots
                                          for m in root.references()])
        r, _ = _standalone(spec)
        w, cb = [(w, cb) for w, cb in zip(r.filter_widgets,
                                          r.filter_callbacks)
                 if type(w).__name__ == kind][0]
        session = js_runner.JsSession(r.filter_callbacks)
        v = _move_widget_value(w, kind, value)
        session.set(w, list(v) if kind == "RangeSlider" else v)
        session.run(cb)
        figs2 = []
        _layout_tree(r._last_layout_root, figs2)
        js = _colour_key_profile(figs2, r._last_layout_root.references())
        self._DONE[key] = (want, srv, js)
        return want, srv, js

    def test_the_oracle_is_twoways_key(self, monkeypatch, name, spec, move,
                                       oracle, truth, df):
        want, _srv, _js = self._three(monkeypatch, spec, move, oracle, df)
        got = _key_truth_of(want, truth[0])
        if truth[0] == "labels" and isinstance(got, dict):
            # Flipped (WP-42 CV-3): the measured bins' inner bounds are the
            # axis's labels (twoway labels a binned key at its cuts); a
            # level key's levels are its swatches.
            ivl = [t for t in truth[1] if "–" in t or t[:1] in "≤>"]
            if ivl:
                cuts = []
                for t in truth[1]:
                    for part in t.replace("≤", "").replace(">", "").split("–"):
                        if part not in cuts:
                            cuts.append(part)
                inner = cuts if truth[1][0][:1] == "≤" else cuts[1:-1]
                assert got["labels"] == inner, (name, got, truth)
            else:
                assert got["levels"] == truth[1], (name, got, truth)
            return
        assert got == truth[1], name

    def test_the_served_key_is_the_kept_rows(self, monkeypatch, name, spec,
                                             move, oracle, truth, df):
        want, srv, _js = self._three(monkeypatch, spec, move, oracle, df)
        diffs = _diff(want, srv)
        assert not diffs, _explain(name, "served colour key", diffs)

    def test_the_saved_scripts_key_is_the_kept_rows(self, monkeypatch, name,
                                                    spec, move, oracle,
                                                    truth, df):
        want, _srv, js = self._three(monkeypatch, spec, move, oracle, df)
        diffs = _diff(want, js)
        assert not diffs, _explain(name, "saved page's colour key", diffs)
