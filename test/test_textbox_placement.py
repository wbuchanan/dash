"""
test_textbox_placement.py -- the textbox sub-options of title(),
subtitle(), note() and caption() (WP-31 D3, section 30).

The defect: ``_dash_textbox`` honoured size(), color(), prefix and suffix
and named every other textbox sub-option, so ``title("T", position(6))``
drew T above the plot and printed "title() sub-option(s) not implemented
and ignored: position(6)"; ``_dash_textbox_place`` was called with the
scheme's clocks only.

twoway's rule (_fr_title_parse_and_log.ado, _fr_tbstyle_parse_and_log.ado;
measured in test/fixtures/textbox_truth.json by
scripts/extract_textbox_truth.do, s2color):

* position(k) puts the box at clock k: 11, 12 and 1 above the plot region,
  5, 6 and 7 below it, 2-4 to its right and 8-10 to its left (horizontal
  text); dash draws a box twoway puts beside the plot on the nearer
  horizontal side (a Bokeh Title in a left or right panel is turned on its
  side), the documented difference;
* ring(0) or position(0) draws the box inside the plot region at the
  clock's compass point; span at position(0) prints "(option span ignored
  for position(0))";
* rings order the boxes on one side: title 7, subtitle 6, caption 5,
  note 4 (`gridringstyle <box>_ring'), legend 3, the edge titles 1-2;
* box draws the frame (bcolor() fill and line, fcolor() fill, lcolor(),
  lwidth()), margin() pads it, linegap() spaces the lines (the line step
  is the font size plus the gap), justification() aligns the text inside
  its box (the box itself stays at the clock), tstyle() is the base style
  and size()/color() still win; an unknown tstyle() draws the default
  attributes with "named style nosuch not found in class textboxstyle,
  default attributes used".

orientation(), width() and height() are what a Bokeh Title cannot draw and
stay named.
"""
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

from bokeh.models import Label, Legend, Node, Title  # noqa: E402

import dash_render as dr  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
import mode_parity_helpers as tp_h  # noqa: E402

MODES = ("saved", "served")
_FIXTURE = os.path.join(_HERE, "fixtures", "textbox_truth.json")

with open(_FIXTURE, encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)

_INSIDE = {
    12: ("center", "top", "top_center"), 1: ("right", "top", "top_right"),
    2: ("right", "top", "top_right"), 3: ("right", "center", "center_right"),
    4: ("right", "bottom", "bottom_right"),
    5: ("right", "bottom", "bottom_right"),
    6: ("center", "bottom", "bottom_center"),
    7: ("left", "bottom", "bottom_left"), 8: ("left", "bottom", "bottom_left"),
    9: ("left", "center", "center_left"), 10: ("left", "top", "top_left"),
    11: ("left", "top", "top_left"), 0: ("center", "center", "center"),
}


from textbox_placement_helpers import (  # noqa: E402,F401
    _fig, _figs)


from textbox_placement_helpers import _box  # noqa: E402,F401
import functools  # noqa: E402,F401
from textbox_placement_helpers import _svg_in  # noqa: E402,F401


def _one(fig, key):
    b = _box(fig, key)
    assert len(b) == 1, b
    return b[0]


def _ring_tag(m):
    return [t for t in m.tags if str(t).startswith("ring=")]


def _named(caught, word):
    return [w for w in caught if "not implemented and ignored" in w
            and word in w]


_svg = functools.partial(_svg_in, TRUTH)


# ============================================================
# The fixture
# ============================================================
class TestTheFixture:

    def test_meta_is_stamped(self):
        m = TRUTH["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "members"):
            assert m.get(k), k
        assert m["source"] == "scripts/extract_textbox_truth.do"

    def test_every_case_was_measured(self):
        keys = ["pos_%d" % k for k in range(13)] + \
            ["ring0_%d" % k for k in (1, 3, 6, 9, 12)] + \
            ["span_pos0", "box", "tstyle_heading", "tstyle_bad",
             "linegap_0", "linegap_3", "order", "user_ring", "just_left"]
        for k in keys:
            assert TRUTH[k]["rc"] == 0, k
        assert TRUTH["span_pos0"]["note"] == \
            "(option span ignored for position(0))"
        assert TRUTH["tstyle_bad"]["note"] == (
            "(note: named style nosuch not found in class textboxstyle, "
            "default attributes used)")

    def test_twoways_clock_as_measured(self):
        """11, 12, 1 above the plot region; 5, 6, 7 below; 2-4 right of
        it and 8-10 left of it; 0 inside, at its centre."""
        for k in range(13):
            t, p = _svg("pos_%d" % k, "T"), TRUTH["pos_%d" % k]["plot"]
            top, bot = p["y"], p["y"] + p["h"]
            left, right = p["x"], p["x"] + p["w"]
            if k in (11, 12, 1):
                assert t["y"] < top, k
            elif k in (5, 6, 7):
                assert t["y"] > bot, k
            elif k in (2, 3, 4):
                assert t["x"] > right, k
            elif k in (8, 9, 10):
                assert t["x"] < left, k
            else:
                assert left < t["x"] < right and top < t["y"] < bot

    def test_ring0_is_inside(self):
        for k in (1, 3, 6, 9, 12):
            t, p = _svg("ring0_%d" % k, "N"), TRUTH["ring0_%d" % k]["plot"]
            assert p["x"] < t["x"] < p["x"] + p["w"], k
            assert p["y"] < t["y"] < p["y"] + p["h"], k

    def test_rings_as_measured(self):
        y = {t["text"]: t["y"] for t in TRUTH["order"]["texts"]}
        assert y["T"] < y["S"] < y["Trunk space (cu. ft.)"] < y["T2"] \
            < y["T1"]
        u = {t["text"]: t["y"] for t in TRUTH["user_ring"]["texts"]}
        # subtitle ring(2) shares t2title's ring, inside the note's 4.
        assert u["T"] < u["N"] < u["S"] < u["T1"]


# ============================================================
# position(): the clock
# ============================================================
class TestPlacement:

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("k", list(range(1, 13)))
    def test_clock_table(self, mode, k):
        f, caught = _fig(mode, {"title": '"T", position(%d)' % k})
        side, _i, m = _one(f, "title")
        want = dr._dash_textbox_place(k, "center")
        # Flipped: twoway draws a box at 2-4 o'clock right of the plot and
        # at 8-10 left of it, level (WP-43 LT-18, title_box_truth.json
        # t_pos<k>): a Label in that side panel, by the frame's top,
        # centre or bottom.
        if k in dr._DASH_TEXTBOX_SIDE_CLOCK:
            pside, sym = dr._DASH_TEXTBOX_SIDE_CLOCK[k]
            assert type(m).__name__ == "Label" and m.text == "T"
            assert (side, m.y.symbol) == (pside, sym)
            assert _ring_tag(m) == ["ring=7"] and f.title is None
            assert not _named(caught, "position")
            return
        assert isinstance(m, Title) and m.text == "T"
        assert (side, m.align) == want
        assert _ring_tag(m) == ["ring=7"]
        assert f.title is None
        assert not _named(caught, "position")

    @pytest.mark.parametrize("mode", MODES)
    def test_note_below_moves_above(self, mode):
        f, _c = _fig(mode, {"note": '"N", position(12)'})
        side, _i, m = _one(f, "note")
        assert side == "above" and m.align == "center"

    def test_a_bad_clock_is_the_default(self):
        f, _c = _fig("saved", {"note": '"N", position(13)'})
        side, _i, m = _one(f, "note")
        assert side == "below" and m.align == "left"


# ============================================================
# ring(0) and position(0): inside the plot region
# ============================================================
class TestInside:

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("k", [1, 3, 6, 9, 12])
    def test_ring0_anchor(self, mode, k):
        f, _c = _fig(mode, {"note": '"N", ring(0) position(%d)' % k})
        side, i, m = _one(f, "note")
        sx, sy, a = _INSIDE[k]
        assert (side, i) == ("center", 0)
        assert isinstance(m, Label) and m.text == "N"
        assert isinstance(m.x, Node) and isinstance(m.y, Node)
        assert (m.x.target, m.x.symbol) == ("frame", sx)
        assert (m.y.target, m.y.symbol) == ("frame", sy)
        assert m.anchor == a

    @pytest.mark.parametrize("mode", MODES)
    def test_position0_is_centre(self, mode):
        f, _c = _fig(mode, {"title": '"T", position(0)'})
        side, _i, m = _one(f, "title")
        assert side == "center" and isinstance(m, Label)
        assert (m.x.symbol, m.y.symbol, m.anchor) == \
            ("center", "center", "center")
        assert f.title is None

    @pytest.mark.parametrize("mode", MODES)
    def test_span_at_zero_notes(self, mode):
        _f, caught = _fig(mode, {"title": '"T", position(0) span'})
        hits = [w for w in caught
                if "option span ignored for position(0)" in w]
        assert len(hits) == 1, caught
        assert not _named(caught, "span")


# ============================================================
# ring(): the order of the boxes on one side
# ============================================================
class TestRingOrder:

    @pytest.mark.parametrize("mode", MODES)
    def test_rings_on_one_side(self, mode):
        plots = [tp_h._sc(), plot_for("scatter", yvar="price",
                                       xvar="weight")]
        f, _c = _fig(mode, {"title": '"T", ring(7)', "subtitle": '"S"',
                            "t1title": '"T1"', "t2title": '"T2"',
                            "legend": "position(12)"}, plots)
        above = list(f.above)

        def at(pred):
            hit = [i for i, m in enumerate(above) if pred(m)]
            assert len(hit) == 1, (above, hit)
            return hit[0]

        t1 = at(lambda m: "t1title" in (m.tags or []))
        t2 = at(lambda m: "t2title" in (m.tags or []))
        leg = at(lambda m: isinstance(m, Legend))
        s = at(lambda m: "subtitle" in (m.tags or []))
        t = at(lambda m: "title" in (m.tags or []))
        assert t1 < t2 < leg < s < t, above

    @pytest.mark.parametrize("mode", MODES)
    def test_user_ring_moves_inside(self, mode):
        f, _c = _fig(mode, {"title": '"T", ring(7)',
                            "subtitle": '"S", ring(2)',
                            "note": '"N", position(12)',
                            "t1title": '"T1"', "t2title": '"T2"'})
        order = [k for m in f.above for k in ("t1title", "t2title",
                                              "subtitle", "note", "title")
                 if k in (m.tags or [])]
        assert order == ["t1title", "t2title", "subtitle", "note", "title"]

    def test_the_scheme_rings(self):
        s = dr.SchemeParser.resolve_or_fallback("s2color", "x")
        assert s.text_ring == {"title": 7, "subtitle": 6, "caption": 5,
                               "note": 4}


# ============================================================
# box, colours, width, margin
# ============================================================
class TestBox:

    @pytest.mark.parametrize("mode", MODES)
    def test_box_props(self, mode):
        f, caught = _fig(mode, {"caption": '"C", box bcolor(gs14) lcolor(red)'
                                           ' lwidth(thick) margin(medium)'})
        _s, _i, m = _one(f, "caption")
        rects = TRUTH["box"]["rects"]
        fill = [r for r in rects if r["style"].startswith("fill:#E0E0E0")]
        line = [r for r in rects if "stroke:#FF0000" in r["style"]]
        assert fill and line
        assert m.background_fill_color.lower() == "#e0e0e0"
        assert m.border_line_color.lower() == "#ff0000"
        assert m.border_line_width == pytest.approx(
            dr.OptionTranslator.translate_lwidth("thick", None, 4.0))
        sides = dr.SchemeParser.resolve_or_fallback(
            "s2color", "x").margin_sides("medium")
        T = dr.OptionTranslator
        px = [int(round(float(v) * T.PT_PER_RS * T.PX_PER_PT))
              for v in sides]
        assert m.padding == {"left": px[0], "right": px[1],
                             "bottom": px[2], "top": px[3]}
        assert not _named(caught, "box")

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("key", ["title", "subtitle", "note",
                                     "caption"])
    def test_an_unspanned_box_is_its_text_and_margin(self, mode, key):
        """D39 D-30.c: a box drawn without span is sized to its text plus
        the text box style's margin, as twoway draws it.  Measured 18oct2026
        (StataNow 19.5, s2color, SVG at 720 px an inch, 28.8 px a unit):
        title("Hello world", box justification(left)), subtitle("Sub", box
        justification(left)), note("A note here", box) and caption("Cap",
        box) each start their text 17.2-17.3 px, 0.6 units, inside the box
        (s2color's ``margin heading/subheading/body/small_body vsmall``,
        ``gsize vsmallmargin relative0p6``); span moves the box (centred on
        the graph, not the plot region) and leaves its width; margin(medium)
        pads 3.5 units.  A Bokeh Title draws its box round the text and its
        padding, so the padding is the margin."""
        f, _c = _fig(mode, {key: '"T", box'})
        m = f.title if key == "title" else _one(f, key)[2]
        T = dr.OptionTranslator
        px = int(round(0.6 * T.PT_PER_RS * T.PX_PER_PT))
        assert px == 2
        assert m.padding == {"left": px, "right": px, "bottom": px,
                             "top": px}

    @pytest.mark.parametrize("mode", MODES)
    def test_no_box_keeps_no_padding(self, mode):
        """Without box nothing is framed and the text keeps its place."""
        f, _c = _fig(mode, {"note": '"N"'})
        _s, _i, m = _one(f, "note")
        assert m.padding in (0, None, {"left": 0, "right": 0, "bottom": 0,
                                       "top": 0})

    @pytest.mark.parametrize("mode", MODES)
    def test_nobox(self, mode):
        f, _c = _fig(mode, {"note": '"N", nobox', "title": '"T"'},
                     scheme="economist")
        found = [m for side in ("center", "above", "below")
                 for m in getattr(f, side)
                 if "note" in (getattr(m, "tags", None) or [])]
        assert len(found) == 1
        assert found[0].background_fill_color is None
        assert found[0].border_line_color is None

    def test_box_colours_need_box(self):
        """twoway draws bcolor()/lcolor() only with box: without it the
        colours are read and nothing is framed."""
        f, caught = _fig("saved", {"caption": '"C", lcolor(red)'})
        _s, _i, m = _one(f, "caption")
        assert m.border_line_color is None
        assert not _named(caught, "lcolor")


# ============================================================
# justification(), alignment(), linegap()
# ============================================================
class TestTextProps:

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("sub", ["justification", "alignment_title",
                                     "alignment_label", "linegap"])
    def test_each(self, mode, sub):
        if sub == "justification":
            f, _c = _fig(mode, {"title": '"T", justification(left)'})
            m = f.title
            if m is None:
                m = _one(f, "title")[2]
            assert m.text_align == "left"
            # The box stays at the clock: twoway's text moved 46 of 3960
            # units (just_left), the box did not.
            assert m.align == "center"
            # With none typed each line stands where the box does: twoway
            # centres the lines of a title, sets them left at 11 o'clock
            # and right at 5 (pairs t2-*, BUGS.md 11dec2026).
            for key, opt, want in (
                    ("title", '"long first line" "b"', "center"),
                    ("subtitle", '"long first line" "b"', "center"),
                    ("title", '"long first line" "b", position(11)',
                     "left"),
                    ("note", '"long first line" "b", position(5)', "right"),
                    ("caption", '"long first line" "b", position(6)',
                     "center")):
                f, _c = _fig(mode, {key: opt})
                m = f.title if key == "title" and f.title is not None \
                    else _one(f, key)[2]
                assert (m.align, m.text_align) == (want, want), (key, opt)
                # ...and its lines step as twoway's do.
                assert m.text_line_height == dr._DASH_TITLE_LINE_STEP, (
                    key, opt)
        elif sub == "alignment_title":
            f, _c = _fig(mode, {"note": '"N", alignment(top)'})
            assert _one(f, "note")[2].vertical_align == "top"
        elif sub == "alignment_label":
            f, _c = _fig(mode, {"note": '"N", ring(0) position(3) '
                                        'alignment(top)'})
            m = _one(f, "note")[2]
            assert isinstance(m, Label) and m.anchor.startswith("top_")
        else:
            f, _c = _fig(mode, {"note": '"N1" "N2", linegap(3)'})
            m = _one(f, "note")[2]
            a, b = _svg("linegap_3", "N1"), _svg("linegap_3", "N2")
            measured = (b["y"] - a["y"]) / a["size"]
            assert m.text_line_height == pytest.approx(measured, abs=0.05)


# ============================================================
# tstyle()
# ============================================================
class TestTstyle:

    @pytest.mark.parametrize("mode", MODES)
    def test_base_style(self, mode):
        f, _c = _fig(mode, {"note": '"N", tstyle(heading)'})
        m = _one(f, "note")[2]
        s = dr.SchemeParser.resolve_or_fallback("s2color", "x")
        size, colour = s.textbox_style("heading")
        assert m.text_font_size == size and m.text_color == colour
        # twoway: heading's 139.96 SVG units, 14pt.
        assert _svg("tstyle_heading", "N")["size"] == pytest.approx(139.96)

    @pytest.mark.parametrize("mode", MODES)
    def test_size_wins(self, mode):
        f, _c = _fig(mode, {"note": '"N", tstyle(heading) size(small)'})
        assert _one(f, "note")[2].text_font_size == "8pt"

    @pytest.mark.parametrize("mode", MODES)
    def test_unknown_named_once(self, mode):
        f, caught = _fig(mode, {"note": '"N", tstyle(nosuch)'})
        m = _one(f, "note")[2]
        s = dr.SchemeParser.resolve_or_fallback("s2color", "x")
        assert m.text_font_size == s.textbox_style("body")[0]
        hits = [w for w in caught if "named style nosuch not found in class "
                "textboxstyle, default attributes used" in w]
        assert len(hits) == 1, caught


# ============================================================
# orientation(), width(), height(): still named, the box drawn
# ============================================================
class TestStillNamed:

    # Flipped: twoway draws them (WP-43 LT-18): the note is a Label in
    # the panel below, turned or fixed, and nothing is named.
    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("sub", ["orientation(vertical)", "width(20)",
                                     "height(5)"])
    def test_named_once(self, mode, sub):
        f, caught = _fig(mode, {"note": '"N", %s' % sub})
        assert [m for m in f.below if type(m).__name__ == "Label"
                and m.text == "N"]
        assert len(_named(caught, sub)) == 0, caught


# ============================================================
# Nothing printed for a drawn sub-option
# ============================================================
class TestSilentWhenHonoured:

    @pytest.mark.parametrize("sub", [
        "position(6)", "ring(5)", "span", "nospan", "justification(left)",
        "alignment(top)", "margin(small)", "linegap(2)", "box", "nobox",
        "bcolor(red)", "bfcolor(red)", "fcolor(red)", "lcolor(red)",
        "lwidth(thin)", "lpattern(dash)", "bmargin(small)",
        "nobexpand", "tstyle(body)", "placement(ne)"])
    # Flipped (WP-43 LT-7, D72): bexpand is named, not taken in silence
    # (test_legend_box.py::TestBexpandNamed).
    def test_no_note(self, sub):
        _f, caught = _fig("saved", {"caption": '"C", %s' % sub})
        assert not [w for w in caught if "caption()" in w], caught


# ============================================================
# Guards
# ============================================================
class TestEconomistBandUnchanged:

    @pytest.mark.parametrize("mode", MODES)
    # Flipped (WP-45 PIC-4): a Label on Title Nodes is never painted by
    # BokehJS (fig.center is clipped to the frame); the band's Label is a
    # row of the above panel on the canvas's top and the frame's edge.
    def test_band(self, mode):
        f, _c = _fig(mode, {"title": '"T"', "note": '"N"'},
                     scheme="economist")
        labs = [m for m in f.above if isinstance(m, Label)
                and m.text == "N"]
        assert len(labs) == 1
        assert labs[0].x.target == "frame" and labs[0].y.target == "canvas"
        assert labs[0].y.symbol == "top"


class TestOnAByGraph:

    @pytest.mark.parametrize("mode", MODES)
    def test_once(self, mode):
        figs, _c = _figs(mode, {"by": "foreign",
                                "note": '"N", ring(0) position(1)'})
        assert len(figs) == 2
        for f in figs:
            labs = [m for m in f.center if isinstance(m, Label)
                    and "dash_textbox" in (m.tags or [])]
            assert len(labs) == 1 and labs[0].text == "N"


class TestHostile:

    def test_values_do_not_reach_html(self):
        spec = tp_h._spec([tp_h._sc()], {"scheme": "s2color"},
                        {"note": '"<b>N</b>", lcolor(</script>) box '
                                 'tstyle(<img src=x>)'})
        r, _caught, page = tp_h._standalone_page(spec)
        fig = list(r.figures.values())[0]
        m = _one(fig, "note")[2]
        assert m.text == "<b>N</b>"
        assert "<img src=x>" not in page
        assert "lcolor(</script>)" not in page
        assert re.search(r"</script>\s*\)", page) is None


# ============================================================
# span: the box placed on the whole graph (WP-32, BUGS.md "A spanned
# title is placed on the plot region")
# ============================================================
#
# Measured 19oct2026 (StataNow 19.5, stcolor, SVG of ``twoway (scatter
# price weight) (scatter mpg weight), ylabel(, format(%15.2fc))``): span
# places title(), subtitle(), note() and caption() above or below the plot
# on the whole graph where twoway otherwise places them on the plot region:
# a centred title at x 2700 of 5400 (2593.5 without, the plot region's
# centre), a note at the graph's left (132.8, 929.6 without, the plot
# region's left plus the margin), title(, pos(1)) and caption(, pos(5)) at
# its right (5267.2, 4257.4 without).  ring(0) is unchanged.

def _spanned(fig):
    from scheme_key_readers_helpers import _span_items
    return [it for it in _span_items(fig) if it[1] == "title"]


class TestSpan:

    @pytest.mark.parametrize("mode", MODES)
    def test_each_box_is_placed_on_the_graph(self, mode):
        fig, _c = _fig(mode, {"title": '"T", span',
                              "subtitle": '"S", span',
                              "note": '"N", span',
                              "caption": '"C", span pos(5)'})
        assert sorted(_spanned(fig)) == sorted([
            ("Title", "title", "above", "center"),
            ("Title", "title", "above", "center"),
            ("Title", "title", "below", "left"),
            ("Title", "title", "below", "right")])

    @pytest.mark.parametrize("mode", MODES)
    def test_a_placed_title_too(self, mode):
        fig, _c = _fig(mode, {"title": '"T", span pos(1)'})
        assert _spanned(fig) == [("Title", "title", "above", "right")]

    @pytest.mark.parametrize("mode", MODES)
    def test_span_beside_nospan_spans(self, mode):
        """Measured 19oct2026 (stcolor and s2color): title("T", span
        nospan) and title("T", nospan span) both draw as title("T",
        span)."""
        for opt in ('"T", span nospan', '"T", nospan span'):
            fig, _c = _fig(mode, {"title": opt})
            assert _spanned(fig) == [("Title", "title", "above", "center")]

    @pytest.mark.parametrize("mode", MODES)
    def test_no_span_nospan_and_inside_place_nothing(self, mode):
        for go in ({"title": '"T"', "note": '"N"'},
                   {"title": '"T", nospan'},
                   {"title": '"T", span ring(0)'},
                   {"note": '"N", span position(0)'},
                   # Beside the plot in twoway, which span moves along
                   # the plot's height only (measured: pos(3) at x 5033.1
                   # with and without span).
                   {"title": '"T", span position(3)'}):
            fig, _c = _fig(mode, go)
            assert _spanned(fig) == [], go

    @pytest.mark.parametrize("mode", MODES)
    def test_a_title_moved_outside_a_larger_ring_keeps_its_span(self, mode):
        """t1title("E", ring(8)) moves the title into the panel as a new
        Title; the span follows it."""
        fig, _c = _fig(mode, {"title": '"T", span',
                              "t1title": '"E", ring(8)'})
        (item,) = _spanned(fig)
        from scheme_key_readers_helpers import _span_items  # noqa: F401
        cb = [c for c in fig.js_property_callbacks["change:inner_width"]
              if c.code == dr._DASH_SPAN_JS][0]
        (m,) = [it[0] for it in cb.args["items"]]
        assert m in list(fig.above) and m.text == "T"

    @pytest.mark.parametrize("mode", MODES)
    def test_by_spans_each_panels_box_on_its_panel(self, mode):
        """Flipped (WP-32 follow-up): by() dropped the span, where twoway
        draws title() and note() given outside by() on every panel, each
        spanned on its own panel's graph (measured 19oct2026, stcolor:
        panel 1's title at x 1431.2 of 5400 against 1646.2 without, its
        note at 355.9 against 899.3, the panel's graph starting at its y
        axis's labels).  Each panel's span is placed on the panel's canvas,
        with no margin in."""
        figs, _c = _figs(mode, {"by": "foreign", "note": '"N", span',
                                "title": '"T", span'})
        assert len(figs) == 2
        for f in figs:
            assert sorted(_spanned(f)) == [
                ("Title", "title", "above", "center"),
                ("Title", "title", "below", "left")]
            cb = [c for c in f.js_property_callbacks["change:inner_width"]
                  if c.code == dr._DASH_SPAN_JS][0]
            # Flipped (WP-32, BUGS.md "A spanned panel title sat left of
            # twoway's: dash's panel ended at its frame"): twoway's panel
            # graph reaches the graph margin (113.4 of 5400) past the
            # plot region on the right (measured 19oct2026: panel 1's
            # spanned title at 1346.8, its caption ending at 2450.3, the
            # plot region's right 2353.4 plus 113.4 less 16.5); the panel
            # is placed as "panel", the scheme's margin graph sides kept.
            # Flipped again (WP-32, BUGS.md "A spanned panel title's box
            # reached the graph margin past the panel, where twoway
            # reaches by()'s panel margin"): s2color's margin by_indiv
            # small, 1.2 units (twoway: 34.6 of 2880).
            assert cb.args["sides"] == [1.2, 1.2, 1.2, 1.2]
            assert [it[5] for it in cb.args["items"]] == ["panel", "panel"]

    @pytest.mark.parametrize("mode", MODES)
    def test_bys_own_boxes_without_span_are_placed_on_the_panels(self, mode):
        """BUGS.md "Without span by()'s title, note and caption were placed
        on their cell, not on the panels": twoway places by()'s own boxes
        on the panels plus their axes (measured 19oct2026, stcolor with
        ytitle("Price") and legend(pos(3)): the title at 2251.3 of 5400,
        the shared x title's centre, the note at 245.4, the panels' left
        226.0 plus 19.4, caption(, pos(5)) ending at 4257.4, their right
        4276.8 less 19.4); dash's head and foot cells place them on the
        panels ("panels"), the default note too."""
        import by_axes_keys_helpers as bk
        from bokeh.models import Plot

        def items(by):
            spec = bk._spec([bk._graph("g1", bk._TWO, {"by": by},
                                       title=False)])
            roots, _n, _o = bk._build(mode, spec)
            got = {}
            for m in {id(m): m for r in roots for m in r.references()
                      if isinstance(m, Plot)}.values():
                if m.name not in ("dash_by_head", "dash_by_foot"):
                    continue
                for c in m.js_property_callbacks.get("change:inner_width",
                                                     []):
                    if c.code == dr._DASH_SPAN_JS:
                        got[m.name] = sorted((it[0].text, it[2], it[3],
                                              it[5])
                                             for it in c.args["items"])
            return got
        assert items('foreign, title("T") note("N") '
                     'caption("C", pos(5))') == {
            "dash_by_head": [("T", "above", "center", "panels")],
            "dash_by_foot": [("C", "below", "right", "panels"),
                             ("N", "below", "left", "panels")]}
        assert items("foreign") == {"dash_by_foot": [
            ("Graphs by Car origin", "below", "left", "panels")]}
        # A spanned box stays on the grid beside one that is not.
        assert items('foreign, title("T", span) note("N")') == {
            "dash_by_head": [("T", "above", "center", "grid")],
            "dash_by_foot": [("N", "below", "left", "panels")]}

    @pytest.mark.parametrize("mode", MODES)
    def test_a_panels_end_boxes_keep_their_margin_at_bys_size(self, mode):
        """BUGS.md "A spanned note or caption on a by() panel sat at the
        panel box's end without its margin": a panel's spanned note and
        caption keep their text box's margin at by()'s size multiplier
        (measured 19oct2026, stcolor: 16.5 of 3240 with two panels, 15.5
        with five: 0.6 units at .85 and .8); a centred title takes none."""
        import by_axes_keys_helpers as bk
        for by, mult in (("foreign", 0.85), ("rep78", 0.8)):
            spec = bk._spec([bk._graph("g1", bk._TWO, {
                "by": by, "note": '"N", span',
                "caption": '"C", span pos(5)', "title": '"T", span'},
                title=False)])
            roots, _n, _o = bk._build(mode, spec)
            figs = {id(m): m for r in roots for m in r.references()
                    if getattr(m, "_dash_by_panel", False)
                    or (type(m).__name__ == "figure" and not m.name)}
            assert figs
            for f in figs.values():
                cbs = [c for c in f.js_property_callbacks.get(
                    "change:inner_width", []) if c.code == dr._DASH_SPAN_JS]
                if not cbs:
                    continue
                got = sorted((it[0].text, round(it[6], 4))
                             for it in cbs[0].args["items"])
                assert got == [("C", round(0.6 * mult, 4)),
                               ("N", round(0.6 * mult, 4)),
                               ("T", 0.0)], (by, got)

    @pytest.mark.parametrize("mode", MODES)
    def test_bys_end_boxes_keep_their_text_box_margin(self, mode):
        """BUGS.md "A by() note or caption sat at the panels' end without
        its margin": twoway keeps the text box's margin inside the end
        (measured 19oct2026, stcolor: the note at the panels' left 226.0
        plus 19.4 of 3240, vsmall's 0.6 units; spanned, at the graph
        region's 113.4 plus 19.4); a centred box takes none, nor one with
        a box (its padding is its margin)."""
        import by_axes_keys_helpers as bk
        from bokeh.models import Plot

        def items(by):
            spec = bk._spec([bk._graph("g1", bk._TWO, {"by": by},
                                       title=False)])
            roots, _n, _o = bk._build(mode, spec)
            got = []
            for m in {id(m): m for r in roots for m in r.references()
                      if isinstance(m, Plot)}.values():
                if m.name not in ("dash_by_head", "dash_by_foot"):
                    continue
                for c in m.js_property_callbacks.get("change:inner_width",
                                                     []):
                    if c.code == dr._DASH_SPAN_JS:
                        got += [(it[0].text, it[6]) for it in c.args["items"]]
            return sorted(got)
        assert items('foreign, title("T") note("N") caption("C", pos(5))') \
            == [("C", 0.6), ("N", 0.6), ("T", 0.0)]
        assert items('foreign, note("N", span) caption("C", pos(5) box)') \
            == [("C", 0.0), ("N", 0.6)]

    def test_bys_panel_margin_is_read_from_the_scheme(self):
        """_dash_by_indiv_sides: the scheme's ``margin by_indiv`` as sides
        (s2color small, 1.2; stcolor allsides-ms 3.5 3.5 1.2 1.2;
        economist medium, 3.5); None without a scheme."""
        assert dr._dash_by_indiv_sides(dr.SchemeParser("s2color")) == \
            [1.2] * 4
        assert dr._dash_by_indiv_sides(dr.SchemeParser("stcolor")) == \
            [3.5, 3.5, 1.2, 1.2]
        assert dr._dash_by_indiv_sides(dr.SchemeParser("economist")) == \
            [3.5] * 4
        assert dr._dash_by_indiv_sides(None) is None

    def test_the_text_box_margin_is_read_relative(self):
        """_dash_textbox_margin_rel: the scheme's margin of a box's text
        box style in relative units (stcolor and s2color vsmall, 0.6);
        None without a scheme or for a style the scheme does not table."""
        sch = dr.SchemeParser("stcolor")
        for opt in ("title", "subtitle", "note", "caption"):
            assert dr._dash_textbox_margin_rel(sch, opt) == [0.6] * 4
        assert dr._dash_textbox_margin_rel(None, "note") is None
        assert dr._dash_textbox_margin_rel(sch, "nosuchbox") is None

    @pytest.mark.parametrize("mode", MODES)
    def test_bys_own_boxes_are_placed_on_the_by_grid(self, mode):
        """by(, title("T", span) note("N", span)): twoway places by()'s own
        boxes on the whole graph (measured 19oct2026, stcolor: the title at
        2700 of 5400 against 2251.3 without, the note at 132.8 against
        245.4, caption(, pos(5) span) ending at 5267.2 against 4257.4);
        dash's head and foot cells place them on the by() grid."""
        import by_axes_keys_helpers as bk
        from bokeh.models import Plot
        spec = bk._spec([bk._graph("g1", bk._TWO, {
            "by": 'foreign, title("T", span) note("N", span) '
                  'caption("C", span pos(5))'})])
        roots, _n, _o = bk._build(
            "saved" if mode == "saved" else "served", spec)
        got = {}
        for m in {id(m): m for r in roots for m in r.references()
                  if isinstance(m, Plot)}.values():
            if m.name not in ("dash_by_head", "dash_by_foot"):
                continue
            for c in m.js_property_callbacks.get("change:inner_width", []):
                if c.code == dr._DASH_SPAN_JS:
                    got[m.name] = sorted((it[0].text, it[3], it[5])
                                         for it in c.args["items"])
        assert got == {"dash_by_head": [("T", "center", "grid")],
                       "dash_by_foot": [("C", "right", "grid"),
                                        ("N", "left", "grid")]}
