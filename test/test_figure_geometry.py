"""
test_figure_geometry.py -- twoway's figure shape and size box, by() graphs
included (WP-45 VF-4 with VF-11, GW-20 and sil:SD-21; DECISIONS A-1).
VF-5's size unit is not drawn yet (VF-4 closed in part).

Before: every figure stretched across the page inside a 160-560 px height
band (2.14:1 at 1200 px where twoway's stcolor graph is 7.5 x 4.5,
1.667:1), xsize()/ysize() without aspectratio() changed only the ratio,
aspectratio() alone reshaped the whole figure, relative sizes were a fixed
2.88 pt a unit whatever the scheme (twoway's stcolor unit is 3.24 pt, its
reference side 4.5 inches), fxsize()/fysize() shrank the cell, and a by()
panel carried the band in its stylesheet.

twoway's measured geometry is test/fixtures/figure_geometry_truth.json
(scripts/extract_figure_geometry_truth.do): ``G_stcolor`` is 7.5 x 4.5
inches with tick labels at 11.26 pt, ``G_s2color`` 5.5 x 4 with 10.0 pt
(the ratio 1.125 is the unit's), ``G_xs44`` 4 x 4, ``G_xs9`` 9 x 4.5,
``G_by_xs84`` 8 x 4; ``G_fx50``/``G_fy50`` keep the 7.5 x 4.5 graph.
"""
import json
import math
import os
import sys

import pytest

from figure_geometry_helpers import (  # noqa: E402,F401
    _FIX, _HERE, _truth)
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402
import by_axes_keys_helpers as tbk  # noqa: E402
from js_runner import requires_node, run_js  # noqa: E402

_MODES = ("saved", "served")
_ONE = tbk._ONE


def _figs(mode, go, scheme="stcolor"):
    """Every figure *mode* draws for ``scatter mpg weight, <go>``."""
    from bokeh.plotting import figure as _fcls
    spec = tbk._spec([tbk._graph("g1", _ONE, go, title=False)],
                     scheme=scheme)
    roots, _, _ = tbk._build(mode, spec)
    out = []
    for root in roots:
        out += [m for m in root.references() if isinstance(m, _fcls)
                and m not in out]
    return roots, out


def _inner(ratio, scheme="stcolor"):
    """The figure's width/height inside the scheme's graph margin (WP-45
    GW-6): the graph region keeps *ratio*."""
    return dr._dash_inner_ratio(ratio, dr._dash_graph_margin_pct(
        {}, dr.SchemeParser(scheme)))


def _pt(css):
    return dr.OptionTranslator.css_to_pt(css)


class TestTheFixture:
    def test_it_is_stamped_and_measured(self):
        with open(_FIX, encoding="utf-8") as fh:
            d = json.load(fh)
        assert d["_meta"]["source"] == \
            "scripts/extract_figure_geometry_truth.do"
        p = d["probes"]
        assert p["G_stcolor"]["canvas"]["w"] == 5400
        assert p["G_stcolor"]["canvas"]["h"] == 3240
        assert p["G_by_stcolor"]["inches"] == [7.5, 4.5]
        assert p["G_xs44"]["inches"] == [4.0, 4.0]
        assert p["G_xs9"]["inches"] == [9.0, 4.5]
        assert p["G_by_xs84"]["inches"] == [8.0, 4.0]


class TestTheThreeCases:
    """D-45-04.a: xsize()/ysize() draw the exact box at 96 px an inch;
    without them the width fills the cell at the scheme's graphsize ratio
    with no height band; aspectratio() alone shapes the plot region."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("probe,go", [
        ("G_xs44", {"xsize": "4", "ysize": "4"}),
        ("G_xs9", {"xsize": "9"}),
    ])
    def test_box(self, probe, go, mode):
        w_in, h_in = _truth()[probe]["inches"]
        roots, figs = _figs(mode, go)
        f = figs[0]
        assert f.sizing_mode == "fixed"
        # Flipped (WP-45 GW-6): the figure was the whole box; twoway draws
        # the scheme's graph margin inside it (G_xs44: the plot region's
        # top 100.8 of 2880 units), so the figure is what the margin
        # leaves and its graph region box, padded by the margin, is the
        # box at 96 px an inch.
        m = 3.5 * min(w_in, h_in) / 100.0 * 96.0
        assert (f.width, f.height) == (round(w_in * 96 - 2 * m),
                                       round(h_in * 96 - 2 * m))
        pad = [float(v[:-2]) for v in
               _region_of(roots).styles["padding"].split()]
        assert f.width + pad[1] + pad[3] == pytest.approx(w_in * 96, abs=1)
        assert f.height + pad[0] + pad[2] == pytest.approx(h_in * 96, abs=1)
        assert f.min_height is None and f.max_height is None
        assert f.aspect_ratio is None

    @pytest.mark.parametrize("mode", _MODES)
    def test_aspectratio_alone_shapes_the_plot_region(self, mode):
        _, figs = _figs(mode, {"aspectratio": "1"})
        f = figs[0]
        assert f.sizing_mode == "stretch_width"
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis,
        # x title and colour key labels"): the figure keeps what the graph
        # margin leaves; its graph region box round it keeps the graph's.
        assert f.aspect_ratio == pytest.approx(_inner(7.5 / 4.5))
        assert f.min_height is None and f.max_height is None
        # Square at the nominal 720 x 432 box (7.5 x 4.5 in at 96 px).
        fw = 720 - f.min_border_left - f.min_border_right
        fh = 432 - f.min_border_top - f.min_border_bottom
        assert fw == pytest.approx(fh, abs=1)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("scheme,ratio", [("stcolor", 7.5 / 4.5),
                                              ("s2color", 5.5 / 4.0)])
    def test_no_band(self, scheme, ratio, mode):
        for go in ({}, {"by": "foreign"}):
            _, figs = _figs(mode, go, scheme)
            for f in figs:
                assert f.min_height is None and f.max_height is None, go
                css = " ".join(getattr(s, "css", "") or ""
                               for s in f.stylesheets)
                assert "max-height" not in css, go
        _, figs = _figs(mode, {}, scheme)
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis,
        # x title and colour key labels"): the figure keeps what the graph
        # margin leaves; its graph region box round it keeps the graph's.
        assert figs[0].aspect_ratio == pytest.approx(_inner(ratio, scheme))

    @pytest.mark.parametrize("mode", _MODES)
    def test_by_box(self, mode):
        roots, figs = _figs(mode, {"by": "foreign", "xsize": "8",
                                   "ysize": "4"})
        grid = tbk._grids(roots)
        grid = next(iter(grid.values()))
        st = dict(grid.styles or {})
        assert st.get("width") == "768px", st
        cbs = [cb for f in figs for k in dr._DASH_SPAN_KEYS
               for cb in f.js_property_callbacks.get("change:" + k, [])
               if cb.code == dr._DASH_BY_FIT_JS]
        assert cbs and cbs[0].args["ratio"] == pytest.approx(2.0)

    def test_the_box(self):
        st = dr.SchemeParser("stcolor")
        gx, gy = st.graphsize_x, st.graphsize_y
        assert dr._dash_graph_box_in({}, gx, gy) is None
        assert dr._dash_graph_box_in({"xsize": "9"}, gx, gy) == (9.0, 4.5)
        assert dr._dash_graph_box_in({"xsize": "abc"}, gx, gy) is None
        assert dr._dash_graph_box_in({"ysize": "2"}, gx, gy) == (7.5, 2.0)

    @requires_node
    def test_the_follow_runs_once_per_size(self):
        """The follow writes on a new drawn size only: run twice at one
        outer size, the second run writes nothing."""
        from bokeh.plotting import figure
        f = figure(width=720, height=432, sizing_mode="stretch_width",
                   aspect_ratio=7.5 / 4.5)
        dr._dash_frame_slack(f, 1.0, "c", 720, 432)
        cbs = [cb for k in ("outer_width", "outer_height")
               for cb in f.js_property_callbacks.get("change:" + k, [])]
        assert len(cbs) == 2 and cbs[0] is cbs[1]
        cb = cbs[0]
        assert cb.code == dr._DASH_GRAPH_MARGIN_JS
        src = """
const fig = {outer_width: 1400, outer_height: 840,
             min_border_left: %d, min_border_right: %d,
             min_border_top: %d, min_border_bottom: %d};
const item = %s;
let writes = 0;
const prox = new Proxy(fig, {set(t, k, v) { writes += 1; t[k] = v;
                                           return true; }});
const run = () => (function (fig, item) { %s })(prox, item);
run(); const first = writes; run();
console.log(JSON.stringify({first: first, second: writes - first,
                            fig: fig}));
""" % (f.min_border_left, f.min_border_right, f.min_border_top,
            f.min_border_bottom, json.dumps(cb.args["item"]), cb.code)
        got = run_js(src)
        assert got["first"] > 0 and got["second"] == 0, got
        g = got["fig"]
        fw = 1400 - g["min_border_left"] - g["min_border_right"]
        fh = 840 - g["min_border_top"] - g["min_border_bottom"]
        assert fw == pytest.approx(fh, abs=1)


class TestTheHelpers:
    def test_border_base(self):
        from bokeh.plotting import figure
        f = figure()
        f.min_border_left = 80
        est = {"left": 45.0, "right": 5.0, "above": 30.0, "below": 45.0}
        assert dr._dash_border_base(f, est) == [80.0, 5.0, 30.0, 45.0]


class TestFxFy:
    """D-45-04.c: fxsize(#)/fysize(#) keep the graph and draw the plot in
    # percent of the scheme's reference side (WP-45 VF-4: 4 inches under
    s2color, 4.5 under stcolor), centred (twoway, sizing_truth.json and
    figure_geometry_truth.json G_fx50/G_fy50 keep 7.5 x 4.5)."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("opt", ["fxsize", "fysize"])
    def test_frame(self, opt, mode):
        assert _truth()["G_" + opt[:2] + "50"]["inches"] == [7.5, 4.5]
        _, figs = _figs(mode, {opt: "50"})
        f = figs[0]
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis,
        # x title and colour key labels"): the figure keeps what the graph
        # margin leaves; its graph region box round it keeps the graph's.
        assert f.aspect_ratio == pytest.approx(_inner(7.5 / 4.5))
        assert "max-width" not in dict(f.styles or {})
        est = f._dash_frame_est
        # Flipped (WP-45 VF-4): the box was 50% of 4 inches (192 px) under
        # every scheme; twoway's is # percent of the scheme's reference
        # side, 4.5 inches under stcolor (G_fx50: the plot region and its
        # axes 1890..3510 of 5400 SVG units, 2.25 in; G_fy50 810..2430 of
        # 3240), so 216 px holds the plot region and its axes, centred:
        # the rest of the nominal 720 x 432 graph is split on its sides.
        # The axes inside it are drawn at stcolor's 1.125 unit (D66), so
        # each estimated border grows by an eighth beside the slack.
        t = _truth()["G_" + opt[:2] + "50"]

        # Flipped (WP-45 GW-6 residual): a side's estimate is at least 0
        # px, the figure's min_border; it was Bokeh's 5 px minimum.
        def grown(side, key):
            return max(0.0, est[key]) * 1.125
        if opt == "fxsize":
            assert f.min_border_left - grown("left", "left") == \
                pytest.approx(252, abs=1)
            assert f.min_border_right - grown("right", "right") == \
                pytest.approx(252, abs=1)
            plot = [r for r in t["rects"] if r["stroke"] is None
                    and r["w"] < 5400][0]
            # twoway's: the plot region less G_stcolor's 409.4-unit y
            # axis on its left starts 1890 units in, (5400 - 1620) / 2.
            assert plot["x"] - 409.4 == pytest.approx(1890, abs=1)
        else:
            assert f.min_border_top - grown("top", "above") == \
                pytest.approx(108, abs=1)
            assert f.min_border_bottom - grown("bottom", "below") == \
                pytest.approx(108, abs=1)
            plot = [r for r in t["rects"] if r["stroke"] is None
                    and r["h"] < 3240][0]
            assert plot["y"] == pytest.approx(810, abs=1)
        assert f._dash_gm_item["fxy"]["ref"] == pytest.approx(4.5)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("opt", ["fxsize", "fysize"])
    def test_by_array(self, opt, mode):
        """by(foreign) fxsize(50)/fysize(50): twoway keeps the 7.5 x 4.5
        graph and draws the array -- strips, panels and axes -- in 50% of
        the 4.5-inch reference side, centred (G_fx50_by: the panels'
        left 2329.93 of 5400, G_by_stcolor's 553.33 less its 439.93
        units beside the array, 1890 = (5400 - 1620) / 2; G_fy50_by: the
        strips at 848.81 of 3240, by_indiv's 38.91 units under the
        array's top, 809.9).  Before: the array was 192 px at any drawn
        width (unscaled, D66), fysize() shortened the whole graph and
        neither was centred in the graph's height."""
        t = _truth()
        if opt == "fxsize":
            px = t["G_fx50_by"]["rects"][3]["x"]
            base = t["G_by_stcolor"]["rects"][3]["x"]
            assert px - (base - 113.4) == pytest.approx(1890, abs=1)
        else:
            sy = t["G_fy50_by"]["rects"][7]["y"]
            base = t["G_by_stcolor"]["rects"][7]["y"]
            assert sy - (base - 113.4) == pytest.approx(810, abs=1)
        roots, figs = _figs(mode, {"by": "foreign", opt: "50"})
        boxes = [m for r in roots for m in r.references()
                 if "dash_graph_region" in (getattr(m, "tags", None) or [])]
        assert len(boxes) == 1, boxes
        st = dict(boxes[0].styles or {})
        # The graph region keeps the graph's shape and centres the array.
        assert st.get("aspect-ratio") == "7.5 / 4.5", st
        assert st.get("justify-content") == "center", st
        grid = next(iter(tbk._grids(roots).values()))
        cbs = [cb for f in figs for k in dr._DASH_SPAN_KEYS
               for cb in f.js_property_callbacks.get("change:" + k, [])
               if cb.code == dr._DASH_BY_FIT_JS]
        assert cbs, figs
        a = cbs[0].args
        pct = dr._dash_graph_margin_pct({}, dr.SchemeParser("stcolor"))
        inner = 720.0 * (1 - (pct[0] + pct[1]) / 100.0)
        assert a["cnom"] == pytest.approx(inner)
        [wcb] = {cb.id: cb for f in figs for k in dr._DASH_SPAN_KEYS
                 for cb in f.js_property_callbacks.get("change:" + k, [])
                 if cb.code == dr._DASH_WIDTH_SCALE_JS}.values()
        if opt == "fxsize":
            assert a["fx_px"] == 216 and a["fy_px"] is None
            gst = dict(grid.styles or {})
            assert gst["width"] == "%.4g%%" % (216 / inner * 100), gst
            assert gst["margin-left"] == "auto", gst
            # D66: the array's width is 216 nominal px.
            assert wcb.args["nominal"] == pytest.approx(216)
        else:
            # 216 nominal px less the first row's by_indiv top margin
            # (1.2 units: the 9 px row spacing halved at 3.84 px a unit,
            # as a share of the 7.5 in width), which the graph region's
            # padding holds.
            top = round(2.4 * 3.84) / 2.0 / 3.84 * 4.5 / 7.5 / 100 * 720
            assert a["fy_px"] == pytest.approx(216 - top)
            assert a["fx_px"] is None
            assert wcb.args["nominal"] == pytest.approx(inner)


class TestAxisPadLess:
    """S3 batch 5 (BUGS.md "An axis's room under scale() keeps about 5 px
    that twoway's does not"): BokehJS adds 3 px after an axis's tick labels
    and 3 px after its title at every size, where twoway's axis room is
    its sizes times the picture's scale (scale_frame_truth.json: 290 units
    beyond the graph margin at scale(1), times scale()); the width scale
    draws a titled axis's standoff (standoff + add) x k - less."""

    def test_the_entries(self):
        from bokeh.plotting import figure
        f = figure()
        ax = f.yaxis[0]
        ax.axis_label = "Y"
        ax.axis_label_text_font_size = "10pt"
        ax.major_label_text_font_size = "10pt"
        ax.axis_label_standoff = 1
        assert dr._dash_axis_pad_less(ax) == (3.0, 6.0)
        assert dr._dash_axis_pad_less(ax, 1.5) == (4.5, 6.0)
        got = [e for e in dr._dash_width_scale_entries([f])
               if e[0] is ax and e[1] == "axis_label_standoff"]
        assert got == [[ax, "axis_label_standoff", 4.0, "int", 6.0]]
        f._dash_scale = 2.0
        got = [e for e in dr._dash_width_scale_entries([f])
               if e[0] is ax and e[1] == "axis_label_standoff"]
        assert got == [[ax, "axis_label_standoff", 7.0, "int", 6.0]]
        # No tick labels: only the title's 3 px goes.
        ax.major_label_text_font_size = "0px"
        assert dr._dash_axis_pad_less(ax) == (0.0, 3.0)
        # No title, or a hidden axis: the standoff draws nothing.
        ax.axis_label = None
        assert dr._dash_axis_pad_less(ax) == (0.0, 0.0)
        ax.axis_label = "Y"
        ax.visible = False
        assert dr._dash_axis_pad_less(ax) == (0.0, 0.0)
        # An untitled axis keeps its four-field entry.
        x = [e for e in dr._dash_width_scale_entries([f])
             if e[0] is f.xaxis[0] and e[1] == "axis_label_standoff"]
        assert [len(e) for e in x] == [4]


class TestOnePicture:
    """DECISIONS D66 (the maintainer's ruling of 01nov2026): the graph is
    one picture -- every size scales with the drawn width against the
    scheme's inch width, times twoway's unit for the reference side -- and
    a page has one toolbar, laid over the grid, so the graph area is
    twoway's box."""

    def test_entries(self):
        from bokeh.plotting import figure
        f = figure()
        f.xaxis[0].major_label_text_font_size = "10pt"
        r = f.scatter([1], [2], size=6)
        got = [(m, p, b, k) for m, p, b, k in
               dr._dash_width_scale_entries([f])]
        assert (f.xaxis[0], "major_label_text_font_size", 10.0, "css") in got
        assert (r.glyph, "size", 6.0, "num") in got
        # A dash pattern grows with the picture, as twoway's (measured
        # 13dec2026: a dash of 64.8 units at 7.5 x 4.5 in, 108 at
        # 12.5 x 7.5): a reference line's, a line plot's, the grid's.
        from bokeh.models import Span
        sp = Span(location=1, line_dash=[8, 4])
        f.add_layout(sp)
        ln = f.line([1, 2], [1, 2], line_dash=[2, 2])
        f.xgrid[0].grid_line_dash = [8, 4]
        got = [(m, p, b, k) for m, p, b, k in
               dr._dash_width_scale_entries([f])]
        assert (sp, "line_dash", [8.0, 4.0], "dash") in got
        assert (ln.glyph, "line_dash", [2.0, 2.0], "dash") in got
        assert (f.xgrid[0], "grid_line_dash", [8.0, 4.0], "dash") in got
        assert not any(k == "dash" and m is r.glyph for m, _p, _b, k in got)
        # One fixed order: a second build reads the same list.
        assert [(p, b) for _m, p, b, _k in got] == [
            (p, b) for _m, p, b, _k in dr._dash_width_scale_entries([f])]
        assert r.glyph.size == 6

    @requires_node
    def test_the_scale_runs_once_per_width(self):
        from bokeh.plotting import figure
        f = figure()
        f.xaxis[0].major_label_text_font_size = "10pt"
        cb = dr._dash_width_scale(f, [f], 720.0, 4.5)
        assert cb.code == dr._DASH_WIDTH_SCALE_JS
        ents = [[i, p, b, k] for i, (m, p, b, k) in
                enumerate(cb.args["entries"])]
        src = """
const ms = %s.map(() => ({}));
let writes = 0;
const entries = %s.map(([i, p, b, k]) => [new Proxy(ms[i], {set(t, q, v) {
  writes += 1; t[q] = v; return true; }}), p, b, k]);
const anchor = {outer_width: 1400};
const state = {k: null};
const run = () => (function (anchor, entries, plots, nominal, unit, by,
                             state, follows) { %s })(
  anchor, entries, [], 720, 1.125, false, state, []);
run(); const first = writes; run();
console.log(JSON.stringify({first: first, second: writes - first,
                            k: state.k, font: ms[%d].major_label_text_font_size}));
""" % (json.dumps(ents), json.dumps(ents), cb.code,
            [i for i, p, b, k in ents
             if p == "major_label_text_font_size"][0])
        got = run_js(src)
        assert got["first"] > 0 and got["second"] == 0, got
        assert got["k"] == pytest.approx(1400 / 720 * 1.125)
        assert got["font"] == "21.88pt"

    @requires_node
    def test_a_four_sided_padding_scales_each_side(self):
        # S3 batch 2: a boxed title's {left, right, top, bottom} padding
        # is a "sides" entry, each side times the width's factor, rounded,
        # and written once (title_box_truth.json t_box_scale: twoway's
        # box grows whole).
        from bokeh.models import Title
        from bokeh.plotting import figure
        f = figure()
        f.title = Title(text="T", padding={"left": 77, "right": 2,
                                           "top": 2, "bottom": 2})
        cb = dr._dash_width_scale(f, [f], 720.0, 4.5)
        ents = [[i, p, b, k] for i, (m, p, b, k) in
                enumerate(cb.args["entries"])]
        [i] = [i for i, p, b, k in ents if p == "padding" and k == "sides"]
        src = """
const ms = %s.map(() => ({}));
let writes = 0;
const entries = %s.map(([i, p, b, k]) => [new Proxy(ms[i], {set(t, q, v) {
  writes += 1; t[q] = v; return true; }}), p, b, k]);
const anchor = {outer_width: 1400};
const state = {k: null};
const run = () => (function (anchor, entries, plots, nominal, unit, by,
                             state, follows) { %s })(
  anchor, entries, [], 720, 1.125, false, state, []);
run(); const pad = Object.assign({}, ms[%d].padding);
state.k = null; const before = writes; run();
console.log(JSON.stringify({pad: pad, again: writes - before}));
""" % (json.dumps(ents), json.dumps(ents), cb.code, i)
        got = run_js(src)
        k = 1400 / 720 * 1.125
        assert got["pad"] == {"left": round(77 * k), "right": round(2 * k),
                              "top": round(2 * k), "bottom": round(2 * k)}
        # The same padding is not written again; the model keeps its own.
        assert got["again"] == 0, got
        assert f.title.padding == {"left": 77, "right": 2, "top": 2,
                                   "bottom": 2}

    @pytest.mark.parametrize("mode", _MODES)
    def test_one_toolbar(self, mode):
        from bokeh.models import GridPlot
        roots, _ = _figs(mode, {"by": "foreign"})
        grids = [g for r in roots for g in r.select({"type": GridPlot})]
        shown = [g for g in grids if g.toolbar_location is not None]
        assert len(shown) == 1 and shown[0].toolbar.autohide is True
        css = " ".join(getattr(s, "css", "") for s in shown[0].stylesheets)
        assert dr._DASH_TOOLBAR_OVERLAY_CSS in css


    def test_a_grid_in_a_column_cell_loses_its_toolbar(self):
        """The nested grids are found through the layout: a by() grid
        under a strip's Column in a cell, as select() found it."""
        from bokeh.layouts import column, gridplot
        from bokeh.models import Div
        from bokeh.plotting import figure
        from bokeh.models import HoverTool, ToolProxy
        inner = gridplot([[figure(tools="pan,hover"),
                           figure(tools="pan,hover")]])
        outer = gridplot([[column(Div(text="strip"), inner), figure()]])
        assert dr._dash_one_toolbar(outer) is outer
        assert inner.toolbar_location is None
        assert outer.toolbar_location is not None and outer.toolbar.autohide

        def hovers(g):
            return [t for t in g.toolbar.tools if isinstance(t, ToolProxy)
                    and any(isinstance(x, HoverTool) for x in t.tools)]
        # The hidden toolbar holds no group of hover tools: a bar whose
        # outline expression holds its figure reached that group from
        # inside its own hover tool, and the page drew nothing (`dash bar
        # mpg weight, by(foreign)`: "HoverTool.visible is unset",
        # 13dec2026).  The page's toolbar keeps the group.
        assert hovers(inner) == [] and len(hovers(outer)) == 1


class TestGraphRegion:
    """WP-45 GW-6 (VF-7): the scheme's graph margin is drawn around the
    graph, a by() array included (figure_geometry_truth.json M_stcolor:
    the plot region's top 113.4 of 3240 SVG units below the edge, 3.5% of
    the smaller side; M_by_stcolor alike), in the graph region's fill:
    the figure's (or the by() grid's) own CSS padding, a share of its
    width, inside a box that keeps the graph's shape."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("go", [{}, {"by": "foreign"}])
    def test_the_margin_box(self, go, mode):
        roots, figs = _figs(mode, go)
        boxes = [m for r in roots for m in r.references()
                 if "dash_graph_region" in (getattr(m, "tags", None) or [])]
        assert len(boxes) == 1, boxes
        st = dict(boxes[0].styles or {})
        # 3.5 units of min(7.5, 4.5) in, as a share of the 7.5 in width.
        pct = 3.5 * 4.5 / 7.5
        # Flipped (WP-41 41-05): a by() array's top also holds its first
        # row's by_indiv top margin (1.2 units: the 9 px row spacing
        # halved at 3.84 px a unit), as twoway's strips sit under it.
        top = pct + (round(2.4 * 3.84) / 2.0 / 3.84 * 4.5 / 7.5
                     if go else 0.0)
        assert st["padding"] == " ".join(["%.4g%%" % top]
                                         + ["%.4g%%" % pct] * 3)
        assert st["background-color"].lower() == \
            str(figs[0].border_fill_color).lower()

    @pytest.mark.parametrize("mode", _MODES)
    def test_a_linked_graph_with_its_own_if(self, mode):
        """A linked graph with its own if draws through a row view; the
        saved page took that view for a by() panel's and gave the figure
        neither its box nor its graph margin.  It is drawn as the linked
        graph beside it is, in both modes."""
        import mode_parity_helpers as tp
        [p] = [p for p in tp.CORPUS if p.values[0]
               == "colorvar() on a linked graph with its own if"]
        if mode == "saved":
            figs = list(tp._standalone(p.values[1])[0].figures.values())
        else:
            from bokeh.plotting import figure as _fcls
            doc = tp._served(p.values[1])[0]
            figs = [f for r in doc.roots for f in r.select({"type": _fcls})]
        assert len(figs) == 2
        for f in figs:
            assert getattr(f, "_dash_nominal_px", None) == (528, 384)
            assert f.aspect_ratio == pytest.approx(figs[0].aspect_ratio)
            assert getattr(f, "_dash_region_cell", None) is not None

    def test_the_inner_ratio(self):
        pct = [2.1] * 4
        r = 7.5 / 4.5
        assert dr._dash_inner_ratio(r, pct) == pytest.approx(
            (1 - 0.042) / (1 / r - 0.042))
        st = dr.SchemeParser("stcolor")
        assert dr._dash_graph_margin_pct({}, st) == pytest.approx([2.1] * 4)

    def test_the_ruler_column(self):
        """by()'s stacking ruler goes just right of the panels: the columns
        from there move one right and a cell spanning across grows one."""
        from bokeh.models import Plot
        def cell(name=None):
            return Plot(name=name) if name else Plot()
        p1, p2, r1 = cell(), cell(), cell("dash_by_r1title")
        head, xt, ru = cell("dash_by_head"), cell("dash_by_xtitle"), \
            cell("dash_by_ruler")
        kids = [(head, 0, 0, 1, 4), (p1, 1, 1), (p2, 1, 2),
                (r1, 1, 3, 1, 1), (xt, 2, 1, 1, 2)]
        out = dr._dash_by_ruler_column(kids, ru)
        got = {id(c[0]): tuple(c[1:]) for c in out}
        assert got[id(ru)] == (1, 3, 1, 1)
        assert got[id(r1)] == (1, 4, 1, 1)
        assert got[id(head)] == (0, 0, 1, 5)
        assert got[id(xt)] == (2, 1, 1, 2)
        assert got[id(p2)] == (1, 2)
        # No panel: the ruler takes the last column, as before.
        out = dr._dash_by_ruler_column([(head, 0, 0, 1, 2)], ru)
        assert tuple(out[-1][1:]) == (0, 2, 1, 1)

    def test_the_panel_borders_and_row_gaps(self):
        """WP-41 41-05: an outer y axis cell reaches into its panel's
        left margin by a scaled negative margin, the y title's cell takes
        that margin on its right; the x title's row keeps half the row
        spacing and the foot's 0.7 units of it."""
        from bokeh.models import Plot
        yax, yt, p1 = Plot(name="dash_by_yaxis_0"), \
            Plot(name="dash_by_ytitle"), Plot()
        xt, foot = Plot(name="dash_by_xtitle"), Plot(name="dash_by_foot")
        dr._dash_by_panel_borders([(yt, 0, 0), (yax, 0, 1), (p1, 0, 2)], 13)
        assert yax.styles["margin-right"] == \
            "calc(-13px * var(--dash-by-k, 1))"
        assert yt.min_border_right == 13 and yt._dash_by_mb
        dr._dash_by_row_gaps([(p1, 0, 0), (xt, 1, 0), (foot, 2, 0)], 9)
        assert xt.styles["margin-top"] == "calc(-4.5px * var(--dash-by-k, 1))"
        u = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT
        assert foot.styles["margin-top"] == \
            "calc(-%.4gpx * var(--dash-by-k, 1))" % (9 - 0.7 * u)
        # S3 batch 4: by()'s ring(0) row under the panels keeps half the
        # row spacing, the x title 0.7 units under it.
        r0, xt = Plot(name="dash_by_ring0"), Plot(name="dash_by_xtitle")
        dr._dash_by_row_gaps([(p1, 0, 0), (r0, 1, 0), (xt, 2, 0)], 9)
        assert r0.styles["margin-top"] == \
            "calc(-4.5px * var(--dash-by-k, 1))"
        assert xt.styles["margin-top"] == \
            "calc(-%.4gpx * var(--dash-by-k, 1))" % (9 - 0.7 * u)


def _region_of(roots):
    """The one graph region box of a page (a model tagged
    ``dash_graph_region``)."""
    boxes = [m for r in roots for m in r.references()
             if "dash_graph_region" in (getattr(m, "tags", None) or [])]
    assert len(boxes) == 1, boxes
    return boxes[0]


def _outline_of(styles):
    """``(colour, width px at k = 1, style, offset px at k = 1)`` of a
    region box's CSS outline, or None."""
    import re
    o = str(styles.get("outline", "") or "")
    m = re.match(r"calc\(var\(--dash-k, [0-9.]+\) \* ([0-9.]+)px\) "
                 r"(solid|dashed|dotted) (#[0-9a-f]{6}|rgba\([^)]*\))$", o)
    if not m:
        return None
    off = re.match(r"calc\(var\(--dash-k, [0-9.]+\) \* (-?[0-9.]+)px\)$",
                   str(styles.get("outline-offset", "") or ""))
    return (m.group(3), float(m.group(1)), m.group(2),
            float(off.group(1)) if off else None)


class TestGraphRegionOutline:
    """WP-45 GW-6 residual: twoway strokes the graph region's outline in
    the scheme's graphregion line, unasked, inside the graph's edge
    (figure_geometry_truth.json M_stcolor: a #ffffff rect at 3.24 of
    width 6.48 SVG units, 3240 tall; M_stcolor_red: graphregion(fcolor(
    red)) fills red and keeps the white line; I_gla: lcolor(red)
    lwidth(thick) strokes red at the edge), and draws the scheme's graph
    margin round a graph at its xsize()/ysize() box too (G_xs44: the
    plot region's top 100.8 of 2880 units, 3.5% of the 4 in side).
    Before: no outline unless asked, and then on the figure's own canvas
    edge, inside the margin; no margin round a box."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("probe,go", [
        ("M_stcolor", {}),
        ("M_stcolor_red", {"graphregion": "fcolor(red)"}),
        ("I_gla", {"graphregion": "lalign(inside) lcolor(red) lwidth(thick)"}),
        ("G_xs44", {"xsize": "4", "ysize": "4"}),
        ("M_by_stcolor", {"by": "foreign"}),
    ])
    def test_the_outline(self, probe, go, mode):
        t = _truth()[probe]
        line = [r for r in t["rects"] if r["fill"] == "none"][0]
        assert line["x"] == pytest.approx(line["sw"] / 2, abs=0.01)
        roots, figs = _figs(mode, go)
        box = _region_of(roots)
        got = _outline_of(dict(box.styles or {}))
        assert got is not None, box.styles
        colour, width, style, off = got
        assert colour == line["stroke"], (got, line)
        assert style == "solid"
        # Drawn inside the edge: offset by its own width.
        assert off == pytest.approx(-width)
        # The width is the region's line as dash draws a line (its thin
        # default, or thick), at the 4-inch reference.
        T = dr.OptionTranslator
        want = T.translate_lwidth("thick" if "thick" in str(go) else
                                  "thin", ref_in=T.size_ref_of(figs[0]))
        assert width == pytest.approx(want, rel=0.01)
        for f in figs:
            assert f.border_line_color is None, f.border_line_color

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_box_margin(self, mode):
        t = _truth()["G_xs44"]
        plot = [r for r in t["rects"] if r["fill"] == "#ffffff"
                and r["stroke"] is None and r["w"] < 2880][0]
        m = plot["y"] / 2880.0 * 384.0
        assert m == pytest.approx(13.44, abs=0.01)
        roots, figs = _figs(mode, {"xsize": "4", "ysize": "4"})
        box = _region_of(roots)
        st = dict(box.styles or {})
        # The right and bottom take the figure's whole-px rounding (357
        # px of 384 - 26.88): the box is exact.
        assert st["padding"] == "13.44px 13.56px 13.56px 13.44px", st
        f = figs[0]
        assert f.sizing_mode == "fixed"
        assert (f.width, f.height) == (357, 357)


class TestInnerBox:
    """WP-45 ST-21 (GW-19): graphregion's inner box and lalign(), as
    twoway draws them (figure_geometry_truth.json I_*, stcolor 5400 x 3240
    SVG units).  ifcolor(red) fills the inner box only -- inside the 113.4
    unit margin, under the plot region -- and outlines it in the scheme's
    white (I_ifc); ilcolor(red) outlines it, inside its edge, with no fill
    (I_ilc); ilalign(outside) puts that line in the margin (I_ila: 100.44
    of width 25.92, the edge 113.4); the graph region's own lalign(center)
    leaves half its line inside the graph (I_glc: centred on the edge),
    lalign(outside) none of it (I_glo: -12.96 of width 25.92).  Before:
    ifcolor() filled the margin too, and the inner line and both
    alignments were only named in a note."""

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_inner_fill(self, mode):
        t = _truth()["I_ifc"]["rects"]
        assert t[3]["fill"] == "#ff0000" and t[3]["x"] == 113.4
        assert t[4]["stroke"] == "#ffffff" and t[4]["x"] == pytest.approx(
            113.4 + t[4]["sw"] / 2)
        roots, figs = _figs(mode, {"graphregion": "ifcolor(red)"})
        box = _region_of(roots)
        assert box.styles["background-color"] == "#ffffff", box.styles
        f = figs[0]
        assert str(f.border_fill_color).lower() == "#ff0000"
        got = _outline_of(dict(f.styles or {}))
        assert got is not None and got[0] == "#ffffff", f.styles
        assert got[3] == pytest.approx(-got[1])

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("probe,go,offset", [
        ("I_ilc", {"graphregion": "ilcolor(red)"}, -1.0),
        ("I_ila", {"graphregion": "ilcolor(red) ilwidth(thick) "
                                  "ilalign(outside)"}, 0.0),
    ])
    def test_the_inner_line(self, probe, go, offset, mode):
        line = [r for r in _truth()[probe]["rects"]
                if r["stroke"] == "#ff0000"][0]
        # twoway's line: inside the inner box's 113.4-unit edge, or (at
        # ilalign(outside)) outside it, in the margin.
        if offset:
            assert line["x"] - line["sw"] / 2 == pytest.approx(113.4)
        else:
            assert line["x"] + line["sw"] / 2 == pytest.approx(113.4)
        roots, figs = _figs(mode, go)
        f = figs[0]
        got = _outline_of(dict(f.styles or {}))
        assert got is not None and got[0] == "#ff0000", f.styles
        assert got[3] == pytest.approx(offset * got[1])
        box = _region_of(roots)
        assert box.styles["background-color"] == "#ffffff"

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_graph_line_alignment(self, mode):
        tw = {k: [r for r in _truth()[k]["rects"] if r["stroke"] == "#ff0000"]
              for k in ("I_glc", "I_glo")}
        # center: on the edge (half of it outside the graph); outside:
        # all of it outside.
        assert tw["I_glc"][0]["x"] == 0.0
        assert tw["I_glo"][0]["x"] == pytest.approx(-tw["I_glo"][0]["sw"] / 2)
        roots, _ = _figs(mode, {"graphregion":
                                "lalign(center) lcolor(red) lwidth(thick)"})
        got = _outline_of(dict(_region_of(roots).styles or {}))
        assert got is not None and got[0] == "#ff0000"
        roots_i, figs_i = _figs(mode, {"graphregion":
                                       "lcolor(red) lwidth(thick)"})
        full = _outline_of(dict(_region_of(roots_i).styles or {}))[1]
        assert got[1] == pytest.approx(full / 2)
        assert got[3] == pytest.approx(-full / 2)
        roots, _ = _figs(mode, {"graphregion":
                                "lalign(outside) lcolor(red) lwidth(thick)"})
        assert "outline" not in dict(_region_of(roots).styles or {})


class TestTitleRoom:
    """WP-45 VF-4 residual: twoway's room for a title, subtitle, note or
    caption outside the plot region is the text's size plus its text box
    style's top and bottom margin (test/fixtures/scale_frame_truth.json:
    title("T") takes 139.96 + 34.62 SVG units at scale(1), the subtitle
    under it 110.01 + 34.54 more, s2color's 0.6 + 0.6 units, and both
    grow with scale()).  Bokeh's Title takes its line box (about 1.15 of
    the size, the font's ascent and descent), its padding and its
    standoff.  Before: Bokeh's default 10 px standoff, scaled by scale(),
    so the room grew 32.31 px per unit where twoway's grows 23.28."""

    @staticmethod
    def _room(mode, go):
        _, figs = _figs(mode, go, scheme="s2color")
        f = figs[0]
        out = {}
        for m in [f.title] + list(f.above) + list(f.below):
            if type(m).__name__ != "Title" or not str(m.text or "").strip():
                continue
            fs = _pt(m.text_font_size) * dr.OptionTranslator.PX_PER_PT
            out[str(m.text)] = (
                fs * (1 + dr._DASH_TITLE_LINE_EXCESS) + m.standoff, fs)
        return out

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_room_is_twoways(self, mode):
        with open(os.path.join(_HERE, "fixtures", "scale_frame_truth.json"),
                  encoding="utf-8") as fh:
            sf = json.load(fh)
        for cmd, go, texts in (
                ("A", {"title": '"T"'}, ("T",)),
                ("B", {"title": '"T"', "subtitle": '"S"'}, ("T", "S"))):
            r = sf["%s:1" % cmd]
            size = {t["text"]: t["size"] for t in r["texts"]}
            got = self._room(mode, go)
            for text in texts:
                # twoway's box: the size plus 34.56 units (1.2 of 28.8, the
                # 4 in side's unit), at 96 px an inch (7.5 units a px).
                want = (size[text] + 1.2 * 28.8) / 7.5
                assert got[text][0] == pytest.approx(want, abs=1.0), (
                    cmd, text, got)
            # The two boxes stack to twoway's room above the plot region.
            top = r["plot"]["top"] - sf["rules"][cmd]["top"]["intercept"]
            assert sum(got[t][0] for t in texts) == pytest.approx(
                top / 7.5, abs=1.5), got

    # Flipped (S3 batch 3): twoway draws title("T", bmargin(5 5 5 5))
    # as title("T") (legend_box_truth.json t_bm_5 against t_plain: the
    # same SVG); bmargin() is drawn only with box, where both sides
    # across the box's panel add to its room (t_box_bm_tb).
    def test_a_given_bmargin_is_kept(self):
        def title(go):
            _, figs = _figs("saved", go, scheme="s2color")
            return [m for m in [figs[0].title] + list(figs[0].above)
                    if type(m).__name__ == "Title"
                    and str(m.text) == "T"][0]
        plain = title({"title": '"T"'})
        assert title({"title": '"T", bmargin(5 5 5 5)'}).standoff == \
            plain.standoff
        box = title({"title": '"T", box'})
        assert title({"title": '"T", box bmargin(5 5 5 5)'}).standoff >= \
            box.standoff + 2 * round(5 * 2.88 * 4 / 3) - 3


class TestPlotMargin:
    """WP-45 ST-21 residual: twoway's plot-region margin is a share of the
    graph's smaller side, whatever the plot region's size
    (figure_geometry_truth.json I_pmz84 against I_pmn84 and I_pmz48
    against I_pmn48: plotregion(margin(10 10 10 10)) moves the "10" tick
    label 288 of 2880 units at 8 x 4 and at 4 x 8 in, where the plot
    regions are 2358.36 and 5238.36 tall), so as a share of the plot
    region it is 288 over the region's side.  Before: dash took 10% of
    the smaller side over the graph's own side as the frame's share, so
    the margin was narrower by the frame's share of the graph (x at 4 x 8
    in: 0.100 of the frame where twoway's is 288 / 2314.62 = 0.124)."""

    @staticmethod
    def _tick_shift(zero, ten):
        t = _truth()
        y0 = [x["y"] for x in t[zero]["texts"] if x["t"] == "10"][0]
        y1 = [x["y"] for x in t[ten]["texts"] if x["t"] == "10"][0]
        return y0 - y1

    def test_the_fixture_reads_the_smaller_side(self):
        for zero, ten in (("I_pmz84", "I_pmn84"), ("I_pmz48", "I_pmn48")):
            assert self._tick_shift(zero, ten) == pytest.approx(288.0,
                                                                abs=0.1)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("probe,go", [
        ("I_pmn84", {"xsize": "8", "ysize": "4"}),
        ("I_pmn48", {"xsize": "4", "ysize": "8"}),
    ])
    def test_the_share_of_the_frame(self, probe, go, mode):
        plot = [r for r in _truth()[probe]["rects"]
                if r["fill"] == "#ffffff" and r["stroke"] is None
                and r["x"] > 0][0]
        go = dict(go, plotregion="margin(10 10 10 10)")
        _, figs = _figs(mode, go)
        m = figs[0]._dash_margin
        for letter, side in (("x", plot["w"]), ("y", plot["h"])):
            want = 288.0 / side
            for got in m[letter]:
                assert got == pytest.approx(want, rel=0.06), (
                    letter, m, want)


class TestPlotLineAlign:
    """WP-45 ST-21 residual: plotregion(lalign()) as twoway draws it
    (figure_geometry_truth.json I_pli, I_plc, I_pla: a 25.92-unit red line
    inside the plot region's 522.79 edge at inside, centred on it at
    center, outside it at outside).  inside: a BoxAnnotation over the frame
    at the image level, twice the width, clipped by the frame to its inner
    half, and no outline; center and outside: the outline (outside is a
    documented difference).  Before: lalign() was named in a note and the
    line centred."""

    @staticmethod
    def _boxes(f):
        return [m for m in f.center if "dash_plot_line" in (m.tags or [])]

    def test_the_truth(self):
        t = _truth()
        edge = 522.79
        li = [r for r in t["I_pli"]["rects"] if r["stroke"] == "#ff0000"][0]
        lc = [r for r in t["I_plc"]["rects"] if r["stroke"] == "#ff0000"][0]
        lo = [r for r in t["I_pla"]["rects"] if r["stroke"] == "#ff0000"][0]
        assert li["x"] - li["sw"] / 2 == pytest.approx(edge, abs=0.01)
        assert lc["x"] == pytest.approx(edge, abs=0.01)
        assert lo["x"] + lo["sw"] / 2 == pytest.approx(edge, abs=0.01)

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_models(self, mode):
        go = "lcolor(red) lwidth(thick)"
        _, (fc,) = _figs(mode, {"plotregion": "lalign(center) " + go})
        w = fc.outline_line_width
        assert str(fc.outline_line_color).lower() == "#ff0000"
        assert not self._boxes(fc)
        _, (fi,) = _figs(mode, {"plotregion": "lalign(inside) " + go})
        (b,) = self._boxes(fi)
        assert fi.outline_line_color is None
        assert b.level == "image" and b.line_width == pytest.approx(2 * w)
        assert str(b.line_color).lower() == "#ff0000" and b.fill_alpha == 0
        # outside stays centred: no canvas outside the frame on a side
        # without an axis (documented, Differences from twoway).
        _, (fo,) = _figs(mode, {"plotregion": "lalign(outside) " + go})
        assert not self._boxes(fo) and fo.outline_line_width == w
        # The default line, no lalign(), stays Bokeh's centred outline.
        _, (fd,) = _figs(mode, {"plotregion": go})
        assert not self._boxes(fd) and fd.outline_line_width == w

    @pytest.mark.parametrize("al", ["inside", "center", "outside"])
    def test_lalign_is_not_named(self, al):
        spec = tbk._spec([tbk._graph(
            "g1", _ONE, {"plotregion": "lalign(%s)" % al}, title=False)],
            scheme="stcolor")
        _, notes, _ = tbk._build("saved", spec)
        assert not [n for n in notes if "lalign" in n], notes


class TestNoBokehBorder:
    """WP-45 GW-6 residual: twoway's plot region on a side with no axis
    text lies its graph margin in from the graph's edge (13.44 px at 528
    px, test_scale_frame.py), so dash's figure has no border of Bokeh's
    own (Bokeh still grows a side for its axis or title) but the room the
    plot region's centred outline needs, its width in whole px (1 px for
    the scheme's thin line), and none without an outline.  Before:
    Bokeh's 5 px minimum on every side."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("go", [{}, {"by": "foreign"},
                                    {"xsize": "4", "ysize": "4"},
                                    {"plotregion": "lalign(inside) "
                                     "lwidth(thick)"},
                                    {"plotregion": "lwidth(thick)"}])
    def test_min_border(self, go, mode):
        _, figs = _figs(mode, go)
        assert figs
        for f in figs:
            want = (0 if f.outline_line_color is None else
                    math.ceil(f.outline_line_width))
            assert f.min_border == want, (go, f.min_border)


class TestTheLookupWalk:
    """``_dash_refs``: the models a page's lookup hooks see, as
    ``references()`` finds them, without building unread defaults."""

    @pytest.mark.parametrize("go", [{}, {"by": "foreign"}])
    def test_it_finds_what_references_finds(self, go):
        roots, _ = _figs("saved", go)
        for r in roots:
            assert dr._dash_refs(r) == r.references()

    def test_a_mapper_inside_a_field_transform(self):
        from bokeh.models import ColumnDataSource
        from bokeh.plotting import figure
        from bokeh.transform import factor_cmap
        fig = figure()
        cmap = factor_cmap("k", palette=["red", "blue"], factors=["a", "b"])
        fig.scatter("x", "y", color=cmap,
                    source=ColumnDataSource({"x": [1], "y": [2], "k": ["a"]}))
        assert cmap.transform in dr._dash_refs(fig)


#: The U_* rows of figure_geometry_truth.json twoway reads as a size: the
#: value typed and the inches drawn (rc 0) or the three lines (r(198)).
_SIZE_ROWS = ("U_10cm", "U_10_cm", "U_3in", "U_3_in", "U_200pt", "U_254cm",
              "U_72pt", "U_y200pt", "U_05in", "U_300cm", "U_200", "U_05",
              "U_y05in", "U_y200")


def _ado_kind():
    """dash.ado's graphsize value kind: its unit pattern and its text."""
    import re
    with open(os.path.join(_HERE, "..", "dash.ado"), encoding="utf-8") as fh:
        ado = fh.read()
    i = ado.index('else if "`kind\'" == "graphsize" {')
    body = ado[i:ado.index("\n    else if ", i + 10)]
    pat = re.search(r'regexm\(scalar\(`T\'\), "(\^[^"]+\$)"\)', body)
    return ado, body, (pat.group(1) if pat else None)


class TestSizeUnits:
    """WP-45 GW-1: twoway reads xsize()/ysize() as a number with an
    optional in, pt or cm -- 10cm and 10 cm are 3.937 in, 200pt 2.778, 72pt
    and 2.54cm 1 in -- and refuses one outside 1 to 100 inches with three
    lines, r(198) (figure_geometry_truth.json U_*; 0.5in, 300cm, 200 and
    0.5 refused).  10CM and abc are style names: noted, the scheme's size
    drawn, rc 0.  Before: dash.ado's style kind passed 10cm on as a name,
    and the renderer ignored it with a note ending "using None instead."""

    @pytest.mark.parametrize("key", _SIZE_ROWS)
    def test_value(self, key):
        import re
        row = _truth()[key]
        opt, val = re.search(r"([xy]size)\((.*)\)$", row["command"]).groups()
        ado, body, pat = _ado_kind()
        assert "xsize=graphsize,1,100 ///" in ado and "ysize=graphsize,1,100 ///" in ado
        assert pat is not None, body[:400]
        m = re.match(pat, val.strip())
        assert m, (val, pat)
        num = float(m.group(1))
        unit = m.group(4) or "in"
        inches = num / {"in": 1.0, "pt": 72.0, "cm": 2.54}[unit]
        if row["rc"]:
            assert row["rc"] == 198 and not 1 <= inches <= 100, row
            # twoway's three lines, as the kind prints them.
            want = [l.replace(opt, "`opt'") for l in row["log"]]
            for line in want:
                assert 'display as error "%s"' % line in body, line
        else:
            got = row["inches"][0 if opt == "xsize" else 1]
            assert inches == pytest.approx(got, abs=5e-4), (row, inches)
            st = dr.SchemeParser("stcolor")
            box = dr._dash_graph_box_in({opt: "%.15g" % inches},
                                        st.graphsize_x, st.graphsize_y)
            assert box[0 if opt == "xsize" else 1] == pytest.approx(got,
                                                                    abs=5e-4)


    @pytest.mark.parametrize("key", ["U_abc", "U_10CMup"])
    def test_a_word_is_passed_on(self, key):
        import re
        row = _truth()[key]
        assert row["rc"] == 0 and row["inches"] == [7.5, 4.5], row
        opt, val = re.search(r"([xy]size)\((.*)\)$", row["command"]).groups()
        spec = tbk._spec([tbk._graph("g1", _ONE, {opt: val},
                                     title=False)], scheme="stcolor")
        roots, notes, _ = tbk._build("saved", spec)
        figs = [m for r in roots for m in r.references()
                if type(m).__name__ == "figure"]
        # The scheme's size: the graph stretches at its shape.
        assert figs[0].sizing_mode != "fixed"
        # Flipped (WP-49 LT-25): the note is twoway's graphsize note,
        # naming the value (noted_option_truth.json lt25 xsize_abc).
        assert any("named style %s not found in class graphsize" % val
                   in n for n in notes), notes
