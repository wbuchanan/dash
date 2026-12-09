"""test_graph_box.py -- ``dash box`` and ``dash hbox`` as drawn (WP-53,
section 53-04).

Each graph is what the dash command stored
(``test/fixtures/gbox_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do`` with GS_SET=box), and is held
to what Stata drew for the command of the same id
(``box_geometry_truth.json``, ``scripts/extract_graph_family53_truth.do``).
The boxes' numbers are test_graph_shapes.py's (``TestBox``).
"""
import math

import pytest

import graph_shapes_helpers as gh

dr, P = gh.dr, gh.P
#: Stata's units a box may stand from Stata's: one series a graph (the
#: plot region is Stata's), and with a legend beside the plot, whose
#: width moves the region's margin (0.6% of the graph; D89).
NEAR, NEAR_KEYED = 12.0, 35.0
#: by() draws one plot a group: not one figure's picture.
BY = {"b_by", "b_by_missing", "b_by_total", "h_by"}


@pytest.fixture(scope="module")
def samples():
    return gh.family_samples("gbox_spec_samples.json")


@pytest.fixture(scope="module")
def stata():
    return gh.truth("box_geometry_truth.json")["probes"]


@pytest.fixture(scope="module")
def pages(samples):
    ids = [i for i in sorted(samples["samples"]) if i not in BY]
    return {"stcolor": gh.family_page(ids, samples=samples),
            "s2color": gh.family_page(
                ["b1", "b2", "b3", "b4", "b5", "h1", "h2", "h3", "h4", "h5"],
                scheme="s2color", samples=samples)}


def _colours(spec):
    """The colours a glyph paints its series with, or the one."""
    t = getattr(spec, "transform", None)
    return list(t.args["colors"]) if t is not None else [spec]


def _stata_boxes(t):
    """Stata's boxes: the filled rectangles inside the plot region."""
    reg = t["plotregion_px"]
    return sorted(
        (q["x"], q["y"], q["w"], q["h"]) for q in t["rects"]
        if q["fill"] not in ("#ffffff", "none", None)
        and reg["x0"] - 1 <= q["x"] and q["x"] + q["w"] <= reg["x1"] + 1
        and reg["y0"] - 1 <= q["y"] <= reg["y1"] + 1
        and q["w"] < 0.9 * (reg["x1"] - reg["x0"]))


def _dash_boxes(fig, t):
    """dash's boxes of *fig* in the units of Stata's picture *t*; a box
    of one value, which Stata draws as a line, left out."""
    r = gh.shape_renderer(fig)
    d, reg = r.data_source.data, t["plotregion_px"]
    lying = r._dash_shape_axis["orient"] == "h"
    out = []
    for i in range(len(d[P + "key"])):
        if math.isnan(d[P + "med"][i]) or d[P + "base"][i] == d[P + "end"][i]:
            continue
        v = [gh.stata_px(fig, reg, **{"x" if lying else "y": d[P + c][i]})
             for c in ("base", "end")]
        c = [gh.stata_px(fig, reg, **{"y" if lying else "x": d[P + c][i]})
             for c in ("lo", "hi")]
        x, y = (v, c) if lying else (c, v)
        out.append((min(x), min(y), abs(x[1] - x[0]), abs(y[1] - y[0])))
    return sorted(out)


class TestPlaces:
    """Where the boxes, the outside values and the scale stand (BH-2)."""

    def test_boxes_stand_where_statas_do(self, pages, stata):
        """Every sample Stata drew: as many boxes, each within NEAR of
        Stata's rectangle (NEAR_KEYED beside a legend) on all four
        sides, under both schemes; as many values outside as Stata's
        markers; and the value axis's ticks Stata's labels."""
        seen = 0
        for scheme, page in pages.items():
            for pid, fig in page.figures.items():
                t = stata.get("%s-%s" % (pid, scheme))
                if t is None:
                    continue
                seen += 1
                r = gh.shape_renderer(fig)
                mine, theirs = _dash_boxes(fig, t), _stata_boxes(t)
                assert len(mine) == len(theirs), (pid, scheme)
                near = NEAR_KEYED if len(set(
                    r.data_source.data[P + "series"])) > 1 else NEAR
                worst = max(abs(a - b) for m, s in zip(mine, theirs)
                            for a, b in zip(m, s))
                assert worst <= near, (pid, scheme, worst)
                out = r._dash_box_outside.data_source.data[P + "value"]
                if "marker" not in t["cmd"]:
                    assert len(out) == sum(
                        1 for c in t["circles"] if c["fill"]), (pid, scheme)
                lying = r._dash_shape_axis["orient"] == "h"
                reg = t["plotregion_px"]
                ticks = [float(x["text"].replace(",", ""))
                         for x in t["texts"]
                         if x["text"].replace(",", "").lstrip("-").isdigit()
                         and (x["y"] > reg["y1"] if lying
                              else x["x"] < reg["x0"])]
                axis = (fig.xaxis if lying else fig.yaxis)[0]
                assert list(axis.ticker.ticks) == sorted(ticks), (pid, scheme)
        assert seen == 38

    def test_scale_reaches_its_ticks(self, pages):
        """The scale holds the nice numbers beyond the boxes (measured
        09dec2026: graph hbox mpg, 12 to 41, is labelled from 10)."""
        page = pages["stcolor"]
        neg, mpg = page.figures["x_neg"], page.figures["x_mpg"]
        assert min(neg.yaxis[0].ticker.ticks) == -5000.0 >= neg.y_range.start
        assert min(mpg.xaxis[0].ticker.ticks) == 10.0 >= mpg.x_range.start

    def test_total_is_a_category_of_every_row(self, pages):
        """over(rep78, total) over(foreign): each origin gains a last
        category (total) of its rows that have a repair record (48 and
        21 of the 52 and 22: measured, Stata's total leaves out the rows
        its categories leave out)."""
        d = gh.shape_renderer(pages["stcolor"].figures["x_total2"]) \
            .data_source.data
        assert list(d[P + "g1"]) == ["1", "2", "3", "4", "5", "(total)"] * 2
        n = [k for g, k in zip(d[P + "g1"], d[P + "n"]) if g == "(total)"]
        assert n == [48, 21]
        assert [sum(d[P + "n"][:5]), sum(d[P + "n"][6:11])] == n

    def test_yvaroptions_total_pools_the_variables(self, pages):
        """yvaroptions(total): a last box of every variable's values
        together in each group, keyed (total) (measured 09dec2026: the
        third box of each origin, in the third colour); under cw only
        the rows complete in every variable are pooled."""
        from bokeh.models import Legend
        fig = pages["stcolor"].figures["x_yvtotal"]
        d = gh.shape_renderer(fig).data_source.data
        assert list(d[P + "yvar"]) == ["Price", "Mileage (mpg)",
                                       "(total)"] * 2
        assert list(d[P + "series"]) == [0, 1, 2] * 2
        assert list(d[P + "n"]) == [52, 52, 104, 22, 22, 44]
        assert [i.label.value for lg in fig.select(Legend)
                for i in lg.items] == ["Price", "Mileage (mpg)", "(total)"]
        d = gh.shape_renderer(pages["stcolor"].figures["x_yvtotal_cw"]) \
            .data_source.data
        assert list(d[P + "n"]) == [69, 69, 69, 207]


class TestLooks:
    """Colours, whiskers, medians, markers and keys (BH-2)."""

    def test_boxes_take_statas_colours(self, pages, stata):
        """Fill and outline of every series are Stata's rectangles'
        under both schemes, intensity(), and box(#, ...); the outline
        Stata's width."""
        for scheme, page in pages.items():
            for pid in ("b2", "b4", "h4", "b_intens"):
                t = stata.get("%s-%s" % (pid, scheme))
                if t is None:
                    continue
                r = gh.shape_renderer(page.figures[pid])
                n = len(set(r.data_source.data[P + "series"]))
                reg = t["plotregion_px"]
                inside = [q for q in t["rects"]
                          if reg["x0"] <= q["x"] <= reg["x1"]
                          and reg["y0"] <= q["y"] <= reg["y1"]
                          and q["w"] < 0.9 * (reg["x1"] - reg["x0"])]
                fills = [q["fill"] for q in inside
                         if q["fill"] not in ("#ffffff", "none", None)]
                lines = [q["stroke"] for q in inside
                         if q["fill"] == "none" and q["stroke"] != "#ffffff"]
                assert sorted(_colours(r.glyph.fill_color)[:n]) == \
                    sorted(set(fills)), (pid, scheme)
                assert sorted(_colours(r.glyph.line_color)[:n]) == \
                    sorted(set(lines)), (pid, scheme)
        d = gh.shape_renderer(pages["stcolor"].figures["x_box"])
        # Measured: box(1, color(green)) fills #80c080 under stcolor.
        assert _colours(d.glyph.fill_color)[0] == "#80c080"
        assert _colours(d.glyph.line_color)[0] == "#008000"

    def test_whiskers_and_medians(self, pages, stata):
        """Whiskers and caps are the box's outline, and lines() alone
        changes nothing; cwhiskers draws them in Stata's colour, then
        lines()'s; a cap is alsize() percent of the box (67) and none on
        a box's own end; medtype(cline) is Stata's line, then
        medline()'s; medtype(marker) one marker a box, Stata's fill,
        ring and size, then medmarker()'s, and no median line."""
        page = pages["stcolor"]

        def parts(pid):
            r = gh.shape_renderer(page.figures[pid])
            return r, r._dash_box_lines, r._dash_box_median
        r, lines, mark = parts("b2")
        own = _colours(r.glyph.line_color)[0]
        assert [_colours(g.glyph.line_color)[0] for g in lines] == [own] * 5
        assert mark is None
        d = r.data_source.data
        assert [round(b - a, 6) for a, b in zip(d[P + "cap_lo"],
                                                d[P + "cap_hi"])] == [.67] * 5
        # rep78 1 has two cars: its quartiles are its adjacent values.
        assert math.isnan(d[P + "wh_lo"][0]) and math.isnan(d[P + "wh_hi"][0])
        assert d[P + "wh_lo"][3] == d[P + "adj_lo"][3]
        for pid in ("b_alsize", "b_alsize0"):
            cap = float(stata[pid + "-stcolor"]["cmd"]
                        .split("alsize(")[1].split(")")[0]) / 100
            d = parts(pid)[0].data_source.data
            assert round(d[P + "cap_hi"][0] - d[P + "cap_lo"][0], 6) == cap
        assert [_colours(g.glyph.line_color)
                for g in parts("x_lines")[1][:4]] == \
            [_colours(g.glyph.line_color) for g in lines[:4]]
        grey = {l["stroke"] for l in stata["b_cwhisk-stcolor"]["lines"]} \
            - {l["stroke"] for l in stata["b2-stcolor"]["lines"]}
        _r, lines, _m = parts("b_cwhisk")
        assert {g.glyph.line_color for g in lines[:4]} == grey == {"#a0a0a0"}
        assert _colours(lines[4].glyph.line_color)[0] == own
        _r, lines, _m = parts("x_cwlines")
        assert {g.glyph.line_color for g in lines[:4]} == {"#ff0000"}
        assert lines[0].glyph.line_width > parts("b_cwhisk")[1][0] \
            .glyph.line_width
        black = {l["stroke"] for l in stata["b_cline-stcolor"]["lines"]
                 if l["width"] > 9} - {own, "#f0f0f0"}
        assert {parts("b_cline")[1][4].glyph.line_color} == black
        assert parts("x_cline")[1][4].glyph.line_color == "#ff0000"
        assert _colours(parts("x_medline")[1][4].glyph.line_color)[0] == own
        r, lines, mark = parts("b_marker")
        assert len(lines) == 4
        t = stata["b_marker-stcolor"]["circles"]
        (fill,) = {c["fill"] for c in t if c["fill"] and c["fill"] != own}
        (ring,) = {c["stroke"] for c in t if c["stroke"] and c["stroke"] != own}
        size = max(c["r"] for c in t) * 2
        assert (mark.glyph.fill_color, mark.glyph.line_color) == (fill, ring)
        assert abs(gh.px_units(mark.glyph.size + mark.glyph.line_width)
                   - size) <= size * .1
        mark = parts("x_medmarker")[2]
        assert str(mark.glyph.marker).endswith("diamond") and \
            mark.glyph.fill_color == "#008000"

    def test_outside_markers(self, pages, stata):
        """A value outside is the series' colour at Stata's size;
        marker(#, ...) changes that series' markers; nooutsides draws
        none."""
        page = pages["stcolor"]
        r = gh.shape_renderer(page.figures["b2"])
        o = r._dash_box_outside
        t = stata["b2-stcolor"]["circles"]
        size = max(c["r"] for c in t) * 2
        # (A marker's outline stands half outside its size.)
        assert abs(gh.px_units(o.glyph.size + o.glyph.line_width)
                   - size) <= size * .1
        assert _colours(o.glyph.fill_color)[0] == \
            _colours(r.glyph.line_color)[0]
        o = gh.shape_renderer(page.figures["b_mark"])._dash_box_outside
        assert _colours(o.glyph.marker)[0] == "x" and \
            _colours(o.glyph.size)[0] > r._dash_box_outside.glyph.size
        o = gh.shape_renderer(page.figures["b_noout"])._dash_box_outside
        assert len(o.data_source.data[P + "value"]) == 0

    def test_titles_and_keys(self, pages):
        """One variable titles the value axis with its label and has no
        key; several are keyed by their labels and title nothing;
        ascategory names them on the category axis."""
        from bokeh.models import Legend
        page = pages["stcolor"]

        def keys(pid):
            return [i.label.value if hasattr(i.label, "value") else i.label
                    for lg in page.figures[pid].select(Legend)
                    if lg.visible for i in lg.items]
        assert page.figures["b2"].yaxis[0].axis_label == "Price"
        assert page.figures["h2"].xaxis[0].axis_label == "Price"
        assert keys("b2") == []
        assert keys("b4") == ["Price", "Weight (lbs.)"]
        assert not page.figures["b4"].yaxis[0].axis_label
        d = gh.shape_renderer(page.figures["x_asc"]).data_source.data
        assert list(d[P + "g1"]) == ["Price", "Mileage (mpg)"]

    def test_every_scheme_draws(self, samples):
        """The 26 shipped schemes each draw the boxes in their own
        colours, with custom whiskers and a median marker."""
        for scheme in sorted(dr.SchemeParser._BUILTIN_NAMES):
            page = gh.family_page(["b4", "b_cwhisk", "b_marker"],
                                  scheme=scheme, samples=samples)
            sch = dr.SchemeParser(scheme)
            r = gh.shape_renderer(page.figures["b4"])
            assert _colours(r.glyph.fill_color)[:2] == \
                list(sch.box_fill)[:2], scheme
            mark = gh.shape_renderer(page.figures["b_marker"])._dash_box_median
            assert mark.glyph.fill_color == sch.box_marker_fill, scheme
            w = gh.shape_renderer(page.figures["b_cwhisk"])._dash_box_lines[0]
            assert w.glyph.line_color == (sch.style_bundle(
                "line", sch.box_whisker_style) or {}).get("line"), scheme
