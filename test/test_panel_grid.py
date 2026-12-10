"""A panel grid with shared outer titles (WP-54 TR-54.9a): one graph
whose panels each draw their own plots on the whole data, laid out and
sized as Stata's graph combine lays out a gladder's graphs, with one left
title, one bottom title and a note.

Stata's sizes: test/fixtures/cmd_layout_truth.json (gl_plain: nine
panels; gl_zneg: three; d_plain: a single graph).
"""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import panel_grid_helpers as pg  # noqa: E402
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
