"""
test_by_axes_keys_browser.py -- by()'s shared axes and the panel label's
box in a browser (WP-30 P1.15c).

test_by_axes_keys.py reads the models; here headless Chrome draws both
modes' pages under their own Content Security Policy.  The stacked view:
at 1400 px the right panel's y axis is hidden and the axis titles are in
their cells; when the grid narrows to one column (the page body is set to
375 px and a resize is dispatched) every panel's axes and titles show and
the cells hide; widened again, twoway's layout returns -- with no CSP
violation.  Each width change lays the grid out at once and waits for the
hook to flip the title cells, since virtual time renders no frames.  The label box: each panel's ``dash_by_label_box`` spans its
frame and ends on its top edge, drawn in the scheme's fill (s2color), and
under s1color its outline is black.  The save button writes one file.
Without Chrome these tests skip, as test_by_scales_chrome.py's do.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import responsive_probe  # noqa: E402
import test_by_axes_keys as bk  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

#: Wide, narrowed and widened again: the panels' axes and the title
#: cells, read from the document's models; CSP violations collected.
_STACK_JS = r"""
<script>
const V = [];
addEventListener('securitypolicyviolation', e => V.push(e.violatedDirective));
function state() {
  const doc = Bokeh.documents[0];
  const ms = [...(doc._all_models ? doc._all_models.values()
                                  : doc.all_models)];
  const ax = ms.filter(m => m.type && m.type.endsWith('Axis'));
  const cells = ms.filter(m => m.name === 'dash_by_ytitle'
                               || m.name === 'dash_by_xtitle');
  return {axes: ax.length, vis: ax.filter(a => a.visible).length,
          titled: ax.filter(a => a.visible && a.axis_label).length,
          cells: cells.map(c => c.visible)};
}
// A new body width: BokehJS lays the roots out from a ResizeObserver,
// which fires only when a frame renders -- and Chrome's virtual time runs
// timers without rendering frames.  after_resize() is that observer's
// handler, so calling it lays the grid out at once; the resize event is
// the one the stacking hook listens for.
function width(w) {
  document.body.style.width = w;
  for (const v of Object.values(Bokeh.index)) v.after_resize();
  dispatchEvent(new Event('resize'));
}
// Each step waits for the stacking hook to act -- the title cells, which
// only the hook shows and hides, flip -- polled every 250 ms for up to
// 2.5 s.
function settle(from, then, left) {
  const now = state();
  if (now.cells.join() !== from.cells.join() || left <= 0) {
    then(now); return;
  }
  setTimeout(() => settle(from, then, left - 250), 250);
}
addEventListener('load', () => setTimeout(() => {
  const wide = state();
  width('375px');
  settle(wide, (narrow) => {
    width('');
    settle(narrow, (again) => {
      parent.postMessage('DASHPROBE' + JSON.stringify(
        {W: innerWidth, wide, narrow, again, V}), '*');
    }, 2500);
  }, 2500);
}, 3000));
</script>
"""

#: Each panel's frame and its label box, and the canvas pixels inside the
#: box (left of the label) and on its top edge.
_BOX_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const rgb = (ctx, x, y) => {
    const r = window.devicePixelRatio || 1;
    return [...ctx.getImageData(Math.round(x * r), Math.round(y * r),
                                1, 1).data].slice(0, 3);
  };
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.name !== 'dash_by_label_box') continue;
        const f = v.frame.bbox, b = rv.bbox;
        const ctx = v.canvas_view.primary.ctx;
        out.push({frame: [f.x0, f.y0, f.x1, f.y1],
                  box: [b.x0, b.y0, b.x1, b.y1],
                  fill: rgb(ctx, b.x0 + 4, b.y0 + b.height / 2),
                  edges: [[rgb(ctx, b.x0 - 0.5, b.y0 + b.height / 2),
                           rgb(ctx, b.x0 + 0.5, b.y0 + b.height / 2)],
                          [rgb(ctx, b.x1 - 0.5, b.y0 + b.height / 2),
                           rgb(ctx, b.x1 + 0.5, b.y0 + b.height / 2)],
                          [rgb(ctx, b.x0 + 4, b.y0 - 0.5),
                           rgb(ctx, b.x0 + 4, b.y0 + 0.5)],
                          [rgb(ctx, b.x0 + 4, b.y1 - 0.5),
                           rgb(ctx, b.x0 + 4, b.y1 + 0.5)]]});
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}),
                     '*');
}, 3000));
</script>
"""


# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release


def _page(mode, spec):
    if mode == "saved":
        tag = next(bk._SEQ)
        a = os.path.join(bk._TMP, "b_%d.json" % tag)
        b = os.path.join(bk._TMP, "bd_%d.json" % tag)
        with open(a, "w") as fh:
            json.dump(spec, fh)
        with open(b, "w") as fh:
            json.dump(bk.tg._data(), fh)
        return bk.dr.DashRenderer(a, b).render()
    from bokeh.embed import file_html
    from bokeh.resources import INLINE
    _roots, _n, owner = bk._build(mode, spec)
    return file_html(owner, INLINE, "served")


def _measure(mode, spec, js, widths=(1400,)):
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", js)
    try:
        return responsive_probe.measure_many(_page(mode, spec), widths)
    finally:
        mp.undo()


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestInChrome:
    def test_stacking(self, mode):
        """1400 px: the right panel's y axis hidden, no panel axis titled,
        the title cells shown; one column: every axis and title shown and
        the cells hidden; wide again: restored; no CSP violation."""
        spec = bk._spec([bk._graph("g1", bk._ONE, {"by": "foreign"},
                                   title=False)], scheme="s2color")
        both = _measure(mode, spec, _STACK_JS, (1400, 375))
        got = both[1400]
        # A phone-width page loads stacked.
        # WP-41 VF-6: the row's outer y axis cell adds one Axis model
        # (5 where 4 were), visible though its cell hides when stacked.
        assert both[375]["wide"]["vis"] == 5 and both[375]["V"] == []
        assert both[375]["wide"]["cells"] == [False, False]
        assert got["V"] == []
        wide, narrow, again = got["wide"], got["narrow"], got["again"]
        assert wide["axes"] == 5 and wide["vis"] == 3
        assert wide["titled"] == 0 and wide["cells"] == [True, True]
        assert narrow["vis"] == 5 and narrow["titled"] == 4
        assert narrow["cells"] == [False, False]
        assert again == wide

    def test_label_box(self, mode):
        """Each box spans its panel's frame and ends on its top edge, in
        s2color's fill; under s1color its outline is black all round."""
        spec = bk._spec([bk._graph("g1", bk._ONE, {"by": "foreign"},
                                   title=False),
                         bk._graph("g2", bk._ONE, {"by": "foreign",
                                                   "scheme": "s1color"},
                                   title=False)], scheme="s2color")
        out = _measure(mode, spec, _BOX_JS)[1400]["out"]
        assert len(out) == 4
        fills = set()
        for rec in out:
            f, b = rec["frame"], rec["box"]
            assert abs(b[0] - f[0]) <= 1 and abs(b[2] - f[2]) <= 1, rec
            assert abs(b[3] - f[1]) <= 1, rec
            fills.add(tuple(rec["fill"]))
        assert (217, 230, 235) in fills          # s2color #D9E6EB
        assert (229, 218, 165) in fills          # s1color #E5DAA5
        s1 = [r for r in out if tuple(r["fill"]) == (229, 218, 165)]
        for rec in s1:
            # Each edge, sampled either side of its line, is drawn darker
            # than the fill: the outline is there all round.
            for pair in rec["edges"]:
                assert min(sum(px) for px in pair) < sum(rec["fill"]) - 150, \
                    rec

    def test_save_button(self, mode):
        """The grid's one save button writes one named file."""
        from bokeh.models import GridPlot, SaveTool
        spec = bk._spec([bk._graph("g1", bk._TWO, {"by": "foreign"})])
        roots, _n, _o = bk._build(mode, spec)
        grids = [m for r in roots for m in r.references()
                 if isinstance(m, GridPlot)
                 and any(getattr(c[0], "name", "") == "dash_by_legend"
                         for c in m.children)]
        assert len(grids) == 1
        saves = [t for t in grids[0].toolbar.tools
                 if isinstance(t, SaveTool)]
        assert len(saves) == 1 and saves[0].filename


#: S3 batch 15 (BUGS.md "Under s2color the toolbar's PNG of a by() graph
#: cuts ink reaching into the graph margin"): each by() cell's ink on the
#: page against each save button's PNG.  For every ``dash_by_*`` cell (the
#: ruler and the legend, whose text is DOM, aside) the rect of its canvas,
#: clipped to the by() grid's box (the page clips there, overflow hidden);
#: in it, the dark pixels (on a 1 px grid of page px) of every canvas on
#: the page, and of each GridPlot save source's export('png') -- the
#: SaveTool's parent, the PNG its button writes -- as a count and the box
#: they span.
_PNG_INK_JS = r"""
<script>
function canv(root, out) { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) canv(el.shadowRoot, out);
    if (el.tagName === 'CANVAS') out.push(el); } return out; }
function dark(d, i) { return d[i + 3] > 200 && d[i] < 60 && d[i + 1] < 60 && d[i + 2] < 60; }
function ink(hit) { let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const k of hit) { const [x, y] = k.split(',').map(Number); n++;
    x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return {n, box: n ? [x0, y0, x1, y1] : null}; }
function onPage(reg) {
  const hit = new Set();
  for (const c of canv(document, [])) {
    const r = c.getBoundingClientRect(); if (!(r.width > 0)) continue;
    const sc = c.width / r.width;
    const x0 = Math.max(0, Math.floor((reg[0] - r.left) * sc)), x1 = Math.min(c.width, Math.ceil((reg[2] - r.left) * sc));
    const y0 = Math.max(0, Math.floor((reg[1] - r.top) * sc)), y1 = Math.min(c.height, Math.ceil((reg[3] - r.top) * sc));
    if (x1 <= x0 || y1 <= y0) continue;
    const d = c.getContext('2d').getImageData(x0, y0, x1 - x0, y1 - y0).data;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const px = Math.floor(r.left + x / sc), py = Math.floor(r.top + y / sc);
      if (px >= reg[0] && px < reg[2] && py >= reg[1] && py < reg[3]
          && dark(d, ((y - y0) * (x1 - x0) + (x - x0)) * 4)) hit.add(px + ',' + py); }
  }
  return ink(hit);
}
function inPng(c, g, reg) {
  const ctx = c.getContext('2d'), W = c.width, H = c.height;
  const sx = W / (g[2] - g[0]), sy = H / (g[3] - g[1]);
  const x0 = Math.max(0, Math.floor((reg[0] - g[0]) * sx)), x1 = Math.min(W, Math.ceil((reg[2] - g[0]) * sx));
  const y0 = Math.max(0, Math.floor((reg[1] - g[1]) * sy)), y1 = Math.min(H, Math.ceil((reg[3] - g[1]) * sy));
  const hit = new Set();
  if (x1 > x0 && y1 > y0) {
    const d = ctx.getImageData(x0, y0, x1 - x0, y1 - y0).data;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const px = Math.floor(g[0] + x / sx), py = Math.floor(g[1] + y / sy);
      if (px >= reg[0] && px < reg[2] && py >= reg[1] && py < reg[3]
          && dark(d, ((y - y0) * (x1 - x0) + (x - x0)) * 4)) hit.add(px + ',' + py); }
  }
  return ink(hit);
}
addEventListener('load', () => setTimeout(() => { let out;
  try {
    const doc = Bokeh.documents[0];
    const ms = [...(doc._all_models ? doc._all_models.values() : doc.all_models)];
    const named = (m) => /^dash_by_/.test(m.name || '');
    const grid = ms.find((m) => m.type === 'GridPlot' && m.children.some((c) => named(c[0])));
    const b = Bokeh.index.find_one(grid).el.getBoundingClientRect();
    const cells = {};
    for (const c of grid.children) {
      const m = c[0];
      if (!named(m) || m.name === 'dash_by_ruler' || m.name === 'dash_by_legend') continue;
      const v = Bokeh.index.find_one(m);
      if (v == null || v.canvas_view == null) continue;
      const r = v.canvas_view.el.getBoundingClientRect();
      if (!(r.width > 0 && r.height > 0)) continue;
      cells[m.name] = [Math.max(r.left, b.left), Math.max(r.top, b.top),
                       Math.min(r.right, b.right), Math.min(r.bottom, b.bottom)];
    }
    const page = {};
    for (const [k, reg] of Object.entries(cells)) page[k] = onPage(reg);
    const pngs = [], seen = new Set();
    for (const sm of ms.filter((m) => m.type === 'SaveTool')) {
      const sv = Bokeh.index.find_one(sm);
      if (sv == null || sv.parent == null || sv.parent.model.type !== 'GridPlot'
          || seen.has(sv.parent)) continue;
      seen.add(sv.parent);
      const g0 = sv.parent.el.getBoundingClientRect(), g = [g0.left, g0.top, g0.right, g0.bottom];
      const c = sv.parent.export('png').canvas;
      const got = {};
      for (const [k, reg] of Object.entries(cells)) got[k] = inPng(c, g, reg);
      pngs.push(got);
    }
    out = {page, pngs};
  } catch (e) { out = {err: String(e)}; }
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}), '*');
}, 3000));
</script>
"""

#: The by() graphs whose PNG is checked: s2color and stcolor, the first
#: strip at 9 o'clock (its label left of the y axis, in the margin), and
#: a legend below the panels.
_PNG_CASES = {
    "s2color": (bk._ONE, {"by": "foreign"}, "s2color"),
    "s2color_pos9": (bk._ONE, {"by": "foreign",
                               "subtitle": ", position(9)"}, "s2color"),
    "stcolor": (bk._ONE, {"by": "foreign"}, "stcolor"),
    "s2color_legend": (bk._TWO, {"by": "foreign"}, "s2color"),
}


@pytest.mark.parametrize("mode", ("saved", "served"))
@pytest.mark.parametrize("case", sorted(_PNG_CASES))
def test_the_png_holds_the_pages_ink(mode, case):
    """The toolbar's PNG holds every by() cell's ink the page shows, at
    1400 and 760 px: in each cell's canvas rect its dark pixels within
    10% of the page's and spanning the page's box, each side within 1 px
    (before: the PNG clipped each cell at its layout box and the cells at
    the grid's padding edge, 35.6 px in at 1400 px under s2color, where
    the page clips only at the grid's outer border -- the x title and
    the note lost their lower part, the y title its leftmost 2 px and the
    9 o'clock label its left 17 px)."""
    plots, go, scheme = _PNG_CASES[case]
    spec = bk._spec([bk._graph("g1", plots, go, title=False)],
                    scheme=scheme)
    bad = []
    for width, got in sorted(_measure(mode, spec, _PNG_INK_JS,
                                      (1400, 760)).items()):
        out = got["out"]
        assert "err" not in out, out
        assert out["pngs"] and "dash_by_xtitle" in out["page"], out
        for i, png in enumerate(out["pngs"]):
            for k, page in sorted(out["page"].items()):
                got_k = png[k]
                if abs(got_k["n"] - page["n"]) > 0.1 * page["n"]:
                    bad.append("%d px, PNG %d, %s: %d dark px, the page's %d"
                               % (width, i, k, got_k["n"], page["n"]))
                if page["box"] and (got_k["box"] is None or max(
                        abs(a - b) for a, b in zip(got_k["box"],
                                                   page["box"])) > 1):
                    bad.append("%d px, PNG %d, %s: ink spans %s, the "
                               "page's %s" % (width, i, k, got_k["box"],
                                              page["box"]))
    assert not bad, bad


#: S3 batch 17 (BUGS.md "A lone graph's graphregion(lcolor()) outline is
#: missing from the toolbar's PNG"): the graph region box's CSS outline
#: as the page draws it (its computed width, offset and colour) and, in
#: each PNG -- the box's own export('png') (what scripts/corpus/pairs.py
#: reads) and each save button's (its SaveTool's parent, a GridPlot) --
#: the pixels of the outline's band, mapped from the page's box, that are
#: in its colour (each channel within 40).
_OUTLINE_PNG_JS = r"""
<script>
function band(c, g, b, w) {
  const ctx = c.getContext('2d'), W = c.width, H = c.height;
  const sx = W / (g[2] - g[0]), sy = H / (g[3] - g[1]);
  const x0 = Math.round((b[0] - g[0]) * sx), x1 = Math.round((b[2] - g[0]) * sx);
  const y0 = Math.round((b[1] - g[1]) * sy), y1 = Math.round((b[3] - g[1]) * sy);
  const t = Math.max(1, Math.round(w * sx));
  const d = ctx.getImageData(0, 0, W, H).data;
  let n = 0, area = 0;
  for (let y = Math.max(0, y0); y < Math.min(H, y1); y++)
    for (let x = Math.max(0, x0); x < Math.min(W, x1); x++) {
      if (x >= x0 + t && x < x1 - t && y >= y0 + t && y < y1 - t) continue;
      area++;
      const i = (y * W + x) * 4;
      if (d[i + 3] > 200 && Math.abs(d[i] - COL[0]) <= 40
          && Math.abs(d[i + 1] - COL[1]) <= 40
          && Math.abs(d[i + 2] - COL[2]) <= 40) n++;
    }
  return {n, area};
}
let COL = [0, 0, 0];
addEventListener('load', () => setTimeout(() => { let out;
  try {
    const doc = Bokeh.documents[0];
    const ms = [...(doc._all_models ? doc._all_models.values() : doc.all_models)];
    const box = ms.find((m) => (m.tags || []).includes('dash_graph_region'));
    const v = Bokeh.index.find_one(box);
    const cs = getComputedStyle(v.el);
    COL = cs.outlineColor.match(/[0-9.]+/g).slice(0, 3).map(Number);
    const r = v.el.getBoundingClientRect(), b = [r.left, r.top, r.right, r.bottom];
    const w = parseFloat(cs.outlineWidth);
    const pngs = [band(v.export('png').canvas, b, b, w)];
    for (const sm of ms.filter((m) => m.type === 'SaveTool')) {
      const sv = Bokeh.index.find_one(sm);
      if (sv == null || sv.parent == null || sv.parent.model.type !== 'GridPlot') continue;
      const g0 = sv.parent.el.getBoundingClientRect();
      pngs.push(band(sv.parent.export('png').canvas,
                     [g0.left, g0.top, g0.right, g0.bottom], b, w));
    }
    out = {style: cs.outlineStyle, width: w, offset: parseFloat(cs.outlineOffset),
           colour: COL, pngs};
  } catch (e) { out = {err: String(e)}; }
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}), '*');
}, 3000));
</script>
"""


@pytest.mark.parametrize("mode", ("saved", "served"))
@pytest.mark.parametrize("scheme", ("s2color", "stcolor"))
def test_a_lone_graphs_png_holds_its_outline(mode, scheme):
    """A lone graph's graphregion(lcolor(black)): the page draws a solid
    black outline inside the graph region box's edge (BUGS.md, measured
    21nov2026: 19522 dark px on the page at 1400 px, 9866 in the PNG), and
    the toolbar's PNG -- the save button's and the box's own -- now holds
    it: at 1400 and 760 px at least 98% of the band's pixels are black
    (before: none were; the band held the graph region's fill)."""
    spec = bk._spec([bk._graph("g1", bk._ONE,
                               {"graphregion": "lcolor(black)"},
                               title=False)], scheme=scheme)
    bad = []
    for width, got in sorted(_measure(mode, spec, _OUTLINE_PNG_JS,
                                      (1400, 760)).items()):
        out = got["out"]
        assert "err" not in out, out
        assert out["style"] == "solid" and out["colour"] == [0, 0, 0], out
        assert out["width"] >= 1 and out["offset"] == -out["width"], out
        # The box's own PNG and the save button's (one GridPlot).
        assert len(out["pngs"]) == 2, out
        for i, png in enumerate(out["pngs"]):
            if png["n"] < 0.98 * png["area"]:
                bad.append("%d px, PNG %d: %d of the band's %d px black"
                           % (width, i, png["n"], png["area"]))
    assert not bad, bad
