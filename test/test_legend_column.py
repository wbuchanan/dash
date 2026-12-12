"""S3 batch 5 (BUGS.md "Under scale(2), twoway widens the plot column
leftward for a legend wider than the plot; dash's plot region keeps its
linear inset"): twoway's columns when a legend above or below the plot
needs a wider plot column than the graph leaves.

Measured (scripts/extract_legend_box_truth.do, legend_box_truth.json
sb_*; scripts/extract_legend_column_truth.do, legend_column_truth.json):
the plot column needs the legend's estimated width plus 1.2 relative
units (times scale()) a side; when that and the side columns' natural
widths are more than the graph less its region's margin, every column is
drawn the same share of its natural width, the share that fills the
graph, and the legend is the plot column less its 1.2 units a side.  The
y title on the left stays where it is drawn without the legend (the
labels move with the plot region); a second y axis's labels and title
move with the plot region.  dash draws the share
(``_dash_column_share``) from twoway's estimate of the legend
(``_dash_legend_fit``) and its own estimate of each side's panels
(``_dash_side_room``), narrowing a side through its outer y title's
standoff (``_dash_side_shrink``) so the title stays and the labels move
with the frame.
"""
import json
import os
import re
import sys

import pytest

from legend_column_helpers import (  # noqa: E402,F401
    _AUTO_LABELS, _B, _BGO, _COL, _HERE, _Y2P, _chrome, _chrome_page,
    _figure, _load)
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import by_axes_keys_helpers as bk  # noqa: E402

MODES = ("saved", "served")



_BOX = _load("legend_box_truth.json")

#: The graph's width and s2color's graph region margin, 3.5 relative
#: units of 28.8 SVG units (720 an inch, the 4-inch side).
_W, _M, _RS = 3959.88, 3.5 * 28.8, 28.8
_G = _W - 2 * _M
_TEXTS = ("Mileage (mpg)", "Fitted values")


def _legend_rect(row):
    """The legend's box (x0, x1): the white rect stroked black."""
    rs = row["rects"]
    for a, b in zip(rs, rs[1:]):
        if a["style"] == "fill:#FFFFFF" and "stroke:#000000" in b["style"]:
            return a["x"], a["x"] + a["w"]
    raise AssertionError("no legend box")


def _estimate(row, k):
    """twoway's natural width of the legend of *row* at scale(*k*): its
    key texts' estimates (``_dash_tw_text_em``) times their size, plus
    the scaled box margins and keys and the unscaled key and column gaps
    (sb_1's box less its texts' estimates; checked against sb_1_5)."""
    texts = [t["text"] for t in row["texts"]
             if t["anchor"] == "start" and t["text"] != "N"]
    assert len(texts) == 2, texts
    ems = sum(dr._dash_tw_text_em(t) for t in texts)
    return k * _FIXED_K + _FIXED + k * 99.99 * ems


#: The legend's unscaled part: two key gaps of 60 and a column gap of
#: 140 SVG units (legend_place_truth.json gaps_*, by_scale), and the
#: scaled part sb_1 leaves.
_FIXED = 260.0
_FIXED_K = (_legend_rect(_BOX["sb_1"])[1] - _legend_rect(_BOX["sb_1"])[0]
            - _FIXED - 99.99 * sum(dr._dash_tw_text_em(t) for t in _TEXTS))


def _natural(row1, side):
    """A side column's natural width at scale(1): the plot's edge from
    the graph region's margin."""
    p = row1["plot"]
    return p["left"] - _M if side == "left" else _W - _M - p["right"]


#: (row, its scale(1) twin, k, fixture): every measured row.
_ROWS = [("sb_%s" % s, "sb_1", float(s.replace("_", ".")), _BOX)
         for s in ("1", "1_5", "1_75", "2", "2_5", "3")]
_ROWS += [("sb_wide", "sb_1", 1.0, _BOX), ("sb_vwide", "sb_1", 1.0, _BOX)]
_ROWS += [("%s_%d" % (c, k), "%s_1" % c, float(k), _COL)
          for c in ("y2", "noyt", "yh", "above") for k in (1, 2)]
# S3 batch 15: the y axis on the right, both on the left, the two swapped.
_ROWS += [("%s_%d" % (c, k), "%s_1" % c, float(k), _COL)
          for c in ("alt", "y2l", "y2sw") for k in (1, 2)]


class TestTwowayRule:
    def test_the_estimate(self):
        """The legend's estimate is sb_1_5's drawn box (it fits)."""
        x0, x1 = _legend_rect(_BOX["sb_1_5"])
        assert abs(_estimate(_BOX["sb_1_5"], 1.5) - (x1 - x0)) < 1.0

    @pytest.mark.parametrize("key, one, k, fx", _ROWS,
                             ids=[r[0] for r in _ROWS])
    def test_the_share(self, key, one, k, fx):
        """The plot region's edges and the legend's box, in SVG units,
        within 0.5 of twoway's: each column the share of its natural
        width that fills the graph."""
        row = fx[key]
        assert row["rc"] == 0 and row["lines"] == []
        left = k * _natural(fx[one], "left")
        right = k * _natural(fx[one], "right")
        bm = dr._DASH_LEGEND_FIT_RS * _RS * k
        est = _estimate(row, k)
        f = dr._dash_column_share(left, right, est + 2 * bm, _G)
        x0, x1 = _legend_rect(row)
        if f < 1:
            want_w = f * (est + 2 * bm) - 2 * bm
        else:
            want_w = est
        assert abs((x1 - x0) - want_w) < 0.5, (key, f, x1 - x0, want_w)
        if key == "sb_3":
            # The plot region is not drawn: its height went below zero.
            assert row["plot"]["left"] == x0
            return
        assert abs(row["plot"]["left"] - (_M + f * left)) < 0.5, key
        assert abs(row["plot"]["right"] - (_W - _M - f * right)) < 0.5, key
        # The legend is centred on the plot region.
        mid = (row["plot"]["left"] + row["plot"]["right"]) / 2
        assert abs((x0 + x1) / 2 - mid) < 0.5, key

    def test_a_fitting_legend_is_one(self):
        assert dr._dash_column_share(100.0, 0.0, 200.0, 400.0) == 1.0
        assert dr._dash_column_share(100.0, 50.0, 250.0, 400.0) == 1.0
        assert dr._dash_column_share(100.0, 100.0, 300.0, 400.0) == 0.8
        assert dr._dash_column_share(0.0, 0.0, 300.0, 0.0) == 1.0

    def test_the_titles(self):
        """The left y title stays where it is drawn without the legend;
        the second axis's labels and title move with the plot region."""
        def text(row, t, i=0):
            return [x for x in row["texts"] if x["text"] == t][i]
        for key in ("sb_2", "sb_2_5"):
            k = float(key[3:].replace("_", "."))
            y1 = text(_BOX["sb_1"], "Y")["x"]
            assert abs(text(_BOX[key], "Y")["x"] - (_M + k * (y1 - _M))) \
                < 0.5
        r1, r2 = _COL["y2_1"], _COL["y2_2"]
        off = text(r1, "Y2")["x"] - r1["plot"]["right"]
        assert abs(text(r2, "Y2")["x"] - r2["plot"]["right"] - 2 * off) \
            < 0.5



def _axis(fig, side):
    from bokeh.models import Axis
    return [m for m in getattr(fig, side) if isinstance(m, Axis)][0]


def _fit_width(fig):
    from bokeh.models import Legend
    lg = [m for m in fig.below if isinstance(m, Legend)][0]
    for ss in lg.stylesheets:
        if "dash_legend_fit" in (getattr(ss, "tags", None) or []):
            m = re.search(r"width:calc\(([0-9.e+]+)px", ss.css)
            return float(m.group(1))
    return None


class TestDrawn:
    @pytest.mark.parametrize("mode", MODES)
    def test_scale_2(self, mode):
        """Command B at scale(2): the y title's standoff gives the plot
        column twoway's share (sb_2: the plot's left edge 589.17 SVG
        units, 78.56 px of a 528-px graph, where its natural edge is
        680.75), and the legend is twoway's 3131.74 units (417.6 px)."""
        fig = _figure(mode, {"scale": "2"})
        ax = _axis(fig, "left")
        # Unchanged it is 2 px (1 px times scale(2)); twoway moves the
        # plot 91.58 units (12.2 px) left.
        assert -14 <= ax.axis_label_standoff <= -8, ax.axis_label_standoff
        w = _fit_width(fig)
        assert w is not None and abs(w - 3131.74 / 7.5) < 3, w

    @pytest.mark.parametrize("mode", MODES)
    def test_a_legend_that_fits(self, mode):
        """scale(1.5): the legend fits its plot column (sb_1_5), so
        nothing moves."""
        fig = _figure(mode, {"scale": "1.5"})
        assert _axis(fig, "left").axis_label_standoff == 2
        assert _fit_width(fig) is None

    @pytest.mark.parametrize("mode", MODES)
    def test_both_sides(self, mode):
        """A second y axis on the right (y2_2): both sides take the
        share."""
        plots = [bk._p("scatter"), bk._p("lfit", yaxis="2")]
        fig = _figure(mode, {"scale": "2", "ytitle2": '"Y2"'}, plots)
        assert _axis(fig, "left").axis_label_standoff < -8
        # Flipped (S3 batch 15, legend_column_truth.json y2_2, alt_2,
        # y2sw_2, sty2_2): twoway keeps the right side's labels and title
        # at their offsets from the plot region, so the right title's
        # standoff is no longer narrowed (it was below -8); the canvas
        # reaches past the graph region instead (TestTheReach).
        assert _axis(fig, "right").axis_label_standoff >= 0
        w = _fit_width(fig)
        x0, x1 = _legend_rect(_COL["y2_2"])
        # dash's second axis's title standoff is 10 px at scale(2) where
        # the first axis's is 2, so its side is estimated 86 px against
        # twoway's 77 and the share is 0.733 against twoway's 0.745.
        assert w is not None and abs(w - (x1 - x0) / 7.5) < 6, w


def _side_fit(go):
    """``(share, figure)``: the width a side legend's own stylesheet
    (``dash_legend_sidefit``) gives it over its natural box's, None when
    it has no such sheet -- three lines on auto's data (two-digit y labels, as measured) under stcolor,
    the legend in one row beside the plot, with graph options *go*."""
    from bokeh.models import Legend, Plot
    plots = [bk._p("line", y=y, sort="") for y in ("mpg", "headroom", "g10")]
    go = dict({"legend": 'rows(1) label(1 "drug = Placebo") '
                         'label(2 "drug = Other") label(3 "drug = NA")',
               "xtitle": '"Weight (lbs.)"'}, **go)
    spec = bk._spec([bk._graph("g1", plots, go, title=False)])
    roots, _notes, _o = bk._build("saved", spec)
    fig = [m for r in roots for m in r.references()
           if isinstance(m, Plot) and m.renderers][0]
    lg = [m for m in fig.right if isinstance(m, Legend)][0]
    T = dr.OptionTranslator
    fs = T.css_to_pt(lg.label_text_font_size) * T.PX_PER_PT
    gw, lg.glyph_width = lg.glyph_width, getattr(lg, "_dash_gw0",
                                                 lg.glyph_width)
    tr, sp, pw, bw = dr._dash_legend_tracks(lg, fs)
    lg.glyph_width = gw
    for ss in lg.stylesheets:
        if "dash_legend_sidefit" in (getattr(ss, "tags", None) or []):
            m = re.search(r"width:calc\(([0-9.e+]+)px", ss.css)
            return float(m.group(1)) / (sum(tr) + 2 * sp + pw + bw), fig
    return None, fig


class TestASideLegendUnderAWideTitle:
    """BUGS.md "A title wider than the plot does not narrow a legend
    beside it" (11dec2026).  Measured on twoway's pictures 720 px wide
    (stcolor; three lines of auto's data, the legend in one row at 3
    o'clock, its keys labelled drug = Placebo, drug = Other, drug = NA):
    a title, subtitle or note that is not spanned needs the plot's column
    its estimated width plus 1.2 relative units a side, and when that and
    the side columns' natural widths are more than the graph, every
    column is drawn the same share of its natural width, each key text
    whole from its column's start.  The first two keys start 168.5 px
    apart under title("Kaplan") (the plot's right edge at 248 px), 142.5
    px under "Kaplan Meier survival estimates" (313.5 px), and 133.5 px
    under "Kaplan Meier survival estimates and more" (355.5 px); the
    last title with span, 168.5 px."""

    @pytest.mark.parametrize("go, share", [
        ({"title": '"Kaplan"'}, None),
        ({"title": '"Kaplan Meier survival estimates"'}, 142.5 / 168.5),
        ({"title": '"Kaplan Meier survival estimates and more"'},
         133.5 / 168.5),
        ({"subtitle": '"Kaplan Meier survival estimates and more words"'},
         135.0 / 168.5),
        ({"note": '"Kaplan Meier survival estimates and more words than '
                  'fit in a small place"'}, 133.5 / 168.5),
        ({"title": '"Kaplan Meier survival estimates and more", span'},
         None),
        # A text is measured as drawn, not as typed (gsdesign's note,
        # BUGS.md 12dec2026: its tags are most of what is typed).
        ({"note": '"{txt:Ka} {txt:{&alpha}} = {res:.05}{txt:,} {txt:{&beta}}'
                  ' = {res:.8}{txt:,} {txt:{&delta}} = {res:1}{txt:,} '
                  '{txt:{&mu}{sub:0}} = {res:0}"'}, None)])
    def test_the_columns_take_twoways_share(self, go, share):
        got, fig = _side_fit(go)
        if share is None:
            assert got is None
            return
        assert got is not None and abs(got - share) < 0.04, (got, share)
        # The keys are drawn the share of their length too.
        lg = [m for m in fig.right if type(m).__name__ == "Legend"][0]
        assert abs(lg.glyph_width / lg._dash_gw0 - share) < 0.06


#: stcolor's graph (7.5 x 4.5 inches) and its graph region margin, 3.5
#: relative units of 32.4 SVG units (the 4.5-inch side).
_ST_W, _ST_M = 5400.0, 3.5 * 32.4


def _text(row, t, i=0):
    return [x for x in row["texts"] if x["text"] == t][i]


class TestTheSides:
    """S3 batch 15 (scripts/extract_legend_column_truth.do rows alt_*,
    y2l_*, y2sw_*, sty2_*, rc 0 and nothing printed for each): under the
    share each axis column is drawn the share of its natural width, and
    an axis title keeps its scaled offset from its column's outer-left
    edge.  A right side's column starts at the plot region, so its labels
    and title move out with the plot region and pass the graph region's
    margin (y2_2: the title's baseline 3906.87 of 3960 units, the margin's
    edge 3859.08); a left title stays where it is drawn without the
    legend, and with two axes on the left the inner title moves in by the
    outer column's part."""

    @pytest.mark.parametrize("key, t, w, m", [
        ("y2_2", "Y2", _W, _M), ("alt_2", "Y", _W, _M),
        ("y2sw_2", "Y", _W, _M), ("sty2_2", "Y2", _ST_W, _ST_M)])
    def test_a_right_title_moves_with_the_plot(self, key, t, w, m):
        r1, r2 = _COL[key[:-1] + "1"], _COL[key]
        for r in (r1, r2):
            assert r["rc"] == 0 and r["lines"] == []
        off = _text(r1, t)["x"] - r1["plot"]["right"]
        assert abs(_text(r2, t)["x"] - r2["plot"]["right"] - 2 * off) < 0.5
        # The right column is drawn narrower than its natural width.
        assert w - m - r2["plot"]["right"] < 2 * (w - m - r1["plot"]["right"])

    def test_each_left_axis_takes_the_share(self):
        one, r1, r2 = _COL["y2_1"], _COL["y2l_1"], _COL["y2l_2"]
        n_o = one["plot"]["left"] - _M  # one titled axis's column
        f = (r2["plot"]["left"] - _M) / (2 * (r1["plot"]["left"] - _M))
        assert f < 0.75
        # The outer title stays.
        assert abs(_text(r2, "Y2")["x"]
                   - (_M + 2 * (_text(r1, "Y2")["x"] - _M))) < 0.5
        # The inner title keeps its offset from its column's outer edge.
        b1, b2 = _M + n_o, _M + f * 2 * n_o
        assert abs(_text(r2, "Y")["x"]
                   - (b2 + 2 * (_text(r1, "Y")["x"] - b1))) < 0.5



def _built(mode, go, plots):
    """``(figure, roots)`` of command B with *go* in *mode*."""
    from bokeh.models import Plot
    spec = bk._spec([bk._graph("g1", plots, dict(_BGO, **go),
                               title=False)], scheme="s2color")
    roots, _notes, _o = bk._build(mode, spec)
    figs = [m for r in roots for m in r.references()
            if isinstance(m, Plot) and m.renderers
            and not str(m.name or "").startswith("dash_by_")]
    assert len(figs) == 1
    return figs[0], roots


class TestTheReach:
    """S3 batch 15: the right side keeps its room and the canvas reaches
    past the graph region's padding by the part the right column gives up
    (``fig._dash_reach``), at the width scale's factor, so the frame and
    the left side are drawn where they were and the right labels and
    title where twoway draws them (TestTheSides); the region box clips
    what passes the graph's edge."""

    @pytest.mark.parametrize("mode", MODES)
    def test_the_right_side_keeps_its_room(self, mode):
        go = {"scale": "2", "ytitle2": '"Y2"'}
        fig = _figure(mode, go, _Y2P)
        nat = _figure(mode, dict(go, legend="off"), _Y2P)
        assert _axis(fig, "right").axis_label_standoff \
            == _axis(nat, "right").axis_label_standoff
        # twoway's right column gives up 147.9 SVG units (19.7 px); dash's
        # estimate of the side is 86 px against twoway's 77.
        assert 15 < float(getattr(fig, "_dash_reach", 0.0)) < 30

    @pytest.mark.parametrize("mode", MODES)
    def test_the_canvas_reaches_past_its_region(self, mode):
        from bokeh.models import Column
        fig, roots = _built(mode, {"scale": "2", "ytitle2": '"Y2"'}, _Y2P)
        reach = float(getattr(fig, "_dash_reach", 0.0))
        nom, gm = fig._dash_nominal_px, fig._dash_gmargin
        nw = float(nom[0]) * (1.0 - (gm[0] + gm[1]) / 100.0)
        unit = dr.OptionTranslator.size_ref_of(fig) / 4.0
        e = reach * unit / nw
        assert e > 0.02
        st = dict(fig.styles or {})
        m = re.fullmatch(r"-([0-9.]+)%", str(st.get("margin-right", "")))
        assert m and abs(float(m.group(1)) - 100.0 * e) < 0.01, st
        assert st.get("max-width") == "none"
        assert abs(fig._dash_width_cb.args["nominal"] - nw * (1 + e)) < 0.01
        assert abs(fig.aspect_ratio
                   - dr._dash_inner_ratio(1.375, gm) * (1 + e)) < 1e-6
        cells = [c for r in roots for c in r.references()
                 if isinstance(c, Column)
                 and "dash_graph_region" in (c.tags or [])]
        assert len(cells) == 1 and cells[0].styles["overflow"] == "hidden"

    @pytest.mark.parametrize("mode", MODES)
    def test_a_legend_that_fits_reaches_nothing(self, mode):
        """y2_1: the legend fits its plot column."""
        fig = _figure(mode, {"scale": "1", "ytitle2": '"Y2"'}, _Y2P)
        assert float(getattr(fig, "_dash_reach", 0.0)) == 0.0
        assert "margin-right" not in dict(fig.styles or {})

    @pytest.mark.parametrize("mode", MODES)
    def test_two_axes_on_the_left(self, mode):
        """y2l_2: each titled axis on the left gives up its own column's
        part at its title's standoff, so the outer axis's labels and the
        inner axis's title move in by the outer column's part, as
        twoway's do (TestTheSides); dash took the whole side's part from
        the outer title."""
        from bokeh.models import Axis
        go = {"scale": "2", "ytitle2": '"Y2"', "yscale2": "alt"}
        fig = _figure(mode, go, _Y2P)
        nat = _figure(mode, dict(go, legend="off"), _Y2P)
        ax = [m for m in fig.left if isinstance(m, Axis)]
        nx = [m for m in nat.left if isinstance(m, Axis)]
        assert [str(a.axis_label) for a in ax] == ["Y", "Y2"]
        gives = [n.axis_label_standoff - a.axis_label_standoff
                 for a, n in zip(ax, nx)]
        assert min(gives) > 8 and abs(gives[0] - gives[1]) < 4, gives



#: The frame and the right side's ink on the plot's primary canvas, in
#: page CSS px (test-only use of BokehJS view internals): every column of
#: the strip right of the frame, over the frame's height, that holds a
#: dark pixel, as runs; and the graph region's box, the canvas's box and
#: the page's scroll width.
_RIGHT_INK_JS = r"""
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
  let g = null;
  for (let q = hit.parent; q != null; q = q.parent) {
    if (q.model && q.el && (q.model.tags || []).includes("dash_graph_region")) {
      g = q.el.getBoundingClientRect(); break;
    }
  }
  const c = hit.canvas_view.primary.canvas, cr = c.getBoundingClientRect();
  const r = c.width / cr.width;
  const fr = [e.left + f.left, e.top + f.top, e.left + f.right,
              e.top + f.bottom];
  const x0 = Math.ceil(fr[2] + 2), x1 = Math.floor(cr.right);
  const y0 = Math.ceil(fr[1]), y1 = Math.floor(fr[3]);
  const img = c.getContext("2d").getImageData(
    Math.round((x0 - cr.left) * r), Math.round((y0 - cr.top) * r),
    Math.round((x1 - x0) * r), Math.round((y1 - y0) * r));
  const runs = [];
  for (let i = 0; i < img.width; i++) {
    let dark = false;
    for (let j = 0; j < img.height && !dark; j++) {
      const p = 4 * (j * img.width + i), d = img.data;
      dark = d[p + 3] > 200 && d[p] + d[p + 1] + d[p + 2] < 330;
    }
    if (!dark) continue;
    const x = x0 + i / r;
    if (runs.length && x - runs[runs.length - 1][1] <= 1.01 / r) {
      runs[runs.length - 1][1] = x;
    } else { runs.push([x, x]); }
  }
  return JSON.stringify({frame: fr, region: [g.left, g.top, g.right, g.bottom],
    canvas: [cr.left, cr.right], runs, sw: document.documentElement.scrollWidth});
})()
"""


def _chrome_measure(page, widths):
    """{width: the _RIGHT_INK_JS reading} of *page* at each width."""
    import range_probe
    out = {}
    with range_probe.RangeProbe(page, timeout=120) as p:
        for w in widths:
            p._send("Emulation.setDeviceMetricsOverride",
                    {"width": w, "height": 900, "deviceScaleFactor": 1,
                     "mobile": False})
            p._eval("window.__dashOld = true")
            p._send("Page.reload", {})
            p._wait_for("!window.__dashOld && (" + range_probe._READY_JS
                        + ")")
            p.wait_settled(6)
            out[w] = json.loads(p._eval(_RIGHT_INK_JS))
        assert p.js_errors() == []
    return out


@pytest.mark.release
@pytest.mark.skipif(_chrome() is None, reason="headless Chrome is not "
                    "installed (set DASH_CHROME); a skip is not a pass")
class TestTheTitleInChrome:
    """S3 batch 15, headless Chrome (saved and served; 528 px, the
    fixture's 5.5-inch graph at 96 px an inch, and 800): y2_2's second
    axis title keeps the offset from the plot region that dash draws
    without the legend (legend(off)), as twoway's keeps its offset
    (TestTheSides): at 528 px its ink ends 52.6 px right of the frame,
    where it ended 32.6 px right of it before (twoway's baseline moves
    the 147.9 SVG units, 19.7 px, with the plot region).  The frame is
    twoway's plot region within 1.5 px, the page does not scroll
    sideways, and the title's ink ends inside the graph (the canvas
    reaches past it, clipped by the graph region's box)."""

    @pytest.mark.parametrize("mode", MODES)
    def test_the_title_moves_out(self, mode, tmp_path):
        wd = str(tmp_path)
        widths = (528, 800)
        got = _chrome_measure(_chrome_page(
            mode, {"scale": "2", "ytitle2": '"Y2"'}, wd, "y2"), widths)
        nat = _chrome_measure(_chrome_page(
            mode, {"scale": "2", "ytitle2": '"Y2"', "legend": "off"}, wd,
            "y2off"), widths)
        p = _COL["y2_2"]["plot"]
        for w in widths:
            g, n = got[w], nat[w]
            u = w / 3960.0  # px per SVG unit
            assert abs(g["frame"][0] - p["left"] * u) < 1.5, (w, g)
            assert abs(g["frame"][2] - p["right"] * u) < 1.5, (w, g)
            assert g["sw"] == w and n["sw"] == w
            off = g["runs"][-1][1] - g["frame"][2]
            off0 = n["runs"][-1][1] - n["frame"][2]
            assert abs(off - off0) < 1.5, (w, off, off0)
            assert g["runs"][-1][1] < g["region"][2]
            # The canvas reaches past the region's padding.
            assert g["canvas"][1] > n["canvas"][1] + 10
