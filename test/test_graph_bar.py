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

dr, P = gh.dr, gh.P
SCHEME = "stcolor"
#: D89's bound on a place is 2% of the graph; the bars are held to 1%.
PLACE = 0.01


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
        """The value axis's title, the legend's keys (none for one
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
