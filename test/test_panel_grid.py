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
    panel's typed options on every panel, a panel's own graph options,
    the grid's titles, note and by() words; another graph is left as it
    is."""
    plots = cf.ladder_plots(
        "gladder", "mpg", _FACT["mpg"], codes=("cubic", "log"), grid={
            "pg_b1title": "Mileage (mpg)", "pg_l1title": "Density",
            "pg_note": "N1", "pg_note2": "N2", "pg_words": "cols(1)",
            "pg_raw_title": '"T", size(large)', "pg_ycommon": "1",
            "pg_xcommon": "0"})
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
    assert (grid["words"], grid["ycommon"], grid["xcommon"]) == (
        "cols(1)", True, False)
    assert [r[:3] for r in grid["derive"]] == [
        [_P + "lad_cubic_mpg", "mpg", "cubic"],
        [_P + "lad_log_mpg", "mpg", "log"]]
    by = dr._dash_panel_grid_route(out)["graphs"][0]["graph_options"]["by"]
    assert 'title("T", size(large))' in by and "cols(1)" in by
    assert 'note(`"N1"\' `"N2"\')' in by and "yrescale" not in by


def test_a_grids_panel_margin_is_the_graphs_own_at_its_scale():
    """graph combine's graphs keep their own region margin, 3.5 units at
    the grid's scale; by(, style(combine))'s panels the measured 1.76."""
    assert dr._dash_by_combine_margin({"grid": True, "iscale": "0.5"}) == 1.75
    assert dr._dash_by_combine_margin({"grid": True, "iscale": "*2"}) == 3.5
    assert dr._dash_by_combine_margin({"iscale": "0.5"}) == \
        dr._DASH_BY_COMBINE_PANEL_MARGIN_RS
