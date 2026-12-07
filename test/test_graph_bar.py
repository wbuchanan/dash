"""test_graph_bar.py -- ``dash graph bar`` and ``dash hbar`` as drawn
(WP-52, section 52-06).

Each graph is what the dash command stored
(``test/fixtures/gbar_spec_samples.json``,
``scripts/extract_gbar_spec_samples.do``), drawn on one page of the
module, and held to what Stata drew for the command of the same id
(``test/fixtures/graph_family_geometry_truth.json``,
``scripts/extract_graph_family_truth.do``, under stcolor).
"""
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


class TestScheme:

    def test_drawn_look_equals_the_scheme(self):
        """The fill, the outline and its width, the gaps between bars,
        between groups and at the ends, and blabel()'s size, gap and
        place are the scheme's (``scheme_truth.json``'s ``bar``): under
        stcolor, whose file carries graph bar's keys, and under s2color,
        whose file does not, so the built-in values stand in.  The
        scheme's label style is none: a graph without blabel() has no
        bar label."""
        px = dr.OptionTranslator.PX_PER_PT
        for name in ("stcolor", "s2color"):
            want = SCHEMES[name]["bar"]
            assert want["written"] == (name == "stcolor")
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
            assert g.line_width == pytest.approx(
                two[0]["line_width"]["pt_at_4in"] * px), name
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
