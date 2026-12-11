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

import numpy as np
import pytest

import graph_shapes_helpers as gh

dr, P = gh.dr, gh.P
_FX = os.path.join(os.path.dirname(__file__), "fixtures")
#: The samples Stata's probes of the same id answer for.
IDS = ["m2", "m3", "m4", "m6", "m8", "m12", "m2_half", "m3_half",
       "m6_half", "m3_aw", "m3_mis", "m3_msym", "m3_mlab", "m3_title",
       "m3_diag", "m3_diagopt", "m3_iscale", "m3_iscalem", "m3_scale",
       "m3_jitter", "m3_maxes", "m3_maxgrid"]
#: The samples of options typed beside the probes (section 53-08), and
#: the by() samples, a figure a group.
MORE = ["o_diag", "o_axes", "o_first", "o_off", "o_bms", "o_jit", "o_mix",
        "m3_by", "m3_by_total"]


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
    r = gh.family_page(IDS + ["m3_noobs"] + MORE, samples=samples,
                       notes=notes)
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
#: of its natscale answers 0, 10, 20 (BUGS.md, "dash matrix: trunk's
#: ticks differ from Stata's in a twelve-variable matrix").
UNRULED = {("m12", "trunk")}


class TestGrid:
    @pytest.mark.parametrize("mid", IDS)
    def test_cells_and_axes_are_statas(self, page, stata, mid):
        """One box a cell and one scatter a pair of variables, every
        scatter on the graph's one source; the tick labels Stata drew,
        on the sides and at the places it drew them."""
        gm = page[0].figures[mid]._dash_gm
        boxes = _grid(stata[mid])[0]
        n = len(gm["vars"])
        # The cells fill the frame, whatever their number (pairs of
        # nine and twelve variables: the frame ran on to the next tick
        # of a hidden axis, 10 and 15 cells; BUGS.md 11dec2026).
        for rng in (page[0].figures[mid].x_range,
                    page[0].figures[mid].y_range):
            # (the sliver is .3% of the frame on each side)
            assert (rng.start, rng.end) == pytest.approx(
                (-0.003 * n / 0.994, n + 0.003 * n / 0.994), abs=1e-6), mid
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
            for side, places, texts in zip(
                    ("below", "above", "left", "right"),
                    (t["x"], t["x"], t["y"], t["y"]),
                    (t["text"], t["text"], t["ytext"], t["ytext"])):
                labels = want.get((side, j), [])
                if side not in t["sides"]:
                    assert not labels, (t["var"], side)
                    continue
                assert texts == [x for _p, x in labels], (t["var"], side)
                for p, (q, _x) in zip(places, labels):
                    assert abs(p - q) < 0.03, (t["var"], side, p, q)
                ax = gm["axes"][side]
                assert [ax.major_label_overrides[p] for p in places] == (
                    texts)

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
        of half, and under iscale() and scale(), against three
        variables' (``_gmatrix_factor``, ``_dash_gmatrix_scale``)."""
        def sizes(probe):
            s = sorted({t["size"] for t in probe["texts"]})
            return s[-1], s[0]

        def drawn(mid):
            return float(str(page[0].figures[mid]._dash_gm[
                "diagonal"].glyph.text_font_size).rstrip("ptx"))
        d3, t3 = sizes(stata["m3"])
        f3 = drawn("m3")
        for mid in ("m2", "m4", "m6", "m8", "m12", "m2_half", "m3_half",
                    "m6_half", "m3_iscale", "m3_iscalem", "m3_scale"):
            f = drawn(mid)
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
        # scale(1.5) iscale(*.5): the title 1.5 times, the matrix's
        # texts 1.5 times half their own (measured 09dec2026).
        mix = figs["o_mix"]
        assert pt(mix.title.text_font_size) == pytest.approx(
            1.5 * pt(figs["m3_title"].title.text_font_size))
        assert pt(mix._dash_gm["diagonal"].glyph.text_font_size) == (
            pytest.approx(0.75 * pt(g3["diagonal"].glyph.text_font_size),
                          rel=0.01))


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

    def test_tick_rules_are_statas(self):
        """No rule is natscale's three ticks; #n, minmax, none, ##n and
        a list with texts as Stata draws them (``_gmatrix_ticks``;
        measured 09dec2026)."""
        for (lo, hi, rule), want in (
                ((3291, 15906, ""), [5000, 10000, 15000]),
                ((12, 41, ""), [10, 20, 30, 40]),
                ((12, 34, ""), [10, 20, 30]),
                ((1.5, 5, ""), [0, 5]),
                ((3291, 15906, "#5"), [0, 5000, 10000, 15000]),
                ((3291, 15906, "#6"), list(range(4000, 16001, 2000))),
                ((3291, 15906, "#1"), [3291, 15906]),
                ((3291, 15906, "minmax"), [3291, 15906]),
                ((3291, 15906, "none"), []),
                ((12, 41, "0(20)40"), [0, 20, 40])):
            assert dr._gmatrix_ticks(lo, hi, rule) == (want, {}), rule
        # A page built in Stata takes Stata's own answer: trunk's 5 to
        # 23 is ticked 0 and 20 (`_natscale 5 23 3`: min 0, max 23,
        # delta 20), where the model of natscale answers 0, 10, 20.
        st = dr._DASH_STATA_ORACLE
        was = dict(st, cache=dict(st["cache"]))
        try:
            st["on"] = True
            st["cache"][(5.0, 23.0, 3, "")] = [0.0, 20.0]
            assert dr._gmatrix_ticks(5, 23, "") == ([0, 20], {})
            assert dr._gmatrix_ticks(5, 23, "#3") == ([0, 20], {})
        finally:
            st.clear()
            st.update(was)
        assert dr._gmatrix_ticks(0, 1, "##5", [5000, 10000, 15000])[0] == [
            6000, 7000, 8000, 9000, 11000, 12000, 13000, 14000]
        assert dr._gmatrix_ticks(0, 1, '5000 "five" 10000') == (
            [5000, 10000], {5000: "five"})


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

    def test_tooltip_and_table_name_every_variable(self, page, samples):
        """The tooltip and the data table of ``table`` name every
        variable of the matrix, not the first two alone (BUGS.md, "dash
        matrix refused table and listed two variables")."""
        import copy
        from bokeh.models import HoverTool
        fig = page[0].figures["m3"]
        tips = [t for t in fig.tools if isinstance(t, HoverTool)]
        text = str([t.tooltips for t in tips])
        assert all("@{%s}" % v in text or "@%s" % v in text
                   for v in ("price", "mpg", "weight"))
        mine = copy.deepcopy(samples)
        mine["samples"]["m3"]["graph"]["graph_options"]["table"] = "on"
        out = gh.page_path()
        gh.family_page(["m3"], page=out, samples=mine)
        from embedded_rows_helpers import _page_docs
        with open(out, encoding="utf-8") as fh:
            tables = [t["attributes"] for doc in _page_docs(fh.read())
                      for t in gh._models(doc, "DataTable", [])]
        assert [[c["attributes"]["title"] for c in t["columns"]]
                for t in tables] == [
            ["Mileage (mpg)", "Price", "Weight (lbs.)"]]

    def test_no_legend_and_no_notes(self, page):
        r, notes = page
        assert notes == []
        assert not any(lg.visible for lg in r.figures["m3"].legend)


class TestOptions:
    def test_axis_options_reach_their_axes(self, page):
        """maxes() acts on every axis of its direction and a bare axis
        option's rule on the first variable's (``_gmatrix_axes``;
        measured 09dec2026)."""
        figs = page[0].figures
        g = figs["o_axes"]._dash_gm
        # maxes(ylabel(#5, angle(45) labcolor(red)) xlabel(, grid
        # glcolor(red) format(%9.1f)) ymtick(##5) xtick(#10))
        assert [t["yat"] for t in g["ticks"]] == [
            [0, 5000, 10000, 15000], [10, 20, 30, 40],
            [2000, 3000, 4000, 5000]]
        assert g["ticks"][0]["text"] == ["5000.0", "10000.0", "15000.0"]
        assert g["ticks"][0]["ytext"] == ["0", "5,000", "10,000", "15,000"]
        for side, ax in g["axes"].items():
            turned = side in ("left", "right")
            assert ax.major_label_orientation == (
                pytest.approx(math.pi / 4) if turned else "horizontal")
            assert (ax.major_label_text_color == "#ff0000") == turned
            assert ax.ticker.minor_ticks and ax.minor_tick_line_color
        # Four minor ticks between each two labels of a y axis.
        assert [len(t["yminor"]) for t in g["ticks"]] == [12, 12, 12]
        assert list(g["grids"]) == ["x"]
        lines = g["grids"]["x"]
        assert lines.glyph.line_color == "#ff0000"
        assert len(lines.data_source.data["x0"]) == 11
        assert set(lines.data_source.data["y1"]) == {3.0}
        # ylabel(0 20000 "top") xlabel(minmax) ymlabel(##2)
        # yvarlabel("a" "b") tline(5000) xscale(off), typed bare.
        g = figs["o_first"]._dash_gm
        first, second = g["ticks"][0], g["ticks"][1]
        # ymlabel()'s label is a minor label: a text of its own, smaller
        # than the labels (Stata's 54 units against 89.9), on a short tick.
        assert first["ytext"] == ["0", "top"]
        assert first["ymtext"] == ["10,000"] and first["yminor"]
        # Drawn at the annotation level: BokehJS clips a Label of the
        # figure's centre to the frame, and the text was never painted.
        (mr, ax, side, _px), = g["mlabels"]
        assert (side, mr.level) == ("right", "annotation")
        assert list(mr.data_source.data["text"]) == ["10,000"]
        assert list(mr.data_source.data["x"]) == [3.0]
        assert mr.glyph.x_offset > 0
        assert dr._dash_gbar_css_px(mr.glyph.text_font_size) == (
            pytest.approx(0.6 * dr._dash_gbar_css_px(
                ax.major_label_text_font_size), rel=0.05))
        assert first["text"] == ["3,291", "15,906"] and first["xoff"]
        assert second["ytext"] == second["text"] == ["10", "20", "30", "40"]
        assert not set(first["x"]) & set(g["axes"]["below"].ticker.ticks)
        assert g["diagonal"].data_source.data["text"] == [
            "a", "b", "Weight\n(lbs.)"]
        (tl,) = [x for x in figs["o_first"].renderers
                 if "tline" in (x.tags or [])]
        # tline() past the first variable's ends is drawn where the
        # scale puts it (Stata's 17,000 is in the second column).
        lo, hi = first["range"]
        mx = g["margin"][0]
        assert dr._gmatrix_tline_at([5000, 17000], lo, hi, mx) == (
            pytest.approx([mx + (v - lo) / (hi - lo) * (1 - 2 * mx)
                           for v in (5000, 17000)]))
        assert list(tl.data_source.data["x0"]) == pytest.approx(
            dr._gmatrix_tline_at([5000], lo, hi, mx))
        # maxes(xscale(off) ylabel(none)): no axis is left.
        assert figs["o_off"]._dash_gm["axes"] == {}

    def test_the_rest_of_the_axis_options_are_drawn(self, samples):
        """The label suboptions that move or restyle the ticks, yscale()'s
        line and title gap, and ttitle() (measured 11dec2026 on Stata's
        pictures, pairs mo-*: each moves the cells by what it adds;
        BUGS.md, "dash matrix: the small remainder of its axis
        options")."""
        import copy
        mine = copy.deepcopy(samples)
        base = mine["samples"]["m3"]

        def case(cid, maxes=(), ax=()):
            c = copy.deepcopy(base)
            c["graph"]["graph_options"]["name"] = cid
            gm = c["graph"]["plots"][0]["options"]["gm"]
            gm["maxes"] = [list(p) for p in maxes]
            gm["ax"] = [list(p) for p in ax]
            mine["samples"][cid] = c
            return cid
        ids = ["m3", case("ticks", [
            ("ylabel", ", labgap(*5) tlength(*4) tposition(inside)"),
            ("xlabel", ", alternate tposition(crossing) noticks")]),
            case("sty", [("ylabel", ", tstyle(minor)"),
                         ("yscale", "lcolor(red) titlegap(*10)"),
                         ("xscale", "noline lcolor(red)")],
                 [("ttitle", '"my title"')])]
        notes = []
        figs = gh.family_page(ids, samples=mine, notes=notes).figures
        assert notes == []
        plain = figs["m3"]._dash_gm["axes"]
        g = figs["ticks"]._dash_gm["axes"]
        for side in ("left", "right"):
            ax, was = g[side], plain[side]
            assert ax.major_label_standoff == pytest.approx(
                5 * was.major_label_standoff, abs=1)
            assert (ax.major_tick_in, ax.major_tick_out) == (
                pytest.approx(4 * was.major_tick_out, abs=1), 0)
        for side in ("below", "above"):
            ax = g[side]
            assert ax.major_tick_line_color is None
            texts = [ax.major_label_overrides[t] for t in ax.ticker.ticks]
            # every second label of a variable a line further out
            assert [("\n" in t) for t in texts[:3]] == [False, True, False]
        g = figs["sty"]._dash_gm["axes"]
        px = lambda v: float(str(v).rstrip("ptx"))  # noqa: E731
        for side in ("left", "right"):
            assert px(g[side].major_label_text_font_size) == pytest.approx(
                0.6 * px(plain[side].major_label_text_font_size), rel=0.05)
            assert g[side].major_tick_out < plain[side].major_tick_out
            assert g[side].axis_label_standoff > 20
        lines = {x.tags[-1]: x for x in figs["sty"].renderers
                 if "axisline" in (x.tags or [])}
        # the y axes' lines alone: xscale() says noline
        assert list(lines) == ["y"]
        assert lines["y"].glyph.line_color == "#ff0000"
        d = lines["y"].data_source.data
        assert sorted(zip(d["x0"], d["y0"], d["y1"])) == [
            (0.0, 1.0, 2.0), (3.0, 0.0, 1.0), (3.0, 2.0, 3.0)]
        # titlegap(*10): nine tick lengths more room (Stata's 43 px)
        assert g["left"].axis_label_standoff == pytest.approx(
            9 * plain["left"].major_tick_out, abs=5)
        tt = g["ttitle"]
        assert tt.major_label_overrides == {0.5: "my title"}
        assert figs["sty"].below.index(tt) == 1

    def test_diagonal_texts_and_box(self, page, stata):
        """diagonal()'s strings in order, ``.`` the default, and the
        text-box suboptions of diagonal() and diagopts()
        (``_gmatrix_diagonal``; Stata's texts of m3_diag)."""
        figs = page[0].figures
        big = max(t["size"] for t in stata["m3_diag"]["texts"])
        assert figs["m3_diag"]._dash_gm["diagonal"].data_source.data[
            "text"] == [t["text"] for t in stata["m3_diag"]["texts"]
                        if t["size"] == big]
        assert figs["m3_diag"]._dash_gm["labelbox"] is None
        opt = figs["m3_diagopt"]._dash_gm["diagonal"].glyph
        assert opt.text_color == [
            t["fill"] for t in stata["m3_diagopt"]["texts"]
            if t["size"] == max(u["size"] for u in
                                stata["m3_diagopt"]["texts"])][0]
        g = figs["o_diag"]._dash_gm
        assert g["diagonal"].data_source.data["text"] == [
            "Cost", "Mileage\n(mpg)", "Mass"]
        assert g["diagonal"].glyph.text_color == "#ff0000"
        assert g["diagonal"].glyph.angle == pytest.approx(math.pi / 2)
        box = g["labelbox"]
        assert (box.glyph.fill_color, box.glyph.line_color) == (
            "#ffff00", "#ff0000")
        d = box.data_source.data
        # bmargin(large): 8% of the graph's smaller side times the
        # factor inside each cell (measured: 207 units of a cell 1506
        # by 872).
        assert d["left"][0] == pytest.approx(207 / 1506, rel=0.05)
        assert 1 - d["top"][2] == pytest.approx(207 / 872, rel=0.05)

    def test_jitter_is_seeded_and_stays_in_its_cell(self, samples, page):
        """jitter(#) jitterseed(#): the same picture each render, a
        point moved alike in every cell of a column, by no more than
        Stata's half-width, and never out of its cell
        (``_gmatrix_jitter``)."""
        def columns(r, mid):
            d = next(iter(r.figures[mid]._dash_gm["cells"].values(
                ))).data_source.data
            return {k: np.asarray(d[k], dtype=float) for k in d
                    if k.startswith(P + "mx_")}
        again = gh.family_page(["m3_jitter", "o_jit"], samples=samples)
        plain = columns(page[0], "m3")
        for mid, amount in (("m3_jitter", 5), ("o_jit", 20)):
            got = columns(page[0], mid)
            twice = columns(again, mid)
            assert all(np.array_equal(got[k], twice[k]) for k in got), mid
        got = columns(page[0], "m3_jitter")
        for j in range(3):
            dx = got[P + "mx_x%d" % j] - plain[P + "mx_x%d" % j]
            dy = got[P + "mx_y%d" % j] - plain[P + "mx_y%d" % j]
            assert 0 < np.abs(dx).max() <= 5 * 0.0030 * 3 / 0.84 + 1e-9
            assert 0 < np.abs(dy).max() <= 5 * 0.0046 * 3 / 0.81 + 1e-9
            assert len(set(np.round(dx, 9))) > 60
            assert ((got[P + "mx_x%d" % j] >= j)
                    & (got[P + "mx_x%d" % j] <= j + 1)).all()
        assert dr._gmatrix_jitter({"jitter": "0"}, 3, 74, 5.5, 4) is None
        assert dr._gmatrix_jitter({"seed": "1"}, 3, 74, 5.5, 4) is None

    def test_bmsymbol_draws_a_second_black_marker(self, page):
        """bmsymbol(X): a black X on every point of every cell, over
        the cell's own marker (measured 09dec2026)."""
        g = page[0].figures["o_bms"]._dash_gm
        assert sorted(g["second"]) == sorted(g["cells"])
        for key, over in g["second"].items():
            cell = g["cells"][key]
            assert (over.glyph.marker, over.glyph.line_color) == (
                "x", "#000000")
            assert (over.glyph.x, over.glyph.y) == (cell.glyph.x,
                                                    cell.glyph.y)
            assert cell.glyph.marker == "circle"
        assert page[0].figures["m3"]._dash_gm["second"] == {}

    def test_by_draws_a_matrix_a_group(self, page, stata):
        """by(): one matrix a group, and by(, total) one more, each
        with the ticks of its own rows (Stata's Domestic mpg stops at
        30) and as many markers as Stata drew."""
        figs = page[0].figures
        panels = [figs["m3_by__by__%d" % k]._dash_gm for k in (0, 1)]
        assert [g["ticks"][1]["at"] for g in panels] == [
            [10, 20, 30], [10, 20, 30, 40]]
        assert [g["vars"] for g in panels] == [["price", "mpg", "weight"]] * 2
        total = [k for k in figs if k.startswith("m3_by_total__by__")]
        assert len(total) == 3
        for mid, keys in (("m3_by", ["m3_by__by__0", "m3_by__by__1"]),
                          ("m3_by_total", total)):
            n = 0
            for k in keys:
                for cell in figs[k]._dash_gm["cells"].values():
                    d = cell.data_source.data
                    n += sum(1 for x, y in zip(d[cell.glyph.x],
                                               d[cell.glyph.y])
                             if not (math.isnan(x) or math.isnan(y)))
            assert n == stata[mid]["circles"]["filled"], mid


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
