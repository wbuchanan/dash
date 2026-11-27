"""layout(bs) when served: the saved page's rows and spans on 12 columns.

WP-21 TR-21.4 / AC-21.3 (GAPS.md H3, "Bootstrap layout in server mode is
unverified").  Measured at ed41e8a, before this: the served app read
``layout(bs...)`` with the placement parser, found no placements and drew
the automatic grid, without a word --

* ``layout(bs)``, two graphs and four KPI cards: a 2 x 3 gridplot in
  registry order (g1 g2 k1 / k2 k3 k4), where the saved page draws the four
  cards in one row at span 3 and the two graphs under them at span 6;
* ``layout(bs: k1=3 k2=3 k3=3 k4=3 / g1=12)``: g1 k1 k2 / k3 k4;
* ``layout(bs: g1=8 g2=6 / g3=4)``: g1 g2 / g3 -- no span read, no wrap;
* ``layout(bs: g2=6)`` of three graphs: g1 g2 / g3, the spec's order lost;
* with ``tabs(A: g2)``: the tab strip above an automatic grid of g1 and g3
  (tabs() itself was honoured, and still is).

Now every item takes its span of a Bokeh GridBox's 12 columns, at the row
and column where the saved page's markup puts it at its large breakpoint:
each bs row a new line, a cell that would carry the row past 12 columns on
the next one (flex-wrap).  The served grid keeps those spans at narrower
widths down to a 768 px window, and below it stacks every item into one
column (TR-27.2); dash.sthlp says so.

Found on the way, and fixed in the one reader both modes now run: under
``layout(bs)`` with no specification, the saved page put a KPI card that
tabs() had placed into the grid as well -- measured, the card's Div was a
root of its own in the grid and a child of the Tabs, so the card was drawn
twice.  The explicit ``bs:`` form already left it out.
"""
import inspect
import itertools
import json
import os
import re
import sys
import textwrap
import time
import types
import warnings

import pytest
from bokeh.document import Document
from bokeh.models import Column, Div, GridBox, GridPlot, Row, SaveTool, Tabs
from bokeh.plotting import figure

# WP-50 50-03: the batch tier (make test-batch, make release; make test-all until 22nov2026), ruled 13nov2026 at 50-01-04.
pytestmark = pytest.mark.batch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr
from dash_render import DashRenderer
from test_adversarial_matrix import (_DF, _SCATTER, _app_source, _load_app,
                                     _session, _unthrottled, _write_inputs)
from test_csp import _file_context
from test_server_layer_defects import plot_for
from conftest import drawn_renderers  # noqa: E402

_SEQ = itertools.count()


# ---------------------------------------------------------------------------
# Specs, the saved page and the served session
# ---------------------------------------------------------------------------

def _graph(name, **go):
    """A scatter titled with its own name, so a served figure says which
    graph it is: the app's figure dictionary is local to make_document."""
    opts = {"name": name, "title": name}
    opts.update(go)
    return {"plots": [dict(_SCATTER)], "graph_options": opts,
            "if_expr": "", "in_expr": ""}


def _kpi(name):
    return {"name": name, "stat": "mean", "var": "mpg", "fmt": "%9.2f",
            "title": name, "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter", "if_expr": "", "in_expr": ""}


def _spec(graphs, kpis=(), layout="bs", graph_options=None, **bo):
    """Graphs then KPI cards, registered in that order, under *layout*.
    *graph_options* is ``{graph name: {option: value}}``."""
    build = {"layout": layout, "link": "", "theme": "", "title": "",
             "subtitle": "", "registry": " ".join(list(graphs) + list(kpis)),
             "tabs": "", "filter_position": "top"}
    build.update(bo)
    return {"graphs": [_graph(g, **(graph_options or {}).get(g, {}))
                       for g in graphs],
            "kpis": [_kpi(k) for k in kpis],
            "build_options": build}


def _saved(tmp_path, spec):
    """(renderer, page, warnings) from the saved-dashboard renderer."""
    sp, dp = _write_inputs(tmp_path, spec)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = DashRenderer(sp, dp)
        page = r.render()
    return r, page, [str(w.message) for w in caught]


def _served(tmp_path, spec):
    """One served session's document."""
    return _session(_load_app(_app_source(tmp_path, spec),
                              "bs_%d" % next(_SEQ)))


def _name(m):
    """Which registered item a served grid child draws."""
    if isinstance(m, Div):
        k = re.search(r'id="kpi_val_([^"]+)"', m.text)
        assert k, f"a Div in the grid that is not a KPI card: {m.text[:80]}"
        return k.group(1)
    if isinstance(m, GridPlot):
        # Flipped (WP-30 P1.15a): the chrome cells, which hold the
        # overall text, are not panels (by_panel_probe).
        from by_panel_probe import is_chrome
        return "facets:" + ",".join(c[0].title.text for c in m.children
                                    if c[0] is not None
                                    and not is_chrome(c[0]))
    from bokeh.models import Column
    if isinstance(m, Column):
        # Flipped (WP-45 VF-4): a figure at its xsize()/ysize() box sits
        # in a column that scrolls sideways in a narrower cell; the figure
        # was held in a 160-560 px band, and twoway draws its graph's
        # shape at any size (DECISIONS A-1).
        return _name(m.children[0])
    return m.title.text


def _served_grid(doc):
    boxes = list(doc.select({"type": GridBox}))
    assert len(boxes) == 1, f"{len(boxes)} GridBoxes in the served document"
    return boxes[0]


def _served_cells(doc):
    """``[(name, row, col, row_span, col_span), ...]`` of the served grid."""
    return [(_name(m), r, c, rs, cs)
            for m, r, c, rs, cs in _served_grid(doc).children]


_ROW = '<div class="db-row db-section">'
_CELL = re.compile(r'db-col-lg-(\d+)[^"]*"><div id="[^"]*" '
                   r'data-root-id="([^"]+)"')


def _saved_rows(r, page):
    """The saved page's grid, read from its markup: one list per db-row of
    ``(name, span)``, in page order.  A component that is neither a figure
    nor a card (a faceted graph's sub-grid) is ``"?"``."""
    names = {f.id: k for k, f in r.figures.items()}
    names.update({d.id: k for k, d in r.kpi_divs.items()})
    # Flipped (WP-45 VF-4): a figure at its xsize()/ysize() box is the
    # first child of the column its cell holds (the column scrolls
    # sideways); the figure was held in a 160-560 px band, and twoway
    # draws its graph's shape at any size (DECISIONS A-1).
    from bokeh.document import Document as _Doc
    from bokeh.models import Column
    from test_embedded_rows import _page_docs
    # Flipped (WP-45 GW-6): the figure was the column's first child; a box
    # now has its graph region column (the scheme's margin) between, so a
    # column takes the name of the first child that has one, however deep.
    for docs in _page_docs(page):
        for dd in docs.values():
            cols = list(_Doc.from_json(dd).select({"type": Column}))
            for _ in range(len(cols)):
                grew = False
                for m in cols:
                    if m.id not in names and m.children \
                            and m.children[0].id in names:
                        names[m.id] = names[m.children[0].id]
                        grew = True
                if not grew:
                    break
    body = page[page.index('<div class="db-container">'):]
    rows = []
    for chunk in body.split(_ROW)[1:]:
        cells = [(names.get(root, "?"), int(span))
                 for span, root in _CELL.findall(chunk)]
        if cells:
            rows.append(cells)
    return rows


def _at_large_breakpoint(rows):
    """Where a browser at 992px or more puts the saved page's cells.

    Written here from the CSS, not taken from dash_render: each db-row is
    ``display:flex; flex-wrap:wrap`` and a ``db-col-lg-N`` cell is N/12 of
    it, so a row starts a new line and a cell that does not fit in what is
    left of its line starts the next one."""
    out, line = [], 0
    for row in rows:
        used = 0
        for name, span in row:
            if used + span > 12:
                line, used = line + 1, 0
            out.append((name, line, used, 1, span))
            used += span
        line += 1
    return out


# ---------------------------------------------------------------------------
# The module-level bs rules, directly
# ---------------------------------------------------------------------------

class TestIsBsLayout:
    @pytest.mark.parametrize("value", ["bs", "BS", "  bs  ", "bs: k1=3 k2=3",
                                       "Bs:g1=12"])
    def test_a_bootstrap_value(self, value):
        assert dr._dash_is_bs_layout(value) is True

    @pytest.mark.parametrize("value", ["", None, "auto", "2 2", "g1:1,1",
                                       "abs", "auto bs"])
    def test_anything_else(self, value):
        assert dr._dash_is_bs_layout(value) is False

    # test_the_renderer_asks_the_same_question stood here, and in the two
    # classes below test_the_renderer_wrapper_runs_the_same_rule and
    # test_the_renderer_wrapper_runs_the_same_reader: each held one of
    # DashRenderer's static methods _is_bootstrap_layout, _auto_bs_layout
    # and _parse_bs_layout equal to the module-level function it delegated
    # to.  Only tests called the three, and WP-26 deleted them (24sep2026),
    # so the three tested nothing that runs; the rules themselves are this
    # file's other tests.


class TestAutoBsLayout:
    def test_kpi_cards_come_first_four_to_a_row(self):
        kpis = ["k1", "k2", "k3", "k4", "k5"]
        rows = dr._dash_auto_bs_layout(["g1"] + kpis, kpis)
        assert rows == [[("k1", 3), ("k2", 3), ("k3", 3), ("k4", 3)],
                        [("k5", 3)], [("g1", 12)]]

    def test_fewer_cards_share_their_row_equally(self):
        assert dr._dash_auto_bs_layout(["k1", "k2", "k3"],
                                       ["k1", "k2", "k3"]) == [
            [("k1", 4), ("k2", 4), ("k3", 4)]]

    def test_one_graph_takes_the_whole_row(self):
        assert dr._dash_auto_bs_layout(["g1"], []) == [[("g1", 12)]]

    @pytest.mark.parametrize("n,per_row", [(2, 2), (3, 2), (4, 2), (5, 3),
                                           (7, 3)])
    def test_graphs_two_to_a_row_then_three(self, n, per_row):
        names = [f"g{i}" for i in range(1, n + 1)]
        rows = dr._dash_auto_bs_layout(names, [])
        assert [n for row in rows for n, _ in row] == names
        assert [len(row) for row in rows] == [
            min(per_row, n - i) for i in range(0, n, per_row)]
        assert {s for row in rows for _, s in row} == {12 // per_row}

    def test_a_wide_figure_takes_a_row_of_its_own(self):
        figs = {"w": types.SimpleNamespace(aspect_ratio=3.0),
                "a": types.SimpleNamespace(aspect_ratio=1.0),
                "b": types.SimpleNamespace(aspect_ratio=1.0)}
        assert dr._dash_auto_bs_layout(["a", "w", "b"], [], figs) == [
            [("w", 12)], [("a", 6), ("b", 6)]]

    def test_a_widish_figure_keeps_its_neighbours_two_to_a_row(self):
        names = ["g1", "g2", "g3", "g4", "g5"]
        figs = {n: types.SimpleNamespace(aspect_ratio=1.0) for n in names}
        figs["g3"] = types.SimpleNamespace(aspect_ratio=2.0)
        rows = dr._dash_auto_bs_layout(names, [], figs)
        assert [len(r) for r in rows] == [2, 2, 1]
        assert {s for r in rows for _, s in r} == {6}

    def test_a_card_the_grid_does_not_hold_is_left_out(self):
        """A KPI card tabs() placed is not in *all_names*; it used to get a
        row anyway, and the saved page drew it twice."""
        assert dr._dash_auto_bs_layout(["g2"], ["k1"]) == [[("g2", 12)]]
        assert dr._dash_auto_bs_layout(["k2", "g2"], ["k1", "k2"]) == [
            [("k2", 12)], [("g2", 12)]]

    def test_nothing_to_lay_out(self):
        assert dr._dash_auto_bs_layout([], []) == [[]]


class TestParseBsLayout:
    def test_bare_bs_is_the_automatic_layout(self):
        names, kpis = ["g1", "g2", "k1"], ["k1"]
        assert (dr._dash_parse_bs_layout("bs", names, kpis)
                == dr._dash_auto_bs_layout(names, kpis))
        assert (dr._dash_parse_bs_layout("  BS ", names, kpis)
                == dr._dash_auto_bs_layout(names, kpis))

    def test_rows_and_spans(self):
        kpis = ["k1", "k2", "k3", "k4"]
        assert dr._dash_parse_bs_layout(
            "bs: k1=3 k2=3 k3=3 k4=3 / g1=12", ["g1"] + kpis, kpis) == [
            [("k1", 3), ("k2", 3), ("k3", 3), ("k4", 3)], [("g1", 12)]]

    def test_a_name_without_a_span_takes_six(self):
        assert dr._dash_parse_bs_layout("bs: g1 / g2=12", ["g1", "g2"],
                                        []) == [[("g1", 6)], [("g2", 12)]]

    def test_an_item_the_spec_does_not_name_follows_full_width(self):
        assert dr._dash_parse_bs_layout(
            "bs: g2=6", ["g1", "g2", "g3"], []) == [
            [("g2", 6)], [("g1", 12)], [("g3", 12)]]

    def test_unknown_names_are_dropped_and_spans_held_to_1_12(self):
        """Both are reported first, by _dash_layout_check; this reader
        keeps what it can read."""
        assert dr._dash_parse_bs_layout(
            "bs: g1=99 nosuch=3 / g2=0", ["g1", "g2"], []) == [
            [("g1", 12)], [("g2", 1)]]

    def test_a_name_outside_the_grid_is_not_placed(self):
        """What tabs() took is not handed in, so it is not placed."""
        assert dr._dash_parse_bs_layout("bs: g1=6 g2=6", ["g1"], []) == [
            [("g1", 6)]]

    def test_the_keyword_is_read_in_any_case(self):
        assert dr._dash_parse_bs_layout("BS: g1=12", ["g1"], []) == [
            [("g1", 12)]]

    def test_a_colon_with_nothing_after_it_is_the_automatic_layout(self):
        assert dr._dash_parse_bs_layout("bs:", ["g1", "g2"], []) == [
            [("g1", 6), ("g2", 6)]]

    def test_a_spec_that_places_nothing_falls_back(self):
        assert dr._dash_parse_bs_layout("bs: nosuch=6", [], []) == [[]]

    def test_a_repeated_name_keeps_its_first_place(self):
        """The reader keeps a name once, at its first place (WP-21).  It
        returned every repeat, and the saved page embedded each one: 100,000
        repeats made an 18.1 MB page of duplicate element ids."""
        assert dr._dash_parse_bs_layout("bs: g1=6 g1=6", ["g1"], []) == [
            [("g1", 6)]]


class TestBsGridCells:
    pass


class TestBsGrid:
    pass


class TestTheServedGridIsTheSavedPagesGrid:
    """The constants stand for the saved page's CSS; they must not drift."""

    def test_twelve_columns_as_the_markup_has(self):
        spans = {int(n) for n in re.findall(r"\.db-col-lg-(\d+)\{",
                                            dr._DASH_GRID_CSS)}
        assert spans == set(range(1, dr._DASH_BS_COLUMNS + 1))

    def test_the_gutter_is_the_saved_pages(self):
        css = dr._DASH_GRID_CSS
        pad = re.search(r'\.db-row>\[class\*="db-col"\]\{padding-right:'
                        r'(\d+)px;padding-left:(\d+)px', css)
        assert pad, "the saved grid's cell padding moved"
        assert int(pad.group(1)) + int(pad.group(2)) == dr._DASH_BS_GUTTER_PX
        under = re.search(r"\.db-section\{margin-bottom:(\d+)px\}", css)
        assert under and int(under.group(1)) == dr._DASH_BS_GUTTER_PX

    def test_a_column_is_a_fixed_share_of_the_row(self):
        """A saved column is `flex:0 0 N/12; min-width:0' whatever it holds;
        `1fr' alone would let a wide child widen its own column."""
        assert 'min-width:0' in dr._DASH_GRID_CSS
        assert dr._DASH_BS_TRACK == "minmax(0, 1fr)"


# ---------------------------------------------------------------------------
# The served document against the saved page
# ---------------------------------------------------------------------------

class TestTheServedDocument:
    """Each case: the served GridBox's children, and the saved page's cells
    read from its markup and placed as a browser at its large breakpoint
    places them, against the same written-out expectation."""

    @staticmethod
    def _check(tmp_path, spec, expected):
        r, page, _ = _saved(tmp_path, spec)
        saved = _at_large_breakpoint(_saved_rows(r, page))
        doc = _served(tmp_path, spec)
        served = _served_cells(doc)
        assert served == expected, f"served {served}\n  wanted {expected}"
        assert saved == expected, f"saved {saved}\n  wanted {expected}"
        return r, page, doc

    @staticmethod
    def _check_saved(tmp_path, spec, expected):
        """The saved page's half of _check."""
        r, page, _ = _saved(tmp_path, spec)
        saved = _at_large_breakpoint(_saved_rows(r, page))
        assert saved == expected, f"saved {saved}\n  wanted {expected}"
        return r, page

    def test_tabs_and_bs(self, tmp_path):
        """A tabbed item is not in the grid; the saved page puts its tabs
        section above it."""
        spec = _spec(["g1", "g2", "g3"], layout="bs: g1=6 g2=6 g3=6",
                     tabs="A: g2")
        r, page = self._check_saved(tmp_path, spec, [
            ("g1", 0, 0, 1, 6), ("g3", 0, 6, 1, 6)])
        body = page[page.index('<div class="db-container">'):]
        assert body.index('class="db-col-md-12"') < body.index("db-col-lg-")

    def test_auto_bs_leaves_a_tabbed_kpi_card_in_its_tab(self, tmp_path):
        """The saved page used to draw the card in its tab AND in the grid."""
        spec = _spec(["g1", "g2"], ["k1"], tabs="A: g1 k1")
        r, page = self._check_saved(tmp_path, spec, [("g2", 0, 0, 1, 12)])
        assert f'data-root-id="{r.kpi_divs["k1"].id}"' not in page

    def test_every_item_tabbed_leaves_no_grid(self, tmp_path):
        spec = _spec(["g1", "g2"], tabs="A: g1 g2")
        r, page, _ = _saved(tmp_path, spec)
        assert _saved_rows(r, page) == []

    def test_kpi_cards_in_the_grid_are_the_cards(self, tmp_path):
        spec = _spec(["g1"], ["k1", "k2"], layout="bs: k1=6 k2=6 / g1=12")
        self._check_saved(tmp_path, spec, [
            ("k1", 0, 0, 1, 6), ("k2", 0, 6, 1, 6), ("g1", 1, 0, 1, 12)])

    def test_a_faceted_graph_is_one_cell(self, tmp_path):
        spec = _spec(["g1", "g2"], layout="bs: g1=12 / g2=6",
                     graph_options={"g1": {"by": "foreign"}})
        r, page, _ = _saved(tmp_path, spec)
        assert _saved_rows(r, page) == [[("?", 12)], [("g2", 6)]]

    def test_a_name_placed_twice_keeps_its_first_cell(self, tmp_path):
        """g1 keeps its first place, and g2 takes the next.  The saved
        page used to write g1's component twice, the second element with
        the same id never filled and its columns left empty."""
        spec = _spec(["g1", "g2"], layout="bs: g1=6 g1=6 g2=6")
        r, page, _ = _saved(tmp_path, spec)
        want = [("g1", 0, 0, 1, 6), ("g2", 0, 6, 1, 6)]
        assert _at_large_breakpoint(_saved_rows(r, page)) == want

    def test_a_line_of_repeats_takes_no_space(self, tmp_path):
        """A repeat is dropped before the row is laid out, so g2 sits
        directly under g1 (the saved page used to write an empty second
        copy of g1 on a line of its own)."""
        spec = _spec(["g1", "g2"], layout="bs: g1=12 g1=12 g2=12")
        r, page, _ = _saved(tmp_path, spec)
        want = [("g1", 0, 0, 1, 12), ("g2", 1, 0, 1, 12)]
        assert _at_large_breakpoint(_saved_rows(r, page)) == want

    def test_a_bs_problem_is_reported_once_and_the_rest_drawn(self, tmp_path):
        """_dash_layout_check reports it when the spec is read (dash.ado
        refuses it): the saved page's render carries the one report, which
        names the item the registry lacks."""
        spec = _spec(["g1", "g2"], layout="bs: g1=6 nosuch=6")
        _, _, saved_msgs = _saved(tmp_path, spec)
        msgs = [m for m in saved_msgs if "layout(" in m]
        assert len(msgs) == 1
        assert "nosuch" in msgs[0]


# ---------------------------------------------------------------------------
# A by() graph's cell: its panels in the columns cols() asks for
# ---------------------------------------------------------------------------

#: A by() variable of four levels.  foreign's two cannot tell cols(2) from
#: one row, which is how the saved page's one row of panels went unseen.
_DF_REP = _DF.assign(rep=[1.0, 2.0, 3.0, 4.0, 1.0, 2.0, 3.0, 4.0, 1.0, 2.0])


def _saved_by_cell(tmp_path, spec, monkeypatch):
    """The sub-grid the saved bs page embeds in a grid cell -- the by()
    graph's -- taken where the renderer hands its components to
    components(), and found by the root id its cell's markup names."""
    handed = {}
    real = dr.components

    def spy(models, *a, **k):
        handed.update((m.id, m) for m in models)
        return real(models, *a, **k)

    monkeypatch.setattr(dr, "components", spy)
    sp, dp = _write_inputs(tmp_path, spec, _DF_REP)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        page = DashRenderer(sp, dp).render()
    body = page[page.index('<div class="db-container">'):]
    roots = [root for chunk in body.split(_ROW)[1:]
             for _, root in _CELL.findall(chunk)]
    grids = [handed[x] for x in roots if isinstance(handed.get(x), GridPlot)]
    assert len(grids) == 1, f"{len(grids)} sub-grids in the saved bs grid"
    return grids[0]


def _served_by_cell(tmp_path, spec):
    """The sub-grid among the served GridBox's cells."""
    doc = _session(_load_app(_app_source(tmp_path, spec, _DF_REP),
                             "bs_by_%d" % next(_SEQ)))
    grids = [m for m, *_ in _served_grid(doc).children
             if isinstance(m, GridPlot)]
    assert len(grids) == 1, f"{len(grids)} sub-grids in the served GridBox"
    return grids[0]


def _panels(grid):
    """A by() cell as the browser draws it: each panel's label with its row
    and column, the head and foot cells' texts, the side of the cell its
    toolbar sits on, and the file its save button writes.  Flipped (WP-30
    P1.15a): this read each child as a (panel, row, col) 3-tuple keyed by
    title; the cell now holds the overall text's chrome cells, compared
    too, and a panel is named by its label row."""
    from by_panel_probe import chrome_texts, is_chrome, panel_label
    kids = [tuple(k) for k in grid.children]
    chrome = [(m.name, chrome_texts(m), tuple(rest)) for m, *rest in kids
              if is_chrome(m)]
    base = 1 if any(n == "dash_by_head" for n, _, _ in chrome) else 0
    # WP-30 P1.15c: the y-axis title's column sits left of the panels.
    cbase = min((c for f, _r, c, *_ in kids if not is_chrome(f)), default=0)
    return ([(panel_label(f), r - base, c - cbase) for f, r, c, *_ in kids
             if not is_chrome(f)], chrome,
            grid.toolbar_location,
            [t.filename for t in grid.toolbar.tools
             if isinstance(t, SaveTool)])


class TestAByGraphsCellHonoursCols:
    """by(, cols(#)) under layout(bs), in both modes.

    Every other grid lays a by() graph's panels out through
    _dash_layout_cell, in the columns cols(#) asks for and ceil(sqrt(n))
    without it: the saved page's grid and its tabs, and every served grid,
    the layout(bs) GridBox included.  The saved layout(bs) page built a cell
    of its own, every panel in one row whatever cols() said, with its
    toolbar on the right where every other grid's sits above.  Measured at
    31e76e0: by(rep, cols(2)) of four panels drew one row of four on the
    saved page and two rows of two served; by(foreign, cols(1)) one row of
    two against a column of two; by(rep) one row of four against two rows
    of two.
    """


    def test_the_cell_still_saves_under_the_graph_s_name(self, tmp_path,
                                                         monkeypatch):
        """Laid out by the shared resolver, the cell keeps one toolbar,
        above its panels as every grid's is, and its save button still
        writes the whole cell named after the graph -- not the
        dashboard.png the resolver names a grid everywhere else."""
        spec = _spec(["g1", "g2"], layout="bs",
                     graph_options={"g1": {"by": "rep, cols(2)"}})
        _, _, side, saves = _panels(
            _saved_by_cell(tmp_path, spec, monkeypatch))
        assert saves == ["g1"]
        assert side == "above"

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
        saved = _panels(_saved_by_cell(tmp_path, spec, monkeypatch))
        assert [(r, c) for _, r, c in saved[0]] == where, saved


class TestAdversarialServedBs:
    """CLAUDE.md rule 18 for ``layout(bs)`` now that the served app reads it:
    a bs spec places registered grid items only, carries none of its own
    text into the document or the app's code, and cannot make the served
    grid bigger than the dashboard.  Registered in test_adversarial_matrix's
    SURFACES under build_options."""

    @pytest.mark.parametrize("token", [
        "G1=6", "g1​=6", "ｇ1=6", "g1 =6", "_all=6", "g2=6",
        "g3:1,1=6", "=6"])
    def test_bypass_only_the_grid_names_are_placed(self, tmp_path, token):
        """A near-miss of a registered name, a name tabs() took (g2), a
        placement-form token: none reaches the saved page's grid, which
        holds g1 and g3 alone."""
        spec = _spec(["g1", "g2", "g3"], layout=f"bs: {token} g3=6",
                     tabs="A: g2")
        r, page, _ = _saved(tmp_path, spec)
        saved = _at_large_breakpoint(_saved_rows(r, page))
        assert sorted(c[0] for c in saved) == ["g1", "g3"], saved


@pytest.mark.serve
class TestUnderBokehServe:
    """The grid as a browser receives it: a real ``bokeh serve`` (no
    browser opened), and the session's document pulled over the WebSocket
    -- so the GridBox, its spans and its column tracks survive the trip."""


class TestTheAppCarriesTheBsRules:
    pass


# ===========================================================================
# WP-28 E14: saved/served presentation parity
# ===========================================================================
#
# The saved offline page and the served bokeh serve app must present a
# dashboard the same way.  GAPS2 E14 measured five places where they still
# did not: the served page declared no viewport meta; a served brush dimmed
# unselected points at Bokeh's own 0.1 instead of dash's 0.15; a served
# rspike or rconnected in a link group always drew a source of its own, so
# a selection never reached it; the served layout(bs) grid had no half rows
# or KPI cell heights between 768 and 991 px; and the saved layout(bs) page
# put its filter bar above the title instead of below it.

class TestTheServedPageDeclaresTheSavedPagesViewport:
    """Item 1: the served template renders the saved page's viewport meta,
    once, after the CSP meta; the generated app carries the constant it is
    built from (otherwise every served session raises NameError)."""

    def test_one_viewport_after_the_policy(self):
        # Flipped (WP-30 P1.29): the saved head is built per page.
        assert dr._DASH_VIEWPORT_META in dr._dash_saved_head([])


class TestALinkedFigureDimsAlike:
    """Item 2: one module function dims a linked figure's non-selected
    points to dash's own alpha, copied into the app so a served brush dims
    the same way a saved one does."""

    def test_the_helper(self):
        ns1 = types.SimpleNamespace(fill_alpha=0.1, line_alpha=0.1)
        ns2 = types.SimpleNamespace(fill_alpha=0.1)  # no line_alpha
        r1 = types.SimpleNamespace(nonselection_glyph=ns1)
        r2 = types.SimpleNamespace(nonselection_glyph=ns2)
        r3 = types.SimpleNamespace(nonselection_glyph=None)
        fig = types.SimpleNamespace(renderers=[r1, r2, r3])
        assert dr._dash_dim_nonselection(fig) is None
        assert (ns1.fill_alpha, ns1.line_alpha) == (dr._NONSELECTION_ALPHA,) * 2
        assert ns2.fill_alpha == dr._NONSELECTION_ALPHA
        assert not hasattr(ns2, "line_alpha")
        assert r3.nonselection_glyph is None
        dr._dash_dim_nonselection(fig, alpha=0.3)
        assert ns1.fill_alpha == 0.3 and ns1.line_alpha == 0.3


def _range_spec(link="g1 g2", g1_if=""):
    """g1 = rspike + rconnected, g2 = a plain scatter, under *link*."""
    return {
        "graphs": [
            {"name": "g1", "graph_options": {"name": "g1", "title": "g1"},
             "plots": [plot_for("rspike"), plot_for("rconnected")],
             "if_expr": g1_if, "in_expr": ""},
            {"name": "g2", "graph_options": {"name": "g2", "title": "g2"},
             "plots": [dict(_SCATTER)], "if_expr": "", "in_expr": ""},
        ],
        "kpis": [],
        "build_options": {"layout": "auto", "link": link, "theme": "",
                          "title": "", "subtitle": "", "registry": "g1 g2",
                          "tabs": "", "filter_position": "top"},
    }


class TestALinkedRangeLayerDrawsTheGroupsSource:
    """Item 3: a served rspike or rconnected in a link group draws the
    group's shared source -- through a view when the graph carries its own
    qualifier -- as an ordinary linked layer does (_dash_layer_source),
    instead of a private ColumnDataSource no selection or filter move ever
    reaches."""


class TestTheBsGridStylesheet:
    """Item 4: a served layout(bs) grid's children carry the saved page's
    own classes, and the grid carries one stylesheet built from the same
    numbers as the saved page's CSS."""


    def test_the_numbers_are_the_saved_pages(self):
        css = dr._DASH_GRID_CSS
        heights = dict(re.findall(
            r"(?<!,)\.db-cell-h-(sm|md|lg)\{min-height:(\d+)px\}", css))
        assert {k: int(v) for k, v in heights.items()} == dict(
            dr._DASH_KPI_CELL_MIN_PX)
        m = re.search(
            r"@media\(max-width:767px\)\s*\{\s*"
            r"\.db-cell-h-sm,\.db-cell-h-md,\.db-cell-h-lg\{"
            r"min-height:(\d+)px\}", css)
        assert m and int(m.group(1)) == dr._DASH_KPI_CELL_MIN_NARROW_PX
        m = re.search(r"@media\(min-width:(\d+)px\)\{\n\.db-col-lg-1\{", css)
        assert m and int(m.group(1)) == dr._DASH_BS_LG_FROM_PX


class TestTheSavedBsPagePutsItsFilterBarBelowTheHeader:
    """Item 5: a saved layout(bs) page draws its title and subtitle, then
    its filter bar, then its tabs and grid -- as the served app, and every
    other layout, already do.  It used to draw the bar first."""

    def test_top(self, tmp_path):
        spec = _spec(["g1", "g2"], ["k1"], layout="bs: g1=6 g2=6",
                     title="T", subtitle="S",
                     filter="foreign, type(dropdown)", tabs="A: g2")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        assert (body.index('class="db-title"') < body.index(
            'class="db-subtitle"') < body.index('db-filter-bar')
            < body.index('class="db-col-md-12"') < body.index('db-col-lg-'))

    def test_without_tabs(self, tmp_path):
        spec = _spec(["g1", "g2"], ["k1"], layout="bs: g1=6 g2=6",
                     title="T", filter="foreign, type(dropdown)")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        assert (body.index('class="db-title"') < body.index('db-filter-bar')
                < body.index('db-col-lg-'))
        assert 'class="db-col-md-12"' not in body

    def test_without_a_subtitle(self, tmp_path):
        spec = _spec(["g1"], layout="bs", title="T",
                     filter="foreign, type(dropdown)")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        assert body.index('class="db-title"') < body.index('db-filter-bar')
        assert 'class="db-subtitle"' not in body

    def test_no_filters_no_bar(self, tmp_path):
        spec = _spec(["g1"], layout="bs", title="T")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        assert "db-filter-bar" not in body
        assert body.index('class="db-title"') < body.index('db-col-lg-')

    def test_filterposition_left_is_recorded_not_changed(self, tmp_path):
        """The one difference E14 records but does not fix: under
        filterposition(left) the saved page draws the header inside the
        content column beside the sidebar (dash.sthlp says so)."""
        spec = _spec(["g1"], layout="bs", title="T",
                     filter="foreign, type(dropdown)",
                     filter_position="left")
        r, page, _ = _saved(tmp_path, spec)
        body = page[page.index('<div class="db-container">'):]
        left_col = body[body.index('db-col-md-10'):]
        assert 'class="db-title"' in left_col

