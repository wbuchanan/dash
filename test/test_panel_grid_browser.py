"""A panel grid on the page, read in headless Chrome (WP-54 TR-54.9a):
the drawn panels form the grid, the outer titles and the note sit where
Stata's graph combine puts a gladder's (test/fixtures/
cmd_layout_truth.json gl_plain, gl_zneg), and a filter move counts every
panel again.  Without Chrome these tests skip.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import responsive_probe  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
import panel_grid_helpers as pg  # noqa: E402
from range_probe import RangeProbe  # noqa: E402
from server_layer_defects_helpers import _DF, standalone  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release

_P = dr._DASH_RP + "_"

#: The drawn boxes [left, top, width, height]: each panel in grid order,
#: the grid's other cells by name, and the graph (the grid's own box).
_BOXES = r"""
(() => { const out = {panels: [], cells: {}, graph: null};
 const roots = Bokeh.index.roots ? Bokeh.index.roots : Object.values(Bokeh.index);
 const box = (v) => { const r = v.el.getBoundingClientRect();
   return [r.left, r.top, r.width, r.height]; };
 const walk = (v, grid) => { const m = v.model;
   if (m.x_range !== undefined) { const n = String(m.name || '');
     if (n.startsWith('dash_by_')) out.cells[n] = box(v);
     else { out.panels.push(box(v)); out.graph = grid; }
     return; }
   const g = m.type === 'GridPlot' ? box(v) : grid;
   for (const k of (v.child_views || [])) walk(k, g); };
 for (const r of roots) walk(r, null);
 return JSON.stringify(out); })()
"""

#: Each panel's layers: [glyph, the bars' heights or the command's
#: quantiles].
_LAYERS = r"""
(() => { const all = [...Bokeh.documents[0]._all_models.values()];
 const fs = all.filter(m => (m.type === 'Plot' || m.type === 'Figure')
   && !String(m.name || '').startsWith('dash_by_'));
 return JSON.stringify(fs.map(f => f.renderers.map(r => {
   const d = r.data_source.data, c = d['%(P)sq'] !== undefined ? d['%(P)sq'] : d.top;
   return [r.glyph.type, c === undefined ? null : Array.from(c)]; }))); })()
""" % {"P": _P}

#: How far a place may lie from Stata's, as a share of the graph's width
#: or height: the 2% of D89.  Measured: every place across within 1.6%
#: of the width, the rows' middles within 0.9% of the height, the bottom
#: title and the note within 0.3%.
_TOLERANCE = 0.02


@pytest.mark.parametrize("case,n", [("gl_plain", 9), ("gl_zneg", 3)])
def test_the_drawn_grid_is_statas(tmp_path, case, n):
    """The panels' boxes are equal, aligned along rows and columns; the
    left title is left of every panel, the bottom title under them and
    the note under it; and each place agrees with Stata's picture."""
    _figs, html, _said = standalone(tmp_path, pg.grid_spec(n, {
        "l1title": "Density", "b1title": "Mileage (mpg)",
        "note": "Histograms by transformation"}))
    page = tmp_path / "grid.html"
    page.write_text(html, encoding="utf-8")
    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        got = json.loads(p._eval(_BOXES))
        errors = p.js_errors()
    assert not errors, errors
    panels, cells = got["panels"], got["cells"]
    gx, gy, gw, gh = got["graph"]
    assert len(panels) == n
    nc = 3 if n == 9 else 2
    for i, (x, y, w, h) in enumerate(panels):
        assert (w, h) == pytest.approx(panels[0][2:], abs=1.5), i
        assert x == pytest.approx(panels[i % nc][0], abs=1.5), i
        assert y == pytest.approx(panels[i - i % nc][1], abs=1.5), i
    l1, b1, note = (cells[k] for k in ("dash_by_ytitle", "dash_by_xtitle",
                                       "dash_by_foot"))
    foot = max(y + h for _x, y, _w, h in panels)
    assert l1[0] + l1[2] <= min(x for x, *_ in panels)
    assert foot <= b1[1] and b1[1] + b1[3] <= note[1]
    want = pg.stata_picture(case)
    mine = {
        "panels": [((x + w / 2 - gx) / gw, (y + h / 2 - gy) / gh)
                   for x, y, w, h in panels],
        "l1": (l1[0] + l1[2] / 2 - gx) / gw,
        "b1": ((b1[0] + b1[2] / 2 - gx) / gw, (b1[1] + b1[3] / 2 - gy) / gh),
        "note": (note[1] + note[3] / 2 - gy) / gh}
    for i, (a, b) in enumerate(zip(mine["panels"], want["panels"])):
        assert a == pytest.approx(b[:2], abs=_TOLERANCE), i
    assert mine["l1"] == pytest.approx(want["l1"], abs=_TOLERANCE)
    assert mine["b1"] == pytest.approx(want["b1"], abs=_TOLERANCE)
    assert mine["note"] == pytest.approx(want["note"], abs=_TOLERANCE)


def test_a_filter_move_counts_every_panel_again(tmp_path):
    """Two panels of bars and one command form: after a move each panel's
    bars count the kept rows and both the command's layers hold its
    columns over them."""
    spec = pg.grid_spec(3, {"l1title": "Density"}, command=(1,),
                        build_options={"filter": "foreign"})
    for pan in spec["graphs"][0]["graph_options"]["panels"][::2]:
        pan["plots"][0]["options"]["frequency"] = "frequency"
    _figs, html, _said = standalone(tmp_path, spec)
    page = tmp_path / "move.html"
    page.write_text(html, encoding="utf-8")
    with RangeProbe(str(page)) as p:
        p.wait_settled(3)
        before = json.loads(p._eval(_LAYERS))
        p._eval(cf.MOVE_FILTER)
        p.wait_settled(3)
        after = json.loads(p._eval(_LAYERS))
        errors = p.js_errors()
    assert not errors, errors
    kept = _DF[_DF["foreign"] == 1]
    assert 0 < len(kept) < len(_DF)
    for got, frame in ((before, _DF), (after, kept)):
        assert len(got) == 3
        q = dr._dash_cmd_data(
            "c_quantile", {pg.VARS[1]: frame[pg.VARS[1]],
                           dr._ROW_ID_COLUMN: range(len(frame))},
            {"var": pg.VARS[1], "rows": None})[_P + "q"]
        for i, layers in enumerate(got):
            if i == 1:
                assert [k for k, _v in layers] == ["Scatter", "Line"]
                assert all(v == q for _k, v in layers)
            else:
                bars = [v for k, v in layers if k == "Quad" and v]
                assert bars and all(sum(v) == len(frame) for v in bars), i
