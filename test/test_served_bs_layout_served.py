"""The served application's tests of test_served_bs_layout.py.

Split from test_served_bs_layout.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_bs_layout.py.
"""
import pytest  # noqa: F401

import test_served_bs_layout as _src
from split_helpers import helpers_of
from served_bs_layout_helpers import _spec
from test_served_bs_layout import (
    Column,
    Div,
    Document,
    GridBox,
    GridPlot,
    Row,
    Tabs,
    _DF,
    _SEQ,
    _app_source,
    _at_large_breakpoint,
    _file_context,
    _load_app,
    _name,
    _panels,
    _range_spec,
    _saved,
    _saved_by_cell,
    _saved_rows,
    _served,
    _served_by_cell,
    _served_cells,
    _served_grid,
    _session,
    _unthrottled,
    _write_inputs,
    dr,
    drawn_renderers,
    figure,
    inspect,
    json,
    os,
    re,
    textwrap,
    time,
    warnings)

pytestmark = pytest.mark.batch


class TestBsGridCells(helpers_of(_src.TestBsGridCells)):
    def test_a_full_row_is_one_line(self):
        assert dr._dash_bs_grid_cells(
            [[("a", 3), ("b", 3), ("c", 3), ("d", 3)]]) == [
            ("a", 0, 0, 1, 3), ("b", 0, 3, 1, 3), ("c", 0, 6, 1, 3),
            ("d", 0, 9, 1, 3)]

    def test_each_bs_row_starts_a_new_line(self):
        assert dr._dash_bs_grid_cells([[("a", 6)], [("b", 6)]]) == [
            ("a", 0, 0, 1, 6), ("b", 1, 0, 1, 6)]

    def test_a_row_past_twelve_wraps(self):
        assert dr._dash_bs_grid_cells([[("a", 8), ("b", 6)], [("c", 4)]]) == [
            ("a", 0, 0, 1, 8), ("b", 1, 0, 1, 6), ("c", 2, 0, 1, 4)]

    def test_a_long_row_wraps_more_than_once(self):
        assert dr._dash_bs_grid_cells([[(n, 5) for n in "abcde"]]) == [
            ("a", 0, 0, 1, 5), ("b", 0, 5, 1, 5), ("c", 1, 0, 1, 5),
            ("d", 1, 5, 1, 5), ("e", 2, 0, 1, 5)]

    def test_exactly_twelve_does_not_wrap(self):
        assert dr._dash_bs_grid_cells([[("a", 7), ("b", 5)]]) == [
            ("a", 0, 0, 1, 7), ("b", 0, 7, 1, 5)]

    def test_an_empty_row_takes_no_line(self):
        assert dr._dash_bs_grid_cells([[("a", 12)], [], [("b", 12)]]) == [
            ("a", 0, 0, 1, 12), ("b", 1, 0, 1, 12)]

    def test_spans_are_held_to_1_12(self):
        assert dr._dash_bs_grid_cells([[("a", 0)], [("b", 99)]]) == [
            ("a", 0, 0, 1, 1), ("b", 1, 0, 1, 12)]

    @pytest.mark.parametrize("rows", [None, [], [[]]])
    def test_nothing_gives_nothing(self, rows):
        assert dr._dash_bs_grid_cells(rows) == []

    @pytest.mark.parametrize("rows", [
        [[("a", 4), ("b", 4), ("c", 4), ("d", 4)]],
        [[("a", 11), ("b", 2), ("c", 10)], [("d", 1)] * 13],
        [[("a", 6)], [("b", 7), ("c", 6), ("d", 5)], [("e", 12)]],
    ])
    def test_it_places_cells_where_the_saved_markup_does(self, rows):
        assert dr._dash_bs_grid_cells(rows) == _at_large_breakpoint(rows)


class TestBsGrid(helpers_of(_src.TestBsGrid)):
    def test_a_gridbox_of_twelve_equal_columns(self):
        f, d = figure(), Div(text="x")
        g = dr._dash_bs_grid([[("a", 8), ("b", 4)]], {"a": f, "b": d}.get)
        assert isinstance(g, GridBox)
        assert g.children == [(f, 0, 0, 1, 8), (d, 0, 8, 1, 4)]
        assert g.cols == ["minmax(0, 1fr)"] * 12
        assert g.spacing == 16
        assert g.sizing_mode == "stretch_width"

    def test_a_name_with_nothing_to_draw_takes_no_columns(self):
        """The saved page leaves a component it has not got out of its row,
        so the next cell moves up into its place."""
        a, b = Div(text="a"), Div(text="b")
        g = dr._dash_bs_grid([[("a", 6), ("gone", 6), ("b", 6)]],
                             {"a": a, "b": b}.get)
        assert g.children == [(a, 0, 0, 1, 6), (b, 0, 6, 1, 6)]

    def test_a_repeated_name_keeps_its_first_cell(self):
        """The saved page writes the component twice and Bokeh fills only the
        first element with its id: the second copy's columns stay empty."""
        a, b = Div(text="a"), Div(text="b")
        g = dr._dash_bs_grid([[("a", 6), ("a", 6), ("b", 6)]],
                             {"a": a, "b": b}.get)
        assert g.children == [(a, 0, 0, 1, 6), (b, 1, 0, 1, 6)]

    def test_a_row_only_repeats_occupy_is_closed_up(self):
        """A line of the saved page's empty copies has no height."""
        a, b = Div(text="a"), Div(text="b")
        g = dr._dash_bs_grid([[("a", 12), ("a", 12), ("a", 12), ("b", 12)]],
                             {"a": a, "b": b}.get)
        assert g.children == [(a, 0, 0, 1, 12), (b, 1, 0, 1, 12)]

    def test_repeats_cannot_grow_the_grid(self):
        """However often a name is repeated, no more rows than items."""
        a, b = Div(text="a"), Div(text="b")
        rows = [[("a", 1)] * 5000 + [("b", 12)], [("a", 12)] * 5000]
        g = dr._dash_bs_grid(rows, {"a": a, "b": b}.get)
        assert g.children == [(a, 0, 0, 1, 1), (b, 1, 0, 1, 12)]

    def test_each_name_is_resolved_once(self):
        """A faceted graph's resolver builds a new sub-grid each call."""
        calls = []

        def cell_of(name):
            calls.append(name)
            return Div(text=name)

        dr._dash_bs_grid([[("a", 6), ("a", 6)], [("b", 12)]], cell_of)
        assert calls == ["a", "b"]

    @pytest.mark.parametrize("rows", [None, [], [[]], [[("gone", 6)]]])
    def test_nothing_to_place_is_an_empty_grid(self, rows):
        g = dr._dash_bs_grid(rows, lambda name: None)
        assert isinstance(g, GridBox) and g.children == []

    def test_a_figure_keeps_its_own_toolbar(self):
        """Not a gridplot, which takes every figure's toolbar into one."""
        f = figure()
        before = f.toolbar_location
        dr._dash_bs_grid([[("a", 12)]], {"a": f}.get)
        assert before is not None and f.toolbar_location == before


class TestTheServedDocument(helpers_of(_src.TestTheServedDocument)):
    def test_auto_bs(self, tmp_path):
        self._check(tmp_path, _spec(["g1", "g2"], ["k1", "k2", "k3", "k4"]), [
            ("k1", 0, 0, 1, 3), ("k2", 0, 3, 1, 3), ("k3", 0, 6, 1, 3),
            ("k4", 0, 9, 1, 3), ("g1", 1, 0, 1, 6), ("g2", 1, 6, 1, 6)])

    def test_auto_bs_reads_each_figures_proportions(self, tmp_path):
        """The automatic rule needs the figures' aspect ratios, and the
        served app hands it its own figures: a 10 x 2 graph takes a row of
        its own in both modes."""
        spec = _spec(["a", "w", "b"],
                     graph_options={"w": {"xsize": "10", "ysize": "2"}})
        self._check(tmp_path, spec, [
            ("w", 0, 0, 1, 12), ("a", 1, 0, 1, 6), ("b", 1, 6, 1, 6)])

    def test_rows_and_spans(self, tmp_path):
        spec = _spec(["g1"], ["k1", "k2", "k3", "k4"],
                     layout="bs: k1=3 k2=3 k3=3 k4=3 / g1=12")
        self._check(tmp_path, spec, [
            ("k1", 0, 0, 1, 3), ("k2", 0, 3, 1, 3), ("k3", 0, 6, 1, 3),
            ("k4", 0, 9, 1, 3), ("g1", 1, 0, 1, 12)])

    def test_a_row_past_twelve_wraps(self, tmp_path):
        spec = _spec(["g1", "g2", "g3"], layout="bs: g1=8 g2=6 / g3=4")
        self._check(tmp_path, spec, [
            ("g1", 0, 0, 1, 8), ("g2", 1, 0, 1, 6), ("g3", 2, 0, 1, 4)])

    def test_a_long_row_wraps_twice(self, tmp_path):
        names = ["g1", "g2", "g3", "g4", "g5"]
        spec = _spec(names, layout="bs: " + " ".join(f"{n}=5" for n in names))
        self._check(tmp_path, spec, [
            ("g1", 0, 0, 1, 5), ("g2", 0, 5, 1, 5), ("g3", 1, 0, 1, 5),
            ("g4", 1, 5, 1, 5), ("g5", 2, 0, 1, 5)])

    def test_items_the_spec_does_not_name_follow_full_width(self, tmp_path):
        spec = _spec(["g1", "g2", "g3"], ["k1"], layout="bs: g2=6")
        self._check(tmp_path, spec, [
            ("g2", 0, 0, 1, 6), ("g1", 1, 0, 1, 12), ("g3", 2, 0, 1, 12),
            ("k1", 3, 0, 1, 12)])

    def test_tabs_and_bs(self, tmp_path):
        """A tabbed item is not in the grid; the tab strip sits above it,
        where the saved page puts its tabs section."""
        spec = _spec(["g1", "g2", "g3"], layout="bs: g1=6 g2=6 g3=6",
                     tabs="A: g2")
        r, page, doc = self._check(tmp_path, spec, [
            ("g1", 0, 0, 1, 6), ("g3", 0, 6, 1, 6)])
        root = doc.roots[0]
        assert isinstance(root, Column)
        assert isinstance(root.children[0], Tabs)
        assert root.children[1] is _served_grid(doc)
        tabbed = [m.title.text for m in root.children[0].select(
            {"type": type(figure())})]
        assert tabbed == ["g2"]
        body = page[page.index('<div class="db-container">'):]
        assert body.index('class="db-col-md-12"') < body.index("db-col-lg-")

    def test_auto_bs_leaves_a_tabbed_kpi_card_in_its_tab(self, tmp_path):
        """The saved page used to draw the card in its tab AND in the grid."""
        spec = _spec(["g1", "g2"], ["k1"], tabs="A: g1 k1")
        r, page, doc = self._check(tmp_path, spec, [("g2", 0, 0, 1, 12)])
        assert f'data-root-id="{r.kpi_divs["k1"].id}"' not in page
        tabs = list(doc.select({"type": Tabs}))
        assert len(tabs) == 1
        assert any("kpi_val_k1" in d.text
                   for d in tabs[0].select({"type": Div}))

    def test_every_item_tabbed_leaves_no_grid(self, tmp_path):
        spec = _spec(["g1", "g2"], tabs="A: g1 g2")
        r, page, _ = _saved(tmp_path, spec)
        assert _saved_rows(r, page) == []
        doc = _served(tmp_path, spec)
        assert not list(doc.select({"type": GridBox}))
        assert isinstance(doc.roots[0], Tabs)

    def test_kpi_cards_in_the_grid_are_the_cards(self, tmp_path):
        spec = _spec(["g1"], ["k1", "k2"], layout="bs: k1=6 k2=6 / g1=12")
        r, _, doc = self._check(tmp_path, spec, [
            ("k1", 0, 0, 1, 6), ("k2", 0, 6, 1, 6), ("g1", 1, 0, 1, 12)])
        for (card, *_), name in zip(_served_grid(doc).children, ("k1", "k2")):
            assert isinstance(card, Div) and 'class="db-kpi-card"' in card.text
            assert card.sizing_mode == "stretch_width"
            # The value the saved card shows.
            shown = re.search(r'id="kpi_val_%s"[^>]*>([^<]*)<' % name,
                              r.kpi_divs[name].text).group(1)
            assert f">{shown}<" in card.text

    def test_a_faceted_graph_is_one_cell(self, tmp_path):
        spec = _spec(["g1", "g2"], layout="bs: g1=12 / g2=6",
                     graph_options={"g1": {"by": "foreign"}})
        r, page, _ = _saved(tmp_path, spec)
        assert _saved_rows(r, page) == [[("?", 12)], [("g2", 6)]]
        cells = _served_cells(_served(tmp_path, spec))
        assert [c[1:] for c in cells] == [(0, 0, 1, 12), (1, 0, 1, 6)]
        facets = cells[0][0]
        assert facets.startswith("facets:") and facets.count("g1") == 2
        assert cells[1][0] == "g2"

    def test_a_name_placed_twice_keeps_its_first_cell(self, tmp_path):
        """g1 keeps its first place in both modes, and g2 takes the next.
        The saved page used to write g1's component twice, the second
        element with the same id never filled and its columns left empty,
        while the served grid dropped the repeat: the two disagreed."""
        spec = _spec(["g1", "g2"], layout="bs: g1=6 g1=6 g2=6")
        r, page, _ = _saved(tmp_path, spec)
        want = [("g1", 0, 0, 1, 6), ("g2", 0, 6, 1, 6)]
        assert _at_large_breakpoint(_saved_rows(r, page)) == want
        assert _served_cells(_served(tmp_path, spec)) == want

    def test_a_line_of_repeats_takes_no_space(self, tmp_path):
        """A repeat is dropped before either mode lays the row out, so g2
        sits directly under g1 in both (the saved page used to write an
        empty second copy of g1 on a line of its own)."""
        spec = _spec(["g1", "g2"], layout="bs: g1=12 g1=12 g2=12")
        r, page, _ = _saved(tmp_path, spec)
        want = [("g1", 0, 0, 1, 12), ("g2", 1, 0, 1, 12)]
        assert _at_large_breakpoint(_saved_rows(r, page)) == want
        assert _served_cells(_served(tmp_path, spec)) == want

    def test_figures_keep_their_toolbars_as_on_the_saved_page(self, tmp_path):
        spec = _spec(["g1", "g2"], layout="bs")
        r, _, _ = _saved(tmp_path, spec)
        children = _served_grid(_served(tmp_path, spec)).children
        # g1 and g2 both reach the grid: an empty grid ran the loop zero
        # times and asserted nothing (measured 24sep2026: two children).
        assert len(children) == 2, [c[0].title.text for c in children]
        for fig, *_ in children:
            # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x title and colour key labels"): a cell is the figure's
            # graph region box, which holds the figure.
            fig = fig.children[0] if "dash_graph_region" in (
                fig.tags or []) else fig
            assert fig.toolbar_location is not None
            assert (fig.toolbar_location
                    == r.figures[fig.title.text].toolbar_location)

    def test_the_grid_has_twelve_equal_columns(self, tmp_path):
        grid = _served_grid(_served(tmp_path, _spec(["g1"])))
        assert grid.cols == [dr._DASH_BS_TRACK] * dr._DASH_BS_COLUMNS
        assert grid.spacing == dr._DASH_BS_GUTTER_PX
        assert grid.sizing_mode == "stretch_width"

    @pytest.mark.parametrize("position", ["top", "left"])
    def test_filters_title_and_subtitle_keep_their_places(self, tmp_path,
                                                          position):
        """Everything around the grid is built as it is for layout(auto):
        the two documents differ in the grid node alone."""
        bo = {"filter": "price, type(range)", "filter_position": position,
              "title": "T", "subtitle": "S"}

        def shape(m):
            if isinstance(m, (GridBox, GridPlot)):
                return "GRID"
            if isinstance(m, Div):
                return ("Div", m.text)
            kids = getattr(m, "children", None)
            if isinstance(m, (Column, Row)) and kids is not None:
                return (type(m).__name__, [shape(k) for k in kids])
            return type(m).__name__

        bs = _served(tmp_path, _spec(["g1", "g2"], layout="bs: g1=6 g2=6",
                                     **bo))
        auto = _served(tmp_path, _spec(["g1", "g2"], layout="auto", **bo))
        assert len(bs.roots) == len(auto.roots) == 1
        assert shape(bs.roots[0]) == shape(auto.roots[0])
        assert "GRID" in repr(shape(bs.roots[0]))
        assert _served_cells(bs) == [("g1", 0, 0, 1, 6), ("g2", 0, 6, 1, 6)]

    def test_a_bs_problem_is_reported_once_and_the_rest_drawn(self, tmp_path):
        """_dash_layout_check reports it when the spec is read (dash.ado
        refuses it); the served grid adds no second report and draws what
        can be read, as the saved page does."""
        spec = _spec(["g1", "g2"], layout="bs: g1=6 nosuch=6")
        _, _, saved_msgs = _saved(tmp_path, spec)
        sp, dp = _write_inputs(tmp_path, spec)
        app = os.path.join(str(tmp_path), "app_problem.py")
        with warnings.catch_warnings(record=True) as built:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(app)
        with open(app, encoding="utf-8") as fh:
            ns = _load_app(fh.read(), "bs_problem")
        with warnings.catch_warnings(record=True) as session:
            warnings.simplefilter("always")
            doc = Document()
            ns["make_document"](doc)

        def layout_msgs(ws):
            return [str(w.message) for w in ws if "layout(" in str(w.message)]

        assert [m for m in saved_msgs if "layout(" in m] == layout_msgs(built)
        assert len(layout_msgs(built)) == 1
        assert "nosuch" in layout_msgs(built)[0]
        assert layout_msgs(session) == []
        assert _served_cells(doc) == [("g1", 0, 0, 1, 6), ("g2", 1, 0, 1, 12)]


class TestAByGraphsCellHonoursCols(helpers_of(_src.TestAByGraphsCellHonoursCols)):
    @pytest.mark.parametrize("by, layout, where", [
        ("rep, cols(2)", "bs: g1=12 / g2=6",
         [(0, 0), (0, 1), (1, 0), (1, 1)]),
        ("rep, cols(2)", "bs", [(0, 0), (0, 1), (1, 0), (1, 1)]),
        ("rep, cols(3)", "bs: g2=6 / g1=12",
         [(0, 0), (0, 1), (0, 2), (1, 0)]),
        ("rep, cols(1)", "bs: g1=6 g2=6", [(0, 0), (1, 0), (2, 0), (3, 0)]),
        ("foreign, cols(1)", "bs: g1=12 / g2=6", [(0, 0), (1, 0)]),
        # No cols(): the default every other grid uses, ceil(sqrt(4)).
        ("rep", "bs: g1=12 / g2=6", [(0, 0), (0, 1), (1, 0), (1, 1)]),
    ])
    def test_the_saved_cell_is_the_served_cell(self, tmp_path, monkeypatch,
                                               by, layout, where):
        spec = _spec(["g1", "g2"], layout=layout,
                     graph_options={"g1": {"by": by}})
        served = _panels(_served_by_cell(tmp_path, spec))
        saved = _panels(_saved_by_cell(tmp_path, spec, monkeypatch))
        assert [(r, c) for _, r, c in served[0]] == where, served
        assert [(r, c) for _, r, c in saved[0]] == where, saved
        assert saved == served


class TestAdversarialServedBs(helpers_of(_src.TestAdversarialServedBs)):
    @pytest.mark.parametrize("token", [
        "G1=6", "g1​=6", "ｇ1=6", "g1 =6", "_all=6", "g2=6",
        "g3:1,1=6", "=6"])
    def test_bypass_only_the_grid_names_are_placed(self, tmp_path, token):
        """A near-miss of a registered name, a name tabs() took (g2), a
        placement-form token: none reaches the grid, and the tabbed item
        stays in its tab alone.  The saved page's grid agrees."""
        spec = _spec(["g1", "g2", "g3"], layout=f"bs: {token} g3=6",
                     tabs="A: g2")
        doc = _served(tmp_path, spec)
        served = _served_cells(doc)
        names = [c[0] for c in served]
        assert sorted(names) == ["g1", "g3"], served
        tabs = list(doc.select({"type": Tabs}))
        assert [m.title.text for m in tabs[0].select(
            {"type": type(figure())})] == ["g2"]
        r, page, _ = _saved(tmp_path, spec)
        assert _at_large_breakpoint(_saved_rows(r, page)) == served

    @pytest.mark.parametrize("payload", [
        "<img src=x onerror=alert('PWNED_7f3a')>",
        "\"><script>PWNED_7f3a()</script>",
        "$$\\href{javascript:PWNED_7f3a}{x}$$",
        "g1=6);__import__('os').system('PWNED_7f3a')#",
        "PWNED_7f3a\"=6'''\n\"\"\"",
    ])
    def test_injection_no_spec_text_reaches_the_document(self, tmp_path,
                                                         payload):
        """The spec is data: embedded as base64, read into names and
        integers, and never written into a model or the app's source."""
        spec = _spec(["g1", "g2"], layout=f"bs: g1=6 {payload}=6 g2=6")
        src = _app_source(tmp_path, spec)
        assert "PWNED_7f3a" not in src
        doc = _session(_load_app(src, "bs_inj_%d" % next(_SEQ)))
        assert sorted(c[0] for c in _served_cells(doc)) == ["g1", "g2"]
        assert "PWNED_7f3a" not in json.dumps(doc.to_json(), default=str)

    def test_exhaustion_repeats_cannot_grow_the_served_grid(self, tmp_path):
        """40,000 repeated placements: the served grid still holds one cell
        an item and no more rows than items, so what a session sends does
        not grow with the spec."""
        layout = "bs: " + "g1=1 " * 20000 + "/ " + "g2=12 " * 20000
        spec = _spec(["g1", "g2"], layout=layout)
        t0 = time.monotonic()
        doc = _served(tmp_path, spec)
        took = time.monotonic() - t0
        assert _served_cells(doc) == [("g1", 0, 0, 1, 1),
                                      ("g2", 1, 0, 1, 12)]
        assert took < 60, f"a served session took {took:.1f}s"


class TestUnderBokehServe(helpers_of(_src.TestUnderBokehServe)):
    def test_the_pulled_document_holds_the_grid(self, tmp_path):
        from server_serves_helpers import _pull, _Served
        spec = _spec(["g1", "g2", "g3"], ["k1"],
                     layout="bs: k1=4 g1=8 / g2=6 g3=6")
        sp, dp = _write_inputs(tmp_path, spec)
        app = os.path.join(str(tmp_path), "app.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(app)
        with _Served(app) as srv:
            doc, roots = _pull(srv)
        assert len(roots) == 1
        assert _served_cells(doc) == [
            ("k1", 0, 0, 1, 4), ("g1", 0, 4, 1, 8), ("g2", 1, 0, 1, 6),
            ("g3", 1, 6, 1, 6)]
        grid = _served_grid(doc)
        assert grid.cols == [dr._DASH_BS_TRACK] * dr._DASH_BS_COLUMNS
        assert grid.spacing == dr._DASH_BS_GUTTER_PX


class TestTheAppCarriesTheBsRules(helpers_of(_src.TestTheAppCarriesTheBsRules)):
    def test_each_bs_helper_is_copied_verbatim(self, tmp_path):
        """One text of the rules: the app runs the module's own source."""
        src = _app_source(tmp_path, _spec(["g1"]))
        for fn in (dr._dash_is_bs_layout, dr._dash_auto_bs_layout,
                   dr._dash_parse_bs_layout, dr._dash_bs_grid_cells,
                   dr._dash_bs_grid):
            text = textwrap.dedent(inspect.getsource(fn)).rstrip("\n")
            assert text in src, f"{fn.__name__} is not in the app as written"
        for const in ("_MAX_KPIS_PER_ROW", "_DASH_BS_COLUMNS",
                      "_DASH_BS_TRACK", "_DASH_BS_GUTTER_PX"):
            assert f"{const} = {getattr(dr, const)!r}" in src, const

    def test_the_app_reads_bs_with_them(self, tmp_path):
        """make_document decides with the shared predicate and reads the
        rows with the shared reader over the names tabs() left."""
        src = _app_source(tmp_path, _spec(["g1"]))
        body = src[src.index("def make_document"):]
        assert "if _dash_is_bs_layout(layout_opt):" in body
        assert "_dash_parse_bs_layout(layout_opt, grid_names" in body
        assert "_dash_bs_grid(" in body


class TestTheServedPageDeclaresTheSavedPagesViewport(helpers_of(_src.TestTheServedPageDeclaresTheSavedPagesViewport)):
    def test_one_viewport_after_the_policy(self):
        page = dr._dash_served_template().render(_file_context())
        assert page.count(dr._DASH_VIEWPORT_META) == 1
        csp_at = page.lower().find('http-equiv="content-security-policy"')
        assert csp_at >= 0
        assert csp_at < page.index(dr._DASH_VIEWPORT_META)
        # Flipped (WP-30 P1.29): the saved head is built per page.
        assert dr._DASH_VIEWPORT_META in dr._dash_saved_head([])

    def test_the_app_carries_the_constant(self, tmp_path):
        import ast
        src = _app_source(tmp_path, _spec(["g1"]))
        found = [n for n in ast.parse(src).body
                if isinstance(n, ast.Assign) and len(n.targets) == 1
                and isinstance(n.targets[0], ast.Name)
                and n.targets[0].id == "_DASH_VIEWPORT_META"]
        assert len(found) == 1
        assert ast.literal_eval(found[0].value) == dr._DASH_VIEWPORT_META


class TestALinkedFigureDimsAlike(helpers_of(_src.TestALinkedFigureDimsAlike)):
    def test_the_served_document(self, tmp_path):
        spec = _spec(["g1", "g2", "g3"], layout="auto", link="g1 g2")
        doc = _served(tmp_path, spec)
        figs = {f.title.text: f for f in doc.select({"type": figure})}
        for gname in ("g1", "g2"):
            seen = False
            for r in drawn_renderers(figs[gname]):
                ns = getattr(r, "nonselection_glyph", None)
                if ns is None:
                    continue
                seen = True
                if hasattr(ns, "fill_alpha"):
                    assert ns.fill_alpha == dr._NONSELECTION_ALPHA
                if hasattr(ns, "line_alpha"):
                    assert ns.line_alpha == dr._NONSELECTION_ALPHA
            assert seen, gname
        seen = False
        for r in drawn_renderers(figs["g3"]):
            ns = getattr(r, "nonselection_glyph", None)
            if ns is None:
                continue
            seen = True
            if hasattr(ns, "fill_alpha"):
                assert ns.fill_alpha == pytest.approx(0.1)
        assert seen


class TestALinkedRangeLayerDrawsTheGroupsSource(helpers_of(_src.TestALinkedRangeLayerDrawsTheGroupsSource)):
    def test_the_helper(self):
        import pandas as pd
        from bokeh.models import CDSView, IndexFilter
        g_df = pd.DataFrame({"y1": [1.0, 2.0, float("nan")],
                             "y2": [3.0, 4.0, 5.0], "x": [10.0, 20.0, 30.0]})
        shared = dr.ColumnDataSource(g_df)
        shared_pos = {i: i for i in g_df.index}
        # Unlinked: a private source, no view, every row (NaN included).
        src, view, ok = dr._dash_range_source(g_df, "y1", "y2", "x", "")
        assert ok and view is None and src is not shared
        assert [v for v in src.data["y1"]][:2] == [1.0, 2.0]
        # Linked, over the whole frame: the shared source itself, no view.
        src, view, ok = dr._dash_range_source(
            g_df, "y1", "y2", "x", "", df=g_df, gname="g1",
            linked_names={"g1"}, shared_source=shared, shared_pos=shared_pos)
        assert ok and src is shared and view is None
        # Linked, over a narrower (qualified) frame: a view of its
        # positions in the shared source.
        narrow = g_df.iloc[[0, 2]]
        src, view, ok = dr._dash_range_source(
            narrow, "y1", "y2", "x", "", df=g_df, gname="g1",
            linked_names={"g1"}, shared_source=shared, shared_pos=shared_pos)
        assert ok and src is shared
        assert isinstance(view, CDSView) and isinstance(view.filter,
                                                         IndexFilter)
        assert list(view.filter.indices) == [0, 2]
        # A required variable missing: draws nothing.
        assert dr._dash_range_source(g_df, "", "y2", "x", "") == (
            None, None, False)

    def test_the_served_document(self, tmp_path):
        doc = _served(tmp_path, _range_spec())
        figs = {f.title.text: f for f in doc.select({"type": figure})}
        g1, g2 = figs["g1"], figs["g2"]
        g2_scatter = next(r for r in drawn_renderers(g2)
                          if type(r.glyph).__name__ == "Scatter")
        seg = next(r for r in drawn_renderers(g1)
                  if type(r.glyph).__name__ == "Segment")
        scatters = [r for r in drawn_renderers(g1)
                   if type(r.glyph).__name__ == "Scatter"]
        lines = [r for r in drawn_renderers(g1) if type(r.glyph).__name__ == "Line"]
        assert len(scatters) == 2 and len(lines) == 2
        assert seg.data_source is g2_scatter.data_source
        assert all(s.data_source is g2_scatter.data_source for s in scatters)
        assert all(ln.data_source is not g2_scatter.data_source
                  for ln in lines)

    def test_the_served_document_with_a_qualifier(self, tmp_path):
        from bokeh.models import IndexFilter
        doc = _served(tmp_path, _range_spec(g1_if="foreign==1"))
        figs = {f.title.text: f for f in doc.select({"type": figure})}
        seg = next(r for r in drawn_renderers(figs["g1"])
                  if type(r.glyph).__name__ == "Segment")
        assert seg.view is not None
        assert isinstance(seg.view.filter, IndexFilter)
        want = set(_DF.index[_DF["foreign"] == 1.0])
        got = {seg.data_source.data["index"][i]
              for i in seg.view.filter.indices}
        assert got == want

    def test_after_a_filter_move(self, tmp_path):
        from bokeh.models import Select
        spec = _range_spec(g1_if="foreign==1")
        spec["build_options"]["filter"] = "foreign, type(dropdown)"
        doc = _served(tmp_path, spec)
        figs = {f.title.text: f for f in doc.select({"type": figure})}
        seg = next(r for r in drawn_renderers(figs["g1"])
                  if type(r.glyph).__name__ == "Segment")
        shared = seg.data_source
        sel = next(iter(doc.select({"type": Select})))
        cb = _unthrottled(sel, "value")
        sel.value = "0.0" if sel.value != "0.0" else "1.0"
        cb("value", "", sel.value)
        # g1's own qualifier (foreign==1) never widens; the widget can only
        # narrow it further, so the view's rows stay inside it.
        want = set(_DF.index[_DF["foreign"] == 1.0])
        got = {shared.data["index"][i] for i in seg.view.filter.indices}
        assert got <= want, (sel.value, got, want)


class TestTheBsGridStylesheet(helpers_of(_src.TestTheBsGridStylesheet)):
    def test_the_class_helper(self):
        assert dr._dash_bs_cell_classes(3, True, True) == [
            "db-bs-cell", "db-col-md-6", "db-col-lg-3", "db-cell-h-sm",
            "db-bs-first"]
        assert dr._dash_bs_cell_classes(8, False, False) == [
            "db-bs-cell", "db-col-md-8", "db-col-lg-8"]
        assert dr._dash_bs_cell_classes(12, True, False)[-1] == "db-cell-h-lg"
        assert dr._dash_bs_cell_classes(6, True, False)[-1] == "db-cell-h-md"
        assert dr._dash_bs_cell_classes(99, True, True)[2] == "db-col-lg-12"
        assert dr._dash_bs_cell_classes(0, True, True)[2] == "db-col-lg-1"

    def test_the_css_helper(self):
        css = dr._dash_bs_grid_css()
        assert "(min-width: 768px) and (max-width: 991.98px)" in css
        assert ":host > .db-bs-cell { grid-row: auto; }" in css
        for n in range(1, 13):
            assert (":host > .db-col-md-%d { grid-column: auto / span %d; } "
                   % (n, n)) in css
        assert ":host > .db-bs-first { grid-column-start: 1; }" in css
        assert ":host > .db-cell-h-sm { min-height: 130px; }" in css
        assert ":host > .db-cell-h-md { min-height: 150px; }" in css
        assert ":host > .db-cell-h-lg { min-height: 170px; }" in css
        assert "(max-width: 767.98px)" in css
        assert "min-height: 120px" in css
        assert "!important" not in css
        assert re.fullmatch(r"[\w\s:{}().;>,\-!@/]+", css)

    def test_the_grid_classes_its_children_and_carries_the_sheet(self):
        from bokeh.models import InlineStyleSheet
        k1, k2 = Div(text="k1"), Div(text="k2")
        k1.stylesheets = [InlineStyleSheet(css=".mine{}")]
        k1.css_classes = ["mine"]
        g1, g2 = figure(), figure()
        cell_of = {"k1": k1, "k2": k2, "g1": g1, "g2": g2}.get
        g = dr._dash_bs_grid(
            [[("k1", 3), ("k2", 3)], [("g1", 8), ("g2", 6)]], cell_of,
            kpi_names={"k1", "k2"})
        assert k1.css_classes == ["mine", "db-bs-cell", "db-col-md-6",
                                  "db-col-lg-3", "db-cell-h-sm",
                                  "db-bs-first"]
        assert k2.css_classes == ["db-bs-cell", "db-col-md-6", "db-col-lg-3",
                                  "db-cell-h-sm"]
        assert g1.css_classes == ["db-bs-cell", "db-col-md-8", "db-col-lg-8",
                                  "db-bs-first"]
        assert g2.css_classes == ["db-bs-cell", "db-col-md-6", "db-col-lg-6"]
        assert k1.stylesheets[0].css == ".mine{}"
        assert g.stylesheets[-1].css == dr._dash_bs_grid_css()

    def test_nothing_of_the_user_reaches_the_classes_or_css(self):
        hostile = Div(text="x")
        b = Div(text="b")
        g = dr._dash_bs_grid([[("<script>x", 0)], [("b", 99)]],
                             {"<script>x": hostile, "b": b}.get,
                             kpi_names={"<script>x"})
        for m, *_pos in g.children:
            for c in m.css_classes:
                assert re.fullmatch(r"db-[a-z0-9-]+", c), c
        assert re.fullmatch(r"[\w\s:{}().;>,\-!@/]+", dr._dash_bs_grid_css())

    def test_the_helpers_it_calls_are_in_the_app(self, tmp_path):
        src = _app_source(tmp_path, _spec(["g1"]))
        for name in ("_md_span", "_cell_height_class",
                    "_dash_bs_cell_classes", "_dash_bs_grid_css"):
            assert ("def %s(" % name) in src, name

    def test_the_served_cells_carry_the_saved_cells_classes(self, tmp_path):
        spec = _spec(["g1", "g2"], ["k1", "k2"],
                     layout="bs: k1=3 k2=3 / g1=8 g2=6")
        r, page, _ = _saved(tmp_path, spec)
        doc = _served(tmp_path, spec)
        names = {f.id: k for k, f in r.figures.items()}
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x title and colour key labels"): the saved cell embeds
        # the figure's graph region box.
        names.update({f._dash_region_cell.id: k for k, f in r.figures.items()
                      if getattr(f, "_dash_region_cell", None) is not None})
        names.update({d.id: k for k, d in r.kpi_divs.items()})
        body = page[page.index('<div class="db-container">'):]
        saved_classes = {}
        for m in re.finditer(
                r'class="(db-col-12[^"]*)"><div id="[^"]*" '
                r'data-root-id="([^"]+)"', body):
            cls, root = m.groups()
            saved_classes[names.get(root, root)] = set(cls.split())
        grid = _served_grid(doc)
        assert grid.children
        for m, *_pos in grid.children:
            name = _name(m)
            wanted = {c for c in saved_classes.get(name, set())
                     if c.startswith(("db-col-md-", "db-col-lg-",
                                      "db-cell-h-"))}
            assert wanted, name
            assert wanted <= set(m.css_classes), (name, wanted, m.css_classes)


class TestTheSavedBsPagePutsItsFilterBarBelowTheHeader(helpers_of(_src.TestTheSavedBsPagePutsItsFilterBarBelowTheHeader)):
    def test_filterposition_left_is_recorded_not_changed(self, tmp_path):
        """The one difference E14 records but does not fix: under
        filterposition(left) the saved page draws the header inside the
        content column beside the sidebar; the served app draws it above
        row(sidebar, content) (dash.sthlp says so)."""
        spec = _spec(["g1"], layout="bs", title="T",
                     filter="foreign, type(dropdown)",
                     filter_position="left")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        left_col = body[body.index('db-col-md-10'):]
        assert 'class="db-title"' in left_col
        doc = _served(tmp_path, spec)
        root = doc.roots[0]
        assert type(root).__name__ == "Column"
        assert type(root.children[0]).__name__ == "Div"
        assert type(root.children[-1]).__name__ == "Row"
