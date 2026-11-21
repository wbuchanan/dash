"""WP-44 44-01: an axis title is drawn as twoway draws it (AX-13, PIC-12,
MS-13, MS-11).

twoway's answers are measured in test/fixtures/axis_title_truth.json
(scripts/extract_axis_title_truth.do; SVG units are 10 per point, a rotate
of -90 reads upward):

* orientation(): horizontal and hor draw the y title upright, vertical and
  vert as the plain one (upward), rvertical downward (rotate -270),
  rhorizontal upside down (rotate -180); an unknown word prints "named
  style <w> not found in class tb_orientstyle" and draws upright
  (ax13_or_*).  xtitle("X", orientation(vertical)) turns the x title.
* placement(): along the axis only -- n and ne put a y title's top end at
  the plot region's top, s and sw its bottom end at the bottom; e and w
  leave it; on an x title e and w move it to the right and left ends, n
  leaves it (ax13_place_*, ax13_xplace_*).
* justification(), alignment() and bmargin() without a box draw what the
  plain title draws (ax13_yjust_*, ax13_xjust_*, ax13_align_*,
  ax13_bmargin_large): taken in silence.
* margin() is the title's own margin in screen sides: margin(l+5) moves
  the y title and the plot region 144 units right; margin(large) the
  title 230 and the plot 461 (ax13_margin_*).
* linegap(5) widens the line step from 100 to 244 units
  (ax13_linegap_5 against ax13_two_lines).
* box draws a frame round the title, in the text box style's fill, and
  fcolor()/lcolor()/lwidth() style it (ax13_box*); tstyle(heading) draws
  the title at heading's size, 140 units where the plain one is 100.

While iterating: ``python3 -m pytest test/test_axis_titles_p9.py -q -n0``.
"""
import json
import math
import os
import sys
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import test_default_axes as tda  # noqa: E402

tb = tda.tb
P = tb._plot
_MODES = ("saved", "served")
_FIXTURE = os.path.join(_HERE, "fixtures", "axis_title_truth.json")
with open(_FIXTURE, encoding="utf-8") as _fh:
    _T = json.load(_fh)
_SC = [P("scatter", "mpg", "weight")]
_Y2 = [P("scatter", "mpg", "weight"), P("scatter", "price", "weight",
                                        yaxis=2)]
_FORMATS = {"weight": "%8.0gc", "mpg": "%8.0g", "price": "%8.0gc"}
_UNITS_PER_PT = 10.0
_PX = dr.OptionTranslator.PX_PER_PT / _UNITS_PER_PT     # px per SVG unit


def _figs(mode, go, plots=None, scheme=""):
    """The first figure and every warning the build printed."""
    from conftest import render_models
    spec = tda._spec(plots or _SC, go, scheme=scheme, formats=_FORMATS)
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        if mode == "saved":
            _tag, sp, dp = tda._write(spec, "auto")
            r = render_models(dr.DashRenderer(sp, dp))
            figs = tb._panels(list(r.figures.values()))
        else:
            figs = tda._figs(mode, spec)
    return figs[0], [str(x.message) for x in w]


def _notes(warns):
    return [w for w in warns if "not implemented" in w]


def _text(key, s):
    """The fixture's <text> whose string is *s* (the title)."""
    return next(t for t in _T[key]["texts"] if t["text"] == s)


def _fixture_angle(key, s):
    """twoway's rotate as a Bokeh angle: counter-clockwise radians in
    (-pi, pi]."""
    r = _text(key, s)["rotate"]
    a = math.radians(-(r or 0.0))
    while a > math.pi + 1e-9:
        a -= 2 * math.pi
    return a


def _boxes(f):
    return [m for side in ("left", "right", "below", "above")
            for m in getattr(f, side)
            if "dash_axis_title_box" in (getattr(m, "tags", None) or [])]


def _side_of(f, model):
    return next(sd for sd in ("left", "right", "below", "above")
                if any(m is model for m in getattr(f, sd)))


# ---------------------------------------------------------------------------

class TestTheFixture:
    def test_meta(self):
        m = _T["_meta"]
        assert m["source"] == "scripts/extract_axis_title_truth.do"
        assert sorted(k for k in m if k != "scheme") == [
            "born_date", "dash_commit", "extracted", "source",
            "stata_version"]

    def test_every_probe_drew(self):
        for k, row in _T.items():
            if k != "_meta":
                assert row["rc"] == 0, (k, row["log"])


_WORDS = ("horizontal", "vertical", "rhorizontal", "rvertical", "hor",
          "vert")


class TestOrientation:
    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("word", _WORDS)
    def test_each_word(self, mode, word):
        key = "ax13_or_" + word
        f, w = _figs(mode, {"ytitle": f'"Y", orientation({word})'})
        assert not _notes(w), w
        got = tda._axis(f, "y").axis_label_orientation
        assert isinstance(got, float), got
        assert got == pytest.approx(_fixture_angle(key, "Y"), abs=1e-9)

    @pytest.mark.parametrize("mode", _MODES)
    def test_an_unknown_word_draws_upright_with_twoways_note(self, mode):
        # twoway: "named style bogus not found in class tb_orientstyle,
        # default attributes used", and the title drawn upright.
        assert any("tb_orientstyle" in ln for ln in _T["ax13_or_bogus"]
                   ["log"])
        assert _text("ax13_or_bogus", "Y")["rotate"] is None
        f, w = _figs(mode, {"ytitle": '"Y", orientation(bogus)'})
        assert not _notes(w), w
        assert any("tb_orientstyle" in x for x in w), w
        assert tda._axis(f, "y").axis_label_orientation == 0.0

    @pytest.mark.parametrize("mode", _MODES)
    def test_an_x_title_turns(self, mode):
        f, w = _figs(mode, {"xtitle": '"X", orientation(vertical)'})
        assert not _notes(w), w
        assert tda._axis(f, "x").axis_label_orientation == pytest.approx(
            _fixture_angle("ax13_xor_vertical", "X"))

    def test_the_word_table(self):
        # "hor" is read by twoway (ax13_or_hor draws upright) and missing
        # from the table: left for the style-word reader (WP-45 ST-1),
        # which widens _dash_tb_orient's one lookup.
        for word in _WORDS:
            if word == "hor":
                continue
            assert dr._dash_tb_orient(word) == pytest.approx(
                _fixture_angle("ax13_or_" + word, "Y"), abs=1e-9)
        assert dr._dash_tb_orient("bogus") is None


def _along(key, letter, s):
    """Which end of the axis twoway moved the title to: "start" (bottom
    or left), "end" (top or right) or "center"."""
    base = _text("ax13_plain", "Y" if letter == "y" else "X")
    t = _text(key, s)
    if t["anchor"] != base["anchor"]:
        # justification() changes the anchor and not the glyph's place:
        # the text is its own box's width.
        return "center"
    if letter == "y":
        d = t["y"] - base["y"]
        return "center" if abs(d) < 1 else ("end" if d < 0 else "start")
    d = t["x"] - base["x"]
    return "center" if abs(d) < 1 else ("end" if d > 0 else "start")


_PLACED = [("ax13_place_" + p, "y", f"placement({p})")
           for p in ("n", "s", "e", "w", "ne", "sw")] + \
          [("ax13_xplace_" + p, "x", f"placement({p})")
           for p in ("e", "w", "n")] + \
          [("ax13_yjust_" + j, "y", f"justification({j})")
           for j in ("left", "center", "right")] + \
          [("ax13_xjust_" + j, "x", f"justification({j})")
           for j in ("left", "right")] + \
          [("ax13_align_" + a, "y", f"alignment({a})")
           for a in ("top", "bottom")] + \
          [("ax13_bmargin_large", "y", "bmargin(large)")]


class TestPlacement:
    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,letter,sub", _PLACED)
    def test_each_value(self, mode, key, letter, sub):
        s = "Y" if letter == "y" else "X"
        f, w = _figs(mode, {f"{letter}title": f'"{s}", {sub}'})
        assert not _notes(w), w
        ax = tda._axis(f, letter)
        assert ax.axis_label_align == _along(key, letter, s), key
        # No box: the axis keeps its own title.
        assert ax.axis_label == s and not _boxes(f)

    @pytest.mark.parametrize("mode", _MODES)
    def test_linegap(self, mode):
        a0 = _text("ax13_two_lines", "A")
        b0 = _text("ax13_two_lines", "B")
        a = _text("ax13_linegap_5", "A")
        b = _text("ax13_linegap_5", "B")
        step = (b["x"] - a["x"]) / a["size"]
        assert step > (b0["x"] - a0["x"]) / a0["size"] + 1
        f, w = _figs(mode, {"ytitle": '`"A"\' `"B"\', linegap(5)'})
        assert not _notes(w), w
        assert tda._axis(f, "y").axis_label_text_line_height == \
            pytest.approx(step, rel=0.02)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,sub", [("ax13_margin_l5", "margin(l+5)"),
                                         ("ax13_margin_large",
                                          "margin(large)")])
    def test_margin(self, mode, key, sub):
        # The title's outer side is how far twoway moved the title; its
        # inner side the rest of the plot region's move.
        p0 = _T["ax13_plain"]["plotregion"]["left"]
        x0 = _text("ax13_plain", "Y")["x"]
        outer = (_text(key, "Y")["x"] - x0) * _PX
        inner = (_T[key]["plotregion"]["left"] - p0) * _PX - outer
        f, w = _figs(mode, {"ytitle": f'"Y", {sub}'})
        assert not _notes(w), w
        (lab,) = _boxes(f)
        assert _side_of(f, lab) == "left"
        sides = dr._dash_axis_title_screen_pad(lab.padding, lab.angle)
        assert sides["left"] == pytest.approx(outer, abs=1)
        assert sides["right"] == pytest.approx(inner, abs=1)
        assert lab.background_fill_color is None
        assert lab.border_line_color is None


#: S3 batch 5 (BUGS.md "An axis title's margin() widens its slot but
#: leaves the plot where it is"): (fixture key, the plain row it moves
#: from, the options, plots, the title's text).  twoway: margin(l+5) and
#: margin(r+5) move the plot region 144 units, margin(t+5) moves the title
#: 72 down the axis and not the plot, 144 at placement(n); a vertical x
#: title's margin(t+5) lifts the plot 144; a right-hand title's
#: margin(l+5) narrows it 144.
_SLOT = [
    ("ax13_margin_l5", "ax13_plain", {"ytitle": '"Y", margin(l+5)'}, None,
     "Y"),
    ("ax13_margin_r5", "ax13_plain", {"ytitle": '"Y", margin(r+5)'}, None,
     "Y"),
    ("ax13_margin_t5", "ax13_plain", {"ytitle": '"Y", margin(t+5)'}, None,
     "Y"),
    ("ax13_margin_t5_n", "ax13_place_n",
     {"ytitle": '"Y", margin(t+5) placement(n)'}, None, "Y"),
    ("ax13_xor_margin_t5", "ax13_xor_vertical",
     {"xtitle": '"X", orientation(vertical) margin(t+5)'}, None, "X"),
    ("ax13_y2_margin_l5", "pic12_y2", {"ytitle2": '"P", margin(l+5)'}, _Y2,
     "P"),
]


def _plot_move(key, base, side):
    """How far twoway's plot region moved on *side*, in px."""
    edge = {"left": "left", "right": "right", "below": "bottom"}[side]
    return abs(_T[key]["plotregion"][edge] - _T[base]["plotregion"][edge]) \
        * _PX


class TestMarginSlot:
    """BokehJS sizes a side-panel Label's slot from its turned text plus
    its padding as given (TextAnnotationView._get_size: width + left +
    right), but draws the padding in the Label's own turned frame, so a
    turned title's margin() on the screen sides across its axis drew a
    wider box and left the slot, and the plot, where they were.  The
    slot's padding is the drawn room across the axis, and a margin along
    the axis moves the text (an offset)."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,base,go,plots,s", _SLOT)
    def test_the_slot_is_twoways_move(self, mode, key, base, go, plots, s):
        f, w = _figs(mode, go, plots)
        assert not _notes(w), w
        (lab,) = _boxes(f)
        side = _side_of(f, lab)
        p = lab.padding
        slot = (p["left"] + p["right"] if side in ("left", "right")
                else p["top"] + p["bottom"])
        assert slot == pytest.approx(_plot_move(key, base, side), abs=1)
        # The drawn box across the axis is the slot.
        scr = dr._dash_axis_title_screen_pad(p, lab.angle)
        drawn = (scr["left"] + scr["right"] if side in ("left", "right")
                 else scr["top"] + scr["bottom"])
        assert drawn == slot

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,base,go,plots,s", _SLOT)
    def test_the_text_moves_along_as_twoways(self, mode, key, base, go,
                                             plots, s):
        f, _w = _figs(mode, go, plots)
        (lab,) = _boxes(f)
        # pic12_y2's right-hand title is the variable's label.
        a, b = _text(key, s), _text(base, "Price" if s == "P" else s)
        if _side_of(f, lab) in ("left", "right"):
            # SVG y grows down; a Label's y_offset up.
            assert lab.y_offset == pytest.approx(-(a["y"] - b["y"]) * _PX,
                                                 abs=1)
        else:
            assert lab.x_offset == pytest.approx((a["x"] - b["x"]) * _PX,
                                                 abs=1)


def _axis_before(f, lab):
    """The axis inside side-panel Label *lab* (a legend may lie between)."""
    from bokeh.models import Axis
    cur = list(getattr(f, _side_of(f, lab)))
    at = next(i for i, m in enumerate(cur) if m is lab)
    return [m for m in cur[:at] if isinstance(m, Axis)][-1]


#: D80 batch 10 (BUGS.md "An axis title drawn as a side-panel Label sits
#: about 6 px nearer the plot than a plain axis title"): each Label route
#: (box, margin(), width()) on each side, as (options, plots, side).
_ROOM = [
    ({"ytitle": '"Y", box'}, None, "left"),
    ({"ytitle": '"Y", margin(l+0)'}, None, "left"),
    ({"ytitle": '"Y", width(20)'}, None, "left"),
    ({"xtitle": '"X", box'}, None, "below"),
    ({"ytitle2": '"P", box'}, _Y2, "right"),
]


class TestTitleRoom:
    """twoway draws a boxed title where it draws the plain one, with the
    plot region where the plain title leaves it.  An axis whose title
    became a side-panel Label kept no title, so BokehJS laid out no
    standoff and no 3 px after it (the width scale's
    _dash_axis_pad_less); the axis now keeps a blank title, whose room
    is the plain title's, and the Label is drawn back across BokehJS's
    3 px after the title."""

    def test_the_fixture(self):
        # The same title place and plot region, boxed or not; the
        # right-hand title 1 pt (10 units) from its labels, as the left.
        for key, base, s, bs in (("ax13_box", "ax13_plain", "Y", "Y"),
                                 ("ax13_xbox", "ax13_plain", "X", "X"),
                                 ("ax13_box_ax2", "pic12_y2", "Y", "Price")):
            assert (_text(key, s)["x"], _text(key, s)["y"]) == \
                (_text(base, bs)["x"], _text(base, bs)["y"])
            assert _T[key]["plotregion"] == _T[base]["plotregion"]
        lab = _text("ax13_box_ax2", "15,000")
        box = [r for r in _T["ax13_box_ax2"]["rects"]
               if r["fill"] == "#d9e6eb"][0]
        assert box["x"] - (lab["x"] + 0.3 * lab["size"]) == \
            pytest.approx(10.0, abs=0.1)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("go,plots,side", _ROOM)
    def test_the_axis_keeps_its_title_room(self, mode, go, plots, side):
        f, w = _figs(mode, go, plots)
        assert not _notes(w), w
        (lab,) = _boxes(f)
        assert _side_of(f, lab) == side
        ax = _axis_before(f, lab)
        blank, size = dr._DASH_AXTITLE_BLANK
        assert ax.axis_label == blank
        assert ax.axis_label_text_alpha == 0
        assert ax.axis_label_text_font_size == size
        assert ax.axis_label_orientation == "parallel"
        gap = (getattr(f, "_dash_scheme", None)
               or dr.SchemeParser.fallback()).axis_title_gap_px
        assert ax.axis_label_standoff == int(round(gap))
        pad = dr._DASH_BOKEH_AXIS_PAD_PX
        attr, want = {"left": ("x", pad), "right": ("x", -pad),
                      "below": ("y", pad), "above": ("y", -pad)}[side]
        assert getattr(lab, attr) == want

    @pytest.mark.parametrize("mode", _MODES)
    def test_by_panels_keep_no_title(self, mode):
        # by()'s panels read their axes' titles for the grid's title
        # cells: the Label route there is as it was.
        f, _w = _figs(mode, {"ytitle": '"Y", box', "by": "foreign"})
        (lab,) = _boxes(f)
        assert _axis_before(f, lab).axis_label is None


#: D80 batch 10 (BUGS.md "A boxed axis title's margin() across its axis
#: widens the box over the axis; twoway moves the plot"): (fixture key,
#: its unmargined row, the options, the unmargined options, plots).
#: twoway widens a box toward the plot by a margin across its axis and
#: moves the plot region by it; a margin along the axis grows the box both
#: ways and moves no plot (axis_title_truth.json; rc 0, no notes).
_BOX_MARGIN = [
    ("ax13_box_margin_%s5" % s, "ax13_box",
     {"ytitle": '"Y", box margin(%s+5)' % s}, {"ytitle": '"Y", box'}, None)
    for s in "lrtb"
] + [
    ("ax13_xbox_margin_%s5" % s, "ax13_xbox",
     {"xtitle": '"X", box margin(%s+5)' % s}, {"xtitle": '"X", box'}, None)
    for s in "lrtb"
] + [
    ("ax13_y2box_margin_%s5" % s, "ax13_box_ax2",
     {"ytitle2": '"P", box margin(%s+5)' % s}, {"ytitle2": '"P", box'},
     _Y2)
    for s in "lr"
]


def _box_rect(key):
    plain = {r["fill"] for r in _T["ax13_plain"]["rects"]}
    return [r for r in _T[key]["rects"]
            if r["fill"] not in plain | {"none", None}][0]


class TestBoxMarginRoom:
    """BokehJS sizes a turned Label's slot from its padding as given but
    draws the padding turned, so a boxed y title's margin(l+5) drew the
    box 144 units wider in an unchanged slot, over its axis's labels, and
    margin(t+5) widened the slot.  The axis's standoff now takes the box's
    size across the axis less the slot's, and a Label drawn from its
    inner edge (right, above) moves toward the plot by the same."""

    def test_the_fixture(self):
        for key, base, _go, _bgo, _p in _BOX_MARGIN:
            assert _T[key]["rc"] == 0 and _T[key]["log"] == [], key
            b, b0 = _box_rect(key), _box_rect(base)
            y = key.startswith(("ax13_box", "ax13_y2box"))
            across = (b["w"] - b0["w"]) if y else (b["h"] - b0["h"])
            along = (b["h"] - b0["h"]) if y else (b["w"] - b0["w"])
            side = ("right" if "y2box" in key else
                    "left" if y else "below")
            move = _plot_move(key, base, side) / _PX
            # The box grows by the margin, 144 units; the plot moves by
            # the part across the axis only.
            assert across + along == pytest.approx(144, abs=0.2), key
            assert move == pytest.approx(across, abs=0.2), key

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,base,go,bgo,plots", _BOX_MARGIN)
    def test_the_room_is_twoways_move(self, mode, key, base, go, bgo,
                                      plots):
        f, w = _figs(mode, go, plots)
        assert not _notes(w), w
        f0, _w = _figs(mode, bgo, plots)
        (lab,), (lab0,) = _boxes(f), _boxes(f0)
        side = _side_of(f, lab)
        ax, ax0 = _axis_before(f, lab), _axis_before(f0, lab0)
        p, p0 = lab.padding, lab0.padding
        sides = (("left", "right") if side in ("left", "right")
                 else ("top", "bottom"))
        slot = sum(p[s] for s in sides) - sum(p0[s] for s in sides)
        grow = ax.axis_label_standoff - ax0.axis_label_standoff
        assert grow + slot == pytest.approx(
            _plot_move(key, base, side), abs=1)
        # The drawn box across the axis is its slot and the growth.
        scr = dr._dash_axis_title_screen_pad(p, lab.angle)
        scr0 = dr._dash_axis_title_screen_pad(p0, lab0.angle)
        assert sum(scr[s] for s in sides) - sum(scr0[s] for s in sides) \
            == grow + slot
        if side == "right":
            assert lab.x_offset == pytest.approx(
                float(lab0.x_offset or 0) - grow)


class TestBox:
    @pytest.mark.parametrize("mode", _MODES)
    def test_left_box(self, mode):
        rects = _T["ax13_box_colours"]["rects"]
        assert any(r["fill"] == "#ff0000" for r in rects)
        assert any(r["stroke"] == "#0000ff" for r in rects)
        f, w = _figs(mode, {"ytitle": '"Y", box fcolor(red) lcolor(blue) '
                                      'lwidth(thick)'})
        assert not _notes(w), w
        ax = tda._axis(f, "y")
        # Flipped (D80 batch 10): the axis keeps a blank, transparent
        # title holding the plain title's room (TestTitleRoom); it draws
        # no text.
        assert ax.axis_label == dr._DASH_AXTITLE_BLANK[0]
        assert ax.axis_label_text_alpha == 0
        (lab,) = _boxes(f)
        assert type(lab).__name__ == "Label"
        assert lab.text == "Y"
        assert _side_of(f, lab) == "left"
        # Directly outside its axis.
        assert f.left.index(lab) == f.left.index(ax) + 1
        assert lab.angle == pytest.approx(_fixture_angle("ax13_box", "Y"))
        assert lab.background_fill_color == "#ff0000"
        assert lab.border_line_color == "#0000ff"
        assert lab.border_line_width > 1

    @pytest.mark.parametrize("mode", _MODES)
    def test_plain_box_takes_the_text_box_fill(self, mode):
        plain = {r["fill"] for r in _T["ax13_plain"]["rects"]}
        fills = [r["fill"] for r in _T["ax13_box"]["rects"]
                 if r["fill"] not in plain | {"none", None}]
        f, w = _figs(mode, {"ytitle": '"Y", box'})
        assert not _notes(w), w
        (lab,) = _boxes(f)
        assert lab.background_fill_color == fills[0]
        assert lab.border_line_color is not None

    @pytest.mark.parametrize("mode", _MODES)
    def test_x_box(self, mode):
        f, w = _figs(mode, {"xtitle": '"X", box'})
        assert not _notes(w), w
        (lab,) = _boxes(f)
        assert _side_of(f, lab) == "below"
        assert lab.angle == 0.0
        # Flipped (D80 batch 10): a blank, transparent title holds the
        # plain title's room (TestTitleRoom).
        assert tda._axis(f, "x").axis_label == dr._DASH_AXTITLE_BLANK[0]
        assert tda._axis(f, "x").axis_label_text_alpha == 0

    @pytest.mark.parametrize("mode", _MODES)
    def test_right_box(self, mode):
        # twoway draws the box round the axis-2 title, right of the plot.
        r = [x for x in _T["ax13_box_ax2"]["rects"]
             if x["fill"] == "#d9e6eb"][0]
        assert r["x"] > _T["ax13_box_ax2"]["plotregion"]["right"]
        f, w = _figs(mode, {"ytitle2": '"Y", box'}, _Y2)
        assert not _notes(w), w
        ax = tda._axis(f, "y", "y2")
        (lab,) = _boxes(f)
        assert _side_of(f, lab) == "right"
        assert f.right.index(lab) == f.right.index(ax) + 1
        assert lab.angle == pytest.approx(math.pi / 2)
        # Flipped (D80 batch 10): the axis keeps a blank, transparent
        # title holding the plain title's room (TestTitleRoom); it draws
        # no text.
        assert ax.axis_label == dr._DASH_AXTITLE_BLANK[0]
        assert ax.axis_label_text_alpha == 0

    @pytest.mark.parametrize("mode", _MODES)
    def test_width_and_height_fix_the_box(self, mode):
        f, w = _figs(mode, {"ytitle": '"Y", box width(20) height(10)'})
        assert not _notes(w), w
        (lab,) = _boxes(f)
        cbs = [c for cs in f.js_property_callbacks.values() for c in cs
               if getattr(c, "code", None) == dr._DASH_TEXT_BOX_JS]
        assert cbs and any(it[0] is lab for it in cbs[0].args["items"])

    @pytest.mark.parametrize("mode", _MODES)
    def test_bexpand_stays_named(self, mode):
        # D72: bexpand is named on every title, the box drawn without it.
        f, w = _figs(mode, {"ytitle": '"Y", box bexpand'})
        assert any("bexpand" in x for x in _notes(w)), w
        assert len(_boxes(f)) == 1

    def test_the_box_title_is_not_an_axis(self):
        f, _w = _figs("saved", {"ytitle": '"Y", box'})
        prim = list(dr._dash_primary_axes(f.yaxis, "y_range_name"))
        assert prim and all(type(a).__name__ != "Label" for a in prim)


def _fixed_rows(plain, boxed, base, opt, title, plots, side):
    """_FIXED's rows for one axis title, its keys *plain* and *boxed*
    followed by w20, h10 or wh."""
    return [(pre + k, base, {opt: '"%s", %s%s' % (title, box, o)},
             {opt: '"%s"' % title}, plots, side)
            for pre, box in ((plain, ""), (boxed, "box "))
            for k, o in (("w20", "width(20)"), ("h10", "height(10)"),
                         ("wh", "width(20) height(10)"))]


#: S3 batch 15 (BUGS.md "An axis title with width() or height() moves the
#: plot about 154 px at 1200 px; twoway's moves it about 57"): (fixture
#: key, its plain row, the options, the plain options, plots, the side).
#: twoway (axis_title_truth.json; rc 0, no notes): width(20) runs along
#: the title, 576 units, and moves no plot; height(10) runs across it,
#: 288 units, and moves the plot region by that less the plain title's
#: 100, boxed or not, on every side; the text keeps the top of a turned
#: title's box and the bottom of a level one's.
_FIXED = (_fixed_rows("ax13_", "ax13_box_", "ax13_plain", "ytitle", "Y",
                      None, "left")
          + _fixed_rows("ax13_x", "ax13_xbox_", "ax13_plain", "xtitle", "X",
                        None, "below")
          + _fixed_rows("ax13_y2_", "ax13_y2box_", "ax13_y2p", "ytitle2", "P",
                        _Y2, "right"))
_FIXED_BOXED = {"left": "ax13_box_", "below": "ax13_xbox_",
                "right": "ax13_y2box_"}
_FIXED_PLAIN = {"left": "ax13_", "below": "ax13_x", "right": "ax13_y2_"}


def _across(key, side):
    """twoway's box across its axis and along it, in units."""
    b = _box_rect(key)
    return (b["w"], b["h"]) if side in ("left", "right") else (b["h"],
                                                               b["w"])


class TestFixedBoxFixture:
    def test_the_fixture(self):
        assert len(_FIXED) == 18
        plain_across = {"left": _across("ax13_box", "left")[0],
                        "below": _across("ax13_xbox", "below")[0],
                        "right": _across("ax13_y2pbox", "right")[0]}
        for key, base, go, _g0, _p, side in _FIXED:
            row = _T[key]
            assert row["rc"] == 0 and row["log"] == [], key
            assert row["command"].count("width(20)") == ("width(20)" in str(
                go)), key
            tall = "height(10)" in str(go)
            move = _plot_move(key, base, side) / _PX
            # height(10) is 288 units across the axis; the plot moves by
            # it less the plain title's 100 units.  width() moves nothing.
            assert move == pytest.approx(
                288 - plain_across[side] if tall else 0, abs=0.5), key
            if "box" in key:
                across, along = _across(key, side)
                assert across == pytest.approx(
                    288 if tall else plain_across[side], abs=0.5), key
                if "width(20)" in str(go):
                    assert along == pytest.approx(576, abs=0.5), key
            else:
                twin = _FIXED_BOXED[side] + key[len(_FIXED_PLAIN[side]):]
                assert _T[twin]["plotregion"] == row["plotregion"], key
        # The text keeps its plain place on the left and below; the
        # right-hand title's moves in with its box (its turned top).
        for key, base, s, bs, shift in (
                ("ax13_box_h10", "ax13_plain", "Y", "Y", 0),
                ("ax13_xbox_h10", "ax13_plain", "X", "X", 0),
                ("ax13_y2box_h10", "ax13_y2p", "P", "P", -188)):
            a, b = _text(key, s), _text(base, bs)
            assert (a["x"] - b["x"], a["y"] - b["y"]) == pytest.approx(
                (shift, 0), abs=0.1), key

    def test_a_long_titles_box_is_shorter_than_its_text(self):
        # Recorded, not drawn: twoway's box is width() long, shorter than
        # its text; a Label's box holds its text (dash.sthlp, text()).
        for key, side in (("ax13_box_w5_long", "left"),
                          ("ax13_xbox_w5_long", "below"),
                          ("ax13_y2box_w5_long", "right")):
            assert _across(key, side)[1] == pytest.approx(144, abs=0.5)
        assert _T["ax13_box_w5_long"]["plotregion"] == \
            _T["ax13_long"]["plotregion"]

    def test_the_text_is_centred_along(self):
        # justification()'s default centres the text along a width() box,
        # at the plain title's centre.
        for key, base, s, side in (("ax13_box_w20", "ax13_plain", "Y", "left"),
                                   ("ax13_box_wh", "ax13_plain", "Y", "left"),
                                   ("ax13_xbox_w20", "ax13_plain", "X",
                                    "below"),
                                   ("ax13_y2box_wh", "ax13_y2p", "P",
                                    "right")):
            b, t = _box_rect(key), _text(key, s)
            assert t["anchor"] == "middle", key
            if side == "below":
                assert t["x"] == pytest.approx(b["x"] + b["w"] / 2, abs=0.1)
                assert t["x"] == _text(base, s)["x"]
            else:
                assert t["y"] == pytest.approx(b["y"] + b["h"] / 2, abs=0.1)
                assert t["y"] == _text(base, s)["y"]


class TestFixedBox:
    """A turned title's fitted box is sized across its axis from its
    height() (the page swaps its padding's sides in the slot BokehJS
    gives it), and its text keeps twoway's side of the box."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("go,plots,turned,valign", [
        ({"ytitle": '"Y", width(20) height(10)'}, None, True, "top"),
        ({"ytitle": '"Y", box height(10)'}, None, True, "top"),
        ({"ytitle2": '"P", box width(20)'}, _Y2, True, "top"),
        ({"xtitle": '"X", box height(10)'}, None, False, "bottom"),
        ({"ytitle": '"Y", box height(10) orientation(horizontal)'}, None,
         False, "middle"),
    ])
    def test_the_fit_item(self, mode, go, plots, turned, valign):
        f, w = _figs(mode, go, plots)
        assert not _notes(w), w
        (lab,) = _boxes(f)
        items = [it for cs in f.js_property_callbacks.values() for c in cs
                 if getattr(c, "code", None) == dr._DASH_TEXT_BOX_JS
                 for it in c.args["items"] if it[0] is lab]
        assert items
        assert items[0][1].get("turn", False) is turned
        assert items[0][1]["valign"] == valign


_AL = ("top", "middle", "bottom", "baseline")

#: S3 batch 15 (BUGS.md "An axis title drawn as a box, or with margin(),
#: width() or height(), failed to build with alignment()"): (fixture key,
#: the options, plots, the fit's valign or None).  twoway draws every one
#: (axis_title_truth.json; rc 0, no notes): the box and the plot region
#: stay where they are; middle moves the text 0.15 of its size down its
#: turned frame and baseline 0.30 (D89, not drawn); with height(10) a y
#: title's text keeps its box's turned top for top, bottom and baseline
#: and is centred for middle, and an x title's goes to the box's top,
#: centre or bottom as named, baseline at the bottom.
_ALIGN = (
    [("ax13_box_al_%s" % a, {"ytitle": '"Y", box alignment(%s)' % a},
      None, None) for a in _AL]
    + [("ax13_xbox_al_%s" % a, {"xtitle": '"X", box alignment(%s)' % a},
        None, None) for a in _AL]
    + [("ax13_box_h10_al_%s" % a,
        {"ytitle": '"Y", box height(10) alignment(%s)' % a}, None,
        {"top": "top", "middle": "middle", "bottom": "top",
         "baseline": "top"}[a]) for a in _AL]
    + [("ax13_xbox_h10_al_%s" % a,
        {"xtitle": '"X", box height(10) alignment(%s)' % a}, None,
        {"top": "top", "middle": "middle", "bottom": "bottom",
         "baseline": "bottom"}[a]) for a in _AL]
    + [("ax13_m0_al_%s" % a, {"ytitle": '"Y", margin(l+0) alignment(%s)'
                              % a}, None, None) for a in ("top", "bottom")]
    + [("ax13_y2box_al_%s" % a, {"ytitle2": '"P", box alignment(%s)' % a},
        _Y2, None) for a in ("top", "bottom")])


def _own_down(key, s, base, bs):
    """How far *key*'s text *s* sits below *base*'s *bs* in its turned
    frame (+x for a y title, which reads upward; +y for an x title), in
    units."""
    a, b = _text(key, s), _text(base, bs)
    return (a["x"] - b["x"]) if a["rotate"] else (a["y"] - b["y"])


class TestAlignmentOnALabel:
    """_dash_textbox_style read a Label's anchor as ``<v>_<h>`` to move it
    by alignment(), and an axis title's side-panel Label had none yet
    ("auto"), so every one with alignment() failed to build ("dash_render:
    failed to build figure 'g1': list index out of range")."""

    def test_the_fixture(self):
        for key, go, plots, _v in _ALIGN:
            row = _T[key]
            assert row["rc"] == 0 and row["log"] == [], key
            word = key.rsplit("_", 1)[1]
            s = "X" if "xbox" in key else ("P" if "y2" in key else "Y")
            if "_m0_" in key:
                assert _text(key, s) == _text("ax13_m0", s), key
                continue
            base = {"Y": "ax13_box", "X": "ax13_xbox",
                    "P": "ax13_y2pbox"}[s]
            if "h10" in key:
                base = base.replace("box", "box_h10") if s == "Y" else \
                    "ax13_xbox_h10"
            assert _box_rect(key) == _box_rect(base), key
            assert row["plotregion"] == _T[base]["plotregion"], key
            down = _own_down(key, s, base, s)
            if "h10" not in key:
                want = {"top": 0, "bottom": 0, "middle": 15, "baseline": 30}
            elif s == "Y":
                # The default is the box's turned top (TestFixedBox):
                # middle centres the text, 94 units down, and 15 more.
                want = {"top": 0, "bottom": 0, "middle": 109,
                        "baseline": 30}
            else:
                # The default is the box's bottom: top 188 units up.
                want = {"top": -188, "bottom": 0, "middle": -79,
                        "baseline": 30}
            assert down == pytest.approx(want[word], abs=0.5), (key, down)

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,go,plots,valign", _ALIGN)
    def test_it_is_drawn(self, mode, key, go, plots, valign):
        f, w = _figs(mode, go, plots)
        assert not _notes(w), w
        (lab,) = _boxes(f)
        assert lab.anchor != "auto"
        items = [it for cs in f.js_property_callbacks.values() for c in cs
                 if getattr(c, "code", None) == dr._DASH_TEXT_BOX_JS
                 for it in c.args["items"] if it[0] is lab]
        if valign is None:
            assert items == []
        else:
            assert items[0][1]["valign"] == valign


class TestTstyle:
    @pytest.mark.parametrize("mode", _MODES)
    def test_heading(self, mode):
        want = (_text("ax13_tstyle_heading", "Y")["size"]
                / _text("ax13_plain", "Y")["size"])
        f0, _ = _figs(mode, {"ytitle": '"Y"'})
        f, w = _figs(mode, {"ytitle": '"Y", tstyle(heading)'})
        assert not _notes(w), w
        T = dr.OptionTranslator
        a = T.css_to_pt(tda._axis(f, "y").axis_label_text_font_size)
        b = T.css_to_pt(tda._axis(f0, "y").axis_label_text_font_size)
        assert a / b == pytest.approx(want, rel=0.03)


#: The turned screen rectangle of every Label tagged dash_axis_title_box,
#: and the plot frame, in canvas px (computed as the next paint computes
#: it: virtual time paints no frames).
_BOX_JS = """(() => {
  const out = {labels: [], frame: null};
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      const f = v.frame.bbox;
      out.frame = [f.x0, f.y0, f.x1, f.y1];
      for (const [m, rv] of v.renderer_views) {
        if (!(m.tags || []).includes("dash_axis_title_box")) continue;
        rv.compute_geometry();
        const r = rv._rect;
        if (!r) continue;
        const a = -(m.angle || 0), ca = Math.cos(a), sa = Math.sin(a);
        const xs = [], ys = [];
        for (const lx of [-r.anchor.x * r.width, (1 - r.anchor.x) * r.width])
          for (const ly of [-r.anchor.y * r.height,
                            (1 - r.anchor.y) * r.height]) {
            xs.push(r.sx + lx * ca - ly * sa);
            ys.push(r.sy + lx * sa + ly * ca);
          }
        out.labels.push([Math.min(...xs), Math.min(...ys), Math.max(...xs),
                         Math.max(...ys)]);
        (out.fonts = out.fonts || []).push(String(m.text_font_size));
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  return JSON.stringify(out);
})()"""


#: D80 batch 10: the frame, each axis's side, panel box and extents, each
#: tagged title box, and where the page draws each text (its origin,
#: after the canvas's transform: a turned title's baseline), recorded from
#: one repaint.
_ROOM_JS = """(() => {
  const out = {frame: null, axes: [], labels: [], texts: [], fonts: []};
  const P = CanvasRenderingContext2D.prototype, fill = P.fillText;
  P.fillText = function(t, x, y, ...rest) {
    const m = this.getTransform();
    out.texts.push([String(t), m.a * x + m.c * y + m.e,
                    m.b * x + m.d * y + m.f]);
    return fill.call(this, t, x, y, ...rest);
  };
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views && v.repaint) {
      const f = v.frame.bbox;
      out.frame = [f.x0, f.y0, f.x1, f.y1];
      for (const [m, rv] of v.renderer_views) {
        if (/Axis$/.test(m.constructor.__name__) && rv.panel) {
          const b = rv.layout ? rv.layout.bbox : rv.bbox, e = rv.extents;
          out.axes.push([rv.panel.side, [b.x0, b.y0, b.x1, b.y1],
                         e.tick + e.tick_label]);
        }
        if (!(m.tags || []).includes("dash_axis_title_box")) continue;
        rv.compute_geometry();
        const r = rv._rect;
        const a = -(m.angle || 0), ca = Math.cos(a), sa = Math.sin(a);
        const xs = [], ys = [];
        for (const lx of [-r.anchor.x * r.width, (1 - r.anchor.x) * r.width])
          for (const ly of [-r.anchor.y * r.height,
                            (1 - r.anchor.y) * r.height]) {
            xs.push(r.sx + lx * ca - ly * sa);
            ys.push(r.sy + lx * sa + ly * ca);
          }
        out.labels.push([Math.min(...xs), Math.min(...ys), Math.max(...xs),
                         Math.max(...ys)]);
        out.fonts.push(String(m.text_font_size));
      }
      v.invalidate_painters(...Array.from(v.renderer_views.values()));
      v.repaint();
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  P.fillText = fill;
  return JSON.stringify(out);
})()"""


def _chrome():
    import responsive_probe
    return responsive_probe.find_chrome()


@pytest.mark.release
@pytest.mark.skipif(_chrome() is None, reason="headless Chrome is not "
                    "installed (set DASH_CHROME); a skip is not a pass")
class TestBoxInChrome:
    """The side-panel Label as BokehJS lays it out on a saved page (the
    served app needs a server, which the tests do not start)."""

    def _measure(self, tmp_path, go, plots=None, js=None):
        import range_probe
        spec = tda._spec(plots or _SC, go, formats=_FORMATS)
        _tag, sp, dp = tda._write(spec, "auto")
        page = os.path.join(str(tmp_path), "o%d.html" % _tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            html = dr.DashRenderer(sp, dp, page).render()
        if not os.path.exists(page):
            with open(page, "w", encoding="utf-8") as fh:
                fh.write(html)
        with range_probe.RangeProbe(page) as p:
            got = json.loads(p._eval(js or _BOX_JS))
            assert p.js_errors() == []
        return got

    def test_right_box_in_chrome(self, tmp_path):
        got = self._measure(tmp_path, {"ytitle2": '"Price", box'}, _Y2)
        (b,) = got["labels"]
        f = got["frame"]
        # Right of the plot, turned: taller than wide, level with it.
        assert b[0] > f[2]
        assert b[3] - b[1] > b[2] - b[0]
        assert b[1] > f[1] and b[3] < f[3]

    def test_left_margin_in_chrome(self, tmp_path):
        # margin(l+5): the slot starts at the graph's edge and holds the
        # 144-unit margin outside the text (ax13_margin_l5).
        got = self._measure(tmp_path, {"ytitle": '"Y", margin(l+5)'})
        (b,) = got["labels"]
        assert b[2] <= got["frame"][0]
        # Flipped (D80 batch 10): 3 px in, where the plain title's box
        # starts -- BokehJS's 3 px after an axis title lie outside it
        # (TestTitleRoom; Chrome at 1200 px: the plain title's text box
        # 3.3 px from the canvas's edge).
        assert b[0] == pytest.approx(dr._DASH_BOKEH_AXIS_PAD_PX, abs=1)
        got0 = self._measure(tmp_path, {"ytitle": '"Y", margin(l+0)'})
        (b0,) = got0["labels"]
        # Flipped (S3 batch 2): the 144-unit margin is drawn at the page's
        # width scale, as the title's text is (D66: the graph is one
        # picture; BUGS.md "scale() leaves a title box's padding
        # unscaled"): 144 units times the factor the font was drawn at,
        # where the margin had stayed at its 4-inch size (19.2 px) while
        # the text grew.
        (m,) = _boxes(_figs("saved", {"ytitle": '"Y", margin(l+5)'})[0])
        k = float(got["fonts"][0].rstrip("pt")) / \
            dr.OptionTranslator.css_to_pt(m.text_font_size)
        assert k > 1.2, got
        assert (b[2] - b[0]) - (b0[2] - b0[0]) == pytest.approx(
            144 * _PX * k, abs=1)

    def test_the_plot_moves_by_the_margin_in_chrome(self, tmp_path):
        # S3 batch 5: twoway moves the plot region 144 units for
        # margin(l+5) and margin(r+5) and not for margin(t+5)
        # (ax13_margin_l5, _r5, _t5); the frame stayed at margin(l+0)'s
        # left edge for all three (82 px at this width) and moved 43 px for
        # margin(t+5).
        got0 = self._measure(tmp_path, {"ytitle": '"Y", margin(l+0)'})
        k = float(got0["fonts"][0].rstrip("pt")) / dr.OptionTranslator \
            .css_to_pt(_boxes(_figs("saved", {"ytitle": '"Y", margin(l+0)'})
                              [0])[0].text_font_size)
        for sub, key in (("l+5", "ax13_margin_l5"), ("r+5", "ax13_margin_r5"),
                         ("t+5", "ax13_margin_t5")):
            got = self._measure(tmp_path, {"ytitle": f'"Y", margin({sub})'})
            want = _plot_move(key, "ax13_plain", "left") * k
            assert got["frame"][0] - got0["frame"][0] == pytest.approx(
                want, abs=1.5), (sub, got, got0)
            (b,) = got["labels"]
            assert b[2] <= got["frame"][0] + 0.5, (sub, got)

    def _title(self, got, s):
        """The page's (x, y) origin of title text *s*."""
        (t,) = [t for t in got["texts"] if t[0] == s]
        return t[1:]

    @pytest.mark.parametrize("go,go0,s", [
        ({"ytitle": '"Y", box'}, {"ytitle": '"Y"'}, "Y"),
        ({"ytitle": '"Y", margin(l+0)'}, {"ytitle": '"Y"'}, "Y"),
        ({"xtitle": '"X", box'}, {"xtitle": '"X"'}, "X"),
        ({"ytitle": '"Y", orientation(horizontal) box'},
         {"ytitle": '"Y", orientation(horizontal)'}, "Y"),
    ])
    def test_a_label_title_sits_where_the_plain_title_sits(self, tmp_path,
                                                           go, go0, s):
        # D80 batch 10: twoway draws a boxed title where it draws the plain
        # one, the plot region unmoved (ax13_box, ax13_xbox: ax13_plain's
        # title place and plot region).  The Label sat 2.7 px nearer the
        # plot and the plot moved 6 px (82 against 88 px at 1200 px).
        got = self._measure(tmp_path, go, js=_ROOM_JS)
        got0 = self._measure(tmp_path, go0, js=_ROOM_JS)
        assert got["frame"] == pytest.approx(got0["frame"], abs=1), \
            (got, got0)
        assert self._title(got, s) == pytest.approx(self._title(got0, s),
                                                    abs=1)

    def test_the_right_title_keeps_twoways_gap(self, tmp_path):
        # D80 batch 10: twoway puts the right-hand title 1 pt from its
        # labels, as the left (ax13_box_ax2, ax13_box); the boxed right
        # title had no gap.
        got = self._measure(tmp_path, {"ytitle2": '"P", box'}, _Y2,
                            js=_ROOM_JS)
        left = self._measure(tmp_path, {"ytitle": '"Y", box'},
                             js=_ROOM_JS)
        (b,), (bl,) = got["labels"], left["labels"]
        (r,) = [a for a in got["axes"] if a[0] == "right"]
        (lft,) = [a for a in left["axes"] if a[0] == "left"]
        gap = b[0] - (got["frame"][2] + r[2])
        assert gap == pytest.approx(left["frame"][0] - lft[2] - bl[2],
                                    abs=1)
        assert gap > 1.5

    @pytest.mark.parametrize("key,base,go,bgo,plots", [
        x for x in _BOX_MARGIN if x[0] in (
            "ax13_box_margin_l5", "ax13_box_margin_r5",
            "ax13_box_margin_t5", "ax13_xbox_margin_t5",
            "ax13_y2box_margin_l5")])
    def test_a_boxed_margin_moves_the_plot_as_twoways(self, tmp_path, key,
                                                      base, go, bgo, plots):
        # D80 batch 10: twoway moves the plot region by a boxed title's
        # margin() across its axis, 144 units, and not by one along it;
        # the frame stayed where it was for box margin(l+5) and the box
        # drew 43 px over the axis's labels, and box margin(t+5) moved it
        # 43 px.
        got = self._measure(tmp_path, go, plots, js=_ROOM_JS)
        got0 = self._measure(tmp_path, bgo, plots, js=_ROOM_JS)
        side = "right" if plots else ("below" if "xbox" in key else "left")
        k = float(got0["fonts"][0].rstrip("pt")) / \
            dr.OptionTranslator.css_to_pt(
                _boxes(_figs("saved", bgo, plots)[0])[0].text_font_size)
        at = {"left": 0, "right": 2, "below": 3}[side]
        move = abs(got["frame"][at] - got0["frame"][at])
        assert move == pytest.approx(_plot_move(key, base, side) * k,
                                     abs=1.5), (got, got0)
        # Clear of the axis's labels.
        (b,) = got["labels"]
        (ax,) = [a for a in got["axes"] if a[0] == side]
        if side == "left":
            assert b[2] <= got["frame"][0] - ax[2] + 0.5
        elif side == "right":
            assert b[0] >= got["frame"][2] + ax[2] - 0.5
        else:
            assert b[1] >= got["frame"][3] + ax[2] - 0.5


def _fixed_page(tmp_path, go, plots, served):
    """A page on disk for *go*: the saved page, or the served app's
    document written out (dash serve's page runs the same JS)."""
    spec = tda._spec(plots or _SC, go, formats=_FORMATS)
    if served:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        html = file_html(list(tda._served(spec).roots), INLINE, "served")
        page = os.path.join(str(tmp_path), "s%d.html" % next(tb._SEQ))
    else:
        _tag, sp, dp = tda._write(spec, "auto")
        page = os.path.join(str(tmp_path), "o%d.html" % _tag)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            html = dr.DashRenderer(sp, dp, page).render()
        if os.path.exists(page):
            return page
    with open(page, "w", encoding="utf-8") as fh:
        fh.write(html)
    return page


def _fixed_in_chrome(page, width=1200):
    """_ROOM_JS's reading of *page* at *width* px, once two readings
    agree (the box fit lays the page out again after the fonts load)."""
    import time
    import range_probe
    with range_probe.RangeProbe(page) as p:
        if width != 1200:
            p._send("Emulation.setDeviceMetricsOverride", {
                "width": width, "height": 900, "deviceScaleFactor": 1,
                "mobile": False})
            p._eval("window.dashOldPage = true")
            p._send("Page.reload")
            p._wait_for("!window.dashOldPage && " + range_probe._READY_JS)
        last = None
        for _ in range(25):
            cur = p._eval(_ROOM_JS)
            if cur == last:
                break
            last = cur
            time.sleep(0.2)
        assert p.js_errors() == []
    return json.loads(cur)


@pytest.mark.release
@pytest.mark.skipif(_chrome() is None, reason="headless Chrome is not "
                    "installed (set DASH_CHROME); a skip is not a pass")
class TestFixedBoxInChrome:
    """S3 batch 15: BokehJS sizes a turned Label's slot from its padding
    as given -- the sides along the text widen it -- so a y title's
    width(20), along its axis, widened its slot and moved the plot 154 px
    at 1200 px, and height(10), across it, drew the box over the axis's
    labels and moved nothing.  twoway moves the plot region by height()'s
    box less the plain title (axis_title_truth.json, TestFixedBoxFixture).
    The plain title's line is 1.2 times its size, twoway's box its size,
    so dash's move is 0.2 of the title's size short (D89: 6 px at
    1200 px, 0.5% of the graph)."""

    _seen = {}

    def _got(self, tmp_path, go, plots, width=1200, served=False):
        key = json.dumps([go, plots is not None, width, served],
                         sort_keys=True)
        if key not in self._seen:
            self._seen[key] = _fixed_in_chrome(
                _fixed_page(tmp_path, go, plots, served), width)
        return self._seen[key]

    def _check(self, tmp_path, key, base, go, bgo, plots, side, width=1200,
               served=False):
        got = self._got(tmp_path, go, plots, width, served)
        got0 = self._got(tmp_path, bgo, plots, width, served)
        (b,) = got["labels"]
        pt = float(got["fonts"][0].rstrip("pt"))
        k = pt / dr.OptionTranslator.css_to_pt(
            _boxes(_figs("saved", go, plots)[0])[0].text_font_size)
        at = {"left": 0, "right": 2, "below": 3}[side]
        move = abs(got["frame"][at] - got0["frame"][at])
        tall = "height(10)" in str(go)
        short = 0.2 * pt * dr.OptionTranslator.PX_PER_PT if tall else 0.0
        assert move == pytest.approx(
            _plot_move(key, base, side) * k - short, abs=1.5), (got, got0)
        across = b[2] - b[0] if side in ("left", "right") else b[3] - b[1]
        if tall:
            # The box across its axis is height()'s, 288 units.
            assert across == pytest.approx(288 * _PX * k, abs=1.5), got
        # Clear of the axis's labels.
        (ax,) = [a for a in got["axes"] if a[0] == side]
        if side == "left":
            assert b[2] <= got["frame"][0] - ax[2] + 0.5, got
        elif side == "right":
            assert b[0] >= got["frame"][2] + ax[2] - 0.5, got
        else:
            assert b[1] >= got["frame"][3] + ax[2] - 0.5, got
        return got, got0, k

    @pytest.mark.parametrize("key,base,go,bgo,plots,side", [
        r for r in _FIXED if r[0] in (
            "ax13_w20", "ax13_h10", "ax13_box_w20", "ax13_box_wh",
            "ax13_xw20", "ax13_xbox_h10", "ax13_xbox_wh",
            "ax13_y2_w20", "ax13_y2box_h10", "ax13_y2box_wh")])
    def test_the_plot_moves_as_twoways(self, tmp_path, key, base, go, bgo,
                                       plots, side):
        self._check(tmp_path, key, base, go, bgo, plots, side)

    @pytest.mark.parametrize("key,base,go,bgo,plots,side", [
        r for r in _FIXED if r[0] in ("ax13_box_wh", "ax13_y2box_wh")])
    def test_at_another_width_and_served(self, tmp_path, key, base, go,
                                         bgo, plots, side):
        self._check(tmp_path, key, base, go, bgo, plots, side, width=800)
        self._check(tmp_path, key, base, go, bgo, plots, side,
                    served=True)

    def _title(self, got, s):
        (t,) = [t for t in got["texts"] if t[0] == s]
        return t[1:]

    @pytest.mark.parametrize("key,base,go,bgo,plots,side,s", [
        r + (t,) for r in _FIXED for t in "YXP"
        if r[0] in ("ax13_box_h10", "ax13_xbox_h10", "ax13_y2box_h10",
                    "ax13_box_wh", "ax13_xbox_wh", "ax13_y2box_wh")
        and t == r[3][next(iter(r[3]))][1]])
    def test_the_text_keeps_twoways_side_of_its_box(self, tmp_path, key,
                                                    base, go, bgo, plots,
                                                    side, s):
        # twoway keeps a turned title's text at its box's turned top -- the
        # left, where the plain title sits, and on the right toward the
        # plot, as far from it as the box without height() -- and a level
        # title's at its bottom, and centres it along a width() box, where
        # the plain title's centre is (TestFixedBoxFixture,
        # test_the_text_is_centred_along).
        got, got0, _k = self._check(tmp_path, key, base, go, bgo, plots,
                                    side)
        x, y = self._title(got, s)
        if side == "right":
            # The right-hand plain title is BokehJS's own axis title, its
            # text origin drawn on another baseline: the boxed title
            # without height() is twoway's same place (ax13_y2pbox).
            got1 = self._got(tmp_path, {"ytitle2": '"P", box'}, plots)
            x1, y1 = self._title(got1, s)
            assert (x - got["frame"][2], y) == pytest.approx(
                (x1 - got1["frame"][2], y1), abs=1.5), (got, got1)
        else:
            assert (x, y) == pytest.approx(self._title(got0, s),
                                           abs=1.5), (got, got0)

    @pytest.mark.parametrize("go,go0,s", [
        ({"ytitle": '"Y", box height(10) alignment(bottom)'},
         {"ytitle": '"Y", box height(10)'}, "Y"),
        ({"ytitle": '"Y", box height(10) alignment(baseline)'},
         {"ytitle": '"Y", box height(10)'}, "Y"),
        ({"xtitle": '"X", box height(10) alignment(top)'},
         {"xtitle": '"X", box'}, "X"),
        ({"ytitle": '"Y", box alignment(middle)'}, {"ytitle": '"Y", box'},
         "Y"),
    ])
    def test_alignment_places_the_text_as_twoways(self, tmp_path, go, go0,
                                                  s):
        # S3 batch 15 (TestAlignmentOnALabel): a y title's text keeps its
        # box's turned top for alignment(bottom) and (baseline), as with
        # none; an x title's alignment(top) puts it at the box's top, as
        # far from it as in a box with no height().  twoway's middle and
        # baseline also move the text 0.15 and 0.30 of its size down (at
        # most 9 px at 1200 px, 1% of the graph: D89), which dash leaves.
        got = self._got(tmp_path, go, None)
        got0 = self._got(tmp_path, go0, None)
        (b,), (b0,) = got["labels"], got0["labels"]
        x, y = self._title(got, s)
        x0, y0 = self._title(got0, s)
        if s == "X":
            assert y - b[1] == pytest.approx(y0 - b0[1], abs=1.5), (got,
                                                                    got0)
        else:
            assert (x, y) == pytest.approx((x0, y0), abs=1.5), (got, got0)


def _right_y_axes(f):
    return [a for a in f.right if type(a).__name__.endswith("Axis")
            and a.axis_label]


_RIGHT = [("pic12_y2", {}, _Y2, "", "Price"),
          ("pic12_econ", {}, None, "economist", "Mileage (mpg)"),
          ("pic12_alt", {"yscale": "alt"}, None, "", "Mileage (mpg)"),
          ("pic12_y3", {}, [P("scatter", "mpg", "weight"),
                            P("scatter", "price", "weight", yaxis=3)],
           "", "Price")]


class TestRightTitles:
    """PIC-12: twoway writes every right-hand y title rotate(-90), reading
    upward (pic12_*); BokehJS turns a "parallel" title on the right to
    read downward."""

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("key,go,plots,scheme,title", _RIGHT,
                             ids=[r[0] for r in _RIGHT])
    def test_upward(self, mode, key, go, plots, scheme, title):
        r = next(t for t in _T[key]["texts"] if t["text"] == title
                 and t["x"] > _T[key]["plotregion"]["right"])
        assert r["rotate"] == -90.0
        f, _w = _figs(mode, go, plots, scheme=scheme)
        axs = _right_y_axes(f)
        assert axs
        for a in axs:
            assert a.axis_label_orientation == pytest.approx(
                _fixture_angle(key, title)), key

    @pytest.mark.parametrize("mode", _MODES)
    def test_left_is_unchanged(self, mode):
        f, _w = _figs(mode, {}, _Y2)
        for side in ("left", "below", "above"):
            for a in getattr(f, side):
                if type(a).__name__.endswith("Axis"):
                    assert a.axis_label_orientation == "parallel", side

    @pytest.mark.parametrize("mode", _MODES)
    def test_explicit_orientation_wins(self, mode):
        assert _text("pic12_y2orient", "P")["rotate"] is None
        f, w = _figs(mode, {"ytitle2": '"P", orientation(horizontal)'}, _Y2)
        assert not _notes(w), w
        (a,) = _right_y_axes(f)
        assert a.axis_label_orientation == 0.0


class TestTwoLines:
    """MS-13: the merged form the Mata merge writes for ytitle(A)
    ytitle(B, suffix) -- two quoted strings -- draws two lines, as twoway
    draws them (ms13_ytitle_suf); the merge itself is pinned by
    test_wp44_truth.cscript Q4401-5."""

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_merged_form_draws_two_lines(self, mode):
        assert _text("ms13_ytitle_suf", "A")["x"] != \
            _text("ms13_ytitle_suf", "B")["x"]
        f, w = _figs(mode, {"ytitle": '`"A"\' `"B"\''})
        assert not _notes(w), w
        assert tda._axis(f, "y").axis_label == "A\nB"


def _ms11(key):
    """twoway's x title for a probe: the text just below the plot
    region, not a tick label's or the legend's."""
    row = _T[key]
    pr = row["plotregion"]
    xt = [t["text"] for t in row["texts"] if t["rotate"] is None
          and t["anchor"] == "middle" and t["y"] > pr["bottom"]
          and t["y"] < pr["bottom"] + 300
          and (any(c.isalpha() for c in t["text"]) or t["text"] == "...")]
    return xt[0] if xt else ""


_LAB = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)",
        "price": "Price", "length": "Length (in.)",
        "turn": "Turn circle (ft.)"}
_REGION = [
    ("ms11_e12", [P("scatter", "mpg", "weight"),
                  P("scatter", "price", "length", yaxis=2)]),
    ("ms11_c04", [P("scatter", "mpg", "weight"),
                  P("scatter", "mpg", "length", yaxis=2),
                  P("scatter", "price", "weight", yaxis=2)]),
    ("ms11_same", [P("scatter", "mpg", "weight"),
                   P("scatter", "price", "weight", yaxis=2)]),
    ("ms11_empty1", [P("scatter", "mpg", "weight"),
                     P("scatter", "mpg", "length"),
                     P("scatter", "price", "weight", yaxis=2)]),
    ("ms11_three", [P("scatter", "mpg", "weight"),
                    P("scatter", "price", "length", yaxis=2),
                    P("scatter", "turn", "weight", yaxis=3)]),
]


class TestTheRegionRule:
    """MS-11: twoway titles an axis per plot region (a layer joins the
    first region whose x and y axes both meet its own) and, walking the
    regions from the last, appends "..." where a region's title differs
    (twowaygraph_g.class create_axes; ms11_*)."""

    @pytest.mark.parametrize("key,plots", _REGION,
                             ids=[r[0] for r in _REGION])
    def test_each_probe(self, key, plots):
        want = _ms11(key)
        x, _y = dr._dash_axis_default_titles(plots, _LAB)
        assert x == want, (key, x, want)

    @pytest.mark.parametrize("mode", _MODES)
    def test_drawn(self, mode):
        want = _ms11("ms11_e12")
        assert want == "Weight (lbs.)..."
        f, _w = _figs(mode, {}, _REGION[0][1])
        assert tda._axis(f, "x").axis_label == want
