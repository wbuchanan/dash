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

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import test_by_axes_keys as bk  # noqa: E402

MODES = ("saved", "served")


def _load(name):
    with open(os.path.join(_HERE, "fixtures", name), encoding="utf-8") as fh:
        return json.load(fh)


_BOX = _load("legend_box_truth.json")
_COL = _load("legend_column_truth.json")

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


#: Command B of test/test_scale_frame.py.
_B = [bk._p("scatter"), bk._p("lfit")]
_BGO = {"title": '"T"', "subtitle": '"S"', "ytitle": '"Y"',
        "xtitle": '"X"', "note": '"N"'}


def _figure(mode, go, plots=None):
    from bokeh.models import Plot
    spec = bk._spec([bk._graph("g1", plots or _B, dict(_BGO, **go),
                               title=False)], scheme="s2color")
    roots, _notes, _o = bk._build(mode, spec)
    figs = [m for r in roots for m in r.references()
            if isinstance(m, Plot) and m.renderers
            and not str(m.name or "").startswith("dash_by_")]
    assert len(figs) == 1
    return figs[0]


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
        assert _axis(fig, "right").axis_label_standoff < -8
        w = _fit_width(fig)
        x0, x1 = _legend_rect(_COL["y2_2"])
        # dash's second axis's title standoff is 10 px at scale(2) where
        # the first axis's is 2, so its side is estimated 86 px against
        # twoway's 77 and the share is 0.733 against twoway's 0.745.
        assert w is not None and abs(w - (x1 - x0) / 7.5) < 6, w
