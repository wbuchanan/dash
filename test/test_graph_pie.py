"""test_graph_pie.py -- ``dash pie`` as computed and drawn (WP-53,
section 53-05).

Each graph is what the dash command stored
(``test/fixtures/gpie_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do`` with GS_SET=pie), and is held to
what Stata drew for the command of the same id: the slices of
``pie_geometry_truth.json`` (``scripts/extract_graph_family53_truth.do``
part G) and the rules of ``pie_rules_truth.json``
(``scripts/extract_pie_rules_truth.do``; ids ``r_<probe>``).
"""
import json
import math
import os

import pandas as pd
import pytest

import graph_shapes_helpers as gh

dr, P = gh.dr, gh.P
_FX = os.path.join(os.path.dirname(__file__), "fixtures")
#: Stata draws each edge at a whole degree (D110): a slice is held to
#: one degree of Stata's, an edge to one more for the edges before it.
DEG = 1.0
#: Drawn a panel a pie (TestOptions): a sample's slices are one pie's.
NOT_COMPARED = {"p_by", "p_by_total", "p_by_noallcat", "o_bylab"}
#: Stata orders sort(v) by a row of each slice that no rule names when v
#: varies inside a slice (two runs of sort(make) gave two orders); dash
#: orders by v's mean.  mpg's means happen to give Stata's order.
UNRULED = {"r_srt_str"}
#: Drawn with an if on _n, which a saved page's qualifier does not read:
#: its slices are read with the rows given (TestRules, below).
QUALIFIED = {"r_ostr"}


def _json(name):
    with open(os.path.join(_FX, name), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def samples():
    return gh.family_samples("gpie_spec_samples.json")


@pytest.fixture(scope="module")
def stata():
    """``{id: Stata's probe}`` under the samples' ids: the geometry
    probes under stcolor, the rules probes as ``r_<id>``."""
    geo = _json("pie_geometry_truth.json")["probes"]
    out = {k[:-len("-stcolor")]: v for k, v in geo.items()
           if k.endswith("-stcolor") and v["cmd"].startswith("graph pie")}
    out.update({"r_" + k: v for k, v in
                _json("pie_rules_truth.json")["probes"].items()})
    out.update(_json("pie_options_drawn_truth.json")["probes"])
    return out


def _frame(samples):
    df = pd.DataFrame(samples["data"])
    fr = {c: [float("nan") if v is None else v for v in df[c]]
          for c in df.columns}
    fr[gh.ROW_ID] = list(range(len(df)))
    return fr


def _slices(samples, pid, scheme=None, **more):
    """The engine's slices of the sample *pid*: ``(shapes, axis)``."""
    opts = samples["samples"][pid]["graph"]["plots"][0]["options"]
    spec = dr._gpie_engine_spec(opts, scheme or dr.SchemeParser.fallback())
    return dr._dash_agg_shapes(_frame(samples), dict(spec, **more))


def _spans(shapes):
    return [math.degrees(b - a) for a, b in zip(shapes[P + "a0"],
                                                shapes[P + "a1"])]


def _texts(t):
    """The texts of Stata's picture, in the order drawn."""
    return [x["text"] if isinstance(x, dict) else x for x in t["texts"]]


def _number(text):
    """A number Stata wrote on a slice, and how many digits it wrote."""
    m = text.replace(",", "")
    digits = len(m.split("e")[0].replace(".", "").replace("-", "").lstrip("0"))
    return float(m), max(1, digits)


class TestRules:
    """The slices, their order, shares, angles and values (PE-1)."""

    def test_slices_are_statas(self, samples, stata):
        """Every sample's slices span Stata's angles, in Stata's order,
        from Stata's first edge; a slice of nothing is drawn by neither;
        the keys are Stata's legend's."""
        seen = 0
        for pid in sorted(samples["samples"]):
            if pid in NOT_COMPARED | UNRULED | QUALIFIED:
                continue
            t = stata[pid]
            shapes, _axis = _slices(samples, pid)
            spans = _spans(shapes)
            if "wedges" in t:
                want = [w["span_deg"] for w in t["wedges"]]
                first = t["wedges"][0]
                # The keys come first unless texts are written on the
                # pie (53-06's plabel() and ptext()).
                keys = [] if "plabel" in t["cmd"] or "ptext" in t["cmd"] \
                    else _texts(t)[:len(spans)]
            else:
                want, first = t["spans"], None
                keys = _texts(t)[-len(spans):]
            if not want:
                # One slice with rows: Stata draws a circle, no wedge.
                assert sorted(round(s) for s in spans)[-1] == 360, pid
                continue
            if len(want) < len(spans):
                spans = [s for s in spans if round(s, 6) > 0]
            assert len(spans) == len(want), pid
            assert all(abs(a - b) <= DEG for a, b in zip(spans, want)), (
                pid, spans, want)
            if first is not None:
                # Stata writes every slice from its counter-clockwise
                # edge (from_deg), whichever way the pie runs.
                assert abs((math.degrees(shapes[P + "a1"][0])
                            - first["from_deg"] + 180) % 360 - 180) <= DEG, pid
            if keys and "legend(off)" not in t["cmd"]:
                assert list(shapes[P + "yvar"]) == keys, pid
            seen += 1
        assert seen >= 55
        # A string variable's values name the slices (over(make) of the
        # first five rows).
        shapes, _axis = _slices(samples, "r_ostr", rows=[0, 1, 2, 3, 4])
        assert list(shapes[P + "yvar"]) == _texts(stata["r_ostr"])[-5:]
        assert [round(s) for s in _spans(shapes)] == stata["r_ostr"]["spans"]

    def test_values_are_statas(self, samples, stata):
        """A slice's value is the number Stata writes on it (plabel(_all
        sum)): the sum, the frequency, and both under each weight; under
        cw the rows complete in every variable; a share is Stata's
        percent, digit for digit."""
        seen = 0
        for pid, t in sorted(stata.items()):
            if "plabel(_all sum)" not in t["cmd"]:
                continue
            shapes, _axis = _slices(samples, pid)
            vals = shapes[P + "value"]
            for text, v in zip(_texts(t)[:len(vals)], vals):
                num, digits = _number(text)
                assert abs(v - num) <= 0.6 * 10 ** (
                    math.floor(math.log10(abs(num))) - digits + 1), (pid, v)
            seen += 1
        assert seen >= 14
        shapes, _axis = _slices(samples, "r_pct")
        assert list(shapes[P + "pct"]) == stata["r_pct"]["texts"][:5]

    def test_a_filtered_pie_keeps_its_slices(self, samples):
        """D107: under a filter the slices, their order and their keys
        are the build's, a slice with no row left at zero, and the pie
        says so (stale) only when a fresh one would show other slices."""
        shapes, axis = _slices(samples, "p2")
        keep = dr._dash_shapes_keep(shapes, axis, dr._DASH_RP)
        fr = _frame(samples)
        for value, counts, stale in ((0, [2, 8, 27, 9, 2], False),
                                     (1, [0, 0, 3, 9, 9], True)):
            rows = [i for i, f in zip(fr[gh.ROW_ID], fr["foreign"])
                    if f == value]
            got, ax = _slices(samples, "p2", keep=keep, rows=rows)
            assert list(got[P + "key"]) == list(shapes[P + "key"])
            assert list(got[P + "yvar"]) == list(shapes[P + "yvar"])
            assert [int(v) for v in got[P + "value"]] == counts
            assert ax["stale"] is stale
            assert math.isclose(sum(_spans(got)), 360.0)
            assert [len(m) for m in got[P + "members"]] == counts


def _same(ours, statas):
    """Whether two lists of colours agree to one step a channel: a fill
    is the p colour at the scheme's intensity, which Stata cuts where
    dash rounds a half (#19c58c and #1ac58c)."""
    def rgb(c):
        return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return len(ours) == len(statas) and all(
        abs(a - b) <= 1 for o, s in zip(ours, statas)
        for a, b in zip(rgb(o), rgb(s)))


class TestDraw:
    """The wedges, the frame, the keys, the tooltip and the table
    (PE-2)."""

    @pytest.fixture(scope="class")
    def pages(self, samples):
        ids = ["p1", "p2", "p3", "r_over2", "p_legoff", "r_one"]
        return {s: gh.family_page(ids, scheme=s, samples=samples)
                for s in ("stcolor", "s2color")}

    def test_wedges_take_statas_colours(self, pages, samples):
        """One wedge a slice, filled and outlined in the colours of
        Stata's slices under both schemes, the outline Stata's width;
        no axis and no grid."""
        geo = _json("pie_geometry_truth.json")["probes"]
        for scheme, page in pages.items():
            for pid in ("p1", "p2", "p3"):
                fig = page.figures[pid]
                r = gh.shape_renderer(fig)
                assert type(r.glyph).__name__ == "Wedge"
                d = r.data_source.data
                t = geo["%s-%s" % (pid, scheme)]["wedges"]
                fills = r.glyph.fill_color.transform.args["colors"]
                lines = r.glyph.line_color.transform.args["colors"]
                series = [int(s) for s in d[P + "series"]]
                assert _same([fills[s] for s in series],
                             [w["fill"] for w in t])
                assert [lines[s] for s in series] == [w["stroke"] for w in t]
                assert abs(gh.px_units(r.glyph.line_width)
                           - t[0]["stroke_width"]) <= 0.5
                assert set(d[P + "rad"]) == {1.0}
                assert not any(a.visible for a in fig.xaxis + fig.yaxis)
                assert not any(g.visible for g in fig.xgrid + fig.ygrid)

    def test_keys_tooltip_and_table(self, pages, samples):
        """The legend keys every slice with its label, a pie of
        variables by their labels; legend(off) draws none; the tooltip
        and the table name the slice, its value under the statistic's
        name, its percent and its rows."""
        from bokeh.models import HoverTool, Legend
        page = pages["stcolor"]

        def keys(pid):
            return [i.label.value if hasattr(i.label, "value") else i.label
                    for lg in page.figures[pid].select(Legend)
                    if lg.visible for i in lg.items]
        assert keys("p2") == ["1", "2", "3", "4", "5"]
        assert keys("p1") == ["Price", "Mileage (mpg)", "Weight (lbs.)"]
        assert keys("r_over2")[:4] == ["1 Domestic", "2 Domestic",
                                       "3 Domestic", "3 Foreign"]
        assert keys("p_legoff") == []
        # Stata keys a pie of one slice too.
        assert keys("r_one") == ["Price"]
        want = {
            "p2": ["Repair record 1978", "frequency", "percent", "rows"],
            "p1": ["slice", "statistic", "value", "percent", "rows"],
            "p3": ["Repair record 1978", "sum of price", "percent", "rows"]}
        for pid, titles in want.items():
            fig = page.figures[pid]
            r = gh.shape_renderer(fig)
            (hover,) = [h for h in fig.select(HoverTool)
                        if r in (h.renderers or [])]
            assert [row[0] for row in hover.tooltips] == titles
            table = r._dash_shape_table
            assert table["titles"] == titles
            assert len(table["rows"]) == len(r.data_source.data[P + "key"])
        d = gh.shape_renderer(page.figures["p2"]).data_source.data
        assert list(d[P + "text"]) == ["2", "8", "30", "18", "11"]
        assert d[P + "pct"][0] == "2.899%"

    def test_every_scheme_draws(self, samples):
        """The 26 shipped schemes each draw the pie with their own
        colours, as many as the slices."""
        for scheme in sorted(dr.SchemeParser._BUILTIN_NAMES):
            page = gh.family_page(["p2"], scheme=scheme, samples=samples)
            r = gh.shape_renderer(page.figures["p2"])
            sch = dr.SchemeParser(scheme)
            assert list(r.glyph.fill_color.transform.args["colors"])[:5] \
                == list(sch.pie_fill)[:5], scheme


#: Stata's pie with nothing pulled out, under stcolor (p2): its radius
#: and centre in the SVG's units; a text's middle is 0.35 of its size
#: above the baseline Stata writes.
R0, CX, CY, MID = 1509.81, 2417.34, 1620.0, 0.35


def _pie_texts(t):
    """The texts Stata wrote on the pie (centred), not its keys."""
    return [x for x in t["texts"] if x["anchor"] == "middle"]


class TestOptions:
    """pie(), plabel(), ptext(), line(), intensity(), pcycle() and by()
    (PO-1..PO-3), against what Stata draws."""

    def test_explode_and_labels_stand_where_statas_do(self, samples, stata):
        """An exploded slice's centre, the shrunk radius, and every
        label's text and place are Stata's: by number and for all, with
        a gap, outside, in a format, two labels at once and on pulled
        slices."""
        ids = ["p_explode", "p_explode10", "o_explode2", "o_all",
               "p_plabel", "p_plabel_1", "p_plabel_gap", "p_plabel_name",
               "p_plabel_sum", "o_exlab", "o_outside", "o_fmt", "o_two"]
        for pid in ids:
            t = stata[pid]
            shapes, _axis = _slices(samples, pid,
                                    scheme=dr.SchemeParser("stcolor"))
            for w, x, y, r in zip(t["wedges"], shapes[P + "cx"],
                                  shapes[P + "cy"], shapes[P + "rad"]):
                assert abs(CX + x * R0 - w["cx"]) <= 2, pid
                assert abs(CY - y * R0 - w["cy"]) <= 2, pid
                assert abs(r * R0 - w["r"]) <= 2, pid
            ours, k = [], 0
            while P + "lt%d" % k in shapes:
                for text, x, y in zip(shapes[P + "lt%d" % k],
                                      shapes[P + "lx%d" % k],
                                      shapes[P + "ly%d" % k]):
                    if text != "":
                        ours.append((text.split("\n"), x, y))
                k += 1
            theirs = _pie_texts(t)
            assert [ln for o in ours for ln in o[0]] \
                == [x["text"] for x in theirs], pid
            at = 0
            for lines, x, y in ours:
                first = theirs[at]
                at += len(lines)
                assert abs(CX + x * R0 - first["x"]) <= 3, pid
                if len(lines) == 1:
                    assert abs(CY - y * R0 + MID * first["size"]
                               - first["y"]) <= 3, pid

    def test_looks_are_statas(self, samples, stata):
        """The fills and outlines under pie(, color()), intensity(),
        pcycle() and line() are the colours and widths of Stata's
        slices; line() without a colour changes nothing; a colour's
        opacity is kept."""
        ids = ["p_color", "p_intens", "p_line", "o_mul", "o_pcycle",
               "o_line0", "o_center", "o_opacity"]
        page = gh.family_page(ids, scheme="stcolor", samples=samples)
        for pid in ids:
            r = gh.shape_renderer(page.figures[pid])
            t = stata[pid]["wedges"]
            fills = r.glyph.fill_color.transform.args["colors"]
            lines = r.glyph.line_color.transform.args["colors"]
            n = len(t)
            ours = [fills[i % len(fills)] for i in range(n)]
            edge = [lines[i % len(lines)] for i in range(n)]
            if pid == "o_opacity":
                assert ours[2] == "rgba(255,26,26,0.5)"
                assert edge[2] == "rgba(255,0,0,0.5)"
                ours[2], edge[2] = "#ff1a1a", "#ff0000"
            assert _same(ours, [w["fill"] for w in t]), pid
            assert edge == [w["stroke"] for w in t], pid
            assert abs(gh.px_units(r.glyph.line_width)
                       - t[0]["stroke_width"]) <= 0.5, pid

    def test_texts_take_statas_suboptions(self, samples, stata):
        """A label's and a free text's size, colour and turn are
        Stata's: orientation() turns the first label alone; of several
        points the first alone takes color() and size(), all take
        tstyle(); a box is drawn round a text only; a free text stands
        at its angle and distance."""
        ids = ["o_vert", "o_ptext3", "o_box", "p_ptext90"]
        page = gh.family_page(ids, scheme="stcolor", samples=samples)

        def texts(pid):
            return gh.shape_renderer(page.figures[pid])._dash_pie_texts
        (lab,) = texts("o_vert")
        t = _pie_texts(stata["o_vert"])
        d = lab.data_source.data
        assert lab.glyph.text_color == t[0]["fill"]
        assert abs(gh.units(lab.glyph.text_font_size) - t[0]["size"]) <= 0.5
        assert [round(math.degrees(a)) for a in d[lab.glyph.angle]] \
            == [-int(x["rotate"] or 0) for x in t]
        first, rest = texts("o_ptext3")
        t = _pie_texts(stata["o_ptext3"])
        assert list(first.data_source.data["t"]) == ["aa"]
        assert list(rest.data_source.data["t"]) == ["bb\ncc"]
        for lab, row in ((first, t[0]), (rest, t[1])):
            assert lab.glyph.text_color == row["fill"]
            assert abs(gh.units(lab.glyph.text_font_size)
                       - row["size"]) <= 0.5
        (lab,) = texts("o_box")
        d = lab.data_source.data
        assert lab.glyph.background_fill_color == "#ff0000"
        # A slice the label is not for has no place: no box there.
        assert [x == x for x in d[lab.glyph.x]] \
            == [False, False, True, False, False]
        (lab,) = texts("p_ptext90")
        (row,) = _pie_texts(stata["p_ptext90"])
        d = lab.data_source.data
        assert abs(CX + d["x"][0] * R0 - row["x"]) <= 2
        assert abs(CY - d["y"][0] * R0 + MID * row["size"] - row["y"]) <= 3
        assert abs(gh.units(lab.glyph.text_font_size) - row["size"]) <= 0.5

    def test_by_draws_a_pie_a_panel(self, samples, stata):
        """Under by() every panel keeps the whole graph's slices, so a
        slice has one colour in every panel; a slice of nothing gets no
        label; the labels are Stata's, panel by panel, at the size
        Stata shrinks them to."""
        page = gh.family_page(["o_bylab"], scheme="stcolor", samples=samples)
        t = stata["o_bylab"]
        theirs = [x for x in _pie_texts(t)
                  if x["text"].endswith("%")]
        seen, fills = [], []
        for name in sorted(page.figures):
            r = gh.shape_renderer(page.figures[name])
            d = r.data_source.data
            assert list(d[P + "yvar"]) == ["1", "2", "3", "4", "5"]
            colors = r.glyph.fill_color.transform.args["colors"]
            fills += [colors[int(s)] for s, v in
                      zip(d[P + "series"], d[P + "value"]) if v > 0]
            (lab,) = r._dash_pie_texts
            seen += [x for x in d[P + "lt0"] if x != ""]
            assert abs(gh.units(lab.glyph.text_font_size)
                       - theirs[0]["size"]) <= 0.5
        assert seen == [x["text"] for x in theirs]
        assert _same(fills, [w["fill"] for w in t["wedges"]])
