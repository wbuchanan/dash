"""by()'s layout drawn as twoway lays it out (WP-41 section 41-05).

The truth is test/fixtures/by_layout_truth.json
(scripts/extract_by_layout_truth.do): per probe Y01-Y21, twoway's rc,
first error line, SVG canvas, rects and texts.  Measured:

- BY-4: ``by(foreign, total style(default) compact)`` and ``total
  compact style(default)`` export the same rects as ``by(foreign,
  total)`` (style() wins over compact); compact draws each plot region
  and each label box with the foreground line (#000000).
"""

import copy
import json
import os
import sys

import pytest

# WP-50 50-03: the batch tier (make test-batch, make release; make test-all until 22nov2026), ruled 13nov2026 at 50-01-04.
pytestmark = pytest.mark.batch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import by_axes_keys_helpers as tk  # noqa: E402
import by_remainder_helpers as tr  # noqa: E402
from common_helpers import json_once  # noqa: E402,F401
from common_helpers import keyed  # noqa: E402,F401

_FIXTURE = os.path.join(_HERE, "fixtures", "by_layout_truth.json")
_MODES = ("saved", "served")


_truth = json_once(_FIXTURE)


_probe = keyed(_truth, "probes")


def _built(mode, go, plots=None, scheme="stcolor"):
    """``(grid, roots, notes)`` of one by() graph."""
    spec = tk._spec([tk._graph("g", plots or tk._ONE, go)], scheme=scheme)
    roots, notes, _o = tk._build(mode, spec, data=tr._data())
    grids = list(tk._grids(roots).values())
    return (grids[0] if grids else None), roots, notes


def _label_boxes(roots):
    from bokeh.models import ColorBar
    return [m for r in roots for m in r.references()
            if isinstance(m, ColorBar) and m.name == "dash_by_label_box"]


def _geometry(grid):
    """What compact changes: the grid's spacing and each panel's drawn
    axes and borders."""
    return (tuple(grid.spacing),
            [(tk._axis_drawn(p, "x"), tk._axis_drawn(p, "y"),
              p.min_border_left, p.min_border_right, p.min_border_top,
              p.min_border_bottom) for p in tk._panels(grid)])


class TestTheFixture:

    def test_style_wins_in_twoway(self):
        p = _truth()["probes"]
        assert p["Y02"]["rects"] == p["Y01"]["rects"]
        assert p["Y03"]["rects"] == p["Y01"]["rects"]


class TestTheCompactWord:
    @pytest.mark.parametrize("tok,want", [
        ("compact", True), ("com", True), ("compa", True), ("co", False),
        ("compacts", False), ("Compact", False), ("", False)])
    def test_spellings(self, tok, want):
        """The grammar's minimum is com (_DASH_BY_GRAMMAR)."""
        assert dr._dash_by_is_compact(tok) is want

    @pytest.mark.parametrize("subs,want", [
        ("total style(default) compact", "total style(default)"),
        ("total comp style(default)", "total style(default)"),
        ("compact style(econ)", None),
        ("total compact", "total compact"),
        ("style(compact) compact", "compact compact")])
    def test_routed(self, subs, want):
        spec = tk._spec([tk._graph("g", tk._ONE, {"by": "foreign, " + subs})])
        go = dr._dash_bystyle_route(spec)["graphs"][0]["graph_options"]
        rest = go["by"].partition(",")[2].strip()
        if want is None:
            assert "compact" not in rest and "plotregion" in go
        else:
            assert rest == want


@pytest.mark.parametrize("mode", _MODES)
class TestCompact:
    @pytest.mark.parametrize("pid", ["Y02", "Y03"])
    def test_style_wins(self, mode, pid):
        """compact beside style(default) is drawn as style(default)."""
        base, _r, _n = _built(mode, {"by": "foreign, total"})
        subs = {"Y02": "total style(default) compact",
                "Y03": "total compact style(default)"}[pid]
        got, _r, _n = _built(mode, {"by": "foreign, " + subs})
        assert _geometry(got) == _geometry(base)

    def test_compact_outlines(self, mode):
        """Y04 (s2color): every plot region and label box outline is the
        foreground line (#000000); the plot region keeps its width."""
        fg = dr.SchemeParser("s2color").style_bundle(
            "line", "foreground")["line"]
        assert fg == "#000000" and {
            r["stroke"] for r in _probe("Y04")["rects"]
            if r["fill"] == "none" and r["sw"] == 4.9 and r["x"] > 300} == {fg}
        grid, roots, _n = _built(mode, {"by": "foreign, compact"},
                                 scheme="s2color")
        plain, _r, _n = _built(mode, {"by": "foreign"}, scheme="s2color")
        panels = tk._panels(grid)
        assert {str(p.outline_line_color).lower() for p in panels} == {fg}
        assert [p.outline_line_width for p in panels] == [
            p.outline_line_width for p in tk._panels(plain)]
        assert {str(b.bar_line_color).lower()
                for b in _label_boxes(roots)} == {fg}
        # BUGS.md 13dec2026: a scheme() typed on the graph fills the cell
        # of by()'s note too (it was the build's scheme's white strip).
        _g, own, _n = _built(mode, {"by": "foreign", "scheme": "s2color"})
        foot = [m for r in own for m in r.references()
                if getattr(m, "name", None) == "dash_by_foot"]
        assert foot and {str(c.border_fill_color).lower() for c in foot} \
            == {str(dr.SchemeParser("s2color").background_color).lower()}

    def test_bystyle_compact_fixture(self, mode):
        """by_remainder_truth.json bystyle_compact: style(compact) draws
        the black plot region and label box outlines."""
        probe = tr._probe("bystyle_compact")
        assert {r["stroke"] for r in probe["rects"]
                if r["fill"] == "none" and r["x"] > 200} == {"#000000"}
        grid, roots, _n = _built(mode, {"by": "rep78, style(compact)"},
                                 plots=tk._TWO, scheme="s2color")
        assert {str(p.outline_line_color).lower()
                for p in tk._panels(grid)} == {"#000000"}
        assert {str(b.bar_line_color).lower()
                for b in _label_boxes(roots)} == {"#000000"}


# ---------------------------------------------------------------------------
# Headless Chrome: each figure's box, frame and label-box strip (page px)
# and the by() grid's box, at load (both modes' pages, as
# test_by_axes_keys_browser.py draws them).
# ---------------------------------------------------------------------------
_LAYOUT_JS = r"""
<script>
function rect(el){const r=el.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}
function state() {
  const figs = [];
  let grid = null;
  const visit = (v, gb) => {
    if (!v) return;
    if (v.model && v.model.type === 'GridBox') gb = v;
    if (v.frame && v.renderer_views && v.canvas_view) {
      const cr = v.canvas_view.el.getBoundingClientRect();
      const f = v.frame.bbox;
      const strips = [], titles = [];
      for (const [m, rv] of v.renderer_views) {
        if (!m.visible) continue;
        if (m.type === 'ColorBar' && m.name === 'dash_by_label_box' && rv.bbox) {
          const b = rv.bbox;
          strips.push({orient: m.orientation,
                       box: [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1, cr.top + b.y1]});
        }
        if (m.type === 'Title' && m.text) {
          rv.compute_geometry();
          const r = rv._rect; if (!r) continue;
          const a = r.angle || 0, ca = Math.cos(a), sa = Math.sin(a);
          const xs = [], ys = [];
          for (const lx of [-r.anchor.x * r.width, (1 - r.anchor.x) * r.width])
            for (const ly of [-r.anchor.y * r.height, (1 - r.anchor.y) * r.height]) {
              xs.push(r.sx + lx * ca - ly * sa + cr.left);
              ys.push(r.sy + lx * sa + ly * ca + cr.top);
            }
          titles.push({text: m.text, box: [Math.min(...xs), Math.min(...ys),
                                           Math.max(...xs), Math.max(...ys)]});
        }
      }
      const axes = [];
      for (const [m, rv] of v.renderer_views) {
        if (!m.visible || !(m.type || '').endsWith('Axis') || !rv.bbox) continue;
        const b = rv.bbox;
        if (!(b.width > 0)) continue;
        axes.push([cr.left + b.x0, cr.top + b.y0, cr.left + b.x1, cr.top + b.y1]);
      }
      let gp = v.parent;
      while (gp != null && !(gp.model != null && gp.model.type === 'GridPlot')) gp = gp.parent;
      figs.push({name: v.model.name || '', el: rect(v.el),
                 gridplot: gp ? rect(gp.el) : null,
                 frame: [cr.left + f.x0, cr.top + f.y0, cr.left + f.x1, cr.top + f.y1],
                 strips, titles, axes,
                 ol: v.model.outline_line_width,
                 alw: ((v.model.left || []).concat(v.model.below || []).find(
                   (a) => (a.type || '').endsWith('Axis')) || {}).axis_line_width,
                 grid: gb ? rect(gb.el) : null});
    }
    for (const c of (v.child_views || [])) visit(c, gb);
  };
  for (const v of Object.values(Bokeh.index)) visit(v, null);
  return figs;
}
addEventListener('load', () => setTimeout(() => {
  parent.postMessage('DASHPROBE' + JSON.stringify(
    {W: innerWidth, wide: state()}), '*');
}, 3000));
</script>
"""


def _measure(mode, go, plots=None, widths=(1400,), scheme="stcolor"):
    """``{width: [figure records]}`` of one by() graph in Chrome."""
    import by_axes_keys_browser_helpers as kb
    spec = tk._spec([tk._graph("g1", plots or tk._ONE, go, title=False)],
                    scheme=scheme)
    got = kb._measure(mode, spec, _LAYOUT_JS, widths)
    return {w: got[w]["wide"] for w in widths}


def _panels_of(figs):
    """The panel records (unnamed figures)."""
    return [f for f in figs if not f["name"]]


# ---------------------------------------------------------------------------
# BY-18: style(combine)'s regions, labels and titles beside the panels,
# aspectratio()'s plot regions and a smaller graph margin.
# Measured (by_layout_truth.json, stcolor 5400 x 3240, 1 unit = 32.4):
# Y10 draws combine's array 2.2 units in from the graph (71.21) and each
# panel's graph region 1.76 units outside its plot region on the side no
# axis takes (57.04); Y11/Y12 a strip 33.07 units wide (the label box's
# two margins, 138.38 less the 105.13 font) as tall as the plot region,
# the label horizontal at its middle; Y13 the title T right of the
# panels, centred on their plot regions; Y14 square plot regions
# (2196.62 x 2196.62); Y15 margin(small) and Y16 margin(zero) an array
# 2.3 and 3.5 units larger on every side.
# ---------------------------------------------------------------------------
_U = 32.4


def _combine_figs(mode, width=1400):
    return _panels_of(_measure(mode, {"by": "rep78, style(combine)"},
                               tk._TWO, (width,))[width])


@pytest.mark.parametrize("mode", _MODES)
class TestCombine:
    def test_fixture(self, mode):
        rects = _probe("Y10")["rects"]
        assert abs(rects[3]["x"] / _U - dr._DASH_BY_COMBINE_INSET_RS) < 0.01
        right = 5400 - 57.04
        assert abs(57.04 / _U - dr._DASH_BY_COMBINE_PANEL_MARGIN_RS) < 0.01
        assert right > 0

    @pytest.mark.release
    def test_regions(self, mode):
        """The array is inset by combine's 2.2 units plus a panel's own
        1.76 (a share of the cell's width, units of its short side; the
        grid's padding on every side), and neighbouring panels are two
        panel margins apart."""
        g0, _r, _n = _built(mode, {"by": "rep78, style(combine)"},
                            plots=tk._TWO)
        pct = (dr._DASH_BY_COMBINE_INSET_RS
               + dr._DASH_BY_COMBINE_PANEL_MARGIN_RS) * 0.6
        assert g0.styles["padding"] == " ".join(["%.4g%%" % pct] * 4)
        figs = _combine_figs(mode)
        g = figs[0]["gridplot"]
        W = g[2] - g[0]
        share = 4.5 / 7.5
        want = (dr._DASH_BY_COMBINE_INSET_RS
                + dr._DASH_BY_COMBINE_PANEL_MARGIN_RS) * share / 100.0 * W
        left = min(f["el"][0] for f in figs) - g[0]
        assert abs(left - want) <= 2, (left, want)
        unit = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
        gap = sorted(f["el"][0] for f in figs if abs(f["el"][1] - figs[0]["el"][1]) < 1)
        row = [f for f in figs if abs(f["el"][1] - figs[0]["el"][1]) < 1]
        row.sort(key=lambda f: f["el"][0])
        got = row[1]["el"][0] - row[0]["el"][2]
        # Flipped (WP-41 41-05): the grid's spacing rides the width scale
        # (D66), so at 1400 x 840 the two panel margins are 1% of the
        # 840 px side each unit (twoway's), not 3.84 px a unit.
        unit = 840 / 100.0
        assert abs(got - 2 * dr._DASH_BY_COMBINE_PANEL_MARGIN_RS * unit) <= 2, (
            got, gap)

    def test_no_outer_axis_titles(self, mode):
        """WP-41 41-05 pair 2: style(combine) draws each panel's own x
        title and no shared one, as graph combine draws its graphs
        (figure_geometry_truth.json P2: five "Weight (lbs.)", one per
        panel; by(foreign, ixtitle) alone keeps the shared title, three
        in all, measured 01nov2026)."""
        g0, roots, _n = _built(mode, {"by": "rep78, style(combine)"},
                               plots=tk._TWO)
        names = {str(getattr(c[0], "name", "") or "") for c in g0.children}
        assert "dash_by_xtitle" not in names and \
            "dash_by_ytitle" not in names, names

    def test_no_note(self, mode):
        _g, _r, notes = _built(mode, {"by": "rep78, style(combine)"},
                               plots=tk._TWO)
        assert [n for n in notes if "style(combine)" in n] == []


def test_room_before_the_y_labels_without_a_title_cell():
    """twoway keeps a panel's margin and the room before its y labels
    with no shared y title, and round each panel that draws its own
    y axis (BUGS.md "twoway by() with an empty y title", 11dec2026:
    the plot regions 17 to 24 px of 720 left of twoway's)."""
    from bokeh.models import ColorBar

    def rooms(by):
        grid, _r, _n = _built("saved", {"by": by})
        cells = [c[0] for c in grid.children if str(getattr(
            c[0], "name", "")).startswith("dash_by_yaxis_")]
        own = [[x for x in p.left if isinstance(x, ColorBar)
                and x.name == "dash_by_label_room"]
               for p in tk._panels(grid)]
        return grid, cells, own
    grid, cells, own = rooms("foreign")
    assert cells and "margin-left" not in cells[0].styles
    assert own == [[], []]
    grid, cells, own = rooms("foreign, noytitles")
    lab = dr.OptionTranslator.css_to_pt(
        cells[0].left[0].major_label_text_font_size)
    half = dr._dash_by_spacing(tk._panels(grid)[0], {},
                               exact=True)[1] / 2.0
    room = half + dr._dash_by_ylabel_room(lab, float(lab) / 10.0) \
        - dr._DASH_BOKEH_AXIS_PAD_PX
    assert cells[0].styles["margin-left"] == \
        "calc(%.4gpx * var(--dash-by-k, 1))" % room
    assert own == [[], []]
    grid, cells, own = rooms("foreign, yrescale")
    assert not cells and [len(o) for o in own] == [1, 1]
    assert own[0][0]._dash_ws_exact == {"width": (
        pytest.approx(room), dr._DASH_BOKEH_AXIS_PAD_PX)}
    # With no row under the panels the last row keeps its bottom margin
    # (the x labels' foot at 405 of 432 px, dash's was at 416).
    assert all("margin-bottom" not in (p.styles or {})
               for p in tk._panels(grid))
    grid, _r, _n = _built("saved", {
        "by": 'foreign, note("") noxtitles', "xtitle": '""'})
    foot = [(p.styles or {}).get("margin-bottom") for p in tk._panels(grid)]
    assert foot[0] and foot[0] == foot[1] and foot[0].startswith("calc(")


def _strip(fig):
    from bokeh.models import ColorBar
    for side in ("left", "right", "above", "below"):
        for m in getattr(fig, side):
            if isinstance(m, ColorBar) and m.name == "dash_by_label_box":
                return side, m
    return None, None


@pytest.mark.parametrize("mode", _MODES)
class TestBeside:
    @pytest.mark.parametrize("pid,where", [("Y11", "right"), ("Y12", "left")])
    def test_labels_beside(self, mode, pid, where):
        """A vertical one-colour strip on the panel's right (3 o'clock)
        or left (9), as wide as the box's two margins (Y11: 33.07 of the
        box's 138.38 against its 105.13 font), the label centred on it."""
        clock = {"Y11": 3, "Y12": 9}[pid]
        grid, _r, _n = _built(mode, {"by": "foreign",
                                     "subtitle": ", position(%d)" % clock})
        plain, _r, _n = _built(mode, {"by": "foreign"})
        _s0, top = _strip(tk._panels(plain)[0])
        font = float(str(top.major_label_text_font_size).rstrip("px"))
        for p in tk._panels(grid):
            side, box = _strip(p)
            assert side == where and box.orientation == "vertical"
            assert abs(box.width - (top.height - font)) <= 1, (box.width,
                                                               top.height)
            assert list(box.ticker.ticks) == [0.5]
            assert box.major_label_text_align == "center"

    def test_room_beside(self, mode):
        """D80 batch 4 (_dash_by_beside_borders): at 3 o'clock each label
        is moved back by half twoway's estimate of its width, and every
        panel's right border is its by() margin, the strip and one reach
        X more, its host reaching X past its column (short of the next
        panel's plot region), a panel stacked over the one to its right
        and the outer y axis over both; a plain by() is left as it was."""
        grid, _r, _n = _built(mode, {"by": "foreign",
                                     "subtitle": ", position(3)"})
        plain, _r, _n = _built(mode, {"by": "foreign"})
        # (less the plain panels' reach over the room between them)
        (base,) = {p.min_border_right - p._dash_by_reach
                   for p in tk._panels(plain)}
        assert dr._dash_by_beside_borders(plain.children) == 0
        assert not any("z-index" in dict(p.styles or {})
                       for p in tk._panels(plain))
        kids = {id(c[0]): c for c in grid.children}
        reach, zs = set(), []
        for p in tk._panels(grid):
            _side, box = _strip(p)
            font = float(str(box.major_label_text_font_size).rstrip("px"))
            est = dr._dash_tw_text_em(box.major_label_overrides[0.5]) * font
            assert box.label_standoff == -int(round((box.width + est) / 2.0))
            x = p.min_border_right - base - box.width
            reach.add(x)
            st = dict(p.styles)
            assert st["margin-right"] == \
                "calc(-%dpx * var(--dash-by-k, 1))" % x, st
            assert "calc(-" in st["margin-right"] and st["max-width"] == \
                "none" and "calc(100% +" in st["width"], st
            zs.append((int(kids[id(p)][2]), int(st["z-index"])))
            # Short of the next panel's plot region.
            assert 0 < x < p.min_border_left, (x, p.min_border_left)
        assert len(reach) == 1
        # Left to right, each panel under the one before it.
        assert [z for _c, z in sorted(zs)] == sorted(
            (z for _c, z in zs), reverse=True)
        (ax,) = [c[0] for c in grid.children if str(getattr(
            c[0], "name", "")).startswith("dash_by_yaxis_")]
        assert int(ax.styles["z-index"]) > max(z for _c, z in zs)

    def test_room_beside_left(self, mode):
        """D80 batch 9 (_dash_by_beside_borders, _dash_by_left_strips): at
        9 o'clock each label is moved back by half twoway's estimate of
        its width and drawn 3 px out, each panel's left border is its
        by() margin, the strip and one reach X more, its host reaching X
        into the column to its left, each panel over the one to its left;
        the first column's strip is hidden on the panel (the stacked view
        shows it) and drawn by the row's outer y axis cell outside its
        axis, twoway's room before the labels between them, the cell
        clear, reaching over the y title's cell by the label's reach and
        into its panel by the margin and the strip, and the y title's
        border holds the margin alone."""
        import json as _json
        from bokeh.models import ColorBar, CustomJS
        grid, _r, _n = _built(mode, {"by": "foreign",
                                     "subtitle": ", position(9)"})
        plain, _r, _n = _built(mode, {"by": "foreign"})
        # (less the plain panels' reach over the room between them)
        (base,) = {p.min_border_left - p._dash_by_reach
                   for p in tk._panels(plain)}
        kids = {id(c[0]): c for c in grid.children}
        reach, zs, boxes = set(), [], []
        for p in tk._panels(grid):
            side, box = _strip(p)
            assert side == "left"
            font = float(str(box.major_label_text_font_size).rstrip("px"))
            est = dr._dash_tw_text_em(box.major_label_overrides[0.5]) * font
            assert box.label_standoff == -int(round((box.width + est) / 2.0))
            assert box._dash_ws_exact == {"label_standoff": (
                float(box.label_standoff), -dr._DASH_BOKEH_AXIS_PAD_PX)}
            x = p.min_border_left - base - box.width
            reach.add(x)
            st = dict(p.styles)
            assert st["margin-left"] == \
                "calc(-%dpx * var(--dash-by-k, 1))" % x, st
            assert st["max-width"] == "none" and "calc(100% +" in st["width"]
            assert 0 < x < p.min_border_right, (x, p.min_border_right)
            zs.append((int(kids[id(p)][2]), int(st["z-index"])))
            boxes.append(box)
        assert len(reach) == 1
        # Left to right, each panel over the one before it.
        assert [z for _c, z in sorted(zs)] == sorted(z for _c, z in zs)
        first, second = boxes
        assert first.visible is False and second.visible is True
        (cell,) = [c[0] for c in grid.children if str(getattr(
            c[0], "name", "")).startswith("dash_by_yaxis_")]
        ax, spacer, copy = cell.left
        assert type(ax).__name__ == "LinearAxis"
        assert isinstance(spacer, ColorBar) and \
            spacer.name == "dash_by_label_room"
        assert isinstance(copy, ColorBar) and copy.visible and \
            copy.name == "dash_by_label_box"
        assert copy.major_label_overrides == first.major_label_overrides
        assert copy.label_standoff == first.label_standoff
        assert copy.width == first.width
        lab = dr.OptionTranslator.css_to_pt(ax.major_label_text_font_size)
        m = float(lab) / 10.0   # stcolor's tick labels, 10 pt at size 1
        room = dr._dash_by_ylabel_room(lab, m)
        assert spacer._dash_ws_exact == {"width": (
            pytest.approx(room), dr._DASH_BOKEH_AXIS_PAD_PX)}
        assert cell.border_fill_alpha == 0 and \
            cell.background_fill_alpha == 0
        half = dr._dash_by_spacing(tk._panels(grid)[0], {},
                                   exact=True)[1] / 2.0
        assert cell.styles["margin-right"] == \
            "calc(-%.4gpx * var(--dash-by-k, 1))" % (half + first.width)
        assert cell.styles["margin-left"] == \
            "calc(-%.4gpx * var(--dash-by-k, 1) - %gpx)" % (
                first.label_standoff + first._dash_beside_est,
                2 * dr._DASH_BOKEH_AXIS_PAD_PX)
        assert int(cell.styles["z-index"]) > max(z for _c, z in zs)
        hook = tk._panels(grid)[0]._dash_by_side["hook"]
        assert hook.name == "dash_by_stack"
        assert hook.args["axes"][-1] is first
        assert _json.loads(hook.args["labels_json"])[-1] == \
            [False, None, None, True]
        yt = tk._cell(grid, "dash_by_ytitle")[0]
        assert yt.styles["margin-right"].endswith(" - 0px)")
        # The width scale draws the spacer and the labels' standoffs.
        cbs = [c for m_ in grid.references() for cbl in getattr(
            m_, "js_property_callbacks", {}).values() for c in cbl
            if isinstance(c, CustomJS) and c.code == dr._DASH_WIDTH_SCALE_JS]
        got = {(id(e[0]), e[1]): e[2:] for e in cbs[0].args["entries"]}
        assert got[(id(spacer), "width")] == [
            pytest.approx(room), "int", dr._DASH_BOKEH_AXIS_PAD_PX]
        for b in (copy, second):
            assert got[(id(b), "label_standoff")] == [
                float(b.label_standoff), "int", -dr._DASH_BOKEH_AXIS_PAD_PX]

    def test_title_beside(self, mode):
        for pos, name, where in (("3", "dash_by_rtext", "right"),
                                 ("9", "dash_by_ltext", "left")):
            grid, _r, _n = _built(mode, {
                "by": 'foreign, title("T", position(%s))' % pos})
            cell = tk._cell(grid, name)
            assert cell is not None, name
            assert tk._cell_side(grid, cell) == where
            assert int(cell[3]) == 1
            axis = (cell[0].right if where == "right" else cell[0].left)[0]
            assert list(axis.major_label_overrides.values()) == ["T"]
            # A renderer, so the build logs no W-1000 for the cell.
            assert [m.name for m in cell[0].center
                    if type(m).__name__ == "Span"] == ["dash_by_anchor"]
            assert tk._cell(grid, "dash_by_head") is None or not str(
                tk._cell(grid, "dash_by_head")[0].title.text or "")

    @pytest.mark.release
    def test_title_centred_on_the_plot_regions(self, mode):
        figs = _measure(mode, {"by": 'foreign, title("T", position(3))'})[1400]
        panels = _panels_of(figs)
        (cell,) = [f for f in figs if f["name"] == "dash_by_rtext"]
        (ax,) = cell["axes"]
        mid = (panels[0]["frame"][1] + panels[0]["frame"][3]) / 2.0
        # (a panel's box reaches over the room beside it, no further than
        # its own border)
        _g, _r, _n = _built(mode, {"by": 'foreign, title("T", position(3))'})
        reach = max(p._dash_by_reach for p in tk._panels(_g))
        assert ax[0] >= max(p["el"][2] for p in panels) - reach - 1
        assert abs((ax[1] + ax[3]) / 2.0 - mid) <= 2, (ax, mid)
        # The text's column is as wide as the text, not a panel's share
        # (twoway's panels narrow by 71.6 of 2196.6 units for T: Y13
        # against Y11d); the two panels keep most of the width.
        W = panels[0]["grid"][2] - panels[0]["grid"][0]
        assert sum(p["el"][2] - p["el"][0] for p in panels) > 0.8 * W


#: Headless Chrome: each panel's frame, its beside label strip's bar (the
#: ColorBar's own frame) and the black ink of its label (every canvas's
#: pixels darker than 60 in each channel, in the band of rows round the
#: frame's middle, within 160 px of the bar), in page px; the graph
#: region's box.  A marker's colour is not that dark.
_BESIDE_JS = r"""
<script>
function rect(el){const r=el.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}
function gbox(v){for(let q=v;q!=null;q=q.parent){if(q.model&&q.el&&(q.model.tags||[]).includes('dash_graph_region'))return q.el;}return v.el;}
function canvases() {
  const cs = [];
  const walk = (root) => { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot);
    if (el.tagName === 'CANVAS') cs.push(el); } };
  walk(document);
  return cs;
}
function ink(reg) {
  const out = {n: 0, x0: 1e9, x1: -1e9};
  for (const c of canvases()) {
    const r = c.getBoundingClientRect();
    if (!(r.width > 0)) continue;
    const sc = c.width / r.width;
    const x0 = Math.max(0, Math.floor((reg[0] - r.left) * sc));
    const x1 = Math.min(c.width, Math.ceil((reg[2] - r.left) * sc));
    const y0 = Math.max(0, Math.floor((reg[1] - r.top) * sc));
    const y1 = Math.min(c.height, Math.ceil((reg[3] - r.top) * sc));
    if (x1 <= x0 || y1 <= y0) continue;
    let d = null;
    try { d = c.getContext('2d').getImageData(x0, y0, x1 - x0, y1 - y0).data; }
    catch (e) { continue; }
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = ((y - y0) * (x1 - x0) + (x - x0)) * 4;
      if (d[i + 3] > 200 && d[i] < 60 && d[i + 1] < 60 && d[i + 2] < 60) {
        const px = r.left + x / sc;
        out.n++; out.x0 = Math.min(out.x0, px); out.x1 = Math.max(out.x1, px + 1 / sc);
      }
    }
  }
  return out;
}
function state() {
  const panels = [];
  let graph = null;
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views && v.canvas_view && v.model && !v.model.name) {
      const cr = v.canvas_view.el.getBoundingClientRect();
      const f = v.frame.bbox;
      const frame = [cr.left + f.x0, cr.top + f.y0, cr.left + f.x1, cr.top + f.y1];
      graph = graph || rect(gbox(v));
      for (const [m, rv] of v.renderer_views) {
        if (m.type === 'ColorBar' && m.name === 'dash_by_label_box' && rv._frame_view) {
          const b = rv._frame_view.bbox;
          const bar = [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1, cr.top + b.y1];
          const mx = (bar[0] + bar[2]) / 2, my = (frame[1] + frame[3]) / 2;
          panels.push({frame, bar, ink: ink([mx - 160, my - 15, mx + 160, my + 15])});
        }
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  return {panels, graph};
}
addEventListener('load', () => setTimeout(() => {
  parent.postMessage('DASHPROBE' + JSON.stringify(
    {W: innerWidth, wide: state()}), '*');
}, 3000));
</script>
"""


@pytest.mark.release
@pytest.mark.parametrize("mode", _MODES)
def test_beside_strips_as_twoway(mode):
    """BUGS.md "by(, subtitle(, position(3))) panel labels sit right of
    their strips and the two plot regions are narrower and unequal"
    (D80 batch 4).  twoway's scatter mpg weight, subtitle(, position(3))
    by(foreign) (by_layout_truth.json Y11, its SVG at 5400 x 3240) draws
    both plot regions 2163.54 units wide, 33.08 narrower than without the
    strips (Y11d: 2196.62), each strip 33.07 wide against its region's
    right edge, and each label centred on its strip (Domestic at x
    2733.41, the strip 2716.88 .. 2749.95), past it on both sides.  At
    1400 px dash's frames are that width within 2 px and within 1 px of
    each other, each bar against its frame and that wide within 1 px, and
    each label's ink centred on its bar within 2 px (a label cut at a
    canvas edge is not)."""
    import by_axes_keys_browser_helpers as kb
    p = _probe("Y11")
    regions = [r for r in p["rects"][3:] if r["fill"] == "#ffffff"
               and r["stroke"] is None]
    strips = [r for r in p["rects"] if r["fill"] == "#f0f0f0"]
    labels = {t["t"]: t["x"] for t in p["texts"]
              if t["t"] in ("Domestic", "Foreign")}
    assert len(regions) == 2 and len(strips) == 2 and len(labels) == 2
    for reg, st, x in zip(regions, strips,
                          (labels["Domestic"], labels["Foreign"])):
        assert abs(st["x"] - (reg["x"] + reg["w"])) < 0.5
        assert abs(st["x"] + st["w"] / 2.0 - x) < 0.5
    spec = tk._spec([tk._graph("g1", tk._ONE, {
        "by": "foreign", "subtitle": ", position(3)"}, title=False)],
        scheme="stcolor")
    st = kb._measure(mode, spec, _BESIDE_JS)[1400]["wide"]
    s = (st["graph"][2] - st["graph"][0]) / p["canvas"]["w"]
    got = sorted(st["panels"], key=lambda q: q["frame"][0])
    assert len(got) == 2, st
    bad = []
    widths = [q["frame"][2] - q["frame"][0] for q in got]
    if max(widths) - min(widths) > 1:
        bad.append("frames %s unequal" % widths)
    for q, reg, sp in zip(got, regions, strips):
        fw, bw = q["frame"][2] - q["frame"][0], q["bar"][2] - q["bar"][0]
        # Flipped (D86, S3 batch 4): 2 -> 5 px.  The y title column now
        # takes twoway's place and gap to the y labels
        # (test_y_title_and_its_gap_as_twoway), 5.6 px more at 1400 px,
        # which the two frames share: dash's outer y axis reaches 4.1 px
        # further from its labels to the frame than twoway's (the labels
        # now end where twoway's do, 126.9 against 127.0) and its right
        # side holds 2.7 px more, so each frame is 3.9 px narrower than
        # twoway's (557.0 against 560.9, measured 20nov2026; 560.0
        # before), 4.9 under BokehJS 3.8, whose title box is 2 px taller.
        # Flipped (D80 batch 9): 5 -> 2 px.  The outer y axis now spans
        # twoway's tick and tickgap from its labels to the frame and the
        # panels' borders are twoway's unrounded margin
        # (test_panels_start_and_end_as_twoway): both frames 560 px,
        # twoway's 560.9 (measured 21nov2026).
        if abs(fw - reg["w"] * s) > 2:
            bad.append("frame %.1f wide, twoway's %.1f" % (fw, reg["w"] * s))
        if abs(q["bar"][0] - q["frame"][2]) > 1 or abs(bw - sp["w"] * s) > 1:
            bad.append("bar %s against frame end %.1f, twoway's %.1f wide"
                       % (q["bar"], q["frame"][2], sp["w"] * s))
        mid = (q["bar"][0] + q["bar"][2]) / 2.0
        ink = q["ink"]
        if not ink["n"] or abs((ink["x0"] + ink["x1"]) / 2.0 - mid) > 2:
            bad.append("label ink %s, bar centre %.1f" % (ink, mid))
    assert not bad, bad


#: Headless Chrome (D80 batch 9): every plot view's name, canvas and
#: frame, and every visible panel label strip (its host's name, its bar
#: and the black ink round its middle, in every canvas but the y title
#: cell's), in page px; the graph region's box and the page's scroll
#: width.
_STRIPS_JS = r"""
<script>
function rect(el){const r=el.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}
function gbox(v){for(let q=v;q!=null;q=q.parent){if(q.model&&q.el&&(q.model.tags||[]).includes('dash_graph_region'))return q.el;}return v.el;}
function canv(root, out) { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) canv(el.shadowRoot, out);
    if (el.tagName === 'CANVAS') out.push(el); } return out; }
function ink(reg, skip) {
  // A column inked through the band's whole height is a line (an axis),
  // not text: left out.
  const out = {n: 0, x0: 1e9, x1: -1e9}, cols = new Map();
  for (const c of canv(document, [])) {
    if (skip.has(c)) continue;
    const r = c.getBoundingClientRect();
    if (!(r.width > 0)) continue;
    const sc = c.width / r.width;
    const x0 = Math.max(0, Math.floor((reg[0] - r.left) * sc));
    const x1 = Math.min(c.width, Math.ceil((reg[2] - r.left) * sc));
    const y0 = Math.max(0, Math.floor((reg[1] - r.top) * sc));
    const y1 = Math.min(c.height, Math.ceil((reg[3] - r.top) * sc));
    if (x1 <= x0 || y1 <= y0) continue;
    let d = null;
    try { d = c.getContext('2d').getImageData(x0, y0, x1 - x0, y1 - y0).data; }
    catch (e) { continue; }
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = ((y - y0) * (x1 - x0) + (x - x0)) * 4;
      if (d[i + 3] > 200 && d[i] < 60 && d[i + 1] < 60 && d[i + 2] < 60) {
        const px = r.left + x / sc;
        const k = Math.round(px * 4);
        const e = cols.get(k) || {px, w: 1 / sc, n: 0, rows: (y1 - y0)};
        e.n++; cols.set(k, e);
      }
    }
  }
  for (const e of cols.values()) {
    if (e.n >= 0.9 * e.rows) continue;
    out.n += e.n; out.x0 = Math.min(out.x0, e.px); out.x1 = Math.max(out.x1, e.px + e.w);
  }
  return out;
}
function state() {
  const views = [], strips = [], skip = new Set();
  let graph = null;
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views && v.canvas_view && v.model) {
      const cr = v.canvas_view.el.getBoundingClientRect();
      const f = v.frame.bbox;
      const frame = [cr.left + f.x0, cr.top + f.y0, cr.left + f.x1, cr.top + f.y1];
      const name = v.model.name || '';
      if (!name) graph = graph || rect(gbox(v));
      if (cr.width > 0) views.push({name, frame});
      if (name === 'dash_by_ytitle') canv(v.canvas_view.el.shadowRoot || v.canvas_view.el, []).forEach(c => skip.add(c));
      for (const [m, rv] of v.renderer_views) {
        if (m.type === 'ColorBar' && m.name === 'dash_by_label_box' && m.visible && rv._frame_view && cr.width > 0) {
          const b = rv._frame_view.bbox;
          strips.push({host: name, frame, bar: [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1, cr.top + b.y1]});
        }
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  for (const s of strips) {
    const mx = (s.bar[0] + s.bar[2]) / 2, my = (s.frame[1] + s.frame[3]) / 2;
    s.ink = ink([mx - 160, my - 15, mx + 160, my + 15], skip);
  }
  return {views, strips, graph, sw: document.documentElement.scrollWidth};
}
addEventListener('load', () => setTimeout(() => {
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, st: state()}), '*');
}, 3000));
</script>
"""


def _skip_before_bokeh_39():
    """D88: BokehJS 3.8 draws by()'s y title box 2 px taller, so its y
    labels and the plot regions after them sit 2 px further right
    (test_y_title_and_its_gap_as_twoway); a version difference is not
    fixed, and the placement is checked under 3.9."""
    import bokeh
    if tuple(int(v) for v in bokeh.__version__.split(".")[:2]) < (3, 9):
        pytest.skip("D88: BokehJS 3.8's y title box is 2 px taller")


def _strips_measured(mode, go, widths=(1400,)):
    """``{width: state}`` of ``_STRIPS_JS`` for one stcolor by() graph."""
    import by_axes_keys_browser_helpers as kb
    spec = tk._spec([tk._graph("g1", tk._ONE, go, title=False)],
                    scheme="stcolor")
    return {w: r["st"] for w, r in kb._measure(mode, spec, _STRIPS_JS,
                                               widths).items()}


def _tw_regions(pid):
    """twoway's plot regions of probe *pid* in reading order (row by
    row, left to right), as SVG rects."""
    regs = [r for r in _probe(pid)["rects"][3:] if r["fill"] == "#ffffff"
            and r["stroke"] is None]
    return sorted(regs, key=lambda r: (round(r["y"]), r["x"]))


def _dash_frames(st):
    """The panels' frames in reading order."""
    fr = [q["frame"] for q in st["views"] if not q["name"]]
    return sorted(fr, key=lambda f: (round(f[1]), f[0]))


#: dash's spelling of the probes whose panels test_panels_start_and_end
#: places.
_PLACED = {"Y11d": {"by": "foreign"}, "Y22": {"by": "rep78"}}


@pytest.mark.release
@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("pid", sorted(_PLACED))
def test_panels_start_and_end_as_twoway(mode, pid):
    """BUGS.md "Under by(), each panel's plot region is about 3 px
    narrower than twoway's at 1400 px" (D80 batch 9).  twoway's
    scatter mpg weight, by(foreign) (by_layout_truth.json Y11d, stcolor
    5400 x 3240) draws its plot regions from x 553.33 and 2976.75, each
    2196.6 units wide, and by(rep78) (Y22) its two rows of 1393 from
    540.67, 2160.51 and 3780.34.  At 1400 and 760 px every panel's frame
    starts and ends within 1.5 px of twoway's region, the y labels' own
    place (test_y_title_and_its_gap_as_twoway) and BokehJS's whole-px
    frames included, and the frames of a row are one width, as twoway's
    are (569.49 and 569.45 units' worth; the merger's report of D80 batch
    9: Y11d drew 569 and 570 px, the last column's right border giving
    up the stacking ruler's pixel) (before: at 1400 px
    Y11d's frames 147.45 .. 713.45 and 772.53 .. 1338.53, twoway's
    143.46 .. 712.95 and 771.75 .. 1341.2)."""
    _skip_before_bokeh_39()
    got = _strips_measured(mode, _PLACED[pid], (1400, 760))
    regs = _tw_regions(pid)
    bad = []
    for w in (1400, 760):
        st = got[w]
        s = (st["graph"][2] - st["graph"][0]) / _probe(pid)["canvas"]["w"]
        frames = _dash_frames(st)
        if len(frames) != len(regs):
            bad.append("%d px: %d frames" % (w, len(frames)))
            continue
        for row in _rows_of([{"frame": f} for f in frames]):
            ws = [q["frame"][2] - q["frame"][0] for q in row]
            if max(ws) - min(ws) > 0.01:
                bad.append("%d px: a row's frames %s wide" % (w, ws))
        for f, r in zip(frames, regs):
            want = (st["graph"][0] + r["x"] * s,
                    st["graph"][0] + (r["x"] + r["w"]) * s)
            if max(abs(f[0] - want[0]), abs(f[2] - want[1])) > 1.5:
                bad.append("%d px: frame %.2f .. %.2f, twoway's %.2f .. %.2f"
                           % (w, f[0], f[2], want[0], want[1]))
    assert not bad, bad


@pytest.mark.release
@pytest.mark.parametrize("mode", _MODES)
def test_left_strips_as_twoway(mode):
    """BUGS.md "by() panel labels at 8-10 o'clock sit left of their
    strips, the plot regions are narrower and unequal, and the first
    panel's strip is inside the y axis" (D80 batch 9).  twoway's
    scatter mpg weight, subtitle(, position(9)) by(foreign)
    (by_layout_truth.json Y12, 5400 x 3240) draws both plot regions
    2163.54 units wide (from 586.41 and 3009.66), the first panel's strip
    (33.07 wide) at x 339.36, the panel margin past the y title's box and
    left of the y labels (ending 529.03), the second's against its
    region's left edge, each label centred on its strip (Domestic at
    355.89, Foreign at 2993.12).  At 1400 px dash's frames start within
    1.5 px of twoway's and are its width within 2 px, each bar is at
    twoway's place and width within 1.5 px (the first, placed past its
    label's estimated reach, 2.5 px) and drawn by the outer y axis cell,
    left of the y labels, and each label's ink is centred on its bar within 2 px; at
    375 px (one column) each panel draws its own strip, and the page has
    no sideways scroll (before, at 1400 px: frames 472 and 494 px, both
    bars against their frames, the labels ending at their middles)."""
    _skip_before_bokeh_39()
    p = _probe("Y12")
    regs = _tw_regions("Y12")
    strips = sorted((r for r in p["rects"] if r["fill"] == "#f0f0f0"),
                    key=lambda r: r["x"])
    labs = [t for t in p["texts"] if t.get("anchor") == "end"]
    assert len(regs) == 2 and len(strips) == 2
    assert strips[0]["x"] + strips[0]["w"] < min(t["x"] for t in labs) \
        - 100 < regs[0]["x"]
    assert abs(strips[1]["x"] + strips[1]["w"] - regs[1]["x"]) < 0.5
    for st, t in zip(strips, ("Domestic", "Foreign")):
        (x,) = [q["x"] for q in p["texts"] if q["t"] == t]
        assert abs(st["x"] + st["w"] / 2.0 - x) < 0.5
    got = _strips_measured(mode, {"by": "foreign",
                                  "subtitle": ", position(9)"}, (1400, 375))
    st = got[1400]
    g0 = st["graph"][0]
    s = (st["graph"][2] - g0) / p["canvas"]["w"]
    bad = []
    frames = _dash_frames(st)
    bars = sorted(st["strips"], key=lambda q: q["bar"][0])
    if len(frames) != 2 or len(bars) != 2:
        bad.append("frames %s, strips %s" % (frames, bars))
    else:
        widths = [f[2] - f[0] for f in frames]
        if max(widths) - min(widths) > 1:
            bad.append("frames %s unequal" % widths)
        for f, r in zip(frames, regs):
            if abs(f[0] - (g0 + r["x"] * s)) > 1.5 or \
                    abs(f[2] - f[0] - r["w"] * s) > 2:
                bad.append("frame %.1f .. %.1f, twoway's %.1f, %.1f wide"
                           % (f[0], f[2], g0 + r["x"] * s, r["w"] * s))
        for i, (q, sp) in enumerate(zip(bars, strips)):
            b = q["bar"]
            want = (g0 + sp["x"] * s, g0 + (sp["x"] + sp["w"]) * s)
            # The first strip stands past its label's reach left of it,
            # which is twoway's estimate of the label's width
            # (_dash_tw_text_em; "Domestic" 116.8 px where BokehJS's
            # Helvetica draws 114.0): 2.5 px, the second 1.5 px.
            if max(abs(b[0] - want[0]), abs(b[2] - want[1])) > \
                    (2.5 if i == 0 else 1.5):
                bad.append("bar %.1f .. %.1f, twoway's %.1f .. %.1f"
                           % (b[0], b[2], want[0], want[1]))
            mid, ink = (b[0] + b[2]) / 2.0, q["ink"]
            if not ink["n"] or abs((ink["x0"] + ink["x1"]) / 2.0 - mid) > 2:
                bad.append("label ink %s, bar centre %.1f" % (ink, mid))
        if bars[0]["host"] != "dash_by_yaxis_0":
            bad.append("the first strip drawn by %r, not the outer y axis"
                       % bars[0]["host"])
    narrow = got[375]
    if narrow["sw"] > 375 or sorted(q["host"] for q in narrow["strips"]) \
            != ["", ""]:
        bad.append("375 px: scroll width %s, strips %s" % (
            narrow["sw"], [q["host"] for q in narrow["strips"]]))
    assert not bad, bad


#: Headless Chrome (D80 batch 9): the by() grid's save button's picture --
#: its toolbar's SaveTool, whose view writes its parent's export('png')
#: canvas through to_blob() -- against the page's canvases: the dark
#: pixels (on a 1 px grid of page px) of each visible label strip's label
#: band, of the y title's column and of the first row's y labels, in
#: each; and each strip's fill 40 px below its top in each.
_PNG_JS = r"""
<script>
function canv(root, out) { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) canv(el.shadowRoot, out);
    if (el.tagName === 'CANVAS') out.push(el); } return out; }
function dark(d, i) { return d[i + 3] > 200 && d[i] < 60 && d[i + 1] < 60 && d[i + 2] < 60; }
function onPage(reg) {
  const hit = new Set();
  for (const c of canv(document, [])) {
    const r = c.getBoundingClientRect(); if (!(r.width > 0)) continue;
    const sc = c.width / r.width;
    const x0 = Math.max(0, Math.floor((reg[0] - r.left) * sc)), x1 = Math.min(c.width, Math.ceil((reg[2] - r.left) * sc));
    const y0 = Math.max(0, Math.floor((reg[1] - r.top) * sc)), y1 = Math.min(c.height, Math.ceil((reg[3] - r.top) * sc));
    if (x1 <= x0 || y1 <= y0) continue;
    const d = c.getContext('2d').getImageData(x0, y0, x1 - x0, y1 - y0).data;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++)
      if (dark(d, ((y - y0) * (x1 - x0) + (x - x0)) * 4))
        hit.add(Math.floor(r.left + x / sc) + ',' + Math.floor(r.top + y / sc));
  }
  return hit.size;
}
function inPng(ctx, W, H, g, reg) {
  const sx = W / (g[2] - g[0]), sy = H / (g[3] - g[1]);
  const x0 = Math.max(0, Math.floor((reg[0] - g[0]) * sx)), x1 = Math.min(W, Math.ceil((reg[2] - g[0]) * sx));
  const y0 = Math.max(0, Math.floor((reg[1] - g[1]) * sy)), y1 = Math.min(H, Math.ceil((reg[3] - g[1]) * sy));
  const hit = new Set();
  if (x1 <= x0 || y1 <= y0) return 0;
  const d = ctx.getImageData(x0, y0, x1 - x0, y1 - y0).data;
  for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++)
    if (dark(d, ((y - y0) * (x1 - x0) + (x - x0)) * 4))
      hit.add(Math.floor(g[0] + x / sx) + ',' + Math.floor(g[1] + y / sy));
  return hit.size;
}
function pagePx(x, y) { for (const c of canv(document, []).reverse()) { const r = c.getBoundingClientRect();
    if (x < r.left || x >= r.right || y < r.top || y >= r.bottom) continue; const sc = c.width / r.width;
    const d = c.getContext('2d').getImageData(Math.floor((x - r.left) * sc), Math.floor((y - r.top) * sc), 1, 1).data;
    if (d[3] > 0) return Array.from(d).slice(0, 3); } return null; }
addEventListener('load', () => setTimeout(() => { let out;
  try {
    let gv = null, ytitle = null, yaxis = null; const strips = [];
    const visit = (v) => { if (!v) return;
      if (v.model && v.model.type === 'GridPlot' && gv == null) gv = v;
      if (v.frame && v.renderer_views && v.canvas_view && v.model) {
        const cr = v.canvas_view.el.getBoundingClientRect(); const f = v.frame.bbox;
        const box = [cr.left, cr.top, cr.right, cr.bottom];
        if (v.model.name === 'dash_by_ytitle') ytitle = box;
        if (v.model.name === 'dash_by_yaxis_0') yaxis = box;
        for (const [m, rv] of v.renderer_views)
          if (m.type === 'ColorBar' && m.name === 'dash_by_label_box' && m.visible && rv._frame_view && cr.width > 0) {
            const b = rv._frame_view.bbox;
            strips.push({x: cr.left + (b.x0 + b.x1) / 2, top: cr.top + f.y0, mid: cr.top + (f.y0 + f.y1) / 2}); }
      }
      for (const c of (v.child_views || [])) visit(c); };
    for (const v of Object.values(Bokeh.index)) visit(v);
    const r0 = gv.el.getBoundingClientRect(), g = [r0.left, r0.top, r0.right, r0.bottom];
    const sm = (gv.model.toolbar.tools || []).find(t => t.type === 'SaveTool');
    const sv = Bokeh.index.find_one(sm);
    const c = sv.parent.export('png').canvas, ctx = c.getContext('2d');
    const regs = {ytitle: [ytitle[0], ytitle[1], ytitle[2] - 25, ytitle[3]],
                  ylabels: [yaxis[2] - 60, yaxis[1], yaxis[2] - 14, yaxis[3]]};
    const fills = [];
    strips.sort((a, b) => a.x - b.x).forEach((s, i) => {
      regs['label' + (i + 1)] = [s.x - 70, s.mid - 15, s.x + 70, s.mid + 15];
      const sx = c.width / (g[2] - g[0]), sy = c.height / (g[3] - g[1]);
      fills.push([pagePx(s.x, s.top + 40), Array.from(ctx.getImageData(
        Math.floor((s.x - g[0]) * sx), Math.floor((s.top + 40 - g[1]) * sy), 1, 1).data).slice(0, 3)]); });
    const dk = {};
    for (const [k, r] of Object.entries(regs)) dk[k] = [onPage(r), inPng(ctx, c.width, c.height, g, r)];
    out = {parent: sv.parent.model.type, dark: dk, fills};
  } catch (e) { out = {err: String(e)}; }
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}), '*');
}, 3000));
</script>
"""


@pytest.mark.release
def test_left_strips_in_the_png():
    """D80 batch 9 (the merger's check of BUGS.md "by() panel labels at
    8-10 o'clock ..."): the saved page's save button writes the grid's
    picture with what the page draws -- each strip in its fill, each
    label, the y title and the y labels (their dark pixels within 10% of
    the page's) -- though the outer y axis cell that draws the first
    strip has a clear canvas reaching over the y title's opaque one
    (before: the first label's half over the y title's cell was missing
    from the picture, 482 dark pixels where the page has 777)."""
    import by_axes_keys_browser_helpers as kb
    _skip_before_bokeh_39()
    spec = tk._spec([tk._graph("g1", tk._ONE, {
        "by": "foreign", "subtitle": ", position(9)"}, title=False)],
        scheme="stcolor")
    out = kb._measure("saved", spec, _PNG_JS, (1400,))[1400]["out"]
    assert "err" not in out, out
    assert out["parent"] == "GridPlot"
    bad = []
    for k, (page, png) in sorted(out["dark"].items()):
        if not page or abs(png - page) > 0.1 * page:
            bad.append("%s: %d dark px in the picture, the page's %d"
                       % (k, png, page))
    assert len(out["fills"]) == 2
    for page, png in out["fills"]:
        if page != [240, 240, 240] or png != page:
            bad.append("strip fill %s in the picture, the page's %s"
                       % (png, page))
    assert not bad, bad


@pytest.mark.parametrize("mode", _MODES)
class TestFrameAspect:
    def test_the_hook(self, mode):
        grid, _r, _n = _built(mode, {"by": "foreign", "aspectratio": "1"})
        p = tk._panels(grid)[0]
        cbs = [c for c in p.js_property_callbacks.get("change:inner_width", [])
               if c.code == dr._DASH_BY_FIT_JS]
        assert len(cbs) == 1 and cbs[0].args["frame_ar"] == 1.0


#: The default tier keeps one Chrome case per item, saved at 1000 px
#: (REVIEW R3-39); the rest are release.
_SQUARE_CASES = [pytest.param(m, w, marks=() if (m, w) == ("saved", 1000)
                              else pytest.mark.release)
                 for m in _MODES for w in (1400, 1000, 760)]


class TestFrameAspectInChrome:
    @pytest.mark.parametrize("mode,width", _SQUARE_CASES)
    def test_plot_regions_square(self, mode, width):
        """Y14: twoway's plot regions are square at aspectratio(1)."""
        a = _probe("Y14")["rects"][3]
        assert a["w"] == a["h"]
        figs = _panels_of(_measure(mode, {"by": "foreign",
                                          "aspectratio": "1"},
                                   widths=(width,))[width])
        assert len(figs) == 2
        for f in figs:
            fr = f["frame"]
            assert abs((fr[2] - fr[0]) - (fr[3] - fr[1])) <= 1, fr


    @pytest.mark.release
    def test_the_squares_shrink_to_the_graphs_height(self):
        """BUGS.md "by() with aspectratio(): the array grows past the
        graph's height" (12dec2026, pairs ctl-byar-a, mdsshepard-separate):
        twoway keeps the graph's size and draws the plot regions as large
        as fit both ways; two rows of full-width squares made the array
        twice the graph's height."""
        width = 1000
        figs = _panels_of(_measure("saved", {"by": "foreign, cols(1)",
                                             "aspectratio": "1"},
                                   widths=(width,))[width])
        assert len(figs) == 2
        for f in figs:
            fr = f["frame"]
            assert abs((fr[2] - fr[0]) - (fr[3] - fr[1])) <= 1.5, fr
        top = min(f["frame"][1] for f in figs)
        bottom = max(f["frame"][3] for f in figs)
        assert bottom - top <= width / 1.375, (top, bottom)
        # ... and the array stands in the graph's middle.
        mid = (figs[0]["frame"][0] + figs[0]["frame"][2]) / 2.0
        assert abs(mid - width / 2.0) <= 0.06 * width, mid


    @pytest.mark.release
    def test_compact_rows_of_squares_touch(self):
        """BUGS.md "mdsshepard, separate: the array of panels is about 8%
        smaller than Stata's" (12dec2026): the array's box spreads spare
        height over its rows, which the fit took for the rows' own, so
        it stopped with the squares too small and the rows apart."""
        width = 1000
        figs2 = _panels_of(_measure("saved", {
            "by": "mpg, compact cols(7) title(A title, span) note(A note)", "aspectratio": "1"},
            tk._TWO, widths=(width,))[width])
        rows = sorted({(round(f["el"][1]), round(f["el"][3])) for f in figs2})
        assert len(rows) >= 3, rows
        for (t0, b0), (t1, b1) in zip(rows, rows[1:]):
            assert abs(t1 - b0) <= 4, rows
        # ... and the rows fill the graph's height (not stopped short).
        assert rows[-1][1] - rows[0][0] >= 0.80 * width / 1.6667, rows


@pytest.mark.release
@pytest.mark.parametrize("mode", _MODES)
class TestSmallMargin:
    @pytest.mark.parametrize("pid,margin,units", [
        ("Y15", "small", 2.3), ("Y16", "zero", 3.5)])
    def test_array_grows(self, mode, pid, margin, units):
        """The array is larger on every side by the scheme's graph margin
        (3.5) less the one given (small 1.2, zero 0)."""
        base = _probe("Y11d")["rects"][3]
        got = _probe(pid)["rects"][3]
        assert abs((base["x"] - got["x"]) / _U - units) < 0.02
        plain = _panels_of(_measure(mode, {"by": "foreign"})[1400])
        small = _panels_of(_measure(mode, {
            "by": "foreign, graphregion(margin(%s))" % margin})[1400])
        W = plain[0]["grid"][2] - plain[0]["grid"][0]
        want = units * 0.6 / 100.0 * W
        dl = min(f["frame"][0] for f in plain) - min(f["frame"][0] for f in small)
        dr_ = max(f["frame"][2] for f in small) - max(f["frame"][2] for f in plain)
        dt = min(f["frame"][1] for f in plain) - min(f["frame"][1] for f in small)
        # Flipped (DECISIONS D66, the maintainer's ruling of 01nov2026):
        # 2 px at the 96-px size; the graph is one picture, its axes'
        # room scales with the drawn width, and the tolerance with it.
        k = W / 720.0 * 4.5 / 4.0
        for d in (dl, dr_, dt):
            # 2.5 px at the 96-px size (margin(zero): 24.4 of 29.4 px).
            assert abs(d - want) <= 2.5 * k, (dl, dr_, dt, want)


# ---------------------------------------------------------------------------
# VF-6: every panel in a row has the same plot-region width.  Measured
# (by_layout_truth.json Y17, scatter price weight, ylabel(, format(%15.2fc))
# by(rep78)): twoway's plot regions are equally wide in every column, the
# shared y labels outside the first column's region.
# ---------------------------------------------------------------------------
# The test data hold no price, so mpg stands in: the formatted labels
# ("40.00") still widen the first column's left side.
_Y17 = ([tk._p("scatter")],
        {"by": "rep78", "ylabel": ", format(%15.2fc)"})

_EQUAL_CASES = [pytest.param(m, w, marks=() if (m, w) == ("saved", 1000)
                             else pytest.mark.release)
                for m in _MODES for w in (1400, 1000, 760)]


def _rows_of(panels):
    rows = {}
    for f in panels:
        rows.setdefault(round(f["frame"][1]), []).append(f)
    return list(rows.values())


class TestEqualPanels:
    def test_fixture(self):
        ws = sorted({r["w"] for r in _probe("Y17")["rects"][3:]
                     if r["fill"] == "#ffffff" and r["h"] > 500})
        assert ws and max(ws) - min(ws) < 1, ws

    @pytest.mark.parametrize("mode,width", _EQUAL_CASES)
    def test_frames_equal_across_a_row(self, mode, width):
        plots, go = _Y17
        figs = _panels_of(_measure(mode, go, plots, (width,))[width])
        assert len(figs) == 5
        for row in _rows_of(figs):
            w = [f["frame"][2] - f["frame"][0] for f in row]
            assert max(w) - min(w) <= 1, w

    @pytest.mark.parametrize("mode", _MODES)
    def test_axis_cells(self, mode):
        """One dash_by_yaxis_<r> cell per panel row, on the row's shared
        y range, left of the panels; no panel draws its own y axis.  The
        cell reaches over its panel's left margin and paints no fill
        there (BUGS.md 13dec2026: it hid half of an x tick label at the
        axis's start)."""
        plots, go = _Y17
        for by in (go["by"], go["by"] + ", graphregion(color(gs13))"):
            grid, _r, _n = _built(mode, dict(go, by=by), plots)
            panels = tk._panels(grid)
            cells = [tk._cell(grid, "dash_by_yaxis_%d" % r) for r in (0, 1)]
            assert all(c is not None for c in cells), cells
            for r, c in enumerate(cells):
                assert tk._cell_side(grid, c) == "left"
                row = [p for p in panels if tk._axis_drawn(p, "x") is not None]
                assert c[0].y_range is panels[3 * r].y_range
                (ax,) = c[0].left
                assert ax.formatter is not None
                assert c[0].border_fill_alpha == 0, c[0].border_fill_alpha
                assert c[0].background_fill_alpha == 0
            assert not any(a.visible for p in panels for a in p.yaxis)
            if by == go["by"]:
                # BUGS.md 11dec2026: a panel's canvas reaches over the
                # room between the panels (BokehJS keeps an axis's end
                # tick labels inside the canvas; twoway lets them run
                # into that room), paints no fill there and keeps its
                # place by a negative margin.
                for p in panels:
                    st = dict(p.styles or {})
                    assert p.border_fill_alpha == 0, p.border_fill_alpha
                    e = p._dash_by_reach
                    assert e > 0 and st.get("margin-left") == "-%dpx" % e \
                        and st.get("margin-right") == "-%dpx" % e \
                        and st.get("min-width") == "calc(100%% + %dpx)" \
                        % (2 * e)
                    assert p.min_border_left == 2 * e
        # Every row or none (BUGS.md "Under by() with rescaled y axes,
        # the lone panel of a last row has its y axis away from it"):
        # where a row's panels each draw their own y axis, the last
        # row's lone panel keeps its own too.
        grid, _r, _n = _built(mode, dict(go, by="rep78, yrescale cols(2)"),
                              plots)
        panels = tk._panels(grid)
        assert len(panels) == 5
        assert all(tk._cell(grid, "dash_by_yaxis_%d" % r) is None
                   for r in (0, 1, 2))
        assert all(any(a.visible for a in p.yaxis) for p in panels)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", _MODES)
    def test_stacked_view_restores(self, mode):
        """Stacked (400 px), each panel shows its own y axis again and the
        axis cells hide."""
        plots, go = _Y17
        figs = _measure(mode, go, plots, (400,))[400]
        panels = _panels_of(figs)
        assert all(f["axes"] for f in panels)
        assert not [f for f in figs if f["name"].startswith("dash_by_yaxis")
                    and f["el"][2] - f["el"][0] > 0]


# ---------------------------------------------------------------------------
# D86 (S3 batch 4): the shared y title takes twoway's place and its gap to
# the y labels.  Measured (by_layout_truth.json, stcolor 5400 x 3240):
# twoway draws the title's baseline 0.699 of its size into a box as wide
# as its size, against the graph margin (Y11d 192.11 at 112.56 from the
# margin's 113.4; Y16 margin(zero) 78.71), and its y labels' left edge a
# by_indiv margin (113.4, none under compact: Y04b) and a room of a third
# of the labels' size plus 0.662 units at by()'s size multiplier past the
# box (Y11d, Y22 by(rep78), Y25 labsize(large)); over two panel rows too
# (Y01, Y22, Y23).
# ---------------------------------------------------------------------------
#: Headless Chrome: the y title's and the first column's top y label's
#: dark ink (each channel under 60) on every canvas, and the same texts
#: of twoway's SVG (``TW``: the fixture's records) laid out by the same
#: Chrome's own font metrics on the graph region's box, in page px.
_YTITLE_JS = r"""
<script>
function rect(el){const r=el.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}
function canvases() {
  const cs = [];
  const walk = (root) => { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot);
    if (el.tagName === 'CANVAS') cs.push(el); } };
  walk(document);
  return cs;
}
function ink(reg) {
  const out = {n: 0, x0: 1e9, x1: -1e9};
  for (const c of canvases()) {
    const r = c.getBoundingClientRect();
    if (!(r.width > 0)) continue;
    const sc = c.width / r.width;
    const x0 = Math.max(0, Math.floor((reg[0] - r.left) * sc));
    const x1 = Math.min(c.width, Math.ceil((reg[2] - r.left) * sc));
    const y0 = Math.max(0, Math.floor((reg[1] - r.top) * sc));
    const y1 = Math.min(c.height, Math.ceil((reg[3] - r.top) * sc));
    if (x1 <= x0 || y1 <= y0) continue;
    let d = null;
    try { d = c.getContext('2d').getImageData(x0, y0, x1 - x0, y1 - y0).data; }
    catch (e) { continue; }
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const i = ((y - y0) * (x1 - x0) + (x - x0)) * 4;
      if (d[i + 3] > 200 && d[i] < 60 && d[i + 1] < 60 && d[i + 2] < 60) {
        const px = r.left + x / sc;
        out.n++; out.x0 = Math.min(out.x0, px); out.x1 = Math.max(out.x1, px + 1 / sc);
      }
    }
  }
  return out;
}
addEventListener('load', () => setTimeout(() => {
  let g = null;
  const visit = (v) => {
    if (!v || g) return;
    if (v.model && v.el && (v.model.tags || []).includes('dash_graph_region')) { g = rect(v.el); return; }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  const s = (g[2] - g[0]) / TW.w;
  const ctx = document.createElement('canvas').getContext('2d');
  const m = (t) => { ctx.font = (t.size * s) + 'px Helvetica'; ctx.textAlign = t.rot ? 'center' : 'right';
                     return ctx.measureText(t.t); };
  const t = TW.title, l = TW.label;
  const mt = m(t), ml = m(l);
  const tx = g[0] + t.x * s, ty = g[1] + t.y * s, lx = g[0] + l.x * s, ly = g[1] + l.y * s;
  const tw = {title: [tx - mt.actualBoundingBoxAscent, tx + mt.actualBoundingBoxDescent],
              label: lx - ml.actualBoundingBoxLeft};
  const mid = (tw.title[1] + tw.label) / 2, half = mt.width / 2, fs = l.size * s;
  const got = {title: ink([g[0], ty - half - 6, mid, ty + half + 6]),
               label: ink([mid, ly - 1.6 * fs, lx + 3 * s * TW.w / 1400, ly + 0.6 * fs])};
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, g, tw, got}), '*');
}, 3000));
</script>
"""

class TestTheYTitleRoom:
    """_dash_by_ytitle_room's lengths, in nominal px at the width scale."""

    def _cells(self, axis=True, left=True):
        from bokeh.models import LinearAxis, Plot, Title
        yt = Plot(name="dash_by_ytitle")
        yt.add_layout(Title(text="Mileage (mpg)", text_font_size="10pt"),
                      "left")
        kids = [(yt, 0, 1, 1, 1)]
        if axis:
            ax = Plot(name="dash_by_yaxis_0")
            ax.add_layout(LinearAxis(major_label_text_font_size="8.5pt"),
                          "left")
            kids.append((ax, 0, 2, 1, 1))
        if left:
            kids.append((Plot(name="dash_by_l2title"), 0, 0, 1, 1))
        kids.append((Plot(name="dash_by_xtitle"), 1, 2, 1, 2))
        return yt, kids

    def test_the_lengths(self):
        T = dr.OptionTranslator
        s = 10 * T.PX_PER_PT
        reach = (dr._DASH_BOKEH_ASCENT_EM - dr._DASH_TW_BASELINE_EM) * s
        own = s + reach - (1 + dr._DASH_TITLE_LINE_EXCESS) * s
        a, b = dr._DASH_BY_YLABEL_ROOM
        for axis, room, pad in (
                (True, own + 13 + a * 8.5 * T.PX_PER_PT
                 + b * T.PT_PER_RS * T.PX_PER_PT * 0.85, 3),
                (False, own, 0)):
            yt, kids = self._cells(axis=axis)
            assert dr._dash_by_ytitle_room(kids, 13, 0.85) is yt
            whole = int(room)
            assert yt.min_border_right == whole and yt._dash_by_mb
            assert yt.styles["margin-left"] == \
                "calc(-%.4gpx * var(--dash-by-k, 1))" % reach
            assert yt.styles["margin-right"] == \
                "calc(%.4gpx * var(--dash-by-k, 1) - %gpx)" % (
                    room - whole, pad)
            assert yt.styles["min-width"] == "max-content"
            # The cell left of the title stacks above it; the x title's,
            # under the panels, does not.
            z = {str(c[0].name): (c[0].styles or {}).get("z-index")
                 for c in kids}
            assert z["dash_by_l2title"] == "1" and z["dash_by_xtitle"] is None
        # Measured: twoway's baseline 0.699 of the size in, BokehJS's 0.92.
        assert abs(reach / s - 0.2207) < 0.001

    def test_no_title_cell(self):
        from bokeh.models import Plot
        assert dr._dash_by_ytitle_room([(Plot(), 0, 0)], 13, 0.85) is None


class TestTheOuterAxisSpan:
    """D80 batch 9: the outer y axis's span from its labels to the plot
    region (twoway's tick and tickgap) and the panels' unrounded
    borders, in nominal px at the width scale."""

    def _axis(self, **kw):
        from bokeh.models import LinearAxis
        kw = {"major_label_text_font_size": "10pt", "major_tick_out": 5,
              "major_tick_in": 0, "major_label_standoff": 5, **kw}
        ax = LinearAxis(**kw)
        ax._dash_scheme_look = {"tick_length": 5.333, "tickgap": 2.667}
        return ax

    def test_the_span(self):
        # The scheme's unrounded tick and tickgap; a labgap() moves it
        # by its own px; a tlength() of its own is its whole px.
        assert dr._dash_by_tw_span(self._axis()) == (5.333 + 2.667, 10.0)
        ax = self._axis()
        ax.major_label_standoff = 8
        assert dr._dash_by_tw_span(ax)[0] == pytest.approx(11.0)
        ax = self._axis()
        ax.major_tick_out = 9
        assert dr._dash_by_tw_span(ax)[0] == pytest.approx(9 + 2.667)
        ax = self._axis(major_label_text_font_size="0pt")
        assert dr._dash_by_tw_span(ax) is None

    def test_the_standoff(self):
        from bokeh.models import Plot
        ax = self._axis()
        ax._dash_by_span1 = dr._dash_by_tw_span(ax)
        # by()'s 0.85 since: the font and the whole-px tick.
        ax.major_label_text_font_size = "8.5pt"
        ax.major_tick_out = 4
        cell = Plot(name="dash_by_yaxis_0")
        cell.add_layout(ax, "left")
        other = Plot(name="dash_by_ytitle")
        assert dr._dash_by_yaxis_span([(cell, 0, 1), (other, 0, 0)]) == [ax]
        st = 8.0 * 0.85 - 4
        assert ax._dash_ws_exact == {"major_label_standoff": (
            pytest.approx(st), dr._DASH_BY_YAXIS_FRAME_PX)}
        assert ax.major_label_standoff == int(round(st))
        # A cell axis with no record is left alone.
        bare = Plot(name="dash_by_yaxis_1")
        bare.add_layout(self._axis(), "left")
        assert dr._dash_by_yaxis_span([(bare, 1, 1)]) == []

    def test_the_label_room(self):
        T = dr.OptionTranslator
        a, b = dr._DASH_BY_YLABEL_ROOM
        assert dr._dash_by_ylabel_room(8.5, 0.85) == pytest.approx(
            a * 8.5 * T.PX_PER_PT + b * T.PT_PER_RS * T.PX_PER_PT * 0.85)
        assert dr._dash_by_ylabel_room(8.5, "x") == pytest.approx(
            a * 8.5 * T.PX_PER_PT + b * T.PT_PER_RS * T.PX_PER_PT)

    def test_exact_spacing(self):
        fig = type("F", (), {"_dash_by_indiv": (3.5, 3.5, 1.2, 1.2)})()
        u = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
        assert dr._dash_by_spacing(fig, {}) == (int(round(2.4 * u)),
                                                int(round(7 * u)))
        assert dr._dash_by_spacing(fig, {}, exact=True) == (
            pytest.approx(2.4 * u), pytest.approx(7 * u))

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_width_scale_reads_them(self, mode):
        """The grid's width scale draws each panel's border from twoway's
        margin (stcolor 3.5 units, 13.44 px), every one alike, and the
        outer axis's standoff from its exact length less its frame
        pixel."""
        from bokeh.models import CustomJS
        grid, _r, _n = _built(mode, {"by": "foreign"})
        cbs = [c for cbl in grid.js_property_callbacks.values() for c in cbl
               if isinstance(c, CustomJS)
               and c.code == dr._DASH_WIDTH_SCALE_JS] or [
            c for m in grid.references() for cbl in getattr(
                m, "js_property_callbacks", {}).values() for c in cbl
            if isinstance(c, CustomJS) and c.code == dr._DASH_WIDTH_SCALE_JS]
        entries = cbs[0].args["entries"]
        u = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
        panels = tk._panels(grid)
        got = {(id(e[0]), e[1]): e[2:] for e in entries}
        for p in panels:
            assert got[(id(p), "min_border_left")][:2] == [
                pytest.approx(3.5 * u), "int"]
            right = got[(id(p), "min_border_right")]
            assert right[:2] == [pytest.approx(3.5 * u), "int"]
            # Flipped (the merger's report on D80 batch 9): the last
            # column's right border no longer gives up the stacking
            # ruler's pixel, which drew its plot region 1 px wider than
            # its row's (test_by_row_frames_browser.py 3col_ar1: 433.23,
            # 433.23 and 434.23 px at 1400 px); every border alike.
            # (the panel's reach over the room beside it, a fixed number
            # of px added after the scale)
            assert right[2:] == [-p._dash_by_reach]
        (cell,) = [c[0] for c in grid.children if str(getattr(
            c[0], "name", "")).startswith("dash_by_yaxis_")]
        ax = cell.left[0]
        st = got[(id(ax), "major_label_standoff")]
        assert st == [pytest.approx(ax._dash_ws_exact[
            "major_label_standoff"][0]), "int", 1.0]


#: dash's spelling of each probe (the test data hold mpg, weight, foreign
#: and rep78, as auto does).
_YTITLE_CASES = {
    "Y11d": {"by": "foreign"},
    "Y01": {"by": "foreign, total"},
    "Y22": {"by": "rep78"},
    "Y23": {"by": "foreign, cols(1)"},
    "Y25": {"by": "foreign", "ylabel": ", labsize(large)"},
}


@pytest.mark.release
@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("pid", sorted(_YTITLE_CASES))
def test_y_title_and_its_gap_as_twoway(mode, pid):
    """BUGS.md "Under by(), dash's shared y title sits about 0.027 of the
    graph's width left of twoway's" (D86).  At 1400 and 760 px the y
    title's ink starts and ends within 1.5 px of twoway's, and the first
    column's top y label's ink starts within 1.5 px of twoway's, so the
    gap between them is twoway's (before: at 1400 px, Y11d's title 35.4 ..
    62.4 against twoway's 28.5 .. 56.3, its labels from 96.4 against
    101.6)."""
    import json as _json
    import by_axes_keys_browser_helpers as kb
    p = _probe(pid)
    (title,) = [t for t in p["texts"] if t.get("rot")]
    labs = [t for t in p["texts"] if t.get("anchor") == "end"]
    x0 = min(t["x"] for t in labs)
    label = min((t for t in labs if abs(t["x"] - x0) < 0.5),
                key=lambda t: t["y"])
    tw = {"w": p["canvas"]["w"], "title": title, "label": label}
    js = _YTITLE_JS.replace("TW.", "DASH_TW.").replace(
        "<script>", "<script>\nconst DASH_TW = %s;" % _json.dumps(tw), 1)
    spec = tk._spec([tk._graph("g1", tk._ONE, _YTITLE_CASES[pid],
                               title=False)], scheme="stcolor")
    got = kb._measure(mode, spec, js, (1400, 760))
    # BokehJS 3.8 draws a one-line text box 2 px taller than 3.9 at every
    # width (_DASH_TITLE_LINE_EXCESS's note: 23 against 21 px), above the
    # baseline, so its title and the labels after it sit 2 px further
    # right (measured 20nov2026: 31.0 and 104.9 against 29.0 and 102.9 at
    # 1400 px; 18.5 and 58.5 against 16.5 and 56.5 at 760).
    import bokeh
    old = tuple(int(v) for v in bokeh.__version__.split(".")[:2]) < (3, 9)
    extra = 2.0 if old else 0.0
    bad = []
    for w in (1400, 760):
        r = got[w]
        t, lab = r["got"]["title"], r["got"]["label"]
        if not (t["n"] and lab["n"]):
            bad.append("%d px: no ink %s" % (w, r["got"]))
            continue
        want = (r["tw"]["title"][0], r["tw"]["title"][1], r["tw"]["label"])
        have = (t["x0"] - extra, t["x1"] - extra, lab["x0"] - extra)
        if max(abs(a - b) for a, b in zip(want, have)) > 1.5:
            bad.append("%d px: title %.1f .. %.1f, labels from %.1f; "
                       "twoway's %.1f .. %.1f, %.1f"
                       % ((w,) + have + want))
    assert not bad, bad


# GW-5: xoverhangs.  Measured (by_layout_truth.json): Y18 (by(foreign)
# xoverhangs) exports Y19's rects (twoway ignores overhangs under by());
# sizing_truth.json overhang_x0/x1 a long first label moving the left edge
# in by 138 units and the right by 80 of 3,960.
# ---------------------------------------------------------------------------
_LONG = '2000 "a very long label" 5000'


def _figures(mode, go):
    """Every plot figure of one graph (its panels under by())."""
    spec = tk._spec([tk._graph("g1", tk._ONE, go, title=False)])
    roots, _n, _o = tk._build(mode, spec, data=tr._data())
    return [m for r in roots for m in r.references()
            if type(m).__name__ == "figure"]


@pytest.mark.parametrize("mode", _MODES)
class TestOverhangs:
    def test_ignored_under_by(self, mode):
        p = _truth()["probes"]
        assert p["Y18"]["rects"] == p["Y19"]["rects"]
        a = _figures(mode, {"by": "foreign", "xlabel": _LONG,
                            "xoverhangs": "xoverhangs"})
        b = _figures(mode, {"by": "foreign", "xlabel": _LONG})
        sides = ("min_border_left", "min_border_right", "min_border_top",
                 "min_border_bottom")
        assert [[getattr(f, s) for s in sides] for f in a] == \
            [[getattr(f, s) for s in sides] for f in b]

    def test_end_labels_per_side(self, mode):
        """Each side follows its own end label: the long first label
        raises the left, the one-letter last label leaves the right."""
        (f,) = _figures(mode, {"xlabel": '2000 "a very long label" 3000 "b" '
                                         '5000 "c"',
                               "xoverhangs": "xoverhangs"})
        (g,) = _figures(mode, {"xlabel": '2000 "a very long label" 3000 "b" '
                                         '5000 "c"'})
        assert (f.min_border_left or 0) > (g.min_border_left or 5)
        assert (f.min_border_right or 5) == (g.min_border_right or 5) or \
            (f.min_border_right or 0) < (f.min_border_left or 0) / 4


@pytest.mark.parametrize("mode", _MODES)
class TestTheOuterYAxisSize:
    """The row's outer y axis cell (WP-41 VF-6) draws its tick labels at
    the panels' size: by()'s multiplier (0.85 for two panels) applies to
    it as to the panels, as twoway draws one size for every tick label
    (figure_geometry_truth.json G_by_stcolor: 9.57 pt, x and y alike)."""

    def test_the_tick_labels_match_the_panels(self, mode):
        grid, _r, _n = _built(mode, {"by": "foreign"})
        panels = tk._panels(grid)
        cells = [c[0] for c in grid.children
                 if str(getattr(c[0], "name", "") or "").startswith(
                     "dash_by_yaxis_")]
        assert cells
        want = panels[0].xaxis[0].major_label_text_font_size
        for cell in cells:
            assert cell.left[0].major_label_text_font_size == want


@pytest.mark.parametrize("mode", _MODES)
class TestCompactPanels:
    """WP-41 41-05 pair 1: by(foreign, compact) under s2color.  Measured
    (figure_geometry_truth.json P1, 3960 x 2880): the plot regions touch
    (353.80 .. 2106.47, 2106.47 .. 3859.02) and each is outlined at the
    axis lines' width (stroke-width 4.90 for both, 1.73 px at 1400)."""

    def test_the_panels_touch_and_are_outlined_as_the_axes(self, mode):
        figs = _panels_of(_measure(mode, {"by": "foreign, compact"},
                                   scheme="s2color")[1400])
        assert len(figs) == 2
        a, b = sorted(figs, key=lambda f: f["frame"][0])
        assert abs(b["frame"][0] - a["frame"][2]) <= 1, (a, b)
        k = 1400.0 / 3960.0
        for f in figs:
            assert f["ol"] == pytest.approx(4.90 * k, abs=0.1), f
            assert f["alw"] == pytest.approx(4.90 * k, abs=0.1), f


def _fg(pid):
    """One probe of test/fixtures/figure_geometry_truth.json."""
    import json
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fixtures", "figure_geometry_truth.json")) as fh:
        return json.load(fh)["probes"][pid]


def _fg_rects(pid, fill, width=1400.0):
    """The probe's rects of *fill*, in px at *width*: ``[x, y, w, h]``."""
    p = _fg(pid)
    k = width / p["canvas"]["w"]
    return sorted([[r["x"] * k, r["y"] * k, r["w"] * k, r["h"] * k]
                   for r in p["rects"] if r["fill"] == fill
                   and r["w"] < 0.9 * p["canvas"]["w"]])


@pytest.mark.parametrize("mode", _MODES)
class TestTheBandsAsTwoway:
    """WP-41 41-05 (shots5): scatter mpg weight, by(foreign) under stcolor
    at 1400 x 840, against twoway's (figure_geometry_truth.json
    G_by_stcolor): the plot regions 618 px tall (75.3 .. 693.3), each label
    strip 1.2 units (by_indiv's top) below the graph margin (39.5), and
    the panels 7 units apart (58.8 px: by_indiv's 3.5 a side)."""

    def test_the_bands(self, mode):
        figs = _panels_of(_measure(mode, {"by": "foreign"})[1400])
        assert len(figs) == 2
        a, b = sorted(figs, key=lambda f: f["frame"][0])
        tw = _fg_rects("G_by_stcolor", "#ffffff")
        strips = _fg_rects("G_by_stcolor", "#f0f0f0")
        got_h = a["frame"][3] - a["frame"][1]
        assert abs(got_h - tw[0][3]) <= 0.02 * tw[0][3], (a, tw)
        assert abs(a["strips"][0]["box"][1] - strips[0][1]) <= 2, (a, strips)
        gap = b["frame"][0] - a["frame"][2]
        want = tw[1][0] - (tw[0][0] + tw[0][2])
        assert abs(gap - want) <= 2, (gap, want)


@pytest.mark.parametrize("mode", _MODES)
class TestAspectArrayCentred:
    """WP-41 41-05 pair 5: scatter mpg weight, aspectratio(1) by(foreign)
    under stcolor at 1400 x 840.  twoway centres the array of square
    panels in the height they leave (figure_geometry_truth.json P5: the
    strips' top 64.1 px, the plot regions 99.9 .. 669.4)."""

    def test_the_array_is_centred(self, mode):
        figs = _panels_of(_measure(mode, {"by": "foreign",
                                          "aspectratio": "1"})[1400])
        strips = _fg_rects("P5", "#f0f0f0")
        a = sorted(figs, key=lambda f: f["frame"][0])[0]
        assert abs(a["strips"][0]["box"][1] - strips[0][1]) <= 3, (
            a, strips)


def test_a_label_past_the_plot_region_is_drawn_into_the_margin():
    """BUGS.md 12dec2026: a figure with marker labels has its canvas
    reach over the graph region's right margin (it ended 1 px past the
    plot region and cut "Buick Opel" to "B", where twoway draws the label
    to the graph's edge), its right border wider by the margin's px so
    the plot region stays; a figure with no label is left as it was."""
    def fig_of(opts):
        plots = copy.deepcopy(tk._ONE)
        plots[0]["options"] = dict(plots[0].get("options") or {}, **opts)
        spec = tk._spec([tk._graph("g", plots, {})])
        roots, _n, _o = tk._build("saved", spec, data=tr._data())
        (fig,) = [m for r in roots for m in r.references()
                  if type(m).__name__ == "figure"]
        return fig
    plain, lab = fig_of({}), fig_of({"mlabel": "rep78"})
    assert "margin-right" not in dict(plain.styles or {})
    st = dict(lab.styles or {})
    assert st.get("margin-right", "").startswith("-") \
        and st.get("max-width") == "none", st
    assert lab.min_border_right > (plain.min_border_right or 5) + 5

