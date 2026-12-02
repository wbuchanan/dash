"""The served application's tests of test_help_claims_3.py.

Split from test_help_claims_3.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_3.py.
"""
import pytest  # noqa: F401

import test_help_claims_3 as _src
from split_helpers import helpers_of
from help_claims_3_helpers import _card_value
from test_help_claims_3 import (
    Div,
    GridPlot,
    HoverTool,
    RangeSlider,
    Select,
    Tabs,
    ToolProxy,
    _FIGURE,
    _app_source,
    _draws_from_group,
    _figures,
    _graphs,
    _grid_shape,
    _linked,
    _parse,
    _two_graphs,
    dr,
    figure_in,
    inspect,
    math,
    os,
    plot_for,
    tp,
    warnings)
import filter_exclude_helpers as tfe  # noqa: E402
import test_filter_exclude as tfe_t  # noqa: E402


class TestBothModesShowTheLabelAsWritten:
    """The widget carries the label exactly, in both modes."""

    RAW = ('foreign, type(dropdown) label("Origin; or not") || '
           "price, type(range) label(Bob's cars) exclude(g2) || "
           'rep, type(range) label("A || B")')

    def test_the_widget_titles(self):
        spec = tp._spec(build_options={"filter": self.RAW}, graphs=_graphs(2))
        r, std_w = tp._standalone(spec)
        doc, srv_w = tp._served(spec)
        want = ["Origin; or not", "Bob's cars", "A || B"]
        assert [w.title for w in r.filter_widgets] == want
        assert [w.title for w in tp._widgets_of(doc)] == want
        assert not [w for w in std_w + srv_w if "filter" in w], std_w + srv_w


class TestAnApostropheInALabelLeavesExcludeAlone(helpers_of(_src.TestAnApostropheInALabelLeavesExcludeAlone)):
    def test_served(self, tmp_path):
        before, after = tfe_t._served(tmp_path, _two_graphs(self.RAW), "range",
                                    self.MOVE)
        assert before == {"g1": 10, "g2": 10}
        assert after == {"g1": 5, "g2": 10}


class TestAdversarialFilterText(helpers_of(_src.TestAdversarialFilterText)):
    def test_injection_a_label_cannot_exclude_a_graph(self, tmp_path):
        """exclude(g2) written inside the quoted label is text: a price move
        filters g2 in both modes."""
        raw = 'price, type(range) label("a) exclude(g2) label(b")'
        got, _ = _parse(raw)
        assert got == [("price", "range", [], "a) exclude(g2) label(b")]
        _, s_after, _, _ = tfe._saved(tmp_path, _two_graphs(raw),
                                      (4000.0, 5000.0))
        _, v_after = tfe_t._served(tmp_path, _two_graphs(raw), "range",
                                 (4000.0, 5000.0))
        assert s_after == v_after == {"g1": 5, "g2": 5}


class TestTheCopiedParserBringsItsHelpers:
    def test_the_app_carries_them(self, tmp_path):
        """A structural guard over the app's text, deliberately: the filter
        text helpers are the renderer's own, copied verbatim.  (Measured,
        WP-24: nothing in the app calls these copies -- the served filters
        are parsed at build time by the renderer -- so what this pins is
        text the app carries, not text it runs.)"""
        src = _app_source(tmp_path, _two_graphs("price, type(range)"))
        for fn in (dr._dash_filter_split, dr._dash_filter_label,
                   dr._dash_parse_filter_raw):
            assert inspect.getsource(fn).strip() in src, fn.__name__


class TestADropdownIsTheTypeWhenNoneIsGiven:
    """filter(foreign) builds the dropdown, opening on All, in both modes."""

    def test_both_modes(self):
        spec = tp._spec(build_options={"filter": "foreign"}, graphs=_graphs(1))
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for w in (r.filter_widgets, tp._widgets_of(doc)):
            assert len(w) == 1 and isinstance(w[0], Select)
            assert w[0].options[0] == ("__all__", "All")
            assert w[0].value == "__all__"


class TestARangeKeepsBothOfItsEnds(helpers_of(_src.TestARangeKeepsBothOfItsEnds)):
    def test_served(self, tmp_path):
        _, after = tfe_t._served(tmp_path, self.SPEC, "range", (4099.0, 4816.0))
        assert after == {"g1": 4}


class TestAMovedFilterDropsAMissingValue:
    """The served recompute's mask (the saved page's is pinned in
    test_export.py): at its full extent a range keeps a missing value,
    moved it drops one; a slider likewise."""

    class _W:
        def __init__(self, kind, value, start, end):
            self._dash_var, self._dash_ftype = "x", kind
            self.value, self.start, self.end = value, start, end

    def test_the_served_mask(self):
        import pandas as pd
        df = pd.DataFrame({"x": [1.0, float("nan"), 3.0, 4.0]})
        m = dr._dash_frame_filter_mask
        assert m(df, [self._W("range", (1.0, 4.0), 1.0, 4.0)]).tolist() == [
            True, True, True, True]
        assert m(df, [self._W("range", (1.0, 3.5), 1.0, 4.0)]).tolist() == [
            True, False, True, False]
        assert m(df, [self._W("slider", 1.0, 1.0, 4.0)]).tolist() == [
            True, True, True, True]
        assert m(df, [self._W("slider", 2.0, 1.0, 4.0)]).tolist() == [
            False, False, True, True]


class TestAKpiCardCanBeExcluded(helpers_of(_src.TestAKpiCardCanBeExcluded)):
    def test_served(self, tmp_path):
        from bokeh.document import Document
        sp, dp = tfe._write_inputs(tmp_path, self.SPEC)
        app = os.path.join(str(tmp_path), "app_kx.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            ns = tfe._load_app(fh.read(), "hc3_kx")
        doc = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](doc)
            [w] = list(doc.select({"type": RangeSlider}))
            tp._fire(w, self.MOVE)
        cards = {n: _card_value(d.text, n) for d in doc.select({"type": Div})
                 for n in ("k1", "k2") if _card_value(d.text, n)}
        assert cards == {"k1": "10", "k2": "5"}


class TestAnExcludedMemberOfALinkGroupIsFilteredWithIt(helpers_of(_src.TestAnExcludedMemberOfALinkGroupIsFilteredWithIt)):
    def test_served(self, tmp_path):
        _, after = tfe_t._served(tmp_path, self._spec(), "dropdown", 1.0)
        assert after == {"g1": 5, "g2": 5}


class TestAnExclusionHoldsAgainstEveryMove(helpers_of(_src.TestAnExclusionHoldsAgainstEveryMove)):
    def test_served(self, tmp_path):
        from bokeh.document import Document
        sp, dp = tfe._write_inputs(tmp_path, self.SPEC)
        app = os.path.join(str(tmp_path), "app_excl.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            ns = tfe._load_app(fh.read(), "hc3_excl")
        doc = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](doc)

        def state():
            s = tfe._served_rows(doc)
            s.update({"k1": v for v in (_card_value(d.text, "k1")
                                        for d in doc.select({"type": Div}))
                      if v})
            return s

        [w_for] = list(doc.select({"type": Select}))
        [w_price] = list(doc.select({"type": RangeSlider}))
        full = (w_price.start, w_price.end)
        got = []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for w, v in ((w_price, self.PRICE), (w_for, 1.0),
                         (w_price, full), (w_for, w_for._dash_sentinel)):
                tp._fire(w, v)
                got.append(state())
        assert got == self.STATES


class TestTheAutomaticGridIsOneRuleInBothModes(helpers_of(_src.TestTheAutomaticGridIsOneRuleInBothModes)):
    @pytest.mark.parametrize("n", [2, 3, 4, 5, 7])
    @pytest.mark.parametrize("shape,go", [
        ("the scheme's", {}),
        ("four times as wide", {"xsize": "12", "ysize": "3"}),
        ("twice as wide", {"xsize": "8", "ysize": "4"}),
    ])
    def test_the_same_grid(self, n, shape, go):
        spec = tp._spec(graphs=_graphs(n, **go))
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        base = math.ceil(math.sqrt(n))
        cols = {"the scheme's": base, "four times as wide": 1,
                "twice as wide": max(1, base - 1)}[shape]
        want = (math.ceil(n / cols), cols)
        assert _grid_shape(r._last_layout_root) == want, "saved"
        assert _grid_shape(doc.roots[0]) == want, "served"

    def test_the_app_carries_the_rule_verbatim(self, tmp_path):
        """A structural guard over the app's text, deliberately: ONE
        automatic-grid rule, the renderer's, copied verbatim and called
        where the served grid is built.  What the rule draws is
        TestTheAutomaticGridIsOneRuleInBothModes."""
        src = _app_source(tmp_path, _two_graphs(""))
        assert inspect.getsource(dr._dash_auto_grid_cols).strip() in src
        assert "_dash_auto_grid_cols(len(grid_names), figures)" in src


class TestItemsFillTheGridInRegistryOrder:
    """Graphs and KPI cards alike, in both modes: k1 registered between g1
    and g2 takes the second cell."""

    def test_both_modes(self):
        spec = tp._spec(graphs=_graphs(2), kpis=[tp._kpi("k1")],
                        build_options={"registry": "g1 k1 g2"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for root in (r._last_layout_root, doc.roots[0]):
            [grid] = list(root.select({"type": GridPlot}))
            order = sorted(grid.children, key=lambda t: (t[1], t[2]))
            # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x
            # title and colour key labels"): a cell is the figure's graph
            # region box, which holds the figure.
            kinds = ["kpi" if isinstance(m, Div) else figure_in(m).title.text
                     for m, _r, _c in order]
            assert kinds == ["g1", "kpi", "g2"]


class TestAnExplicitGridDrawsTheCellsItsItemsReach:
    """layout(2 3): items fill it row by row; a cell no item reaches is
    empty, and a row or column after the last item is not drawn.  gridplot()
    leaves an empty cell out of the GridPlot, and with its rows unset and
    its cols one track size for every column (_dash_reflow's
    minmax(0, 1fr), TR-27.2) BokehJS sizes the CSS grid to the cells that
    are there (CSSGridBoxView._update_layout: nrows, ncols = the largest
    row and column + 1) -- so two items take one row of two columns."""

    @pytest.mark.parametrize("n,cells", [
        (2, {(0, 0), (0, 1)}),
        (4, {(0, 0), (0, 1), (0, 2), (1, 0)}),
    ])
    def test_both_modes(self, n, cells):
        spec = tp._spec(graphs=_graphs(n), build_options={"layout": "2 3"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for root in (r._last_layout_root, doc.roots[0]):
            [grid] = list(root.select({"type": GridPlot}))
            assert {(rr, cc) for _m, rr, cc in grid.children} == cells
            assert grid.rows is None and grid.cols == dr._DASH_BS_TRACK
        # What the grid limit is for: dash lays out every one of the six
        # cells, empty or not, before gridplot() leaves the empty ones out.
        assert r._compute_grid(n, "2 3") == (2, 3)


class TestAGridTooSmallForItsItemsGrowsRows:
    """layout(1 2) given three graphs keeps two columns and adds a row."""

    def test_both_modes(self):
        spec = tp._spec(graphs=_graphs(3), build_options={"layout": "1 2"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        assert _grid_shape(r._last_layout_root) == (2, 2)
        assert _grid_shape(doc.roots[0]) == (2, 2)


class TestAnItemThePlacementDoesNotNameTakesAFreeCell:
    """layout(g2:1,2) with g1, g2 and g3: g2 at row 1 column 2, g1 in the
    first free cell, g3 in a row added for it."""

    def test_both_modes(self):
        spec = tp._spec(graphs=_graphs(3), build_options={"layout": "g2:1,2"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for root in (r._last_layout_root, doc.roots[0]):
            [grid] = list(root.select({"type": GridPlot}))
            # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x
            # title and colour key labels"): a cell is the figure's graph
            # region box, which holds the figure.
            where = {figure_in(m).title.text: (rr, cc)
                     for m, rr, cc in grid.children}
            assert where == {"g2": (0, 1), "g1": (0, 0), "g3": (1, 0)}


class TestTabsPastTheLimit:
    """Fifty tabs are drawn; an item that only a later tab names is drawn
    below the tabs, in both modes."""

    TABS = " / ".join(["T%d: g1" % i for i in range(1, 51)]
                      + ["T51: g2", "T52: g3"])

    def test_both_modes(self):
        spec = tp._spec(graphs=_graphs(3), build_options={"tabs": self.TABS})
        r, std_w = tp._standalone(spec)
        doc, srv_w = tp._served(spec)
        for root in (r._last_layout_root, doc.roots[0]):
            [tabs] = list(root.select({"type": Tabs}))
            assert len(tabs.tabs) == 50
            inside = {f.title.text for f in tabs.select({"type": _FIGURE})}
            everything = {f.title.text
                          for f in root.select({"type": _FIGURE})}
            assert inside == {"g1"} and everything - inside == {"g2", "g3"}
        note = ("dash: tabs() has 52 tabs, more than the 50 a dashboard "
                "draws; the first 50 are drawn. Set global dash_max_tabs to "
                "draw more (at most 500).")
        assert note in std_w and note in srv_w


class TestTabTitles:
    """A title is used as written less the blanks around it; a group with
    no colon is titled by its place; the first colon ends a title."""

    def test_both_modes(self):
        spec = tp._spec(graphs=_graphs(3), build_options={
            "tabs": "  My  Tab :  g1 / g2 / A:B: g3"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for root in (r._last_layout_root, doc.roots[0]):
            [tabs] = list(root.select({"type": Tabs}))
            assert [t.title for t in tabs.tabs] == ["My  Tab", "Tab 2", "A"]


class TestASelectionReachesTheLayersThatDrawTheGroupsRows:
    """A box or lasso selection is the group source's selection, so it
    shows only on a layer drawn from that source."""

    @pytest.mark.parametrize("ptype", ["scatter", "connected", "dot"])
    def test_a_marker_layer_draws_the_group_source(self, ptype):
        saved, served = _linked(ptype)
        assert any(saved) and any(served), (saved, served)

    def test_connected_draws_its_line_from_its_own(self):
        saved, served = _linked("connected")
        assert sorted(saved) == sorted(served) == [False, True]

    @pytest.mark.parametrize("ptype", [
        "line", "area", "bar", "spike", "dropline", "lfit", "qfitci",
        "lowess", "fpfit", "mspline", "mband", "histogram", "kdensity",
        "tsline", "rarea", "rcap", "rline", "rcapsym", "rscatter", "tsrline",
        "pcspike", "pcscatter", "pccapsym",
        # rbar since WP-27: drawn from a copy of its own rows, so the saved
        # page's filter callback keeps a move's rows of it and recomputes
        # the bars' width from them, as the served app draws it.
        "rbar"])
    def test_any_other_layer_draws_from_its_own(self, ptype):
        saved, served = _linked(ptype)
        assert saved and served
        assert not any(saved) and not any(served), (saved, served)

    @pytest.mark.parametrize("ptype", ["rspike", "rconnected"])
    def test_two_range_layers_draw_it_in_both_modes(self, ptype):
        """WP-28 E14: a served rspike or rconnected in a link group now
        draws the group's shared source (_dash_range_source), through a
        view when qualified, exactly as the saved page's mapper does; it
        used to build a private source every time."""
        saved, served = _linked(ptype)
        assert any(saved) and any(served), (saved, served)
        if ptype == "rconnected":
            assert sorted(saved) == sorted(served)


class TestAKpiNameInLinkHasNoEffect:
    """link(k1 g1 g2) links g1 and g2 as link(g1 g2) does; link(k1 g1)
    links nothing to g2."""

    @pytest.mark.parametrize("link,shared", [
        ("k1 g1 g2", True), ("g1 g2", True), ("k1 g1", False)])
    def test_both_modes(self, link, shared):
        spec = tp._spec(graphs=_graphs(2), kpis=[tp._kpi("k1")],
                        build_options={"link": link})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for figs in (_figures(r), _figures(doc)):
            assert _draws_from_group(figs["g1"], figs["g2"]) == [shared]


class TestOneToolbarPerGrid:
    """A grid's figures share one toolbar above it, whose every tool acts on
    each figure; in both modes."""

    def _roots(self, bo=None, n=3, kpis=None):
        spec = tp._spec(graphs=_graphs(n), build_options=bo, kpis=kpis)
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        return r._last_layout_root, doc.roots[0]

    def test_above_the_grid(self):
        for root in self._roots():
            [grid] = list(root.select({"type": GridPlot}))
            assert grid.toolbar_location == "above"
            # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x
            # title and colour key labels"): a cell is the figure's graph
            # region box, which holds the figure.
            assert all(figure_in(m).toolbar_location is None
                       for m, _r, _c in grid.children)

    def test_each_tool_is_every_figure_s(self):
        for root in self._roots():
            [grid] = list(root.select({"type": GridPlot}))
            proxies = [t for t in grid.toolbar.tools
                       if isinstance(t, ToolProxy)]
            kinds = {}
            for p in proxies:
                kinds.setdefault(type(p.tools[0]).__name__, []).append(
                    len(p.tools))
            for kind in ("PanTool", "WheelZoomTool", "BoxZoomTool",
                         "BoxSelectTool", "LassoSelectTool", "UndoTool",
                         "RedoTool", "ResetTool"):
                assert kinds.get(kind) == [3], (kind, kinds)

    def test_the_image_holds_only_the_grid(self):
        """The save button exports its toolbar's grid: a KPI card is a Div
        in it, which BokehJS draws as blank, and the title and the filters
        sit outside it."""
        for root in self._roots(
                bo={"title": "T", "filter": "foreign, type(dropdown)"},
                n=2, kpis=[tp._kpi("k1")]):
            [grid] = list(root.select({"type": GridPlot}))
            in_grid = {id(m) for m in grid.select({"type": Div})}
            kpi_cells = [m for m, _r, _c in grid.children
                         if isinstance(m, Div)]
            assert len(kpi_cells) == 1
            outside = [m for m in root.select({"type": Div})
                       if id(m) not in in_grid]
            assert any(">T</h2>" in (m.text or "") for m in outside)
            assert not list(grid.select({"type": Select}))
            assert list(root.select({"type": Select}))


class TestLayoutBsGivesEachItemItsOwnToolbar:
    def test_a_graph_s_toolbar_is_beside_it(self):
        spec = tp._spec(graphs=_graphs(2), build_options={"layout": "bs"})
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        for figs in (_figures(r), _figures(doc)):
            assert {f.toolbar_location for f in figs.values()} == {"right"}

    def test_a_by_graph_s_panels_have_theirs_above_them(self):
        """The cell both modes place for a by() graph (_dash_layout_cell)."""
        spec = tp._spec(graphs=[("g1", [plot_for("scatter")],
                                 {"by": "foreign"})],
                        build_options={"layout": "bs"})
        r, _ = tp._standalone(spec)
        cell = dr._dash_layout_cell("g1", r.figures, r._facet_map,
                                    r.kpi_divs, lambda _n: {})
        assert isinstance(cell, GridPlot)
        assert cell.toolbar_location == "above"
        doc, _ = tp._served(spec)
        [grid] = list(doc.roots[0].select({"type": GridPlot}))
        assert grid.toolbar_location == "above"


class TestResetAndHover:
    def _figs(self):
        spec = tp._spec(graphs=[
            ("g1", [plot_for("scatter")], {"title": "g1"}),
            ("g2", [plot_for("function")], {"title": "g2"})])
        r, _ = tp._standalone(spec)
        doc, _ = tp._served(spec)
        return _figures(r), _figures(doc)

    def test_reset_clears_the_selection_too(self):
        """BokehJS's PlotView.reset() clears the view state, the ranges and
        the selection when reset_policy is "standard"."""
        for figs in self._figs():
            assert {f.reset_policy for f in figs.values()} == {"standard"}

    def test_every_figure_has_a_hover_button(self):
        """Tool.visible (Bokeh 3.4's name for toggleable): the inspector's
        button is on the toolbar, and clicking it turns the tooltips off
        and on.  Every figure has tooltips -- a function plot, which had
        none until the tooltip fallback read every glyph's own columns
        (test_help_claims_1.py TestEveryFigureHasTooltips), as much as a
        scatter -- so every figure has the button, in both modes."""
        for figs in self._figs():
            for name in ("g1", "g2"):
                hover = [t for t in figs[name].tools
                         if isinstance(t, HoverTool)]
                assert hover and all(t.visible for t in hover), name
