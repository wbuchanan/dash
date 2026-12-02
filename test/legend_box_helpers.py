"""Helpers of ``test/test_legend_box.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_legend_box`` takes
them back by name."""
import json
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))
with open(os.path.join(_HERE, "fixtures", "legend_box_truth.json"),
          encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)
with open(os.path.join(_HERE, "fixtures", "legend_keyrow_truth.json"),
          encoding="utf-8") as _fh:
    ROWS = json.load(_fh)
with open(os.path.join(_HERE, "fixtures", "scheme_truth.json"),
          encoding="utf-8") as _fh:
    SCHEMES = json.load(_fh)
#: The key texts of the fixture's three scatters.
KEYS = ("Mileage (mpg)", "Price", "Turn circle (ft.)")


def _rects(key):
    """The fixture row *key*'s rects smaller than the canvas, as
    ``(x0, y0, x1, y1, style)``."""
    row = TRUTH[key]
    return [(r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"], r["style"])
            for r in row["rects"] if r["w"] < row["viewbox"][2] - 1]


def _legend_region(key):
    """The legend's region box (fill and line) of row *key*: the rects
    holding every key text."""
    texts = [t for t in TRUTH[key]["texts"] if t["text"] in KEYS]
    return [r for r in _rects(key)
            if all(r[0] <= t["x"] <= r[2] and r[1] <= t["y"] <= r[3]
                   for t in texts)]
#: One relative unit in fixture SVG units; s2color's text and row gap.
_U, _TEXT, _GAP = 28.8, 99.99, 1.3888 * 28.8


def _region_box(key):
    """The legend's fill rect in row *key* (the smallest filled rect
    holding every key text), as (x0, y0, x1, y1)."""
    rs = [r for r in _legend_region(key) if "fill:none" not in r[4]]
    return min(rs, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))[:4] \
        if rs else None
_U = 28.8          # SVG units a Stata unit
#: (row, its baseline row, legend() text): every side and placement
#: measured (legend_box_truth.json).
_BM_ROWS = [
    ("bm_t20", "ctl", "bmargin(t=20)"),
    ("bm_b20", "ctl", "bmargin(b=20)"),
    ("bm_l20", "ctl", "bmargin(l=20)"),
    ("bm_4", "ctl", "bmargin(1 20 5 10)"),
    ("p3_bm_t20", "p3", "pos(3) bmargin(t=20)"),
    ("p3_bm_r20", "p3", "pos(3) bmargin(r=20)"),
    ("p3_bm_l20", "p3", "pos(3) bmargin(l=20)"),
    ("p2_bm_l20", "p2", "pos(2) cols(1) bmargin(l=20)"),
    ("p5_bm_r20", "p5", "pos(5) cols(1) bmargin(r=20)"),
    ("p5_bm_t20", "p5", "pos(5) cols(1) bmargin(t=20)"),
    ("p7_bm_l20", "p7", "pos(7) cols(1) bmargin(l=20)"),
    ("p9_bm_r20", "p9", "pos(9) cols(1) bmargin(r=20)"),
    ("p12_bm_b20", "p12", "pos(12) bmargin(b=20)"),
    ("p1_bm_t20", "p1", "pos(1) cols(1) bmargin(t=20)"),
    ("r0_bm", "r0", "ring(0) bmargin(l=20 t=10)"),
    ("r0_p5_bm", "r0_p5", "ring(0) pos(5) cols(1) bmargin(r=20 b=10)"),
    ("r0_p11_bm", "r0_p11", "ring(0) pos(11) cols(1) bmargin(l=20 t=10)"),
    ("pos0_bm", "pos0", "pos(0) cols(1) bmargin(l=20 b=10)"),
]


def _bm_twoway(row, base):
    """twoway's change from *base* to *row*, in Stata units: the plot
    region's sides (left, right, bottom, top; SVG y down) and the legend
    box's move (dx, dy; dy down)."""
    pa, pb = TRUTH[base]["plot"], TRUTH[row]["plot"]
    sides = tuple((pb[s] - pa[s]) / _U
                  for s in ("left", "right", "bottom", "top"))
    ba, bb = _region_box(base), _region_box(row)
    return sides, ((bb[0] - ba[0]) / _U, (bb[1] - ba[1]) / _U)
