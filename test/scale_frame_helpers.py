"""Helpers of ``test/test_scale_frame.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scale_frame`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import range_probe  # noqa: E402
#: The graph's box and the frame's [top, left, bottom, right], in page
#: CSS px (test-only use of BokehJS view internals): the Plot view is
#: found under the root views Bokeh.index holds.  Flipped (WP-45 GW-6):
#: the graph's box was the figure view's own bbox, inside the graph
#: region box that draws the scheme's margin round it (so the margin was
#: never seen, SCALE_FRAME_KNOWN's GW-6 intercept rows); it is that box
#: (tagged dash_graph_region) when the page has one.
_INSETS_JS = r"""
(() => {
  const seen = new Set();
  let hit = null;
  const walk = (v) => {
    if (!v || seen.has(v) || hit) return;
    seen.add(v);
    if (v.model && (v.model.type === "Plot" || v.model.type === "Figure")
        && v.frame) { hit = v; return; }
    for (const k of ["child_views", "renderer_views"]) {
      const c = v[k];
      if (!c) continue;
      const xs = typeof c.values === "function" ? [...c.values()]
        : (Array.isArray(c) ? c : []);
      for (const x of xs) walk(x);
    }
  };
  for (const v of Object.values(Bokeh.index)) walk(v);
  if (!hit) return null;
  const e = hit.el.getBoundingClientRect(), f = hit.frame.bbox;
  let g = e;
  for (let q = hit.parent; q != null; q = q.parent) {
    if (q.model && q.el && (q.model.tags || []).includes("dash_graph_region")) {
      g = q.el.getBoundingClientRect(); break;
    }
  }
  return JSON.stringify([g.top, g.left, g.bottom, g.right,
                         e.top + f.top, e.left + f.left, e.top + f.bottom,
                         e.left + f.right].map(Math.round));
})()
"""


class _ScaleProbe(range_probe.RangeProbe):
    def viewport(self, w, h):
        """Set the page to *w* x *h* CSS px and reload it."""
        self._send("Emulation.setDeviceMetricsOverride",
                   {"width": w, "height": h, "deviceScaleFactor": 1,
                    "mobile": False})
        self._eval("window.__dashOld = true")
        self._send("Page.reload", {})
        self._wait_for("!window.__dashOld && (" + range_probe._READY_JS
                       + ")")


def _spec(plots, go):
    g = {"name": "g1"}
    g.update(go)
    b = {"layout": "auto", "link": "", "filter": "", "theme": "",
         "scheme": "s2color", "session_scheme": "", "title": "",
         "subtitle": "", "registry": "g1", "tabs": "",
         "filter_position": "top", "csv": "0", "level": "95",
         "formats": {}, "limits": {}}
    return {"graphs": [{"plots": plots, "graph_options": g, "if_expr": "",
                        "in_expr": ""}], "kpis": [], "build_options": b}
