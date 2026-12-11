"""test_graph_bar.py -- ``dash graph bar`` and ``dash hbar`` as drawn
(WP-52, section 52-06).

Each graph is what the dash command stored
(``test/fixtures/gbar_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do``), drawn on one page of the
module, and held to what Stata drew for the command of the same id
(``test/fixtures/graph_family_geometry_truth.json``,
``scripts/extract_graph_family_truth.do``, under stcolor).
"""
import copy

import pandas as pd
import pytest

import graph_shapes_helpers as gh
from conftest import mlabel_sets
from legend_box_helpers import SCHEMES

dr, P = gh.dr, gh.P
SCHEME = "stcolor"
#: D89's bound on a place is 2% of the graph; the bars are held to 1%.
PLACE = 0.01
#: The scheme's big tick label, an outer over()'s label.
BIG = {"size": SCHEMES[SCHEME]["textbox_tick_biglabel_size"],
       "color": SCHEMES[SCHEME]["textbox_tick_biglabel_color"]}


@pytest.fixture(scope="module")
def stata():
    """Stata's picture of every sample command it measured."""
    samples = gh.family_samples()["samples"]
    return {cid: g for cid, g in gh.geometry(SCHEME).items()
            if cid in samples}


@pytest.fixture(scope="module")
def page(stata):
    return gh.family_page(sorted(stata), scheme=SCHEME)


def _layer(fig):
    layers = [r for r in fig.renderers
              if getattr(r, "_dash_shape_spec", None) is not None]
    assert len(layers) == 1
    return layers[0]


def _boxes(fig, layer, region):
    """The drawn bars in Stata's px, as (x0, x1, y0, y1, fill)."""
    d = layer.data_source.data
    horiz = layer._dash_shape_axis["orient"] == "h"
    colors = layer.glyph.fill_color.transform.args["colors"]
    out = []
    for i, v in enumerate(d[P + "value"]):
        if v != v:
            continue
        cat = (d[P + "lo"][i], d[P + "hi"][i])
        val = (d[P + "base"][i], d[P + "end"][i])
        xs, ys = (val, cat) if horiz else (cat, val)
        xs = sorted(gh.stata_px(fig, region, x=float(q)) for q in xs)
        ys = sorted(gh.stata_px(fig, region, y=float(q)) for q in ys)
        out.append((xs[0], xs[1], ys[0], ys[1],
                    colors[d[P + "series"][i] % len(colors)]))
    return out


class TestDraw:

    def test_bars_equal_stata(self, stata, page):
        """Every bar is where Stata drew it, in its colour, on Stata's
        value scale: plain, one, two and three over()s, several y
        variables, asyvars, stacks (one negative), percentages, hbar's
        order and exclude0."""
        for cid, g in stata.items():
            fig = page.figures[cid]
            layer = _layer(fig)
            horiz = layer._dash_shape_axis["orient"] == "h"
            assert horiz == g["cmd"].startswith("graph hbar"), cid
            W, H = g["graph_px"]["w"], g["graph_px"]["h"]
            # By category place, then along the value scale (a stack).
            key = (lambda b: (b[2], b[0])) if horiz else (
                lambda b: (b[0], b[2]))
            mine = sorted(_boxes(fig, layer, g["plotregion_px"]), key=key)
            theirs = sorted(((b["x0"], b["x1"], b["y0"], b["y1"], b["fill"])
                             for b in g["bars"]), key=key)
            assert len(mine) == len(theirs), cid
            for m, t in zip(mine, theirs):
                assert m[0] == pytest.approx(t[0], abs=PLACE * W), cid
                assert m[1] == pytest.approx(t[1], abs=PLACE * W), cid
                assert m[2] == pytest.approx(t[2], abs=PLACE * H), cid
                assert m[3] == pytest.approx(t[3], abs=PLACE * H), cid
                assert m[4] == t[4], cid
            rng, ax = ((fig.x_range, fig.xaxis[0]) if horiz
                       else (fig.y_range, fig.yaxis[0]))
            lo, hi = sorted((rng.start, rng.end))
            assert (lo <= 0 <= hi) == g["value_axis"]["zero_included"], cid
            assert list(ax.ticker.ticks) == sorted(
                float(t.replace(",", ""))
                for t in g["value_axis"]["tick_labels"]), cid

    def test_labels_titles_and_legend(self, stata, page):
        """The value axis's title and number format, the legend's keys (none for one
        series), every row of category labels and blabel(bar)'s texts
        and places are Stata's."""
        for cid, g in stata.items():
            fig = page.figures[cid]
            layer = _layer(fig)
            horiz = layer._dash_shape_axis["orient"] == "h"
            W, H = g["graph_px"]["w"], g["graph_px"]["h"]
            val, cat = ((fig.xaxis[0], fig.yaxis[0]) if horiz
                        else (fig.yaxis[0], fig.xaxis[0]))
            assert (val.axis_label or None) == g["value_axis"]["title"], cid
            # The value axis writes its ticks in the y variable's format
            # on either side: where Stata writes "2,000", dash's format
            # has the comma (%8.0gc).
            if any("," in t for t in g["value_axis"]["tick_labels"]):
                assert val.formatter.args["fmt"].endswith("c"), cid
            assert not cat.axis_label, cid
            keys = [i.label.value for lg in fig.legend if lg.visible
                    for i in lg.items]
            assert keys == ([] if g["legend"] == "none"
                            else g["legend"]), cid
            # A key's swatch fills its key box, as Stata's does (pairs
            # pie-over, pie-s2color: Stata's 34 by 14 px, dash's 28 by
            # 11 while Bokeh drew the quad a tenth inside the box).
            for lg in fig.legend:
                for i in (lg.items if lg.visible else ()):
                    (sw,) = i.renderers
                    assert sw.glyph.defs["@dash_key"].args["shape"] == \
                        "rect", cid
            c = "y" if horiz else "x"
            for at, model in enumerate(layer._dash_shape_axes):
                want = [lab["text"] for lab in sorted(
                    (lab for lab in g["category_labels"]
                     if lab["level"] == at + 1), key=lambda lab: lab[c])]
                over = model.major_label_overrides
                assert [over[t] for t in sorted(over)] == want, (cid, at)
                # An outer over()'s labels are the scheme's big tick
                # labels (Stata's SVG: 123.69 of 3240 units, medium).
                if at:
                    assert (model.major_label_text_font_size,
                            model.major_label_text_color) == (
                        "%gpt" % BIG["size"]["pt_at_4in"], BIG["color"]), cid
            sets = mlabel_sets(fig)
            assert len(sets) == (1 if g["bar_labels"] else 0), cid
            if not sets:
                continue
            lab, d = sets[0], layer.data_source.data
            assert lab.source is layer.data_source
            assert (lab.x, lab.y) == (P + "pos", P + "end")
            fmt = lab.text.transform.args["fmt"]
            mine = sorted(
                (gh.stata_px(fig, g["plotregion_px"], x=d[P + "pos"][i]),
                 gh.stata_px(fig, g["plotregion_px"], y=d[P + "end"][i]),
                 dr._dash_js("dash_fmt_text", d[P + "value"][i], fmt, None,
                             "period", None).strip())
                for i in range(len(d[P + "value"])))
            theirs = sorted((t["x"], t["y"], t["text"])
                            for t in g["bar_labels"])
            assert [m[2] for m in mine] == [t[2] for t in theirs], cid
            for m, t in zip(mine, theirs):
                assert m[0] == pytest.approx(t[0], abs=PLACE * W), cid
                # Stata's y is the text's baseline, above the bar's end.
                assert 0 < m[1] - t[1] < 0.03 * H, cid
            assert lab.y_offset < 0 and lab.text_baseline == "bottom"
            assert lab.text_align == "center"


UNIT, _units, _px_units = gh.UNIT, gh.units, gh.px_units
#: Stata's thin line and its bar label's size, in those units.
THIN, BLABEL = 6.48, 89.94


def _pads(padding):
    """A text glyph's padding as its four sides, in Stata's SVG units."""
    p = padding or 0
    if not isinstance(p, dict):
        p = {"left": p, "right": p, "top": p, "bottom": p}
    elif "x" in p:
        p = {"left": p["x"], "right": p["x"], "top": p["y"], "bottom": p["y"]}
    return {k: _px_units(v) for k, v in p.items()}


def _text_width(text, size):
    """A bar label's width in Helvetica at *size*: a digit or a letter
    is .556 of the size wide, a point or a comma half that."""
    return sum(0.278 if c in ".,' " else 0.556 for c in str(text)) * size


def _runs(lines, along):
    """Lines that lie on one line (a dashed line is written as its
    dashes) as one run each: (place across, start, end, stroke, width,
    dashed)."""
    a, b, c = (("x1", "x2", "y1") if along == "x" else ("y1", "y2", "x1"))
    by = {}
    for ln in lines:
        by.setdefault((round(ln[c]), ln["stroke"], ln["width"]), []).append(ln)
    out = []
    for k, v in by.items():
        # Three or more pieces are dashes; fewer are lines of their own
        # (a value axis's tick mark lies on the category axis's line).
        for part in ([v] if len(v) > 2 else [[ln] for ln in v]):
            out.append((k[0], min(min(ln[a], ln[b]) for ln in part),
                        max(max(ln[a], ln[b]) for ln in part), k[1], k[2],
                        len(part) > 2 or bool(part[0]["dash"])))
    return sorted(out)


class _Stata:
    """One probe of the option fixture, read by what each mark is."""

    def __init__(self, g):
        self.g, self.pr = g, g["plotregion_px"]
        self.horiz = g["cmd"].startswith("graph hbar")
        self.W, self.H = g["graph_px"]["w"], g["graph_px"]["h"]
        self.skip = set()

    def inside(self, x, y, tol=1.0):
        pr = self.pr
        return (pr["x0"] - tol <= x <= pr["x1"] + tol
                and pr["y0"] - tol <= y <= pr["y1"] + tol)

    def bars(self):
        """(x0, x1, y0, y1, fill, outline colour, outline width)."""
        out, rects = [], self.g["rects"]
        for i, r in enumerate(rects):
            if r["fill"] in (None, "none") or not (
                    self.inside(r["x0"], r["y0"]) and self.inside(r["x1"], r["y1"])):
                continue
            nxt = rects[i + 1] if i + 1 < len(rects) else {}
            edge = nxt if nxt.get("fill") == "none" else {}
            out.append((r["x0"], r["x1"], r["y0"], r["y1"], r["fill"],
                        edge.get("stroke"), edge.get("stroke_width")))
        return out

    def _texts(self):
        return [t for t in self.g["texts"] if t["role"] is None]

    def bar_labels(self):
        return [t for t in self._texts()
                if self.inside(t["x"], t["y"], -5)
                or abs(t["size"] - BLABEL) < 1]

    def cat_labels(self):
        pr, own = self.pr, self.bar_labels()
        out = []
        for t in self._texts():
            if t in own:
                continue
            if self.horiz:
                ok = (pr["y0"] - 60 <= t["y"] <= pr["y1"] + 60
                      and not pr["x0"] + 5 <= t["x"] <= pr["x1"] - 5)
            else:
                ok = (pr["x0"] - 60 <= t["x"] <= pr["x1"] + 60
                      and not pr["y0"] + 5 <= t["y"] <= pr["y1"] - 5)
            if ok:
                out.append(t)
        return out

    def _split(self):
        """The lines along the category axis and those across it, less
        the dashes of a bar's or a label box's outline (``skip``: their
        colours, where the width is not the thin line's)."""
        own = [ln for ln in self.g["lines"]
               if not (ln["stroke"] in self.skip and ln["width"] != THIN)]
        h = [ln for ln in own if ln["y1"] == ln["y2"]]
        v = [ln for ln in own if ln["x1"] == ln["x2"]]
        return (v, h) if self.horiz else (h, v)

    def cat_lines(self):
        """The category rows' lines: runs along the axis, off the plot's
        inside, longer than a third of it."""
        pr = self.pr
        lo, hi = ((pr["x0"], pr["x1"]) if self.horiz else (pr["y0"], pr["y1"]))
        span = (pr["y1"] - pr["y0"]) if self.horiz else (pr["x1"] - pr["x0"])
        return [r for r in _runs(self._split()[0], "y" if self.horiz else "x")
                if (r[0] <= lo + 2 or r[0] >= hi - 2) and r[2] - r[1] > span / 3]

    def cat_ticks(self):
        """Short lines across the axis that touch or cross one of the
        plot's two category edges: (place, length, stroke, width)."""
        pr = self.pr
        edges = ((pr["x0"], pr["x1"]) if self.horiz else (pr["y0"], pr["y1"]))
        a, b, c = ("x1", "x2", "y1") if self.horiz else ("y1", "y2", "x1")
        out = []
        for ln in self._split()[1]:
            p, q = sorted((ln[a], ln[b]))
            if q - p < 400 and any(p - 3 <= e <= q + 3 for e in edges):
                out.append((ln[c], q - p, ln["stroke"], ln["width"]))
        return out

    def spikes(self):
        """A confidence interval's lines: runs across the axis inside
        the plot, off its edges and off the bars' edges, that do not
        cross the whole plot: (place, low end, high end, stroke, width,
        dashed)."""
        return [r for r in self._across() if not self._whole(r)]

    def grid(self):
        """The category grid: the fixture's ``cat_grid`` (the lines in
        the scheme's grid colour) and the runs of another colour that
        cross the whole plot: (place, stroke, width, dashed)."""
        return sorted(
            [(r["at"], r["stroke"], r["width"], r["dash"])
             for r in self.g.get("cat_grid") or []]
            + [(r[0], r[3], r[4], r[5]) for r in self._across()
               if self._whole(r)])

    def _whole(self, run):
        pr = self.pr
        span = (pr["x1"] - pr["x0"]) if self.horiz else (pr["y1"] - pr["y0"])
        return run[2] - run[1] > 0.9 * span

    def _across(self):
        pr = self.pr
        i, j = (2, 3) if self.horiz else (0, 1)
        off = [e for b in self.bars() for e in (b[i], b[j])] + (
            [pr["y0"], pr["y1"]] if self.horiz else [pr["x0"], pr["x1"]])
        c = "y1" if self.horiz else "x1"
        return [r for r in _runs(
            [ln for ln in self._split()[1]
             if self.inside(ln["x1"], ln["y1"], 3)
             and self.inside(ln["x2"], ln["y2"], 3)
             and all(abs(ln[c] - e) > 3 for e in off)],
            "x" if self.horiz else "y")]


class TestOptions:

    @pytest.fixture(scope="class")
    def probes(self):
        return gh.option_geometry()

    @pytest.fixture(scope="class")
    def opage(self, probes):
        """The probes' graphs by id and the scheme, from pages of sixty
        graphs (a page holds a hundred at most)."""
        ids, figs, scheme = sorted(probes), {}, None
        for at in range(0, len(ids), 60):
            page = gh.family_page(ids[at:at + 60], scheme=SCHEME)
            figs.update(page.figures)
            scheme = page.scheme
        return figs, scheme

    def test_drawn_options(self, probes, opage):
        """Every option and suboption graph bar takes is drawn as Stata
        draws it (D103), one probe each: the bars' places, fills and
        outlines; every row of category labels with its texts, places,
        size, colour, angle and side; the category rows' lines and tick
        marks; the bar labels' texts, places, look and boxes; a
        confidence interval's lines; the value axis's side; the legend.
        A probe Stata draws no differently (``same``) holds the plain
        command's picture."""
        figures, scheme = opage
        thin = scheme.bar_line_width
        for cid, g in probes.items():
            st = _Stata(g)
            fig = figures[cid]
            layer = _layer(fig)
            # A dashed outline's dashes are no axis line and no tick.
            st.skip = {o.glyph.line_color for o in layer._dash_shape_outlines}
            st.skip |= {lab.glyph.border_line_color
                        for lab in getattr(layer, "_dash_shape_label_sets", [])
                        if lab.glyph.border_line_dash}
            # The value scale's end margin is a share of an estimated
            # plot; with two label columns beside lying bars the bars'
            # ends stand 1% of the graph off, inside D89's 2%.
            place = 0.02 if cid == "o_showyvh" else PLACE
            horiz = st.horiz
            W, H, pr = st.W, st.H, st.pr
            assert (layer._dash_shape_axis["orient"] == "h") == horiz, cid
            d = layer.data_source.data
            cat_px = (lambda v: gh.stata_px(fig, pr, y=float(v))) if horiz \
                else (lambda v: gh.stata_px(fig, pr, x=float(v)))
            val_px = (lambda v: gh.stata_px(fig, pr, x=float(v))) if horiz \
                else (lambda v: gh.stata_px(fig, pr, y=float(v)))
            CAT, VAL = (H, W) if horiz else (W, H)

            # -- the bars -------------------------------------------------
            key = (lambda b: (round(b[2]), b[0])) if horiz else (
                lambda b: (round(b[0]), b[2]))
            lines = layer.glyph.line_color.transform.args["colors"]
            lw = layer.glyph.line_width
            widths = (lw.transform.args["colors"]
                      if getattr(lw, "transform", None) is not None else None)
            dashed = {o.view.filter.indices[0]: o
                      for o in layer._dash_shape_outlines}
            mine = []
            for i, b in zip([i for i, v in enumerate(d[P + "value"])
                             if v == v], _boxes(fig, layer, pr)):
                si = d[P + "series"][i]
                o = next((o for o in layer._dash_shape_outlines
                          if i in o.view.filter.indices), None)
                mine.append(b + (
                    o.glyph.line_color if o else lines[si % len(lines)],
                    o.glyph.line_width if o else
                    (widths[si % len(widths)] if widths else lw),
                    bool(o)))
            mine.sort(key=key)
            theirs = sorted(st.bars(), key=key)
            assert len(mine) == len(theirs), cid
            for m, t in zip(mine, theirs):
                assert m[0] == pytest.approx(t[0], abs=place * W), cid
                assert m[1] == pytest.approx(t[1], abs=place * W), cid
                assert m[2] == pytest.approx(t[2], abs=place * H), cid
                assert m[3] == pytest.approx(t[3], abs=place * H), cid
                assert m[4] == t[4], cid
                if m[7]:
                    # A dashed outline: Stata writes its dashes as lines.
                    assert m[5] in {ln["stroke"] for ln in g["lines"]}, cid
                elif t[5]:
                    assert m[5] == t[5], cid
                    assert m[6] / thin * THIN == pytest.approx(
                        t[6], rel=0.15), cid

            # -- the category labels --------------------------------------
            mine, side = [], set()
            for model in layer._dash_shape_axes:
                where = ("right" if model in fig.right else "left") if horiz \
                    else ("above" if model in fig.above else "below")
                for tick, text in model.major_label_overrides.items():
                    if str(text).strip():
                        side.add(where)
                        mine.append((
                            str(text).strip(), cat_px(tick),
                            _units(model.major_label_text_font_size),
                            model.major_label_text_color,
                            abs(float(model.major_label_orientation))
                            if not isinstance(model.major_label_orientation,
                                              str) else 0.0))
            theirs = sorted((t["text"], t["y" if horiz else "x"], t["size"],
                             t["fill"], abs(float(t["rotate"] or 0)))
                            for t in st.cat_labels())
            mine.sort()
            assert [m[0] for m in mine] == [t[0] for t in theirs], cid
            for m, t in zip(mine, theirs):
                assert m[1] == pytest.approx(t[1], abs=0.02 * CAT), (cid, m[0])
                assert m[2] == pytest.approx(t[2], rel=0.10), (cid, m[0])
                assert m[3] == t[3], (cid, m[0])
                if not horiz:
                    import math
                    assert math.degrees(m[4]) == pytest.approx(
                        t[4], abs=1), (cid, m[0])
            # A staggered row (label(alternate)): the labels that stand
            # on the further row are those of Stata's picture.
            edge = (pr["x1"] if "right" in side else pr["x0"]) if horiz \
                else (pr["y0"] if "above" in side else pr["y1"])
            for near in layer._dash_shape_axes:
                rest = [m for m in layer._dash_shape_axes
                        if getattr(m, "_dash_cat_far", False)
                        and m._dash_cat_level == near._dash_cat_level]
                if near._dash_cat_far or not rest:
                    continue
                got = sorted([(cat_px(k), False)
                              for k in near.major_label_overrides]
                             + [(cat_px(k), True)
                                for k in rest[0].major_label_overrides])
                texts = {str(v) for m in (near, rest[0])
                         for v in m.major_label_overrides.values()}
                row = sorted((t for t in st.cat_labels()
                              if t["text"] in texts and abs(t["size"] - _units(
                                  near.major_label_text_font_size))
                              < 0.05 * t["size"]),
                             key=lambda t: t["y" if horiz else "x"])
                off = [abs(t["x" if horiz else "y"] - edge) for t in row]
                assert [f for _a, f in got] == [
                    d > min(off) + 30 for d in off], cid
            if theirs:
                their_side = {
                    ("right" if t["x"] > pr["x1"] else "left") if horiz
                    else ("above" if t["y"] < pr["y0"] else "below")
                    for t in st.cat_labels()}
                assert side == their_side, cid

            # -- the category rows' lines and tick marks -------------------
            lo, hi = ((pr["y0"], pr["y1"]) if horiz else (pr["x0"], pr["x1"]))
            mine = []
            for model in layer._dash_shape_axes:
                if model.axis_line_color is None:
                    continue
                b = model.bounds
                ext = (lo, hi) if isinstance(b, str) else tuple(
                    sorted(cat_px(v) for v in b))
                mine.append((model.axis_line_color,
                             model.axis_line_width, bool(model.axis_line_dash),
                             ext))
            theirs = st.cat_lines()
            assert len(mine) == len(theirs), cid
            for m, t in zip(mine, theirs if not layer._dash_shape_axes[0]
                            in (fig.above + fig.right) else theirs[::-1]):
                assert m[0] == t[3], cid
                assert m[1] / scheme.axis_line_width * THIN == pytest.approx(
                    t[4], rel=0.15), cid
                assert m[2] == t[5], cid
                if not isinstance(layer._dash_shape_axes[0].bounds, str) \
                        or len(mine) == 1:
                    assert m[3][0] == pytest.approx(t[1], abs=0.02 * CAT), cid
                    assert m[3][1] == pytest.approx(t[2], abs=0.02 * CAT), cid
            main = layer._dash_shape_axes[0]
            # An interval's dashes near the edge are no tick marks.
            own = {(s[3], s[4]) for s in ([] if g["boxes"] else st.spikes())
                   if s[2] - s[1] > 60}
            # Nor are a category grid's dashes at the plot's edge.
            own |= {(t[1], t[2]) for t in st.grid()}
            ticks = [t for t in st.cat_ticks() if (t[2], t[3]) not in own]
            drawn = main.major_tick_line_color is not None
            assert drawn == bool(ticks), cid
            if drawn:
                assert len(ticks) == len(main.ticker.ticks), cid
                assert main.major_tick_line_color == ticks[0][2], cid
                assert main.major_tick_line_width / scheme.tick_line_width \
                    * THIN == pytest.approx(ticks[0][3], rel=0.15), cid
                assert _px_units(main.major_tick_out + main.major_tick_in) \
                    == pytest.approx(ticks[0][1], abs=max(
                        12, 0.25 * ticks[0][1])), cid

            # -- the category grid ----------------------------------------
            # label(grid) and an axis style's grid: a line across the
            # plot at each of the row's labels, in the scheme's grid
            # look or glcolor()'s, glwidth()'s and glpattern()'s.
            mine = sorted(
                (cat_px(tick), gr.grid_line_color, gr.grid_line_width,
                 bool(gr.grid_line_dash))
                for gr in (getattr(m, "_dash_cat_grid", None)
                           for m in layer._dash_shape_axes)
                if gr is not None for tick in gr.ticker.ticks)
            theirs = st.grid()
            assert len(mine) == len(theirs), cid
            for m, t in zip(mine, theirs):
                assert m[0] == pytest.approx(t[0], abs=0.02 * CAT), cid
                assert m[1] == t[1], cid
                assert m[2] / scheme.grid_line_width * 9.72 == pytest.approx(
                    t[2], rel=0.15), cid
                assert m[3] == t[3], cid
            for gr in fig.center:
                if "dash_cat_grid" in (getattr(gr, "tags", None) or ()):
                    assert gr.level == "underlay" and gr.visible, cid

            # Each text by its middle across and its baseline, as Stata
            # writes it: placement()'s compass point, and the text's
            # place in a box width() or height() sizes.
            mine = []
            for lab in getattr(layer, "_dash_shape_label_sets", []):
                gl = lab.glyph
                tr = getattr(gl.text, "transform", None)
                for i in range(len(d[P + "pos"])):
                    v = d[lab._dash_label_col][i]
                    if tr is not None:
                        if v != v:
                            continue
                        text = (tr.args["pre"] + dr._dash_js(
                            "dash_fmt_text", v, tr.args["fmt"], None,
                            "period", None).strip() + tr.args["post"])
                    else:
                        text = str(v)
                        if not text or d[P + "value"][i] != d[P + "value"][i]:
                            continue
                    size = _units(gl.text_font_size)
                    pad = _pads(gl.padding)
                    wide = _text_width(text, size)
                    x = gh.stata_px(fig, pr, x=float(d[gl.x][i])) \
                        + _px_units(gl.x_offset) + {
                            "left": wide / 2 + pad["left"],
                            "right": -wide / 2 - pad["right"]}.get(
                                gl.text_align, 0)
                    y = gh.stata_px(fig, pr, y=float(d[gl.y][i])) \
                        + _px_units(gl.y_offset) + {
                            "bottom": -0.2 * size - pad["bottom"],
                            "top": 0.8 * size + pad["top"]}.get(
                                gl.text_baseline, 0.3 * size)
                    mine.append((text, round(x), round(y), size,
                                 gl.text_color, gl))
            theirs = sorted(
                (t["text"], round(t["x"] + {"middle": 0, "end": -1}.get(
                    t["anchor"], 1) * _text_width(t["text"], t["size"]) / 2),
                 round(t["y"]), t["size"], t["fill"])
                for t in st.bar_labels())
            mine.sort(key=lambda m: m[:3])
            assert [m[0] for m in mine] == [t[0] for t in theirs], cid
            for m, t in zip(mine, theirs):
                assert m[1] == pytest.approx(t[1], abs=0.012 * W), (cid, m[0])
                # An interval's end labels stand 41 units off (D89).
                assert m[2] == pytest.approx(t[2], abs=(
                    0.015 if cid.startswith("o_ci") else 0.012) * H), (
                        cid, m[0])
                assert m[3] == pytest.approx(t[3], rel=0.10), (cid, m[0])
                assert m[4] == t[4], (cid, m[0])
            # A label Stata writes in the graph's margin beyond the
            # bars' ends has that margin inside the figure, where it
            # can be drawn (BUGS.md, 08dec2026: a boxed label over the
            # tallest bar was cut off at the canvas's edge).
            side, i = ("right", 1) if horiz else ("top", 3)
            held = list(fig.right if horiz else fig.above)
            if not horiz and fig.title is not None:
                held.append(fig.title)
            free = not any(
                getattr(h, "visible", True) and (
                    not hasattr(h, "text") or str(h.text or "").strip())
                for h in held)
            if mine and "by(" not in g["cmd"]:
                moved = [s for s in fig._dash_gm_item["sides"]
                         if s[0] == "min_border_" + side] \
                    if getattr(fig, "_dash_gm_item", None) else []
                assert bool(moved) == free, cid
                assert (fig._dash_gmargin[i] == 0) == free, cid
                if free:
                    # Stata's margin there, in px of the smaller side.
                    assert moved[0][2] == pytest.approx(
                        scheme.graph_margin_sides[i] / 100.0
                        * min(fig._dash_gsize) * 96.0, abs=1), cid
            scaled = {(id(e[0]), e[1])
                      for e in dr._dash_width_scale_entries([fig])}
            boxes = g["boxes"]
            frames = getattr(layer, "_dash_shape_label_boxes", [])
            for m in mine:
                gl = m[5]
                assert (gl.background_fill_color is not None or bool(frames)) \
                    == bool(boxes), cid
                if not boxes or frames:
                    continue
                b = boxes[0]
                assert gl.background_fill_color == b["fill"], cid
                if gl.border_line_dash:
                    # A dashed outline: Stata writes its dashes as lines.
                    assert gl.border_line_color in {
                        ln["stroke"] for ln in g["lines"]}, cid
                else:
                    assert gl.border_line_color == b["stroke"], cid
                    # Stata strokes a box's path twice as wide and clips
                    # it.
                    assert gl.border_line_width / thin * THIN == \
                        pytest.approx(b["stroke_width"] / 2, rel=0.15), cid
                pad = _pads(gl.padding)
                assert (pad["top"] + pad["bottom"] > 0) == (
                    b["y1"] - b["y0"] > 1.5 * m[3]), cid
                if pad["top"] + pad["bottom"] > 0:
                    # margin(), or height(): the box is as high as
                    # Stata's -- height()'s to the line BokehJS draws,
                    # _DASH_GBAR_TEXT_BOX of the size -- and grows with
                    # the page as the text does (BUGS.md, 08dec2026).
                    line, rel = ((dr._DASH_GBAR_TEXT_BOX, 0.06)
                                 if "height(" in g["cmd"] else (1.0, 0.15))
                    assert line * m[3] + pad["top"] + pad["bottom"] == \
                        pytest.approx(b["y1"] - b["y0"], rel=rel), cid
                    assert (id(gl), "padding") in scaled, cid
            # A box drawn at a size of its own (width()): its sides
            # stand where Stata's do.
            got = []
            for fr in frames:
                gl = fr.glyph
                wide, high = (_px_units(v) for v in fr._dash_box_size)
                assert (id(gl), "padding") in scaled, cid
                assert gl.background_fill_color == boxes[0]["fill"], cid
                assert gl.border_line_color == boxes[0]["stroke"], cid
                for i, v in enumerate(d[fr._dash_label_col]):
                    if v != v:
                        continue
                    x = gh.stata_px(fig, pr, x=float(d[gl.x][i])) \
                        + _px_units(gl.x_offset)
                    y = gh.stata_px(fig, pr, y=float(d[gl.y][i])) \
                        + _px_units(gl.y_offset)
                    got.append((x - wide / 2, x + wide / 2,
                                y - high / 2, y + high / 2))
            if frames:
                want = sorted((b["x0"], b["x1"], b["y0"], b["y1"])
                              for b in boxes)
                assert len(got) == len(want), cid
                for m, t in zip(sorted(got), want):
                    assert m[0] == pytest.approx(t[0], abs=0.012 * W), cid
                    assert m[1] == pytest.approx(t[1], abs=0.012 * W), cid
                    assert m[2] == pytest.approx(t[2], abs=0.012 * H), cid
                    assert m[3] == pytest.approx(t[3], abs=0.012 * H), cid

            # -- a confidence interval's lines -----------------------------
            ci = getattr(layer, "_dash_shape_ci", None)
            spikes = st.spikes()
            long = [] if g["boxes"] else [
                s for s in spikes if s[2] - s[1] > 60]
            assert (ci is not None) == bool(long), cid
            if ci is not None:
                mine = sorted((cat_px(d[P + "pos"][i]),
                               *sorted((val_px(d[P + "ci_lo"][i]),
                                        val_px(d[P + "ci_hi"][i])))
                               ) for i, v in enumerate(d[P + "ci_lo"]) if v == v)
                assert len(mine) == len(long), cid
                for m, t in zip(mine, long):
                    assert m[0] == pytest.approx(t[0], abs=PLACE * CAT), cid
                    assert m[1] == pytest.approx(t[1], abs=PLACE * VAL), cid
                    assert m[2] == pytest.approx(t[2], abs=PLACE * VAL), cid
                assert ci.line_color == long[0][3], cid
                assert bool(ci.line_dash) == long[0][5], cid
                medium = dr.OptionTranslator.translate_lwidth("medium")
                assert ci.line_width / medium * 9.72 == pytest.approx(
                    long[0][4], rel=0.15), cid

            # -- the value axis's side and the legend ----------------------
            vt = [t for t in g["texts"] if t["role"] == "vtick"]
            if vt:
                if horiz:
                    assert (fig.xaxis[0] in fig.above) == (
                        vt[0]["y"] < pr["y0"]), cid
                else:
                    assert (fig.yaxis[0] in fig.right) == (
                        vt[0]["x"] > pr["x1"]), cid
            items = [i for lg in fig.legend if lg.visible for i in lg.items]
            assert [i.label.value for i in items] == [
                t["text"] for t in g["texts"] if t["role"] == "legend"], cid
            # A key is its series' swatch alone, its edge as wide as the
            # series' bars' (pair gbar-opt-bar: bar(1, lwidth(thick))).
            lw = layer.glyph.line_width
            tr = getattr(lw, "transform", None)
            for k, item in enumerate(items):
                assert len(item.renderers) == 1, cid
                want = tr.args["colors"][k] if tr is not None else lw
                assert item.renderers[0].glyph.line_width == want, (cid, k)
            # Room beyond a row (axis(outergap())) is an axis with a tick:
            # Bokeh gives one with none no depth (pair gbar-opt-outer).
            for ax in fig.below + fig.above + fig.left + fig.right:
                if "dash_cat_gap" in (getattr(ax, "tags", None) or ()):
                    assert ax.ticker.ticks and ax.major_tick_out > 0, cid
            if "same" in g:
                assert g["same"], cid


    def test_by_panels(self):
        """by() draws a panel for each group and one more under total,
        each with its own group's bars: the means of price over rep78
        among the panel's rows.  Every panel keeps the whole graph's
        categories, empty where it has no row, and the value scale is
        ticked at the scheme's count, as Stata draws ``graph bar price,
        over(rep78) by(foreign)`` (pair gbar-by: Foreign keeps 1 and 2;
        0(2,000)8,000 over means to 6,607)."""
        S = gh.family_samples()
        df = pd.DataFrame(S["data"]).dropna(subset=["rep78"])
        want = [df[df["foreign"] == v].groupby("rep78")["price"].mean()
                for v in sorted(df["foreign"].unique())]
        for cid, groups in (("by2", want), ("by3", want + [
                df.groupby("rep78")["price"].mean()])):
            figs = gh.family_page([cid], scheme=SCHEME).figures
            assert len(figs) == len(groups), cid
            for k, means in enumerate(groups):
                d = _layer(figs["%s__by__%d" % (cid, k)]).data_source.data
                got = [v for v in d[P + "value"] if v == v]
                assert got == pytest.approx(list(means)), (cid, k)
                fig = figs["%s__by__%d" % (cid, k)]
                cats = [str(int(v)) for v in sorted(df["rep78"].unique())]
                axis = _layer(fig)._dash_shape_axes[0]
                assert [axis.major_label_overrides[t]
                        for t in axis.ticker.ticks] == cats, (cid, k)
                assert len(d[P + "value"]) == len(cats), (cid, k)
                assert list(fig.yaxis[0].ticker.ticks) == [
                    0, 2000, 4000, 6000, 8000], (cid, k)
        # hbar: Stata labels the categories of every panel (pair hbar-by).
        hb = copy.deepcopy(S)
        hb["samples"]["by2"]["graph"]["plots"][0]["type"] = "ghbar"
        figs = gh.family_page(["by2"], scheme=SCHEME, samples=hb).figures
        for k in range(2):
            fig = figs["by2__by__%d" % k]
            assert all(a.visible for a in fig.yaxis), k
            assert _layer(fig)._dash_shape_axes[0] in fig.left, k


class TestScheme:

    def test_drawn_look_equals_the_scheme(self):
        """The fill, the outline and its width, the gaps between bars,
        between groups and at the ends, and blabel()'s size, gap and
        place are the scheme's (``scheme_truth.json``'s ``bar``), under
        stcolor, s2color and economist (no gap at the ends); every
        shipped scheme's file carries graph bar's keys (WP-53 SC-1).
        The scheme's label style is none: a graph without blabel() has
        no bar label.  Under each of the 26 schemes the two series'
        fills and outlines are the colours Stata's own picture has
        (``family_scheme_chain_truth.json``)."""
        px = dr.OptionTranslator.PX_PER_PT
        for name, drawn in gh.family_samples(
                "family_scheme_chain_truth.json").items():
            g = _layer(gh.family_page(["yv2"], scheme=name)
                       .figures["yv2"]).glyph
            for got, want in (
                    (g.fill_color.transform.args["colors"][:2],
                     drawn["bar"]["fills"][:2]),
                    (g.line_color.transform.args["colors"][:2],
                     [o[0] for o in drawn["bar"]["outline"][:2]])):
                for a, b in zip(got, want):
                    assert max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16))
                               for i in (1, 3, 5)) <= 1, (name, got, want)
        for name in ("stcolor", "s2color", "economist"):
            want = SCHEMES[name]["bar"]
            assert want["written"]
            page = gh.family_page(["yv2", "b9"], scheme=name)
            fig = page.figures["yv2"]
            layer = _layer(fig)
            g, d = layer.glyph, layer.data_source.data
            two = want["series"][:2]
            assert g.fill_color.transform.args["colors"][:2] == [
                dr.GlyphMapper._blend_intensity(s["fill"],
                                                s["fill_intensity"])
                for s in two], name
            assert g.line_color.transform.args["colors"][:2] == [
                dr.GlyphMapper._blend_intensity(s["line"],
                                                s["line_intensity"])
                for s in two], name
            # economist's vvthin is under the 0.3 pt floor of a drawn line.
            assert g.line_width == pytest.approx(
                max(two[0]["line_width"]["pt_at_4in"], 0.3) * px), name
            # Two series in two groups: bars 0 and 1, then 2 and 3.
            lo, hi = d[P + "lo"], d[P + "hi"]
            w = hi[0] - lo[0]
            start = min(layer._dash_shape_axis["range"])
            assert (lo[1] - hi[0]) / w * 100 == pytest.approx(
                want["gap"], abs=1e-6), name
            assert (lo[2] - hi[1]) / w * 100 == pytest.approx(
                want["group_gap"]), name
            assert (lo[0] - start) / w * 100 == pytest.approx(
                want["outer_gap"]), name
            assert want["label_style"] == "none" and not mlabel_sets(fig)
            (lab,) = mlabel_sets(page.figures["b9"])
            assert lab.text_font_size == "%gpt" % want[
                "label_size"]["pt_at_4in"], name
            assert want["label_pos"] == "outside"
            assert lab.text_baseline == "bottom" and lab.y_offset == \
                pytest.approx(-want["label_gap"]["pt_at_4in"] * px,
                              rel=1e-3), name
