"""A panel grid with shared outer titles (WP-54 TR-54.9a): one graph
whose panels each draw their own plots on the whole data, laid out and
sized as Stata's graph combine lays out a gladder's graphs, with one left
title, one bottom title and a note.

Stata's sizes: test/fixtures/cmd_layout_truth.json (gl_plain: nine
panels; gl_zneg: three; d_plain: a single graph).
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
import panel_grid_helpers as pg  # noqa: E402
import server_layer_defects_helpers as sld  # noqa: E402
from by_panel_probe import chrome_texts, panel_label, side_title  # noqa: E402
from server_layer_defects_helpers import _DF  # noqa: E402

_TITLES = {"l1title": "Density", "b1title": "Mileage (mpg)"}


def _pt(size):
    return float(str(size).replace("pt", ""))


@pytest.mark.parametrize("n,cols,want", [
    (9, None, (3, 3)),      # Stata's nine: three by three
    (3, None, (2, 2)),      # two columns, the third alone on row two
    (4, 1, (4, 1)),
    (5, 3, (2, 3)),
])
def test_the_panels_fill_the_rows_in_order(tmp_path, n, cols, want):
    """Every panel once, in the list's order along the rows, in the
    default ceil(sqrt(n)) columns or the cols() given, each with its
    subtitle and its own plots."""
    grid = dict(_TITLES, **({"cols": cols} if cols else {}))
    panels, _chrome = pg.cells(pg.built(
        tmp_path, pg.grid_spec(n, grid, command=(1,))))
    nc = want[1]
    assert [(r, c) for r, c, _f in panels] == [divmod(i, nc)
                                               for i in range(n)]
    assert [panel_label(f) for _r, _c, f in panels] == [
        "P%d" % i for i in range(n)]
    kinds = [sorted({type(r.glyph).__name__ for r in f.renderers})
             for _r, _c, f in panels]
    assert kinds == [["Line", "Scatter"] if i == 1 else ["Quad"]
                     for i in range(n)]


def test_each_panel_draws_the_whole_data_from_its_own_columns(tmp_path):
    r = pg.built(tmp_path, pg.grid_spec(
        3, _TITLES, build_options={"filter": "foreign"}))
    for i in range(3):
        data = r.sources["g1__by__%d" % i].data
        held = {v for v in pg.VARS if v in data}
        assert held == {pg.VARS[i]}
        assert "foreign" in data
        assert len(data[pg.VARS[i]]) == len(_DF)


@pytest.mark.parametrize("common", [(), ("y",), ("x",), ("x", "y")])
def test_ranges_are_each_panels_own_unless_common(tmp_path, common):
    grid = dict(_TITLES, **{d + "common": True for d in common})
    panels, _chrome = pg.cells(pg.built(tmp_path, pg.grid_spec(3, grid)))
    figs = [f for _r, _c, f in panels]
    for d in ("x", "y"):
        ranges = {id(getattr(f, d + "_range")) for f in figs}
        assert len(ranges) == (1 if d in common else len(figs)), d


@pytest.mark.parametrize("grid,head,foot", [
    (dict(_TITLES, note="Histograms by transformation"),
     None, ["Histograms by transformation"]),
    (dict(_TITLES, note=["Line one", "Line (two), \"quoted\""],
          title="A title"),
     ["A title"], ["Line one\nLine (two), \"quoted\""]),
    (dict(_TITLES), None, None),
])
def test_the_outer_titles_and_the_note_are_drawn_once(tmp_path, grid, head,
                                                      foot):
    """One left title, one bottom title, the note's lines and the title
    over the grid; by()'s own default note is never drawn, and no panel
    carries an outer text."""
    panels, chrome = pg.cells(pg.built(tmp_path, pg.grid_spec(9, grid)))
    assert side_title(chrome["dash_by_ytitle"]) == ("y", "Density")
    assert side_title(chrome["dash_by_xtitle"]) == ("x", "Mileage (mpg)")
    for name, want in (("dash_by_head", head), ("dash_by_foot", foot)):
        got = chrome_texts(chrome[name]) if name in chrome else None
        assert got == want, name
    outer = set(_TITLES.values()) | set(head or ()) | set(foot or ())
    for _r, _c, f in panels:
        own = {str(getattr(m, "text", "") or getattr(m, "axis_label", "")
                   or "")
               for m in f.above + f.below + f.left + f.right + f.center}
        assert not own & outer


@pytest.mark.parametrize("asked", [False, True])
def test_the_legend_is_off_unless_asked(tmp_path, asked):
    """No key by default; asked for, each panel draws its own and the
    grid none."""
    spec = pg.grid_spec(3, _TITLES, command=(0, 1, 2),
                        graph_options={"legend": "on"} if asked else None)
    panels, chrome = pg.cells(pg.built(tmp_path, spec))
    assert "dash_by_legend" not in chrome
    for _r, _c, f in panels:
        assert any(leg.visible for leg in f.legend) is asked


@pytest.mark.parametrize("case,n", [("gl_plain", 9), ("gl_zneg", 3)])
def test_the_text_is_sized_as_graph_combine_sizes_it(tmp_path, case, n):
    """Each text's size over a single graph's tick labels', against
    Stata's: the panels' tick labels and subtitles shrink with the panel
    count, the outer titles and the note do not (within 2%)."""
    single = pg.built(tmp_path, pg.sld.make_spec(
        pg.panel(0)["plots"], build_options={"scheme": "stcolor"}))
    base = _pt(single.figures["g1"].xaxis[0].major_label_text_font_size)
    panels, chrome = pg.cells(pg.built(tmp_path, pg.grid_spec(
        n, dict(_TITLES, note="Histograms by transformation"))))
    foot = chrome["dash_by_foot"]
    got = {
        "tick": {_pt(a.major_label_text_font_size)
                 for _r, _c, f in panels for a in f.xaxis + f.yaxis},
        "subtitle": {_pt(m.text_font_size) for _r, _c, f in panels
                     for m in f.above if getattr(m, "name", "")
                     == "dash_by_label"},
        "outer": {_pt(m.text_font_size) for k, s in (
            ("dash_by_ytitle", "left"), ("dash_by_xtitle", "below"))
            for m in getattr(chrome[k], s) if hasattr(m, "text_font_size")},
        "note": {_pt(m.text_font_size) for m in foot.references()
                 if getattr(m, "text", None)},
    }
    want = pg.text_sizes(case)
    unit = pg.text_sizes("d_plain")["tick"]
    for key, sizes in got.items():
        assert len(sizes) == 1, (key, sizes)
        assert sizes.pop() / base == pytest.approx(want[key] / unit,
                                                   rel=0.02), key


# ---- The ladder of powers: dash gladder, dash qladder (WP-54 54-11) ----
_FACT = pd.read_csv(os.path.join(_HERE, "fixtures", "data",
                                 "auto_factors.csv"))
_P = dr._DASH_RP + "_"


def _ladder(tmp_path, command, var, **kw):
    """The built panels of a ladder of *var* as _dash_cmd.ado stores it."""
    spec = sld.make_spec(
        cf.ladder_plots(command, var, _FACT[var], **kw),
        graph_options={"xtitle": '""', "ytitle": '""'},
        build_options={"scheme": "stcolor"})
    return pg.cells(pg.built(tmp_path, spec, _FACT[[var, "foreign"]]))


def _data(fig, glyph):
    return [r for r in fig.renderers
            if type(r.glyph).__name__ == glyph][0].data_source.data


@pytest.mark.parametrize("case,var,kind,bins", [
    ("gl_plain", "mpg", "density", 9),
    ("gl_bin", "mpg", "density", 5),
    ("gl_price", "price", "density", 9),
    ("gl_fraction", "mpg", "fraction", 9),
    ("gl_frequency", "mpg", "frequency", 9),
    ("gl_percent", "mpg", "percent", 9),
])
def test_gladders_bars_and_curves_are_statas(tmp_path, case, var, kind, bins):
    """Each transformation's panel: the bars' heights and places and the
    normal curve are the numbers Stata's gladder plotted
    (cmd_plotted_truth.json; a serset holds no empty bin)."""
    panels, _chrome = _ladder(tmp_path, "gladder", var, kind=kind, bins=bins)
    truth = cf.plotted(case)
    assert [panel_label(f) for _r, _c, f in panels] == [
        sub for _code, sub, _fn in cf.LADDER]
    for k, (_r, _c, fig) in enumerate(panels):
        bars, curve = truth[2 * k], truth[2 * k + 1]
        h, m = bars[list(bars)[0]], bars[list(bars)[2]]
        quad, line = _data(fig, "Quad"), _data(fig, "Line")
        top = np.asarray(quad["top"], dtype=float)
        mid = (np.asarray(quad["left"]) + np.asarray(quad["right"])) / 2
        assert len(top) == bins
        want = np.zeros(bins)
        for hv, mv in zip(h[np.isfinite(h)], m[np.isfinite(h)]):
            at = int(np.argmin(np.abs(mid - mv)))
            assert abs(mid[at] - mv) < 1e-5 * (mid[1] - mid[0]), (case, k)
            want[at] = hv
        assert np.allclose(top, want, rtol=1e-6, atol=1e-300), (case, k)
        y, x = curve[list(curve)[0]], curve[list(curve)[1]]
        assert np.allclose(line[_P + "gx"], x, rtol=1e-6), (case, k)
        # Stata hands the curve its area in %9.0g: under 1e-4 that is
        # three digits (6.27e-05 for 6.2688e-05), so its own curve stands
        # up to 0.02% off the bars' scale; dash draws the bars' scale.
        assert np.allclose(line[_P + "normal"], y, rtol=3e-4,
                           atol=1e-6 * float(np.max(y))), (case, k)


@pytest.mark.parametrize("case,var", [("ql_plain", "mpg"),
                                      ("ql_price", "price")])
def test_qladders_points_are_statas(tmp_path, case, var):
    """Each transformation's quantile-normal plot: the values are Stata's
    float for float, the normal quantiles its numbers."""
    panels, _chrome = _ladder(tmp_path, "qladder", var)
    truth = cf.plotted(case)
    assert len(panels) == 9
    for k, (_r, _c, fig) in enumerate(panels):
        pts = truth[2 * k]
        data = _data(fig, "Scatter")
        assert sorted({type(r.glyph).__name__ for r in fig.renderers}) == [
            "Line", "Scatter"]
        assert (np.sort(np.asarray(data[_P + "y"], dtype=float))
                == np.sort(pts[list(pts)[0]])).all(), (case, k)
        assert np.allclose(np.sort(np.asarray(data[_P + "x"], dtype=float)),
                           np.sort(pts[list(pts)[1]]), rtol=1e-6), (case, k)


def test_a_ladders_values_are_missing_where_it_has_none():
    """Out of a transformation's domain the value is missing, never
    infinite; an unknown transformation gives nothing."""
    v = [-2.0, 0.0, 4.0, None]
    got = {c: dr._dash_ladder_values(v, c) for c, _s, _f in cf.LADDER}
    assert np.isnan(got["sqrt"][0]) and got["sqrt"][2] == 2.0
    assert np.isnan(got["log"][:2]).all() and np.isnan(got["inverse"][1])
    assert got["icubic"][2] == float(np.float32(-1 / 64))
    assert all(np.isnan(a[3]) and np.isfinite(a[np.isfinite(a)]).all()
               for a in got.values())
    assert dr._dash_ladder_values(v, "nope") is None
    assert dr._dash_ladder_name("mpg", "log") == _P + "lad_log_mpg"


def test_a_ladder_is_parted_into_its_panels():
    """The stored layers become the grid: each panel's plots on its own
    column and drawn by its command, a histogram's start, the first
    panel's typed options on every panel but one that holds its own
    (with its own legend, drawn as by(, ilegends)), a panel's own graph options,
    the grid's titles, note and by() words; another graph is left as it
    is."""
    plots = cf.ladder_plots(
        "gladder", "mpg", _FACT["mpg"], codes=("cubic", "log"), grid={
            "pg_b1title": "Mileage (mpg)", "pg_l1title": "Density",
            "pg_note": "N1", "pg_note2": "N2", "pg_words": "cols(1)",
            "pg_raw_title": '"T", size(large)', "pg_ycommon": "1",
            "pg_xcommon": "0", "pg_altshrink": "1"})
    plots[0]["options"]["fcolor"] = "red"
    plots[2]["options"]["cm"]["g_ylabel2"] = "1 2, nogrid"
    spec = {"graphs": [{"plots": plots, "graph_options": {"name": "g"}},
                       {"plots": [{"type": "scatter", "yvar": "mpg",
                                   "xvar": "price", "options": {}}],
                        "graph_options": {"name": "h"}}]}
    plain = json.loads(json.dumps(spec["graphs"][1]))
    out = dr._dash_ladder_panels(spec)
    go = out["graphs"][0]["graph_options"]
    assert out["graphs"][1] == plain
    assert [p["subtitle"] for p in go["panels"]] == ["Cubic", "Log"]
    cubic, log = (p["plots"] for p in go["panels"])
    assert [p["type"] for p in log] == ["histogram", "c_histogram"]
    assert log[0]["var"] == log[1]["options"]["cm"]["var"] == \
        _P + "lad_log_mpg"
    assert cubic[0]["options"]["start"] == repr(float(np.float32(12 ** 3)))
    assert cubic[0]["options"]["fcolor"] == log[0]["options"]["fcolor"] \
        == "red"
    assert "fcolor" not in log[1]["options"]
    assert go["panels"][1]["graph_options"] == {"ylabel2": "1 2, nogrid"}
    grid = go["panel_grid"]
    assert (grid["l1title"], grid["b1title"], grid["note"]) == (
        "Density", "Mileage (mpg)", ["N1", "N2"])
    assert grid["raw"] == {"title": '"T", size(large)'}
    assert (grid["words"], grid["ycommon"], grid["xcommon"],
            grid["altshrink"]) == ("cols(1)", True, False, True)
    assert [r[:3] for r in grid["derive"]] == [
        [_P + "lad_cubic_mpg", "mpg", "cubic"],
        [_P + "lad_log_mpg", "mpg", "log"]]
    by = dr._dash_panel_grid_route(out)["graphs"][0]["graph_options"]["by"]
    assert 'title("T", size(large))' in by and "cols(1)" in by
    assert 'note(`"N1"\' `"N2"\')' in by and "yrescale" not in by
    # A panel that is a graph of its own (graph combine's: irf cgraph)
    # holds its own plot options and draws its own legend.
    plots = cf.ladder_plots("gladder", "mpg", _FACT["mpg"],
                            codes=("cubic", "log"),
                            grid={"pg_words": "iscale(*.75)"})
    plots[0]["options"]["fcolor"] = "red"
    for p in plots[2:]:
        p["options"]["cm"]["popts"] = 1
    plots[2]["options"]["cm"]["g_legend"] = "label(1 a)"
    own = dr._dash_ladder_panels(
        {"graphs": [{"plots": plots, "graph_options": {"name": "g"}}]})
    go = own["graphs"][0]["graph_options"]
    assert "fcolor" not in go["panels"][1]["plots"][0]["options"]
    assert go["panels"][1]["graph_options"]["legend"] == "label(1 a)"
    assert "ilegends" not in by
    by = dr._dash_panel_grid_route(own)["graphs"][0]["graph_options"]["by"]
    assert "ilegends" in by
    # iscale(*#) multiplies graph combine's size for two graphs (0.75),
    # not by()'s (irf cgraph).
    assert "iscale(0.5625)" in by and "*" not in by


def test_a_grids_title_row_is_graph_combines(tmp_path):
    """graph combine's title row is the text and its margins, with no
    panel margin under it: ``gladder mpg, title(Ladder)`` moves the
    panels 196.3 of 3240 down (cmd f1 t_gl, t_gl0, 10dec2026), as by()'s
    title does, where the grid's row gap of two panel margins stood
    under the head too; and the title stands 12 of 432 px higher than
    the head's line box put it (pairs gl-fraction, t-gl).  The head
    reaches down by by()'s 8 px and the gap's excess over by()'s, and is
    lifted 11.2 px (20 at the 1200 px page), both with the width scale."""
    r = pg.built(tmp_path, pg.grid_spec(9, {"title": "T"}))
    head = pg.cells(r)[1]["dash_by_head"]
    opts = dr._dash_by_grid_options(
        r.master_spec["graphs"][0]["graph_options"]["by"])
    unit = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
    reach = 8 + 2 * (dr._dash_by_combine_margin(opts) - 1.2) * unit
    assert reach > 8
    st = head.styles
    assert st["margin-bottom"] == "calc(-%.2fpx * var(--dash-by-k, 1))" % reach
    assert st["height"] == "calc(100%% + %.2fpx * var(--dash-by-k, 1))" % reach
    assert st["position"] == "relative"
    assert st["top"] == "calc(-11.20px * var(--dash-by-k, 1))"
    # by()'s own title stood 9 of 432 px under twoway's (pair
    # by-title-place, BUGS.md 10dec2026): its text is lifted too, by
    # 8.4 px with the width scale, the head reaching down by()'s 8 px.
    r = pg.built(tmp_path, sld.make_spec(
        [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
          "options": {}}], graph_options={"by": "foreign, title(T)"},
        build_options={"scheme": "stcolor"}))
    st = pg.cells(r)[1]["dash_by_head"].styles
    assert st["margin-bottom"] == "calc(-8px * var(--dash-by-k, 1))"
    assert (st["position"], st["top"]) == (
        "relative", "calc(-8.40px * var(--dash-by-k, 1))")


def test_a_grids_panel_margin_is_imargin_at_its_scale():
    """graph combine draws each graph inside imargin(), 3.5 units a side
    unless typed, at the grid's scale; by(, style(combine))'s panels keep
    the measured 1.76.  Measured 10dec2026 on ``gladder mpg`` (scale 2/3,
    5400 x 3240, a unit 32.4): the first plot region's left edge 682.93;
    imargin(zero) 607.33 (3.5 * 2/3 units less), imargin(large) 780.13
    (8 for 3.5), imargin(5 0 0 0) 715.33 and its top 179.72, zero's."""
    assert dr._dash_by_combine_margin({"grid": True, "iscale": "0.5"}) == 1.75
    assert dr._dash_by_combine_margin({"grid": True, "iscale": "*2"}) == 3.5
    assert dr._dash_by_combine_margin({"iscale": "0.5"}) == \
        dr._DASH_BY_COMBINE_PANEL_MARGIN_RS
    k = 2.0 / 3.0
    for typed, want in (("", [3.5] * 4), ("zero", [0.0] * 4),
                        ("large", [8.0] * 4), ("5 0 0 0", [5.0, 0, 0, 0]),
                        ("l=10", [10.0, 3.5, 3.5, 3.5])):
        got = dr._dash_by_combine_sides(
            {"grid": True, "iscale": repr(k), "imargin": typed})
        assert got == pytest.approx([v * k for v in want]), typed
        # Stata's left edge: 607.33 with no margin, a unit 32.4.
        assert 607.33 + got[0] * 32.4 == pytest.approx(
            {"": 682.93, "zero": 607.33, "large": 780.13,
             "5 0 0 0": 715.33, "l=10": 823.33}[typed], abs=0.1)
    assert dr._dash_by_combine_sides({"imargin": "zero"}) == \
        [dr._DASH_BY_COMBINE_PANEL_MARGIN_RS] * 4
    # graph combine keeps its outer texts where they are: the bottom
    # rows take back the top margin's change as well, and a side with a
    # text moves its panels by the gap's other half alone.
    words = '__dash_panel, iscale(0.666667) %s l1title("L") note("N") ' \
        '__dash_combine'
    unit = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
    back, base = dr._dash_by_grid_foot_gap(words % "")
    assert back == base == pytest.approx(
        2 * dr._DASH_BY_COMBINE_PANEL_MARGIN_RS * unit, rel=1e-5)
    typed = words % "imargin(1 8 2 5)"
    assert dr._dash_by_grid_foot_gap(typed) == pytest.approx(
        (base + (5 - 3.5) * k * unit, base), rel=1e-5)
    assert dr._dash_by_grid_foot_gap(typed, "foot") == pytest.approx(
        (base + (5 + 2 - 7) * k * unit, base), rel=1e-5)
    assert dr._dash_by_grid_edge_moves(words % "") == pytest.approx(
        [0, 0, 0, 0], abs=1e-5)
    assert dr._dash_by_grid_edge_moves(typed) == pytest.approx(
        [-(8 - 3.5) * k, -(1 - 3.5) * k, 0, (5 - 3.5) * k], abs=1e-5)
    # A row takes back no more than its own height: what a bottom row
    # cannot take back (imargin(large): the panels ended 31 of 432 px
    # high, pair gl-imargin-large, BUGS.md 10dec2026) is given to the
    # panels by a taller grid, and the note keeps its place.
    both = '__dash_panel, iscale(0.666667) %s b1title("X") note("N") ' \
        '__dash_combine'
    assert dr._dash_by_grid_foot_lost(both % "") == (0.0, 0.0)
    assert dr._dash_by_grid_foot_lost(words % "imargin(large)")[0] == 0.0
    lost = dr._dash_by_grid_foot_lost(both % "imargin(large)")
    large = both % "imargin(large)"
    assert lost == pytest.approx((
        dr._dash_by_grid_foot_gap(large)[0] - dr._DASH_BY_GRID_ROW_PX[0],
        dr._dash_by_grid_foot_gap(large, "foot")[0]
        - dr._DASH_BY_GRID_ROW_PX[1]))
    assert min(lost) > 0


def test_a_grids_plot_region_is_a_band_round_the_panels(tmp_path):
    """graph combine paints plotregion(color()) between the outer titles
    and the panels, each panel staying its own white graph, and
    plotregion(margin()) is the band's width (pairs gl-plotregion and
    gb-*: the band's box 31-711 by 9-384 px of 720 by 432 in Stata,
    46-689 by 13-379 here; BUGS.md 10dec2026).  dash painted the whole
    graph and every panel's border."""
    r = pg.built(tmp_path, pg.grid_spec(9, {
        "words": "plotregion(margin(2 6 4 8) color(yellow))",
        "b1title": "X", "l1title": "Y", "note": ["N"]}))
    panels, chrome = pg.cells(r)
    plain = pg.cells(pg.built(tmp_path, pg.grid_spec(9, {})))[0]
    assert {f.border_fill_color for _r, _c, f in panels} == \
        {f.border_fill_color for _r, _c, f in plain}
    root = r._last_layout_root
    (sheet,) = [ss for g in root.references()
                for ss in (getattr(g, "stylesheets", None) or [])
                if "dash_by_band" in (getattr(ss, "tags", None) or [])]
    unit = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
    assert "border-color:#ffff00" in sheet.css
    # top right bottom left of margin(2 6 4 8) = left right bottom top
    assert "border-width:" + " ".join(
        "calc(%.2fpx * var(--dash-by-k, 1))" % (v * unit)
        for v in (8, 6, 4, 2)) in sheet.css
    rows = sorted({rw for rw, _c, _f in panels})
    assert "grid-row:%d / %d;" % (rows[0] + 1, rows[-1] + 2) in sheet.css
    # the outer titles keep their places: each moves back by the margin
    st = chrome["dash_by_xtitle"].styles
    plain_st = pg.cells(pg.built(tmp_path, pg.grid_spec(9, {
        "b1title": "X", "l1title": "Y", "note": ["N"]})))[1][
            "dash_by_xtitle"].styles
    px = lambda t: float(t.split("calc(")[1].split("px")[0])  # noqa: E731
    assert px(st["top"]) - px(plain_st["top"]) == pytest.approx(
        4 * unit, abs=0.01)


@pytest.mark.parametrize("n,words,want", [
    (9, "", 35.78), (9, "cols(1)", 11.98), (9, "cols(2)", 21.43),
    (9, "cols(4)", 35.78), (9, "cols(5)", 38.98), (9, "cols(9)", 21.60),
    (9, "rows(2)", 38.98), (3, "", 53.66), (3, "cols(1)", 35.78),
    (3, "cols(3)", 64.80),
])
def test_altshrink_sizes_by_a_panels_room(n, words, want):
    """graph combine's altshrink draws each graph's text, markers and
    lines by the smaller side of its cell over the graph's, whatever
    iscale() says: measured 10dec2026 on gladder (5400 x 3240, a
    subtitle 123.69 at scale 1, left and bottom titles and one note
    line), the subtitle's size in each shape, here within 2%."""
    got = dr._dash_panel_grid_altshrink(
        n, words, {"l1title": "L", "b1title": "B", "note": ["N"]}, 0.6)
    assert got * 123.69 == pytest.approx(want, rel=0.02)


def test_altshrink_replaces_the_grids_scale(tmp_path):
    spec = pg.grid_spec(9, {"altshrink": True, "words": "iscale(1)",
                            "l1title": "L", "b1title": "B", "note": "N"})
    by = dr._dash_panel_grid_route(spec)["graphs"][0]["graph_options"]["by"]
    assert "iscale(1)" not in by
    assert "iscale(%.6g)" % dr._dash_panel_grid_altshrink(
        9, "", {"l1title": "L", "b1title": "B", "note": ["N"]},
        dr._dash_short_side_share({}, dr.SchemeParser.fallback())) in by


def test_a_grid_keeps_its_columns_however_narrow(tmp_path):
    """Stata's graph combine keeps its columns at any size; a ladder of
    three columns stood as one column of nine panels where its graph was
    under three stacking widths (the gallery's half-page cell, 10dec2026).
    The grid's sheet holds no stacking query (a by() graph's does:
    test_responsive_layout.py)."""
    from bokeh.models import GridPlot
    r = pg.built(tmp_path, pg.grid_spec(9))
    grids = [g for g in r._last_layout_root.references()
             if isinstance(g, GridPlot) and len(g.children) >= 9]
    assert len(grids) == 1
    css = " ".join(getattr(s, "css", s) for s in grids[0].stylesheets)
    assert "flex-direction: column" not in css


def test_a_grid_of_shaped_graphs_has_no_shape_of_its_own():
    """BUGS.md "biplot, separate: the two panels are drawn a third of
    Stata's size" (12dec2026): where every panel is a graph with its own
    aspectratio(), the grid keeps none (each frame was shaped twice: in
    the whole graph's box and in its cell); a grid whose panels hold
    none, and a by() graph, keep the graph's."""
    def go_of(panel_ar, isby=False):
        spec = pg.grid_spec(2, {"by": True} if isby else {})
        go = spec["graphs"][0]["graph_options"]
        go["aspectratio"] = "1"
        for pan, ar in zip(go["panels"], panel_ar):
            if ar:
                pan.setdefault("graph_options", {})["aspectratio"] = ar
        return dr._dash_panel_grid_route(spec)["graphs"][0]["graph_options"]
    assert "aspectratio" not in go_of(("1", "1"))
    assert go_of(("1", ""))["aspectratio"] == "1"
    assert go_of(("", ""))["aspectratio"] == "1"
    assert go_of(("1", "1"), isby=True)["aspectratio"] == "1"


def _scatter_grid(grid, go):
    """Two panels, each a scatter that is a graph of its own with the
    options *go* (graph combine's graphs)."""
    spec = pg.grid_spec(2, grid)
    for pan in spec["graphs"][0]["graph_options"]["panels"]:
        pan["plots"] = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                         "options": {}}]
        pan["graph_options"] = dict(go)
    return spec


def test_a_combined_graph_keeps_its_own_scale_range(tmp_path):
    """BUGS.md "A graph combine's graph loses its xscale(range())"
    (12dec2026, pair caprojection-plain): each graph of a graph combine
    draws its own range(); a by() panel on its own scale drops it, as
    twoway does (WP-29 P0.2)."""
    assert dr._dash_panel_own_range({"by": "foreign, xrescale"}) is False
    assert dr._dash_panel_own_range({}) is False
    spec = _scatter_grid({}, {"xscale": "range(0 9000)"})
    panels, _chrome = pg.cells(pg.built(tmp_path, spec))
    for _r, _c, f in panels:
        assert f.x_range.start <= 0 and f.x_range.end >= 9000


def test_common_scales_keep_each_graphs_axes(tmp_path):
    """BUGS.md "graph combine, xcommon ycommon: the graphs are drawn
    with no axes" (12dec2026, pairs mcaplot-plain, caprojection-plain):
    the graphs share a scale and each keeps its ticks and labels."""
    from bokeh.models import LinearAxis
    spec = _scatter_grid({"xcommon": True, "ycommon": True}, {})
    by = dr._dash_panel_grid_route(
        _scatter_grid({"xcommon": True, "ycommon": True}, {})
    )["graphs"][0]["graph_options"]["by"]
    assert " ixaxes " in by + " " and " iyaxes " in by + " "
    panels, _chrome = pg.cells(pg.built(tmp_path, spec))
    panels = [f for _r, _c, f in panels]
    assert len(panels) == 2
    for f in panels:
        for side in (f.left, f.below):
            ax = [a for a in side if isinstance(a, LinearAxis)]
            assert ax and ax[0].visible \
                and ax[0].major_label_text_font_size != "0px", side
    assert panels[0].y_range.start == panels[1].y_range.start


def test_a_by_grids_panels_are_shaped_once(tmp_path):
    """BUGS.md "mdsshepard, separate: the panels are tall and narrow"
    (12dec2026): the panels of a by() graph Stata drew are shaped by the
    array's fit alone; a graph combine's graphs shape their own."""
    assert dr._dash_panel_by_shaped({"by": dr._DASH_PANEL_VAR + ", compact"})
    assert not dr._dash_panel_by_shaped(
        {"by": dr._DASH_PANEL_VAR + ", " + dr._DASH_BY_COMBINE_WORD})
    assert not dr._dash_panel_by_shaped({"by": "foreign"})
    for by, want in ((True, 0), (False, 2)):
        spec = _scatter_grid({"by": by}, {"aspectratio": "1"})
        spec["graphs"][0]["graph_options"]["aspectratio"] = "1"
        panels, _chrome = pg.cells(pg.built(tmp_path, spec))
        own = [f for _r, _c, f in panels
               if any(c.code == dr._DASH_GRAPH_MARGIN_JS
                      and (c.args.get("item") or {}).get("slack")
                      for c in f.js_property_callbacks.get(
                          "change:outer_width", []))]
        assert len(own) == want, by
