"""Helpers of ``test/test_legend_span_browser.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_legend_span_browser`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
#: by(): every legend and titled box (page px) and the by() grid's own box:
#: the GridBox nearest above the by() legend cell (inside the GridPlot,
#: without its toolbar).
_BY_JS = r"""
<script>
function rect(el){const r=el.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom];}
// Flipped (WP-45 GW-6): the graph is the grid's graph region box, the
// scheme's graph margin (its CSS padding) included, where it was the grid.
function gbox(v){for(let q=v;q!=null;q=q.parent){if(q.model&&q.el&&(q.model.tags||[]).includes('dash_graph_region'))return q.el;}return v.el;}
function state() {
  const boxes = [], pframes = [], prows = [], pcells = [];
  let grid = null, pgrid = null;
  const visit = (v, box) => {
    if (!v) return;
    if (v.model && v.model.type === 'GridBox') box = v;
    if (v.model && (v.model.name === 'dash_by_legend'
        || v.model.name === 'dash_by_clegend'
        || v.model.name === 'dash_by_plegend') && box) grid = rect(gbox(box));
    if (v.frame && v.model && !v.model.name && box && !pgrid) {
      pgrid = rect(gbox(box));
    }
    if (v.frame && v.model && !v.model.name && box) {
      pframes.push(v.frame.bbox.width);
      const cr0 = v.canvas_view.el.getBoundingClientRect();
      prows.push([cr0.top + v.frame.bbox.y0, cr0.top + v.frame.bbox.y1]);
      // WP-41 41-04: each panel's frame's top left corner (page px).
      pcells.push([cr0.left + v.frame.bbox.x0, cr0.top + v.frame.bbox.y0]);
    }
    // Flipped (WP-42 CV-3): dash's by() colour key was a ColorBar; twoway
    // draws swatches beside a z axis (CV-3): a key cell is read as the
    // key -- its length and "bar" the z axis's line, its "key" box the
    // swatches to the axis's labels and title, upright.
    if (v.frame && v.model && (v.model.tags || []).includes('dash_key_cell')) {
      const cr = v.canvas_view.el.getBoundingClientRect();
      const f = v.frame.bbox, yr = v.model.y_range;
      let am = null, ab = null, lx = null;
      for (const [m, rv] of v.renderer_views) {
        if ((m.type || '').endsWith('Axis')) { am = m; ab = rv.bbox; }
        if (m.type === 'Label' && rv.bbox) lx = rv.bbox.x1;
      }
      if (am && ab && yr && yr.end !== yr.start) {
        const yy = (z) => cr.top + f.y0 + (yr.end - z) / (yr.end - yr.start) * f.height;
        const y0 = yy(am.bounds[1]), y1 = yy(am.bounds[0]);
        const x0 = cr.left + f.x0,
          x1 = cr.left + Math.max(ab.x1, lx === null ? ab.x1 : lx);
        boxes.push({type: 'ColorBar', cell: v.model.name || '', text: '',
                    box: [x0, y0, x1, y1],
                    canvas: [cr.left, cr.top, cr.left + v.bbox.width,
                             cr.top + v.bbox.height],
                    frame: [cr.left + f.x0, cr.left + f.x1],
                    len: y1 - y0, key: [x0, y0, x1, y1],
                    bar: [cr.left + f.x1, y0, cr.left + f.x1, y1],
                    orient: 'vertical'});
      }
    }
    if (v.frame && v.renderer_views) {
      const cr = v.canvas_view.el.getBoundingClientRect();
      for (const [m, rv] of v.renderer_views) {
        const t = m.type || '';
        if (!m.visible) continue;
        if ((t === 'Legend' || t === 'ColorBar') && rv.bbox
            && rv.bbox.width > 0
            && (t === 'Legend' || m.name !== 'dash_by_label_box')) {
          const b = rv.bbox;
          boxes.push({type: t, cell: v.model.name || '', text: '',
                      box: t === 'Legend' ? rect(rv.el)
                        : [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1,
                           cr.top + b.y1],
                      canvas: [cr.left, cr.top, cr.left + v.bbox.width,
                               cr.top + v.bbox.height],
                      frame: [cr.left + v.frame.bbox.x0,
                              cr.left + v.frame.bbox.x1],
                      len: t === 'ColorBar' ? m.height : null,
                      // A colour key's box and its colour strip.
                      key: (t === 'ColorBar' && rv._inner_layout) ? (() => {
                        const b = rv._inner_layout.bbox;
                        return [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1,
                                cr.top + b.y1]; })() : null,
                      bar: (t === 'ColorBar' && rv._frame_view) ? (() => {
                        const b = rv._frame_view.bbox;
                        return [cr.left + b.x0, cr.top + b.y0, cr.left + b.x1,
                                cr.top + b.y1]; })() : null,
                      orient: t === 'ColorBar' ? m.orientation : null});
        } else if ((t === 'Title' || (t === 'Label'
                    && (v.model.name || '').startsWith('dash_by_')))
                   && m.text) {
          // A by() cell's Label too: r1title()/r2title() read upward
          // (WP-43 LT-19).
          rv.compute_geometry();
          const r = rv._rect; if (!r) continue;
          // The text's box about its anchor, turned by its angle (a y
          // title is turned a quarter).
          const a = r.angle || 0, ca = Math.cos(a), sa = Math.sin(a);
          const xs = [], ys = [];
          for (const lx of [-r.anchor.x * r.width, (1 - r.anchor.x) * r.width])
            for (const ly of [-r.anchor.y * r.height, (1 - r.anchor.y) * r.height]) {
              xs.push(r.sx + lx * ca - ly * sa + cr.left);
              ys.push(r.sy + lx * sa + ly * ca + cr.top);
            }
          boxes.push({type: t, cell: v.model.name || '', text: m.text,
                      box: [Math.min(...xs), Math.min(...ys),
                            Math.max(...xs), Math.max(...ys)],
                      canvas: [cr.left, cr.top, cr.right, cr.bottom],
                      frame: [cr.left + v.frame.bbox.x0,
                              cr.left + v.frame.bbox.x1],
                      // The outer edge of the panel's visible left axes.
                      yaxis: (() => { let x = null;
                        for (const [am, av] of v.renderer_views) {
                          if (!am.visible || !(v.model.left || []).includes(am)
                              || !(am.type || '').endsWith('Axis')) continue;
                          const b = av.bbox; if (!b || !(b.width > 0)) continue;
                          x = x == null ? b.x0 : Math.min(x, b.x0);
                        }
                        return x == null ? null : cr.left + x; })()});
        }
      }
    }
    for (const c of (v.child_views || [])) visit(c, box);
  };
  for (const v of Object.values(Bokeh.index)) visit(v, null);
  if (!grid) grid = pgrid;
  // The panels plus their axes: the union of the grid's panel figures
  // (every child not named dash_by_*).
  let panels = null, pright = null, preach = 0;
  const gv = (() => { let f = null; const look = (v) => { if (!v || f) return;
    if (v.model && v.model.type === 'GridBox' && (v.child_views || []).some(
      (k) => k.model && (k.model.name === 'dash_by_legend'
        || k.model.name === 'dash_by_clegend'
        || k.model.name === 'dash_by_plegend'))) { f = v; return; }
    for (const c of (v.child_views || [])) look(c); };
    for (const v of Object.values(Bokeh.index)) look(v); return f; })();
  if (gv) {
    let yt = null;
    for (const k of gv.child_views || []) {
      const nm = (k.model && k.model.name) || '';
      if (nm === 'dash_by_ytitle') { yt = k; continue; }
      // WP-41 VF-6: a row's outer y axis cell is the panels' own axis.
      // Flipped (WP-45 GW-6): the stacking ruler closes the panels on the
      // right, as twoway's panels reach the graph region's edge.
      if (nm.startsWith('dash_by_') && !nm.startsWith('dash_by_yaxis_')
          && nm !== 'dash_by_ruler') continue;
      const r = rect(k.el);
      if (!(r[2] > r[0])) continue;
      // A panel's element reaches over the room on its right by its
      // negative margin and paints nothing there (preach, page px).
      if (!nm) preach = Math.max(preach, -Math.min(
        parseFloat(getComputedStyle(k.el).marginRight) || 0, 0));
      if (nm !== 'dash_by_ruler') pright = pright == null ? r[2] : Math.max(pright, r[2]);
      panels = panels == null ? r : [Math.min(panels[0], r[0]),
        Math.min(panels[1], r[1]), Math.max(panels[2], r[2]),
        Math.max(panels[3], r[3])];
    }
    // Flipped (WP-45 GW-6): twoway's panels start one y-title size right
    // of the y title's cell (by_text_truth.json bp40: 113.4 + 112.56 of
    // 5400), not at dash's y labels.
    const tm = yt && (yt.model.left || []).find((t) => t && t.type === 'Title' && t.text);
    if (panels && tm) {
      const fs = String(tm.text_font_size || ''), fn = parseFloat(fs);
      panels[0] = Math.min(panels[0], rect(yt.el)[0] + (/pt$/.test(fs) ? fn * 4 / 3 : fn));
    }
  }
  return {grid, boxes, panels, pright, preach, pframes, prows, pcells};
}
addEventListener('load', () => setTimeout(() => {
  const wide = state();
  document.body.style.width = '700px';
  for (const v of Object.values(Bokeh.index)) v.after_resize();
  dispatchEvent(new Event('resize'));
  setTimeout(() => {
    parent.postMessage('DASHPROBE' + JSON.stringify(
      {W: innerWidth, wide, narrow: state()}), '*');
  }, 2500);
}, 3000));
</script>
"""


def _anchored_edge(box, anchor):
    """The x of *box*'s edge an SVG text-anchor names (start: left, end:
    right, middle: its centre)."""
    return {"end": box[2], "middle": (box[0] + box[2]) / 2.0}.get(
        anchor, box[0])
