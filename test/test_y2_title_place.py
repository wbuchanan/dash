"""S3 batch 17 (BUGS.md "A second y axis's title sits 8 to 16 px nearer
the plot than twoway's"): a right-hand y title read upward is drawn where
twoway draws it.

Measured (scripts/extract_legend_column_truth.do, legend_column_truth.json
y2_1 and y2_2; the image pairs y2-title-1 and y2-title-2, with
legend(off) beside them): twoway writes the title rotate(-90) at the plot
region's middle (y2_1: 1269.59 against the region's 1269.53 units; y2_2:
1099.06 against 1099.06) with its baseline 240 units times scale() right
of the plot region (239.97 and 479.99), its box the left title's box
mirrored: beside the labels' box at the title gap.  BokehJS draws a
quarter-turned axis title from one end (AxisView._draw_axis_label: a
numeric orientation anchors the text's start at the axis's middle and its
line's centre on the standoff), so dash's title began at the plot's
middle and sat half its line nearer the labels: at 528 px 8 px up and
7 px in at scale(1), 15 px up and 11 px in at scale(2).  The page's
document_ready script ``dash_axis_title_up`` (``_DASH_AXIS_TITLE_UP_JS``,
added by ``_dash_axis_title_up_hook``) draws such a title centred along
its axis with its line's inner edge on the standoff, in the room BokehJS
lays out for it.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import by_grid_helpers as tg  # noqa: E402
import by_axes_keys_helpers as bk_h  # noqa: E402
import legend_column_helpers as lc  # noqa: E402

MODES = ("saved", "served")
_COL = lc._COL
_MAGENTA = '"Y2", color("255 0 255")'


def _title(row):
    return [t for t in row["texts"] if t["text"] == "Y2"][0]


class TestTwowayRule:
    """twoway's right-hand title: at the plot region's middle, its
    baseline 240 units times scale() right of the plot region."""

    @pytest.mark.parametrize("key, s", [("y2_1", 1.0), ("y2_2", 2.0)])
    def test_the_place(self, key, s):
        row = _COL[key]
        assert row["rc"] == 0 and row["lines"] == []
        t, p = _title(row), row["plot"]
        assert t["rotate"] == -90.0 and t["anchor"] == "middle"
        assert abs(t["y"] - (p["top"] + p["bottom"]) / 2.0) < 0.1
        assert abs(t["x"] - p["right"] - 240.0 * s) < 0.1


def _figure(mode, go):
    return lc._figure(mode, go, lc._Y2P)


class TestTheHook:
    """The script is added to a page only where a right-hand y title reads
    upward, in both modes and both saved layouts."""

    @pytest.mark.parametrize("mode", MODES)
    def test_the_hook(self, mode):
        for go, n in (({"ytitle2": '"Y2"'}, 1),
                      ({"ytitle2": '"Y2"', "scale": "2"}, 1),
                      ({"ytitle2": '"Y2", orientation(horizontal)'}, 0),
                      ({"ytitle2": '"Y2", box'}, 0)):
            fig = _figure(mode, go)
            hooks = dr._dash_axis_title_up_hook([fig])
            assert len(hooks) == n, go
            for h in hooks:
                assert h.name == "dash_axis_title_up"
                assert h.code == dr._DASH_AXIS_TITLE_UP_JS
                assert not h.args
        # One y axis on the left only: nothing to draw.
        fig = lc._figure(mode, {})
        assert dr._dash_axis_title_up_hook([fig]) == []
        assert dr._dash_axis_title_up_hook([]) == []

    @pytest.mark.parametrize("where", ("auto", "bs", "served"))
    def test_wired_in_every_page(self, where):
        from bokeh.io import curdoc
        for go, n in (({"ytitle2": '"Y2"'}, 1), ({}, 0)):
            g = dict(lc._BGO, **go)
            spec = bk_h._spec([bk_h._graph("g1", lc._Y2P if go else lc._B, g,
                                       title=False)], scheme="s2color")
            if where == "served":
                _roots, _notes, doc = bk_h._build("served", spec)
                hooks = doc.callbacks._js_event_callbacks.get(
                    "document_ready", [])
                got = sum(getattr(h, "name", "") == "dash_axis_title_up"
                          for h in hooks)
            else:
                spec["build_options"]["layout"] = where
                tag = next(bk_h._SEQ)
                a = os.path.join(bk_h._TMP, "y2t_%d.json" % tag)
                b = os.path.join(bk_h._TMP, "y2td_%d.json" % tag)
                with open(a, "w") as fh:
                    json.dump(spec, fh)
                with open(b, "w") as fh:
                    json.dump(tg._data(), fh)
                try:
                    page = dr.DashRenderer(a, b).render()
                finally:
                    curdoc().clear()
                got = page.count('"dash_axis_title_up"')
            assert got == n, (where, go, got)

    def test_the_draw_exists_in_the_bundle(self):
        import bokeh
        path = os.path.join(os.path.dirname(bokeh.__file__), "server",
                            "static", "js", "bokeh.min.js")
        with open(path, encoding="utf-8") as fh:
            js = fh.read()
        # The script finds AxisView through Bokeh.Models.LinearAxis's
        # default_view and wraps the method that paints the title.
        for name in ("_draw_axis_label(", "_axis_label_view", "default_view",
                     "get_label_angle_heuristic(", "axis_label_text",
                     "axis_label_standoff_mode", "base_font_size",
                     "x_anchor", "y_anchor", "request_paint("):
            assert name in js, name
        rows = [r for r in dr._DASH_BOKEH_INTERNALS
                if r[1].startswith("_dash_axis_title_up_hook")]
        assert len(rows) == 1 and rows[0][2].endswith(
            "TestTheHook::test_the_draw_exists_in_the_bundle")


#: The frame and the magenta ink on the plot's primary canvas, in page CSS
#: px (test-only use of BokehJS view internals).
_MAGENTA_JS = r"""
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
  const c = hit.canvas_view.primary.canvas, cr = c.getBoundingClientRect();
  const r = c.width / cr.width;
  const img = c.getContext("2d").getImageData(0, 0, c.width, c.height);
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const d = img.data;
  for (let j = 0; j < img.height; j++) {
    for (let i = 0; i < img.width; i++) {
      const p = 4 * (j * img.width + i);
      if (d[p + 3] > 200 && d[p] > 180 && d[p + 1] < 120 && d[p + 2] > 180) {
        x0 = Math.min(x0, i); x1 = Math.max(x1, i + 1);
        y0 = Math.min(y0, j); y1 = Math.max(y1, j + 1);
      }
    }
  }
  return JSON.stringify({
    frame: [e.left + f.left, e.top + f.top, e.left + f.right, e.top + f.bottom],
    ink: [cr.left + x0 / r, cr.top + y0 / r, cr.left + x1 / r, cr.top + y1 / r]});
})()
"""


def _measure(page, w):
    import range_probe
    with range_probe.RangeProbe(page, timeout=120) as p:
        p._send("Emulation.setDeviceMetricsOverride",
                {"width": w, "height": 900, "deviceScaleFactor": 1,
                 "mobile": False})
        p._eval("window.__dashOld = true")
        p._send("Page.reload", {})
        p._wait_for("!window.__dashOld && (" + range_probe._READY_JS + ")")
        p.wait_settled(6)
        out = json.loads(p._eval(_MAGENTA_JS))
        assert p.js_errors() == []
    return out


@pytest.mark.release
@pytest.mark.skipif(lc._chrome() is None, reason="headless Chrome is not "
                    "installed (set DASH_CHROME); a skip is not a pass")
class TestTheTitleInChrome:
    """Headless Chrome at 528 px (the fixture's 5.5-inch graph at 96 px an
    inch), saved and served: the title's ink is centred on the frame's
    middle within 1.5 px (it began at the middle, 8 px off at scale(1),
    15 at scale(2)), and its outer edge (twoway's baseline, the text
    having no descender) lies right of the frame by twoway's 240 units
    times scale(): 33 px against 32 at scale(1); 70 against 64 at
    scale(2), inside D89's 2% of the graph's width (10.6 px): the box
    starts where the room BokehJS lays out for the tick labels and the
    standoff ends, as the left title's does (image pair at scale(2),
    legend(off): dash's left title ink 51-69 px from the frame, twoway's
    54-72; its right one now 51-70, twoway's 45-63, for twoway draws its
    right text 32 units times scale() nearer than the left's mirror).
    legend(off) draws the same; Bokeh 3.8 and 3.9 alike."""

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("scale, key, off_px", [
        ("1", "y2_1", 2.0), ("2", "y2_2", 7.5)])
    def test_the_title_place(self, mode, scale, key, off_px, tmp_path):
        w = 528
        u = w / 3960.0  # px per SVG unit
        row = _COL[key]
        want = (_title(row)["x"] - row["plot"]["right"]) * u
        for legend in ("", "off"):
            go = {"scale": scale, "ytitle2": _MAGENTA}
            if legend:
                go["legend"] = legend
            got = _measure(lc._chrome_page(
                mode, go, str(tmp_path), "y2t_%s_%s" % (scale, legend)), w)
            fr, ink = got["frame"], got["ink"]
            mid = (fr[1] + fr[3]) / 2.0
            assert abs((ink[1] + ink[3]) / 2.0 - mid) < 1.5, (legend, got)
            assert ink[0] > fr[2], (legend, got)
            assert abs(ink[2] - fr[2] - want) <= off_px, (legend, want, got)


def _label_figure(go):
    return lc._figure("saved", go, lc._Y2P)


class TestUprightTickLabels:
    """BUGS.md "A y axis's tick labels turned upright end or begin at
    their tick" (12dec2026): the page's document_ready script
    ``dash_axis_label_mid`` (``_DASH_AXIS_LABEL_MID_JS``, added by
    ``_dash_axis_label_mid_hook``) centres each such label on its tick,
    as twoway does (pairs ctl-y2-vertical, shewhart-plain)."""

    def test_the_hook(self):
        # (s2color, the fixture's scheme, turns both y axes' labels
        # upright itself: the flat cases say so on both.)
        flat = ", angle(horizontal)"
        for go, n in (({}, 1),
                      ({"ylabel": flat, "ylabel2": ", angle(vertical)"}, 1),
                      ({"ylabel": ", angle(90)", "ylabel2": flat}, 1),
                      ({"ylabel": flat, "ylabel2": flat,
                        "xlabel": ", angle(vertical)"}, 0),
                      ({"ylabel": ", angle(45)", "ylabel2": flat}, 0),
                      ({"ylabel": flat, "ylabel2": flat}, 0)):
            hooks = dr._dash_axis_label_mid_hook([_label_figure(go)])
            assert len(hooks) == n, go
            for h in hooks:
                assert h.name == "dash_axis_label_mid"
                assert h.code == dr._DASH_AXIS_LABEL_MID_JS
                assert not h.args
        assert dr._dash_axis_label_mid_hook([]) == []

    def test_the_draw_exists_in_the_bundle(self):
        import bokeh
        path = os.path.join(os.path.dirname(bokeh.__file__), "server",
                            "static", "js", "bokeh.min.js")
        with open(path, encoding="utf-8") as fh:
            js = fh.read()
        for name in ("_draw_oriented_labels(", "get_label_text_heuristics(",
                     "vertical_align", "default_view", "request_paint("):
            assert name in js, name
        rows = [r for r in dr._DASH_BOKEH_INTERNALS
                if r[1].startswith("_dash_axis_label_mid_hook")]
        assert len(rows) == 1 and rows[0][2].endswith(
            "TestUprightTickLabels::test_the_draw_exists_in_the_bundle")

    @pytest.mark.release
    @pytest.mark.skipif(lc._chrome() is None, reason="headless Chrome is "
                        "not installed (set DASH_CHROME); a skip is not a "
                        "pass")
    @pytest.mark.parametrize("opt", ("ylabel", "ylabel2"))
    def test_a_label_is_centred_on_its_tick(self, opt, tmp_path):
        """One magenta label on each axis in turn, flat and upright: the
        upright ink's middle is the flat ink's (BokehJS centres a flat
        label on its tick) within 1.5 px; it lay 20 px off."""
        mid = {}
        for word in ("horizontal", "vertical"):
            go = {opt: '20.123456, angle(%s) labcolor("255 0 255")' % word}
            got = _measure(lc._chrome_page(
                "saved", go, str(tmp_path), "ylm_%s_%s" % (opt, word)), 528)
            mid[word] = (got["ink"][1] + got["ink"][3]) / 2.0
        assert abs(mid["vertical"] - mid["horizontal"]) < 1.5, mid
