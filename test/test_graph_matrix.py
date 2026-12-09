"""test_graph_matrix.py -- ``dash matrix`` as drawn (WP-53, section
53-07).

Each graph is what the dash command stored
(``test/fixtures/gmatrix_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do`` with GS_SET=matrix), and is
held to what Stata drew for the command of the same id:
``matrix_layout_truth.json`` (``scripts/extract_graph_family53_truth.do``),
its cells, ticks, texts and markers.
"""
import json
import math
import os

import pytest

import graph_shapes_helpers as gh

dr, P = gh.dr, gh.P
_FX = os.path.join(os.path.dirname(__file__), "fixtures")
#: The samples Stata's probes of the same id answer for.
IDS = ["m2", "m3", "m4", "m6", "m8", "m12", "m2_half", "m3_half",
       "m6_half", "m3_aw", "m3_mis", "m3_msym", "m3_mlab", "m3_title"]


@pytest.fixture(scope="module")
def samples():
    return gh.family_samples("gmatrix_spec_samples.json")


@pytest.fixture(scope="module")
def stata():
    with open(os.path.join(_FX, "matrix_layout_truth.json"),
              encoding="utf-8") as fh:
        probes = json.load(fh)["probes"]
    return {k[:-len("-stcolor")]: v for k, v in probes.items()
            if k.endswith("-stcolor")}


@pytest.fixture(scope="module")
def page(samples):
    """The renderer of one page of every sample, and its notes."""
    notes = []
    r = gh.family_page(IDS + ["m3_noobs"], samples=samples, notes=notes)
    return r, notes


def _grid(probe):
    """Stata's cells: ``(boxes, x0, y0, w, h)``, the outlined boxes and
    the first one's corner and size, in its pixels."""
    boxes = list({(b["x"], b["y"]): b for b in probe["rects"]
                  if b["stroke"] == "#000000"}.values())
    x0 = min(b["x"] for b in boxes)
    y0 = min(b["y"] for b in boxes)
    return boxes, x0, y0, boxes[0]["w"], boxes[0]["h"]


def _edges(c, r):
    """The four edges of the cell at column *c*, row *r*."""
    return ((c, r, c + 1, r), (c, r + 1, c + 1, r + 1),
            (c, r, c, r + 1), (c + 1, r, c + 1, r + 1))


def _number(text):
    return text.replace(",", "").replace(".", "").lstrip("-").isdigit()


def _stata_ticks(probe):
    """Stata's tick labels as ``{(side, j): [(place, text)]}`` for the
    variable *j*, the place in cells from the grid's left or bottom
    edge, in order."""
    boxes, x0, y0, w, h = _grid(probe)
    n = int(round(max((b["x"] + b["w"] - x0) / w for b in boxes)))
    out = {}
    for t in probe["texts"]:
        if not _number(t["text"]) or t["size"] == max(
                u["size"] for u in probe["texts"]):
            continue
        if t["anchor"] == "middle":
            side = "below" if t["y"] > y0 + n * h else "above"
            place = (t["x"] - x0) / w
            j = int(place)
        else:
            side = "left" if t["anchor"] == "end" else "right"
            # A label's baseline sits under its tick by a third of it.
            place = n - (t["y"] - t["size"] / 3.0 - y0) / h
            j = n - 1 - int(place)
        out.setdefault((side, j), []).append((place, t["text"]))
    return {k: sorted(v) for k, v in out.items()}


#: Twelve variables: Stata's ticks of trunk are 0 and 20 where the model
#: of its natscale answers 0, 10, 20, and of foreign 0 and 1 where five
#: variables' are 0, .5, 1 (BUGS.md, "dash matrix: two axes' ticks").
UNRULED = {("m12", "trunk"), ("m12", "foreign")}


class TestGrid:
    @pytest.mark.parametrize("mid", IDS)
    def test_cells_and_axes_are_statas(self, page, stata, mid):
        """One box a cell and one scatter a pair of variables, every
        scatter on the graph's one source; the tick labels Stata drew,
        on the sides and at the places it drew them."""
        gm = page[0].figures[mid]._dash_gm
        boxes = _grid(stata[mid])[0]
        n = len(gm["vars"])
        assert len(gm["boxes"].data_source.data["left"]) == len(boxes)
        # Each edge once, as wide as Stata's against three variables'.
        x0 = min(b["x"] for b in boxes)
        y0 = min(b["y"] for b in boxes)
        edges = {e for b in boxes for e in _edges(
            round((b["x"] - x0) / b["w"]), round((b["y"] - y0) / b["h"]))}
        assert len(gm["edges"].data_source.data["x0"]) == len(edges)
        w3 = page[0].figures["m3"]._dash_gm["edges"].glyph.line_width
        assert gm["edges"].glyph.line_width / w3 == pytest.approx(
            boxes[0]["stroke_width"] / _grid(stata["m3"])[0][0][
                "stroke_width"], rel=0.02)
        want = n * (n - 1) // (2 if gm["half"] else 1)
        assert len(gm["cells"]) == want
        assert len({id(c.data_source) for c in gm["cells"].values()}) == 1
        src = next(iter(gm["cells"].values())).data_source
        for (r, c), cell in gm["cells"].items():
            assert cell.glyph.x == P + "mx_x%d" % c
            assert cell.glyph.y == P + "mx_y%d" % r
            assert not (gm["half"] and c > r)
            xs = [v for v in src.data[cell.glyph.x] if not math.isnan(v)]
            assert all(c <= v <= c + 1 for v in xs)
        want = _stata_ticks(stata[mid])
        for j, t in enumerate(gm["ticks"]):
            if (mid, t["var"]) in UNRULED:
                continue
            for side, places in zip(("below", "above", "left", "right"),
                                    (t["x"], t["x"], t["y"], t["y"])):
                labels = want.get((side, j), [])
                if side not in t["sides"]:
                    assert not labels, (t["var"], side)
                    continue
                assert t["text"] == [x for _p, x in labels], (t["var"], side)
                for p, (q, _x) in zip(places, labels):
                    assert abs(p - q) < 0.03, (t["var"], side, p, q)
                ax = gm["axes"][side]
                assert [ax.major_label_overrides[p] for p in places] == (
                    t["text"])

    @pytest.mark.parametrize("mid", ["m3", "m3_mis", "m3_half", "m6"])
    def test_a_pair_is_drawn_where_both_are_seen(self, page, stata, mid):
        """As many markers as Stata's: a row is in a cell when neither
        of the cell's two variables is missing."""
        gm = page[0].figures[mid]._dash_gm
        n = 0
        for cell in gm["cells"].values():
            d = cell.data_source.data
            n += sum(1 for x, y in zip(d[cell.glyph.x], d[cell.glyph.y])
                     if not (math.isnan(x) or math.isnan(y)))
        assert n == stata[mid]["circles"]["filled"]

    def test_no_observations_draws_the_empty_grid(self, page, stata):
        """Stata draws the cells and the labels, and no tick."""
        gm = page[0].figures["m3_noobs"]._dash_gm
        assert len(gm["boxes"].data_source.data["left"]) == len(
            _grid(stata["m3_noobs"])[0])
        assert gm["axes"] == {} and len(gm["cells"]) == 6
        assert not any(t["text"] for t in stata["m3_noobs"]["texts"]
                       if t["text"][:1].isdigit())


class TestSizes:
    def test_sizes_shrink_with_the_variables_as_statas(self, page, stata):
        """The diagonal text and the tick labels of 2 to 12 variables,
        and of half, against three variables' (``_gmatrix_factor``)."""
        def sizes(probe):
            s = sorted({t["size"] for t in probe["texts"]})
            return s[-1], s[0]
        d3, t3 = sizes(stata["m3"])
        f3 = page[0].figures["m3"]._dash_gm["factor"]
        for mid in ("m2", "m4", "m6", "m8", "m12", "m2_half", "m3_half",
                    "m6_half"):
            f = page[0].figures[mid]._dash_gm["factor"]
            d, t = sizes(stata[mid])
            assert f / f3 == pytest.approx(d / d3, rel=0.01), mid
            if mid != "m2_half":
                assert f / f3 == pytest.approx(t / t3, rel=0.01), mid

    def test_the_drawn_sizes_are_the_factors(self, page):
        """The factor reaches the texts, ticks and markers; the title
        keeps its size (``_dash_gmatrix_scale``)."""
        figs = page[0].figures
        g3, g6 = figs["m3"]._dash_gm, figs["m6"]._dash_gm
        k = g6["factor"] / g3["factor"]

        def pt(v):
            return float(str(v).replace("pt", "").replace("px", ""))
        assert pt(g6["diagonal"].glyph.text_font_size) == pytest.approx(
            k * pt(g3["diagonal"].glyph.text_font_size), rel=0.01)
        assert pt(g6["axes"]["below"].major_label_text_font_size) == (
            pytest.approx(k * pt(
                g3["axes"]["below"].major_label_text_font_size), rel=0.01))
        assert g6["cells"][(0, 1)].glyph.size == pytest.approx(
            k * g3["cells"][(0, 1)].glyph.size, rel=0.01)
        assert figs["m3_title"].title.text_font_size == (
            page[0].scheme.title_font_size)
        assert pt(figs["m3_title"].title.text_font_size) > pt(
            figs["m3_title"]._dash_gm["diagonal"].glyph.text_font_size)


class TestTexts:
    def test_diagonal_lines_are_statas(self, page, stata):
        """A word a line, a parenthesised group together, in Stata's
        order down the diagonal (``_gmatrix_lines``)."""
        for mid in ("m3", "m12", "m3_half"):
            gm = page[0].figures[mid]._dash_gm
            big = max(t["size"] for t in stata[mid]["texts"])
            want = [t["text"] for t in stata[mid]["texts"]
                    if t["size"] == big]
            got = [ln for cell in gm["diagonal"].data_source.data["text"]
                   for ln in cell.split("\n")]
            assert got == want, mid

    def test_ticks_stop_near_the_data(self):
        """A tick less than .63 of a step outside the data is drawn."""
        assert dr._gmatrix_ticks(3291, 15906) == [5000, 10000, 15000]
        assert dr._gmatrix_ticks(12, 41) == [10, 20, 30, 40]
        assert dr._gmatrix_ticks(1.5, 5) == [0, 5]


class TestLook:
    def test_marker_options_reach_every_cell(self, page):
        """msymbol(), mcolor() and msize() on every cell; without them
        the scheme's matrix marker, larger than a scatter's."""
        r = page[0]
        plain = r.figures["m3"]._dash_gm["cells"]
        typed = r.figures["m3_msym"]._dash_gm["cells"]
        assert len({(type(c.glyph).__name__, c.glyph.marker,
                     c.glyph.line_color, c.glyph.size)
                    for c in typed.values()}) == 1
        one = typed[(0, 1)].glyph
        assert one.marker == "x" and one.line_color == "#ff0000"
        assert one.size > plain[(0, 1)].glyph.size
        assert plain[(0, 1)].glyph.marker == "circle"
        assert plain[(0, 1)].glyph.size > (
            r.scheme.default_marker_size(0)
            * r.figures["m3"]._dash_gm["factor"])

    def test_weights_size_the_markers_of_every_cell(self, page):
        """Each cell's sizes are its own column: the weights are scaled
        over the rows the cell draws."""
        cells = page[0].figures["m3_aw"]._dash_gm["cells"]
        fields = {getattr(c.glyph.size, "field", c.glyph.size)
                  for c in cells.values()}
        assert len(fields) == 6
        assert all(isinstance(f, str) and "wsize" in f for f in fields)

    def test_marker_labels_sit_over_the_markers(self, page):
        """mlabel(): the scheme's small black text at 12 o'clock, in
        every cell (measured, m3_mlab)."""
        from bokeh.models import Text
        fig = page[0].figures["m3_mlab"]
        labs = [x.glyph for x in fig.renderers if isinstance(x.glyph, Text)
                and "diagonal" not in (x.tags or [])]
        assert len(labs) == 6
        assert {(g.text_align, g.text_baseline, g.text_color)
                for g in labs} == {("center", "bottom", "#000000")}

    def test_s2color_tints_the_diagonal(self, samples):
        r = gh.family_page(["m3"], samples=samples, scheme="s2color")
        fill = r.figures["m3"]._dash_gm["boxes"].data_source.data["fill"]
        assert len(set(fill)) == 2
        assert [fill[i] for i in (0, 4, 8)] == [fill[0]] * 3

    def test_tooltip_names_every_variable(self, page):
        from bokeh.models import HoverTool
        fig = page[0].figures["m3"]
        tips = [t for t in fig.tools if isinstance(t, HoverTool)]
        text = str([t.tooltips for t in tips])
        assert all("@{%s}" % v in text or "@%s" % v in text
                   for v in ("price", "mpg", "weight"))

    def test_no_legend_and_no_notes(self, page):
        r, notes = page
        assert notes == []
        assert not any(lg.visible for lg in r.figures["m3"].legend)


class TestSoftCap:
    def test_many_panels_are_noted_and_drawn(self, samples):
        """Over the cap of panels the note says so; the matrix is
        drawn all the same."""
        spec, df, labels = gh.family_spec(["m4"], samples=samples)
        spec["build_options"]["limits"] = {"matrix_panels": 10}
        notes = []
        r = gh.render(spec, df, None, notes, **labels)
        assert len(r.figures["m4"]._dash_gm["cells"]) == 12
        assert [n for n in notes if "12 panels may be slow" in n
                and "over 10" in n]
