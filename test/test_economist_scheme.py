"""
test_economist_scheme.py -- economist's shipped look as twoway draws it
(WP-45 section 45-01).

PIC-4: twoway draws economist's note() in its reverse_big box (white text
on #7b92a8) at the top right of the title's band
(test/fixtures/economist_truth.json ``note``: the box's top at the graph
margin, its right edge at the plot region's, the band no taller than the
title's alone).  dash's Label sat in ``fig.center`` on Nodes of the
Title, and BokehJS clips every annotation of the centre to the frame
(``AnnotationView.needs_clip`` is ``layout == null``): nothing was
painted.  The Label is now a row of the ``above`` panel, pinned to the
canvas's top and the frame's right edge.

The pixel test runs the saved and served pages in headless Chrome
(``responsive_probe``), the release tier, as test_title_boxes.py's do.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import test_mode_parity as tp  # noqa: E402

MODES = ("saved", "served")

with open(os.path.join(_HERE, "fixtures", "economist_truth.json"),
          encoding="utf-8") as _fh:
    _TRUTH = json.load(_fh)

_HELP = os.path.join(_HERE, "..", "dash.sthlp")

_GO = {"title": '"T"', "note": '"The note"'}


def _spec(go=None):
    return tp._spec([tp._sc()], {"scheme": "economist"}, dict(go or _GO))


def _fig(mode, go=None):
    figs, _caught = tp._figures_in(mode, _spec(go))
    assert len(figs) == 1, len(figs)
    return figs[0]


def _note(fig):
    """The figure's note Labels, wherever they are."""
    from bokeh.models import Label
    out = []
    for side in ("center", "above", "below", "left", "right"):
        out += [(side, m) for m in getattr(fig, side)
                if isinstance(m, Label) and "note" in (m.tags or [])]
    return out


def _between(text, start, end):
    i = text.index(start)
    j = text.index(end, i + len(start))
    return text[i:j]


class TestTheNoteIsMeasured:

    def test_twoways_box(self):
        """The fixture: the box filled #7b92a8 with white text, its top at
        the graph margin (3.5% of 1584), its right edge at the plot
        region's, and the title's band no taller with the note than
        without it."""
        n, pr, t = (_TRUTH["note"][k] for k in
                    ("N_note_pr", "N_note_pr", "N_title_pr"))
        x, y, w, _h = n["note_box"]
        assert n["note_box_fill"] == "#7b92a8"
        assert n["note_text"]["fill"] == "#ffffff"
        assert y == pytest.approx(3.5 / 100 * 1584, abs=0.1)
        px, py, pw, _ph = pr["plotregion"]
        assert x + w == pytest.approx(px + pw, abs=0.05)
        assert py == pytest.approx(t["plotregion"][1], abs=0.05)


class TestTheNoteIsPainted:

    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode):
        """A Label of the above panel (not the centre, which BokehJS clips
        to the frame), anchored top right on the frame's right edge and
        the canvas's top, in twoway's text and fill, tagged as the band's
        note."""
        from bokeh.models import Node
        f = _fig(mode)
        [(side, lab)] = _note(f)
        assert side == "above"
        assert lab.text == _TRUTH["note"]["N_note"]["note_text"]["text"]
        assert isinstance(lab.x, Node) and isinstance(lab.y, Node)
        assert (lab.x.target, lab.x.symbol) == ("frame", "right")
        assert (lab.y.target, lab.y.symbol) == ("canvas", "top")
        assert lab.anchor == "top_right"
        assert lab.background_fill_color == \
            _TRUTH["note"]["N_note"]["note_box_fill"]
        assert lab.text_color == _TRUTH["note"]["N_note"]["note_text"]["fill"]
        # Flipped: S3 batch 5 measured the canvas's top at the graph
        # margin's inner edge (headless Chrome, both modes: the graph
        # region's CSS padding-top is the margin, 13.44 px at 384), where
        # twoway puts the box's top (economist_truth.json N_note_pr
        # note_box y 55.49 = N_none_pr's plot region top), so the old
        # offset of one graph margin (-13 px) drew the box a margin low.
        assert lab.y_offset == 0
        assert lab.x_offset == 0
        assert "dash_band_note" in lab.tags

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px: #7b92a8 pixels fill a box
        above the frame whose right edge is the frame's and whose top is
        the Label's offset, with the note's white text inside it."""
        got = _chrome(mode)
        for w in _WIDTHS:
            p = got[w]
            box, white, fr = p["box"], p["white"], p["frame"]
            assert box is not None, (w, p)
            x0, y0, bw, bh, n = box
            assert y0 + bh <= fr[1] + 1, (w, p)
            assert x0 + bw == pytest.approx(fr[0] + fr[2], abs=2), (w, p)
            assert y0 == pytest.approx(p["offset"], abs=2), (w, p)
            assert n >= 0.6 * bw * bh, (w, p)
            assert white is not None, (w, p)
            assert x0 <= white[0] and white[0] + white[2] <= x0 + bw, (w, p)
            assert y0 <= white[1] and white[1] + white[3] <= y0 + bh, (w, p)
            assert p["errors"] == [], (w, p)


class TestTheHelpSaysSo:

    def test_hr15(self):
        """dash.sthlp's economist sentence (Appendix B HR-15), true now
        that the box is painted."""
        with open(_HELP, encoding="utf-8") as fh:
            text = fh.read()
        para = " ".join(_between(text, "under {cmd:economist} the title, "
                                       "subtitle and caption",
                                 "Clock positions 2 to 4").split())
        assert "the note sits in its box in the title's band, at the top " \
            "right" in para


_WIDTHS = (384, 600, 1000)

#: In Chrome: each figure's picture as its save tool exports it, the
#: bounding box and count of its #7b92a8 pixels above the frame, the
#: bounding box of the white pixels above the frame, the frame, and the
#: note Label's y offset in canvas px.
_CHROME_JS = r"""
<script>
const E = [];
addEventListener('error', e => E.push(String(e.message)));
window.addEventListener('load', () => setTimeout(() => {
  const out = {plots: []};
  const seen = new Set();
  const visit = (v) => {
    if (v == null || seen.has(v)) return;
    seen.add(v);
    if (v.frame && v.export) {
      const c = v.export("png", false).canvas;
      const W = c.width, H = c.height;
      const r = W / v.canvas.bbox.width;
      const d = c.getContext('2d').getImageData(0, 0, W, H).data;
      const top = Math.floor(v.frame.bbox.top * r);
      const box = (f) => { let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1, n = 0;
        for (let y = 0; y < top; y++) for (let x = 0; x < W; x++) {
          const i = (y * W + x) * 4;
          if (f(d[i], d[i + 1], d[i + 2], d[i + 3])) { n++;
            if (x < x0) x0 = x; if (y < y0) y0 = y;
            if (x > x1) x1 = x; if (y > y1) y1 = y; } }
        return x1 < 0 ? null
          : [x0 / r, y0 / r, (x1 - x0 + 1) / r, (y1 - y0 + 1) / r,
             n / (r * r)]; };
      const near = (a, b) => Math.abs(a - b) <= 3;
      const b = v.frame.bbox;
      const lab = [...v.model.above].find(
        m => (m.tags || []).includes("note"));
      out.plots.push({
        box: box((R, G, B, A) => near(R, 0x7b) && near(G, 0x92)
                 && near(B, 0xa8) && A > 200),
        white: box((R, G, B, A) => R > 245 && G > 245 && B > 245 && A > 200),
        frame: [b.left, b.top, b.width, b.height],
        offset: lab ? -lab.y_offset : null});
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  parent.postMessage('DASHPROBE' + JSON.stringify(
    Object.assign(out, {E, W: innerWidth})), '*');
}, 3000));
</script>
"""


def _chrome(mode):
    """{width: the one figure's probe result, with the page's errors}."""
    import responsive_probe
    if responsive_probe.find_chrome() is None:
        pytest.skip("headless Chrome is not installed (set DASH_CHROME)")
    spec = _spec()
    if mode == "saved":
        page = tp._standalone_page(spec)[2]
    else:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        page = file_html(tp._served(spec)[0], INLINE, "served")
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", _CHROME_JS)
    try:
        got = responsive_probe.measure_many(page, _WIDTHS)
    finally:
        mp.undo()
    out = {}
    for w in _WIDTHS:
        assert len(got[w]["plots"]) == 1, got[w]
        out[w] = dict(got[w]["plots"][0], errors=got[w]["E"])
    return out


# ---------------------------------------------------------------------------
# S3 batch 5: the band holds the title and the note side by side
# ---------------------------------------------------------------------------

def _line_box(m):
    """A text model's lines as BokehJS's text box sizes them, in the
    model's 4-inch px: the font's line box (its size times 1 +
    _DASH_TITLE_LINE_EXCESS) a line, the line height's excess between
    lines."""
    pt = dr.OptionTranslator.css_to_pt(m.text_font_size)
    n = str(m.text or "").count("\n") + 1
    lh = float(m.text_line_height or 1.2)
    return (pt * 4.0 / 3.0 * (1.0 + dr._DASH_TITLE_LINE_EXCESS)
            * (n + (lh - 1.0) * (n - 1)))


def _pad_tb(m):
    """(top, bottom) of a text model's padding."""
    p = m.padding
    if isinstance(p, dict):
        return float(p.get("top") or 0), float(p.get("bottom") or 0)
    if isinstance(p, (tuple, list)):
        return ((float(p[1]), float(p[1])) if len(p) == 2
                else (float(p[2]), float(p[3])))
    return float(p or 0), float(p or 0)


def _band(fig):
    """(depth, title_top): the above panel's rows as BokehJS sizes them
    -- a Title its lines plus its padding and standoff, a Label its lines
    plus its padding, the figure's own title outermost -- summed, and the
    title's text top from the canvas's top (its row's top plus its
    padding's top and half its standoff, TitleView._get_position)."""
    from bokeh.models import Label, Title
    rows = [m for m in fig.above if isinstance(m, (Title, Label))
            and str(m.text or "").strip()]
    if fig.title is not None and str(fig.title.text or "").strip():
        rows.append(fig.title)
    depth, top = 0.0, None
    for m in reversed(rows):
        t, b = _pad_tb(m)
        so = float(m.standoff) if isinstance(m, Title) else 0.0
        if m is fig.title:
            top = depth + t + so / 2.0
        depth += _line_box(m) + t + b + so
    return depth, top


#: In Chrome: each figure's frame top, its title's text box and its note
#: Label's (the drawn box less its padding) [left, top, width, height] in
#: canvas px.
_BAND_JS = r"""
<script>
const E = [];
addEventListener('error', e => E.push(String(e.message)));
window.addEventListener('load', () => setTimeout(() => {
  const out = {plots: []};
  const seen = new Set();
  // The text's box: the drawn rect less its padding.
  const rect = (rv) => { const r = rv && rv._rect; if (!r) return null;
    const p = r.padding || {left: 0, right: 0, top: 0, bottom: 0};
    return [r.sx - r.anchor.x * r.width + p.left,
      r.sy - r.anchor.y * r.height + p.top,
      r.width - p.left - p.right, r.height - p.top - p.bottom]; };
  const visit = (v) => {
    if (v == null || seen.has(v)) return;
    seen.add(v);
    if (v.frame && v.model && v.model.above !== undefined) {
      const rvs = v.computed_renderer_views || [];
      const of = (m) => rvs.find(r => r.model === m) || null;
      const lab = [...v.model.above].find(
        m => (m.tags || []).includes("note"));
      const lr = lab ? of(lab) : null;
      out.plots.push({frame_top: v.frame.bbox.top,
        title: v._title ? rect(of(v._title)) : null,
        note: lab ? rect(lr) : null,
        note_pad_top: lr && lr._rect && lr._rect.padding
          ? lr._rect.padding.top : 0});
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  parent.postMessage('DASHPROBE' + JSON.stringify(
    Object.assign(out, {E, W: innerWidth})), '*');
}, 3000));
</script>
"""


def _chrome_band(mode, go):
    """{width: the one figure's frame top, title and note boxes, with the
    page's errors}, for graph options *go*."""
    import responsive_probe
    if responsive_probe.find_chrome() is None:
        pytest.skip("headless Chrome is not installed (set DASH_CHROME)")
    spec = _spec(go)
    if mode == "saved":
        page = tp._standalone_page(spec)[2]
    else:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        page = file_html(tp._served(spec)[0], INLINE, "served")
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", _BAND_JS)
    try:
        got = responsive_probe.measure_many(page, _WIDTHS)
    finally:
        mp.undo()
    out = {}
    for w in _WIDTHS:
        assert len(got[w]["plots"]) == 1, got[w]
        out[w] = dict(got[w]["plots"][0], errors=got[w]["E"])
    return out


class TestTheBandHoldsBoth:
    """twoway's band holds the title and the note side by side
    (economist_truth.json: the plot region starts 220.23 of 1584 down
    under title("T") note("The note") and under title("T") alone, and the
    note's box starts at the graph margin, 55.49, where the plot region
    starts with neither); BokehJS gives the note's Label a row of its own,
    which the title's row now gives back."""

    def test_twoways_band(self):
        """The fixture: the note's box starts where the plot region does
        with neither text, and with the title its plot region starts where
        the title's alone does."""
        n, t, none = (_TRUTH["note"][k] for k in
                      ("N_note_pr", "N_title_pr", "N_none_pr"))
        assert n["note_box"][1] == pytest.approx(none["plotregion"][1],
                                                 abs=0.1)
        assert n["plotregion"][1] == pytest.approx(t["plotregion"][1],
                                                   abs=0.05)
        assert n["title_text"] == t["title_text"]

    def test_pad_sides(self):
        """A padding read as BokehJS reads it: a number every side, a
        pair x and y, four left, right, top and bottom, or a dict."""
        from bokeh.models import Title
        want = {"left": 1.0, "right": 2.0, "top": 3.0, "bottom": 4.0}
        assert dr._dash_pad_sides(Title(padding=5)) == dict.fromkeys(
            want, 5.0)
        assert dr._dash_pad_sides(Title(padding=(1, 3))) == {
            "left": 1.0, "right": 1.0, "top": 3.0, "bottom": 3.0}
        assert dr._dash_pad_sides(Title(padding=(1, 2, 3, 4))) == want
        assert dr._dash_pad_sides(Title(padding={
            "left": 1, "right": 2, "top": 3, "bottom": 4})) == want
        assert dr._dash_pad_sides(Title(padding={"top": 3})) == {
            "left": 0.0, "right": 0.0, "top": 3.0, "bottom": 0.0}

    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode):
        """The band's rows, as BokehJS sizes them, sum to the title
        alone's within a px of the 4-inch reference, and the title's text
        starts where it does alone."""
        both = _band(_fig(mode))
        alone = _band(_fig(mode, {"title": '"T"'}))
        assert both[0] == pytest.approx(alone[0], abs=1.0), (both, alone)
        assert both[1] == pytest.approx(alone[1], abs=0.5), (both, alone)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px: the frame starts where it
        does with the title alone (within 2 px), the title's text box is
        where it is alone (within 1 px), and the note's box starts at the
        canvas's top -- the graph margin's inner edge -- and ends above
        the frame."""
        both = _chrome_band(mode, _GO)
        alone = _chrome_band(mode, {"title": '"T"'})
        for w in _WIDTHS:
            b, a = both[w], alone[w]
            assert b["errors"] == [] and a["errors"] == [], (w, b, a)
            assert b["frame_top"] == pytest.approx(a["frame_top"], abs=2), \
                (w, b, a)
            assert b["title"] == pytest.approx(a["title"], abs=1), (w, b, a)
            _x0, y0, _bw, bh = b["note"]
            # Flipped: S3 batch 10 gave the box twoway's margin as its
            # padding (economist_truth.json N_note_only_pr: the box is the
            # note's 65.99 plus 9.5 a side), so the text box starts the
            # padding below the box's top, which stays at the canvas's
            # top (2 px at 600 in headless Chrome, was 0 with no padding).
            assert y0 - b["note_pad_top"] == pytest.approx(0, abs=1), (w, b)
            assert y0 + bh <= b["frame_top"] + 1, (w, b)


# ---------------------------------------------------------------------------
# S3 batch 10: with no title the note's box is a row of its own, the box
# alone, and its padding is twoway's margin
# ---------------------------------------------------------------------------

#: twoway's margin round economist's note box, a side, in its graph's
#: units: 0.6 relative units of the 1584-unit graph (economist_truth.json
#: N_note_only_pr: the box is the note's 65.99 plus 19.0 and ends 9.5
#: right of the text's end).
_TW_NOTE_MARGIN = 0.6 * 1584 / 100.0

#: The graph options of the measured cases (economist_truth.json
#: N_note_only_pr, N_sub_note_pr, N_sub_pr, N_note2_pr, N_caption_pr,
#: N_note_pr).
_ROOM_GO = {"note": {"note": '"The note"'},
            "sub_note": {"subtitle": '"S"', "note": '"The note"'},
            "sub": {"subtitle": '"S"'},
            "note2": {"note": '"The note" "Line two"'},
            "caption": {"caption": '"C"'},
            "title_note": _GO}


def _tw_px(units, width=384):
    """twoway's *units* of its 1584-unit graph in px of a page *width*
    wide (the graph margin is the page's CSS padding, so the canvas's top
    is the margin's inner edge)."""
    return units * width / 1584.0


def _note_row(fig):
    """The figure's one note model of the above panel, Title or Label."""
    from bokeh.models import Label, Title
    [m] = [m for m in fig.above if isinstance(m, (Title, Label))
           and "note" in (m.tags or [])]
    return m


class TestTheBandWithoutATitle:
    """twoway's band with no title is the note's box alone: the plot
    region starts at its foot (economist_truth.json N_note_only_pr,
    140.48 = 55.49 + 84.99), a subtitle's row below it (N_sub_note_pr:
    264.33 = N_sub_pr's 179.34 + 84.99), the box the note's lines plus
    0.6 units a side; with the title the band stays the title's
    (N_title_sub_note_pr = N_title_sub_pr, as batch 5 matched); the
    caption alone leaves the top to the plot (N_caption_pr).  dash gave
    the note's row Bokeh's default 10 px standoff and its box no
    padding."""

    def test_twoways_band(self):
        """The fixture's band in each case."""
        N = _TRUTH["note"]
        none, only, two = N["N_none_pr"], N["N_note_only_pr"], \
            N["N_note2_pr"]
        x, y, w, h = only["note_box"]
        size = only["note_text"]["size"]
        assert y == pytest.approx(none["plotregion"][1], abs=0.1)
        assert only["plotregion"][1] == pytest.approx(y + h, abs=0.05)
        assert h == pytest.approx(size + 2 * _TW_NOTE_MARGIN, abs=0.1)
        assert x + w - only["note_text"]["x"] == pytest.approx(
            _TW_NOTE_MARGIN, abs=0.1)
        _x2, y2, _w2, h2 = two["note_box"]
        assert h2 == pytest.approx(2 * size + 2 * _TW_NOTE_MARGIN, abs=0.1)
        assert two["plotregion"][1] == pytest.approx(y2 + h2, abs=0.05)
        sn, s = N["N_sub_note_pr"], N["N_sub_pr"]
        assert sn["note_box"] == only["note_box"]
        assert sn["plotregion"][1] == pytest.approx(
            s["plotregion"][1] + h, abs=0.05)
        assert sn["subtitle_text"]["y"] == pytest.approx(
            s["subtitle_text"]["y"] + h, abs=0.05)
        tsn, ts = N["N_title_sub_note_pr"], N["N_title_sub_pr"]
        assert tsn["plotregion"] == ts["plotregion"]
        assert tsn["subtitle_text"] == ts["subtitle_text"]
        cap = N["N_caption_pr"]
        assert cap["note_box"] is None and cap["caption_text"] is not None
        assert cap["plotregion"][1] == pytest.approx(
            none["plotregion"][1], abs=0.05)

    def test_note_box_room(self):
        """_dash_note_box_room: economist's reverse_big box (no `margin
        reverse_big' in the scheme) is padded 0.6 units a side, top and
        bottom less half the line box's excess, in whole px at the 4-inch
        reference, and a Title loses its standoff; a Label has none to
        lose; a box with no fill, or with margin() or tstyle(), and a
        scheme-less call are left alone."""
        from bokeh.models import Label, Title
        sch = dr.SchemeParser("economist")
        assert dr._dash_textbox_margin_rel(sch, "note") is None
        assert sch.note_textbox == "reverse_big"
        side = 0.6 * dr.OptionTranslator.PT_PER_RS \
            * dr.OptionTranslator.PX_PER_PT
        half = 16.0 * dr._DASH_TITLE_LINE_EXCESS / 2.0
        want = {"left": round(side), "right": round(side),
                "top": round(side - half), "bottom": round(side - half)}

        def title(text="The note", fill="#7b92a8"):
            return Title(text=text, text_font_size="12pt",
                         background_fill_color=fill)
        t = title()
        dr._dash_note_box_room(t, {}, sch)
        assert t.padding == want and t.standoff == 0
        lab = Label(text="The note", text_font_size="12pt",
                    text_line_height=1.0, background_fill_color="#7b92a8")
        dr._dash_note_box_room(lab, {}, sch)
        assert lab.padding == want
        two = title("The note\nLine two")
        dr._dash_note_box_room(two, {}, sch)
        assert (two.padding["top"], two.padding["bottom"]) == (0, 0)
        for m, opts, s in ((title(fill=None), {}, sch),
                           (title(), {"margin": "small"}, sch),
                           (title(), {"tstyle": "body"}, sch),
                           (title(), {}, None)):
            dr._dash_note_box_room(m, opts, s)
            assert m.padding == 0 and m.standoff == 10, (opts, s)

    @pytest.mark.parametrize("case", ("note", "sub_note", "note2",
                                      "title_note"))
    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode, case):
        """The note's box, its lines as BokehJS sizes them plus its
        padding, is twoway's at the 4-inch reference within 0.75 px, its
        sides twoway's margin within 0.5 px, and a Title row has no
        standoff; with no title the band is the box alone, or the
        subtitle's row and the box."""
        from bokeh.models import Title
        N = _TRUTH["note"]
        key = {"note": "N_note_only_pr", "sub_note": "N_sub_note_pr",
               "note2": "N_note2_pr", "title_note": "N_note_pr"}[case]
        f = _fig(mode, _ROOM_GO[case])
        m = _note_row(f)
        p = dr._dash_pad_sides(m)
        box = _line_box(m) + p["top"] + p["bottom"]
        assert box == pytest.approx(_tw_px(N[key]["note_box"][3]),
                                    abs=0.75), (box, p)
        for side in ("left", "right"):
            assert p[side] == pytest.approx(_tw_px(_TW_NOTE_MARGIN),
                                            abs=0.5), p
        if isinstance(m, Title):
            assert m.standoff == 0, m.standoff
        if case in ("note", "note2"):
            assert _band(f)[0] == pytest.approx(
                _tw_px(N[key]["plotregion"][1]
                       - N["N_none_pr"]["plotregion"][1]), abs=1.0)
        elif case == "sub_note":
            sub = _band(_fig(mode, _ROOM_GO["sub"]))[0]
            assert _band(f)[0] - sub == pytest.approx(
                _tw_px(N[key]["note_box"][3]), abs=1.0)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px: with the note alone the
        #7b92a8 box starts at the canvas's top, is twoway's box tall and
        the frame starts at its foot (each within 1.5 px), its right edge
        the frame's, the note's baseline twoway's within 1.5 px; beside a
        subtitle the frame starts the box's height below the subtitle's
        alone; with the caption alone the frame's foot is twoway's within
        2 px, the caption below it."""
        import bokeh
        N = _TRUTH["note"]
        top0 = N["N_none_pr"]["plotregion"][1]
        # BokehJS 3.8 lays every Title row 2 px deeper than 3.9, above
        # its text (BUGS.md "Under Bokeh 3.8 every title-family box is 2
        # px taller than under 3.9", D88: not fixed); measured 21nov2026
        # in headless Chrome: the note's box starts 2 px down and the
        # frame 2 px lower at every width.  The values are twoway's under
        # 3.9.
        old = tuple(int(v) for v in bokeh.__version__.split(".")[:2]) \
            < (3, 9)
        extra = 2.0 if old else 0.0
        got = {c: _chrome_room(mode, _ROOM_GO[c])
               for c in ("note", "sub_note", "sub", "caption")}
        for w in _WIDTHS:
            only, sn, sub, cap = (got[c][w] for c in
                                  ("note", "sub_note", "sub", "caption"))
            for p in (only, sn, sub, cap):
                assert p["errors"] == [], (w, p)
            tw = N["N_note_only_pr"]
            bh = _tw_px(tw["note_box"][3], w)
            x0, y0, bw, h, _n = only["box"]
            fl, ft, fw, _fh = only["frame"]
            assert y0 - extra == pytest.approx(0, abs=1), (w, only)
            assert h == pytest.approx(bh, abs=1.5), (w, bh, only)
            assert ft - extra == pytest.approx(bh, abs=1.5), (w, bh, only)
            assert x0 + bw == pytest.approx(fl + fw, abs=2), (w, only)
            r = only["note"]
            base = r["y"] + r["pad"]["top"] + \
                dr._DASH_BOKEH_ASCENT_EM * r["size"]
            assert base - extra == pytest.approx(
                _tw_px(tw["note_text"]["y"] - top0, w), abs=1.5), (w, r)
            assert sn["box"][1] - extra == pytest.approx(0, abs=1), (w, sn)
            assert sn["frame"][1] - sub["frame"][1] - extra == \
                pytest.approx(bh, abs=1.5), (w, sn, sub)
            c = N["N_caption_pr"]
            foot = _tw_px(c["plotregion"][1] + c["plotregion"][3] - top0, w)
            assert cap["frame"][1] + cap["frame"][3] + extra == \
                pytest.approx(foot, abs=2), (w, cap)
            assert cap["caption"] is not None, (w, cap)
            assert cap["caption"]["y"] >= cap["frame"][1] + \
                cap["frame"][3], (w, cap)


#: In Chrome: each figure's frame, the bounding box and count of its
#: #7b92a8 pixels above the frame, and its note's and caption's drawn
#: rects ({x, y, w, h} in canvas px, with their padding and font size).
_ROOM_JS = r"""
<script>
const E = [];
addEventListener('error', e => E.push(String(e.message)));
window.addEventListener('load', () => setTimeout(() => {
  const out = {plots: []};
  const seen = new Set();
  const rect = (rv) => { const r = rv && rv._rect; if (!r) return null;
    const p = r.padding || {left: 0, right: 0, top: 0, bottom: 0};
    const m = /^([0-9.]+)(pt|px)$/.exec(String(rv.model.text_font_size));
    return {x: r.sx - r.anchor.x * r.width, y: r.sy - r.anchor.y * r.height,
      w: r.width, h: r.height, pad: p,
      size: m ? parseFloat(m[1]) * (m[2] === "pt" ? 96 / 72 : 1) : null}; };
  const visit = (v) => {
    if (v == null || seen.has(v)) return;
    seen.add(v);
    if (v.frame && v.export && v.model.above !== undefined) {
      const c = v.export("png", false).canvas;
      const W = c.width, H = c.height;
      const r = W / v.canvas.bbox.width;
      const d = c.getContext('2d').getImageData(0, 0, W, H).data;
      const top = Math.floor(v.frame.bbox.top * r);
      let x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1, n = 0;
      const near = (a, b) => Math.abs(a - b) <= 3;
      for (let y = 0; y < top; y++) for (let x = 0; x < W; x++) {
        const i = (y * W + x) * 4;
        if (near(d[i], 0x7b) && near(d[i + 1], 0x92) && near(d[i + 2], 0xa8)
            && d[i + 3] > 200) { n++;
          if (x < x0) x0 = x; if (y < y0) y0 = y;
          if (x > x1) x1 = x; if (y > y1) y1 = y; } }
      const rvs = v.computed_renderer_views || [];
      const of = (m) => rvs.find(q => q.model === m) || null;
      const one = (k) => { for (const s of ["above", "below"])
        for (const m of v.model[s]) if ((m.tags || []).includes(k))
          return rect(of(m));
        return null; };
      const b = v.frame.bbox;
      out.plots.push({frame: [b.left, b.top, b.width, b.height],
        box: x1 < 0 ? null : [x0 / r, y0 / r, (x1 - x0 + 1) / r,
                              (y1 - y0 + 1) / r, n / (r * r)],
        note: one("note"), caption: one("caption")});
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  parent.postMessage('DASHPROBE' + JSON.stringify(
    Object.assign(out, {E, W: innerWidth})), '*');
}, 3000));
</script>
"""


def _chrome_room(mode, go):
    """{width: the one figure's _ROOM_JS answer, with the page's errors},
    for graph options *go*."""
    import responsive_probe
    if responsive_probe.find_chrome() is None:
        pytest.skip("headless Chrome is not installed (set DASH_CHROME)")
    spec = _spec(go)
    if mode == "saved":
        page = tp._standalone_page(spec)[2]
    else:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        page = file_html(tp._served(spec)[0], INLINE, "served")
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", _ROOM_JS)
    try:
        got = responsive_probe.measure_many(page, _WIDTHS)
    finally:
        mp.undo()
    out = {}
    for w in _WIDTHS:
        assert len(got[w]["plots"]) == 1, got[w]
        out[w] = dict(got[w]["plots"][0], errors=got[w]["E"])
    return out


# ---------------------------------------------------------------------------
# S3 batch 15: a left- or right-placed title, subtitle or caption starts its
# text box's margin in from its end, and the subtitle's row has its margin
# below it, none above
# ---------------------------------------------------------------------------

_BANDS = _TRUTH["band"]

#: The band's three texts at their defaults (economist_truth.json B_all
#: less the note), placed right (B_pos) and centred (B_pc).
_THREE = {"title": '"T"', "subtitle": '"S"', "caption": '"C"'}
_THREE_POS = {"title": '"T", position(1)', "subtitle": '"S", position(1)',
              "caption": '"C", position(5)'}
_THREE_PC = {"title": '"T", position(12)', "subtitle": '"S", position(12)',
             "caption": '"C", position(6)'}
_KEYS3 = {"title": "title_text", "subtitle": "subtitle_text",
          "caption": "caption_text"}

#: The 4-inch reference's px per relative unit (dash's model: 3.84).
_U = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT


def _unit(case):
    """twoway's relative unit in *case*'s SVG units: 1% of the graph's
    smaller side."""
    return min(case["graph"]) / 100.0


def _texts(fig):
    """{option: model} of the figure's title, subtitle and caption Titles,
    the figure's own title among them."""
    from bokeh.models import Title
    out = {}
    for side in ("above", "below"):
        for m in getattr(fig, side):
            tags = list(m.tags or [])
            if isinstance(m, Title) and len(tags) > 1 \
                    and tags[0] == "dash_textbox" and tags[1] in _KEYS3:
                out[tags[1]] = m
    if fig.title is not None and str(fig.title.text or "").strip():
        out["title"] = fig.title
    return out


def _sfig(mode, go, scheme="economist"):
    figs, _caught = tp._figures_in(
        mode, tp._spec([tp._sc()], {"scheme": scheme}, dict(go)))
    assert len(figs) == 1, len(figs)
    return figs[0]


class TestTheBandsInset:
    """twoway starts a title, subtitle or caption placed at the left its
    text box's left margin in from the plot region's left edge, and ends
    one placed at the right its right margin in from the right edge
    (economist_truth.json: economist's heading, subheading and body boxes
    have 2.2 units a side, B_all, B_wide, B_tall, and beside a left y axis
    unspanned, B_nospan, B_keyoff; s2color's 0.6, B_s2, B_s2alt).  dash
    drew each at the frame's edge, about 8.45 px from twoway's at 384 px
    under economist."""

    def test_twoways_inset(self):
        """The fixture: each left text 2.2 units of the graph's smaller
        side in from the plot region's left under economist, at every
        shape and beside a left y axis unspanned; under s2color 0.6 units
        in from either end."""
        N = _TRUTH["note"]
        for c in (N["N_title_pr"], N["N_sub_pr"], N["N_caption_pr"],
                  _BANDS["B_all"], _BANDS["B_wide"], _BANDS["B_tall"],
                  _BANDS["B_nospan"], _BANDS["B_keyoff"]):
            u, x0 = _unit(c), c["plotregion"][0]
            for k in _KEYS3.values():
                t = c[k]
                if t is None:
                    continue
                assert t["anchor"] == "start", (k, t)
                assert (t["x"] - x0) / u == pytest.approx(2.2, abs=0.01), \
                    (k, t, c["plotregion"])
        for name in ("B_s2", "B_s2alt"):
            c = _BANDS[name]
            u, (x0, _y, w, _h) = _unit(c), c["plotregion"]
            for k in ("title_text", "caption_text"):
                assert (c[k]["x"] - x0) / u == pytest.approx(0.6, abs=0.01)
            t = c["subtitle_text"]
            assert t["anchor"] == "end"
            assert (x0 + w - t["x"]) / u == pytest.approx(0.6, abs=0.01)

    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode):
        """Each left- or right-placed Title is offset its text box's
        margin at the 4-inch reference (2.2 units under economist, 0.6
        under s2color), or, spanned (economist's title, subtitle and
        caption), carries it on its span item; a centred one, one whose
        padding holds the margin (margin(), box) and the note's box keep
        no offset."""
        got = _texts(_sfig(mode, _THREE))
        assert set(got) == set(_KEYS3), got
        # Flipped (S3 batch 17): economist's `yesno title_span',
        # `subtitle_span' and `caption_span' are yes (economist_truth.json
        # band B_yalt against B_keyoff), so the three are spanned and their
        # margin is on their span item (_dash_title_inset), the Title's own
        # offset 0 until the span hook sets it; it was the offset.  The
        # unspanned offset is checked under the keys off
        # (TestTheSchemesSpan::test_model).
        items = _span_titles(_sfig(mode, _THREE))
        for k, m in got.items():
            assert (m.align, m.offset) == ("left", 0), (k, m.align, m.offset)
            assert (items[k][3], items[k][6]) == ("left", pytest.approx(
                2.2)), (k, items.get(k))
        items = _span_titles(_sfig(mode, _THREE_POS))
        for k, m in _texts(_sfig(mode, _THREE_POS)).items():
            assert (m.align, m.offset) == ("right", 0), (k, m.align, m.offset)
            assert (items[k][3], items[k][6]) == ("right", pytest.approx(
                2.2)), (k, items.get(k))
        for k, m in _texts(_sfig(mode, _THREE_PC)).items():
            assert (m.align, m.offset) == ("center", 0), k
        for opt in ('"T", margin(zero)', '"T", box'):
            t = _texts(_sfig(mode, {"title": opt}))["title"]
            assert t.offset == 0, (opt, t.offset, t.padding)
        assert _note_row(_sfig(mode, {"note": '"The note"'})).offset == 0
        s2 = _texts(_sfig(mode, {"title": '"T", position(11)',
                                 "subtitle": '"S", position(1)'},
                          scheme="s2color"))
        for k, m in s2.items():
            assert m.offset == pytest.approx(0.6 * _U, abs=0.01), \
                (k, m.offset)

    def test_title_inset(self):
        """_dash_title_inset: a left Title's offset is its margin's left
        side at the 4-inch reference and a right one's its right side; a
        centred one and one whose offset is set are left alone; a spanned
        one's span item takes the side in relative units instead."""
        from bokeh.models import Title
        from bokeh.plotting import figure
        rel = [2.2, 1.0, 4.0, 0.0]
        f = figure()
        left, right, mid, mine, span = (
            Title(text="L", align="left"), Title(text="R", align="right"),
            Title(text="C", align="center"),
            Title(text="M", align="left", offset=5),
            Title(text="S", align="right"))
        dr._dash_span(f, span, "title", "above", "right", 0.0)
        for m in (left, right, mid, mine, span):
            dr._dash_title_inset(f, m, rel)
        assert left.offset == pytest.approx(2.2 * _U, abs=0.01)
        assert right.offset == pytest.approx(1.0 * _U, abs=0.01)
        assert (mid.offset, mine.offset, span.offset) == (0, 5, 0)
        cb = next(c for c in f.js_property_callbacks[
            "change:" + dr._DASH_SPAN_KEYS[0]]
            if c.code == dr._DASH_SPAN_JS)
        [it] = [it for it in cb.args["items"] if it[0] is span]
        assert it[6] == pytest.approx(1.0)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px, on economist's square graph
        and on xsize(8) ysize(4): each text box starts twoway's inset in
        from the frame's left (2.2 units of the graph's smaller side,
        B_all, B_wide), within 1 px.  The drawn unit is read from the
        canvas: the graph less its 3.5-unit margin each side (the page's
        CSS padding)."""
        for go, case in ((_THREE, "B_all"),
                         (dict(_THREE, xsize="8", ysize="4"), "B_wide")):
            c = _BANDS[case]
            margin = c["plotregion"][0] / _unit(c)
            got = _chrome_texts(mode, go)
            for w in _WIDTHS:
                p = got[w]
                assert p["errors"] == [], (w, p)
                inset = 2.2 * min(p["canvas"]) / (100.0 - 2.0 * margin)
                for k in _KEYS3:
                    x = p["texts"][k]["x"]
                    assert x - p["frame"][0] == pytest.approx(
                        inset, abs=1.0), (case, w, k, inset, p)


class TestTheSubtitleRow:
    """twoway's subtitle box under economist has no margin above and 4.0
    units below (economist_truth.json N_sub_pr: the row is the size plus
    4.0 units from the graph margin to the plot region, the baseline 0.699
    of the size below the row's top; under the title, N_title_sub_pr,
    B_wide, B_tall); dash split the room above and below its text, so its
    baseline was 20.0 px down at 384 px against twoway's 10.3."""

    def test_twoways_row(self):
        """The fixture: the subtitle's row is its size plus 4.0 units
        below, its text at the row's top."""
        N = _TRUTH["note"]
        sub, none = N["N_sub_pr"], N["N_none_pr"]
        u, t = _unit(sub), sub["subtitle_text"]
        top = none["plotregion"][1]
        assert sub["plotregion"][1] - top == pytest.approx(
            t["size"] + 4.0 * u, abs=0.05)
        assert t["y"] - top == pytest.approx(
            dr._DASH_TW_BASELINE_EM * t["size"], abs=0.1)
        for c in (N["N_title_sub_pr"], _BANDS["B_wide"], _BANDS["B_tall"]):
            u, tt, st = _unit(c), c["title_text"], c["subtitle_text"]
            # The title's row: its size and 2.2 units a side.
            row = c["plotregion"][1] if c is N["N_title_sub_pr"] else None
            t_foot = (tt["y"] - dr._DASH_TW_BASELINE_EM * tt["size"]
                      + tt["size"] + 2.2 * u)
            assert st["y"] - t_foot == pytest.approx(
                dr._DASH_TW_BASELINE_EM * st["size"], abs=0.15), c
            if row is not None:
                assert row - t_foot == pytest.approx(
                    st["size"] + 4.0 * u, abs=0.1)

    def test_title_rows(self):
        """_dash_title_rows: margins of 0 above and 4.0 units below give a
        standoff of 0 and the room as the padding's bottom; more above than
        below the rest as the padding's top; equal margins, and no room,
        leave the standoff alone."""
        from bokeh.models import Title
        ex = dr._DASH_TITLE_LINE_EXCESS * 11.0 * 4.0 / 3.0
        want = 4.0 * _U - ex
        m = Title(text="S", standoff=13)
        dr._dash_title_rows(m, [2.2, 2.2, 4.0, 0.0], 11.0, want)
        assert (m.standoff, m.padding) == (0, {
            "left": 0, "right": 0, "top": 0, "bottom": round(want)})
        # All above: the text starts the whole room down (the top margin
        # less half the excess is more than the room, so the room).
        up = Title(text="S", standoff=13)
        dr._dash_title_rows(up, [2.2, 2.2, 0.0, 4.0], 11.0, want)
        assert (up.standoff, up.padding) == (0, {
            "left": 0, "right": 0, "top": round(want), "bottom": 0})
        more = Title(text="S", standoff=13)
        dr._dash_title_rows(more, [2.2, 2.2, 1.0, 3.0], 11.0, want)
        top = 3.0 * _U - ex / 2.0
        assert more.standoff == round(2 * (want - top))
        assert more.padding == {"left": 0, "right": 0, "bottom": 0,
                                "top": round(want) - more.standoff}
        for rel, w in (([2.2, 2.2, 2.2, 2.2], 13.4), ([0, 0, 4.0, 0], 0.0)):
            same = Title(text="S", standoff=13)
            dr._dash_title_rows(same, rel, 11.0, w)
            assert (same.standoff, same.padding) == (13, 0), rel

    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode):
        """The subtitle's text starts at its row's top (its padding's top
        and half its standoff: none) and its row, as BokehJS sizes it, is
        twoway's at the 4-inch reference within 1 px; alone and under the
        title."""
        for go in ({"subtitle": '"S"'}, {"title": '"T"', "subtitle": '"S"'}):
            m = _texts(_sfig(mode, go))["subtitle"]
            t, b = _pad_tb(m)
            assert t + m.standoff / 2.0 == pytest.approx(0, abs=0.5), \
                (go, m.padding, m.standoff)
            size = dr.OptionTranslator.css_to_pt(m.text_font_size) \
                * dr.OptionTranslator.PX_PER_PT
            assert _line_box(m) + t + b + m.standoff == pytest.approx(
                size + 4.0 * _U, abs=1.0), (go, m.padding, m.standoff)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px: alone, the subtitle's text
        box starts at the canvas's top and the frame starts twoway's row
        below it (within 1.5 px); under the title, its text box starts
        where the title's row ends (twoway's, within 1.5 px), and the frame
        where twoway's does within 2.5 px.  Its
        baseline stays BokehJS's line box's ascent below that top (0.92
        of the size where twoway's is 0.699, D89)."""
        import bokeh
        N = _TRUTH["note"]
        top0 = N["N_none_pr"]["plotregion"][1]
        # BokehJS 3.8 lays every Title row 2 px deeper than 3.9, above its
        # text (D88, as TestTheBandWithoutATitle.test_pixels; measured
        # 21nov2026: the subtitle's text 2 px down alone, 4 under the
        # title, the frame as much lower).  The values are twoway's under
        # 3.9.
        old = tuple(int(v) for v in bokeh.__version__.split(".")[:2]) \
            < (3, 9)
        extra = 2.0 if old else 0.0
        alone = _chrome_texts(mode, {"subtitle": '"S"'})
        under = _chrome_texts(mode, {"title": '"T"', "subtitle": '"S"'})
        for w in _WIDTHS:
            a, b = alone[w], under[w]
            assert a["errors"] == [] and b["errors"] == [], (w, a, b)
            assert a["texts"]["subtitle"]["y"] - extra == pytest.approx(
                0, abs=1), (w, a)
            assert a["frame"][1] - extra == pytest.approx(
                _tw_px(N["N_sub_pr"]["plotregion"][1] - top0, w),
                abs=1.5), (w, a)
            ts = N["N_title_sub_pr"]
            foot = _tw_px(N["N_title_pr"]["plotregion"][1] - top0, w)
            assert b["texts"]["subtitle"]["y"] - 2 * extra == \
                pytest.approx(foot, abs=1.5), (w, foot, b)
            # The two rows' whole px leave the frame 1.2 to 2.3 px high
            # (68, 107 and 181 against twoway's 69.96, 109.3 and 182.2;
            # measured 21nov2026, as before this batch): D89.
            assert b["frame"][1] - 2 * extra == pytest.approx(
                _tw_px(ts["plotregion"][1] - top0, w), abs=2.5), (w, b)


#: In Chrome: each figure's frame [left, top, width, height], its canvas
#: [width, height] and its title's, subtitle's and caption's text boxes
#: (the drawn rect less its padding, {x, y, w, h} in canvas px).
_TEXTS_JS = r"""
<script>
const E = [];
addEventListener('error', e => E.push(String(e.message)));
window.addEventListener('load', () => setTimeout(() => {
  const out = {plots: []};
  const seen = new Set();
  const rect = (rv) => { const r = rv && rv._rect; if (!r) return null;
    const p = r.padding || {left: 0, right: 0, top: 0, bottom: 0};
    return {x: r.sx - r.anchor.x * r.width + p.left,
      y: r.sy - r.anchor.y * r.height + p.top,
      w: r.width - p.left - p.right, h: r.height - p.top - p.bottom}; };
  const visit = (v) => {
    if (v == null || seen.has(v)) return;
    seen.add(v);
    if (v.frame && v.model && v.model.above !== undefined) {
      const rvs = v.computed_renderer_views || [];
      const of = (m) => rvs.find(q => q.model === m) || null;
      const texts = {};
      for (const s of ["above", "below"]) for (const m of v.model[s]) {
        const t = m.tags || [];
        if (t[0] === "dash_textbox" && t.length > 1) {
          texts[t[1]] = rect(of(m)); } }
      if (v._title) { texts.title = rect(of(v._title)); }
      const b = v.frame.bbox;
      out.plots.push({frame: [b.left, b.top, b.width, b.height], texts,
        canvas: [v.canvas.bbox.width, v.canvas.bbox.height]});
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  for (const v of Object.values(Bokeh.index)) visit(v);
  parent.postMessage('DASHPROBE' + JSON.stringify(
    Object.assign(out, {E, W: innerWidth})), '*');
}, 3000));
</script>
"""


def _chrome_texts(mode, go):
    """{width: the one figure's _TEXTS_JS answer, with the page's
    errors}, for economist graph options *go*."""
    import responsive_probe
    if responsive_probe.find_chrome() is None:
        pytest.skip("headless Chrome is not installed (set DASH_CHROME)")
    spec = _spec(go)
    if mode == "saved":
        page = tp._standalone_page(spec)[2]
    else:
        from bokeh.embed import file_html
        from bokeh.resources import INLINE
        page = file_html(tp._served(spec)[0], INLINE, "served")
    mp = pytest.MonkeyPatch()
    mp.setattr(responsive_probe, "PROBE_JS", _TEXTS_JS)
    try:
        got = responsive_probe.measure_many(page, _WIDTHS)
    finally:
        mp.undo()
    out = {}
    for w in _WIDTHS:
        assert len(got[w]["plots"]) == 1, got[w]
        out[w] = dict(got[w]["plots"][0], errors=got[w]["E"])
    return out


# ---------------------------------------------------------------------------
# S3 batch 17: economist's `yesno title_span', `subtitle_span' and
# `caption_span' place those texts on the whole graph region, as span does
# ---------------------------------------------------------------------------

#: The three texts beside a left y axis (economist_truth.json B_yalt).
_THREE_ALT = dict(_THREE, yscale="alt")


def _span_titles(fig):
    """{option: span item} of the figure's title, subtitle and caption
    Titles that the span hook places."""
    by_model = {id(m): k for k, m in _texts(fig).items()}
    out = {}
    for c in fig.js_property_callbacks.get(
            "change:" + dr._DASH_SPAN_KEYS[0], []):
        if getattr(c, "code", None) != dr._DASH_SPAN_JS:
            continue
        for it in c.args.get("items", []):
            if it[1] == "title" and id(it[0]) in by_model:
                out[by_model[id(it[0])]] = list(it)
    return out


class TestTheSchemesSpan:
    """economist's `yesno title_span', `subtitle_span' and `caption_span'
    are yes: twoway places the title, subtitle and caption on the whole
    graph region, as their span suboption does, and the note on the plot
    region (economist_truth.json B_yalt, B_pos, B_pc against B_span); with
    the keys no (a scheme that includes economist, B_keyoff) or nospan
    (B_nospan) on the plot region.  dash read none of the keys: beside a
    left y axis its left texts started 40.5 px right of twoway's at 384
    px."""

    def test_twoways_span(self):
        """The fixture: beside a left y axis the three texts start their
        2.2-unit margin in from the graph region's left, as span puts them
        (B_yalt, B_span), and their margin in from the plot region's left
        with the keys no or nospan (B_keyoff, B_nospan); placed right they
        end their margin in from the graph region's right and centred they
        are centred on the graph (B_pos, B_pc), where the plot region ends
        and is centred elsewhere; the note's box ends at the plot region's
        right edge (B_all)."""
        for name, edge in (("B_yalt", "graph"), ("B_span", "graph"),
                           ("B_keyoff", "plot"), ("B_nospan", "plot")):
            c = _BANDS[name]
            u, gx = _unit(c), c["plotregion"][0]
            x0 = 3.5 * u if edge == "graph" else gx
            assert gx - 3.5 * u > 100, (name, c["plotregion"])
            for k in _KEYS3.values():
                assert c[k]["anchor"] == "start", (name, k)
                assert (c[k]["x"] - x0) / u == pytest.approx(
                    2.2, abs=0.01), (name, k, c[k])
        c = _BANDS["B_pos"]
        u, (px, _y, pw, _h) = _unit(c), c["plotregion"]
        gw = c["graph"][0]
        assert gw - 3.5 * u - (px + pw) > 100, c["plotregion"]
        for k in _KEYS3.values():
            assert c[k]["anchor"] == "end", k
            assert (gw - 3.5 * u - c[k]["x"]) / u == pytest.approx(
                2.2, abs=0.01), (k, c[k])
        c = _BANDS["B_pc"]
        (px, _y, pw, _h) = c["plotregion"]
        assert abs(px + pw / 2.0 - c["graph"][0] / 2.0) > 50
        for k in _KEYS3.values():
            assert c[k]["anchor"] == "middle", k
            assert c[k]["x"] == pytest.approx(c["graph"][0] / 2.0, abs=0.1)
        c = _BANDS["B_all"]
        nb, (px, _y, pw, _h) = c["note_box"], c["plotregion"]
        assert nb[0] + nb[2] == pytest.approx(px + pw, abs=0.05)

    def test_scheme_reads_the_keys(self):
        """SchemeParser.text_span: economist's three keys are yes, and a
        scheme without them (s2color) has none."""
        assert dr.SchemeParser("economist").text_span == {
            "title": True, "subtitle": True, "caption": True}
        assert dr.SchemeParser("s2color").text_span == {
            "title": False, "subtitle": False, "caption": False}

    @pytest.mark.parametrize("mode", MODES)
    def test_model(self, mode, tmp_path, monkeypatch):
        """Under economist the title, subtitle and caption Titles are
        placed by the span hook, each with its 2.2-unit margin on its item
        (left, right or centred as placed), and the note is not; nospan
        and a scheme with the keys no leave each on the plot region."""
        got = _span_titles(_sfig(mode, dict(_THREE_ALT, note='"The note"')))
        assert sorted(got) == sorted(_KEYS3), got
        for k, it in got.items():
            assert (it[2], it[3]) == (
                "below" if k == "caption" else "above", "left"), (k, it)
            assert it[6] == pytest.approx(2.2), (k, it)
        for k, it in _span_titles(_sfig(mode, _THREE_POS)).items():
            assert (it[3], it[6]) == ("right", pytest.approx(2.2)), (k, it)
        pc = _span_titles(_sfig(mode, _THREE_PC))
        assert sorted(pc) == sorted(_KEYS3), pc
        assert {it[3] for it in pc.values()} == {"center"}, pc
        nospan = {"title": '"T", nospan', "subtitle": '"S", nospan',
                  "caption": '"C", nospan', "yscale": "alt"}
        assert _span_titles(_sfig(mode, nospan)) == {}
        monkeypatch.chdir(tmp_path)
        (tmp_path / "w17esp.scheme").write_text(
            "#include economist\nyesno title_span no\n"
            "yesno subtitle_span no\nyesno caption_span no\n",
            encoding="utf-8")
        off = _sfig(mode, _THREE_ALT, scheme="w17esp")
        assert _span_titles(off) == {}
        for k, m in _texts(off).items():
            assert (m.align, m.offset) == ("left", pytest.approx(
                2.2 * _U, abs=0.01)), (k, m.align, m.offset)

    @pytest.mark.release
    @pytest.mark.parametrize("mode", MODES)
    def test_pixels(self, mode):
        """In Chrome at 384, 600 and 1000 px: beside a left y axis each
        text starts where twoway's does, its margin in from the graph
        region's left (B_yalt), within 1 px; placed right it ends where
        twoway's does (B_pos), centred it is centred where twoway's is
        (B_pc), and with nospan it starts its margin in from the frame's
        left (B_nospan).  The canvas's left is the graph margin's inner
        edge (the page's CSS padding)."""
        cases = (("B_yalt", _THREE_ALT, "start"), ("B_pos", _THREE_POS, "end"),
                 ("B_pc", _THREE_PC, "middle"))
        for case, go, anchor in cases:
            c = _BANDS[case]
            m = 3.5 * _unit(c)
            got = _chrome_texts(mode, go)
            for w in _WIDTHS:
                p = got[w]
                assert p["errors"] == [], (case, w, p)
                for k, fk in _KEYS3.items():
                    r = p["texts"][k]
                    x = {"start": r["x"], "end": r["x"] + r["w"],
                         "middle": r["x"] + r["w"] / 2.0}[anchor]
                    assert x == pytest.approx(
                        _tw_px(c[fk]["x"] - m, w), abs=1.0), (case, w, k, p)
        c = _BANDS["B_nospan"]
        got = _chrome_texts(mode, {"title": '"T", nospan',
                                   "subtitle": '"S", nospan',
                                   "caption": '"C", nospan',
                                   "yscale": "alt"})
        for w in _WIDTHS:
            p = got[w]
            assert p["errors"] == [], (w, p)
            for k, fk in _KEYS3.items():
                assert p["texts"][k]["x"] - p["frame"][0] == pytest.approx(
                    _tw_px(c[fk]["x"] - c["plotregion"][0], w), abs=1.0), \
                    (w, k, p)


# ---------------------------------------------------------------------------
# PIC-7 (PIC-8): the range, spike, drop-line and paired-coordinate lines
# take linestyle p#other; rarea's outline takes p#area
# ---------------------------------------------------------------------------

#: The types whose shaft twoway strokes at linestyle p#other (measured:
#: economist_truth.json widths -- 0.8 under economist's pother thick, 2.6
#: under wt45's pother vvthick, 0.3 under s2color, for every one).
_OTHER = ("rspike", "rcap", "rcapsym", "rline", "rconnected", "pcspike",
          "pccapsym", "pcarrow", "pcbarrow", "spike", "dropline")

_TW = _TRUTH["widths"]


def _tw_parts(scheme, ptype):
    """(shaft, heads, markers): sets of twoway's drawn widths in relative
    units -- the shaft the line, path or area outline drawn fewest times
    (a clipped, inside-aligned outline draws half its SVG width), the
    heads the other lines, the markers the circles."""
    st = _TW[scheme][ptype]["strokes"]
    n_min = min(s[2] for s in st if s[0] in ("line", "path", "use"))
    shaft, heads, marks = set(), set(), set()
    for tag, rs, n, clipped in st:
        rs = round(rs / 2.0 if clipped else rs, 3)
        if tag == "circle":
            marks.add(rs)
        elif n == n_min:
            shaft.add(rs)
        else:
            heads.add(rs)
    return shaft, heads, marks


def _dash_parts(fig):
    """(shaft, heads, markers): sets of dash's drawn widths in relative
    units (px / 3.84) of the layer's glyphs."""
    import test_scheme_linewidth as tsl
    shaft, heads, marks = set(), set(), set()
    for r in tsl.drawn_renderers(fig):
        g = getattr(r, "glyph", None)
        w = getattr(g, "line_width", None)
        if isinstance(w, bool) or not isinstance(w, (int, float)):
            continue
        rs = round(float(w) / 3.84, 3)
        if "dash-arrowhead" in (r.tags or []):
            heads.add(rs)
        elif type(g).__name__ in ("Line", "Segment", "MultiLine"):
            shaft.add(rs)
        elif type(g).__name__ == "Scatter":
            marks.add(rs)
    return shaft, heads, marks


def _one_layer(ptype):
    import test_scheme_linewidth as tsl
    return tsl._layers(ptype)[:1]


@pytest.fixture
def wd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "wt45.scheme").write_text(_TRUTH["schemes"]["wt45"],
                                          encoding="utf-8")
    return tmp_path


class TestEconomistWidths:

    def test_twoway_draws_p_other(self):
        """The fixture: every listed type's shaft at pother, under
        economist (thick, 0.8), wt45 (vvthick, 2.6) and s2color (p, 0.3);
        rarea's outline at parea (0.2, wt45's vthin 0.15, s2color's p)."""
        want = {"economist": 0.8, "wt45": 2.6, "s2color": 0.3}
        for s, w in want.items():
            for t in _OTHER:
                assert _tw_parts(s, t)[0] == {w}, (s, t)
        assert {s: _tw_parts(s, "rarea")[0] for s in want} == {
            "economist": {0.2}, "wt45": {0.15}, "s2color": {0.3}}

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("ptype", _OTHER + ("rarea",))
    @pytest.mark.parametrize("scheme", ("economist", "wt45", "s2color"))
    def test_type(self, wd, mode, ptype, scheme):
        """dash's shaft (rarea's bound lines) at twoway's drawn width,
        within 0.05 relative units, saved and served."""
        import test_scheme_linewidth as tsl
        fig = tsl._figure(mode, wd, _one_layer(ptype), scheme)
        [want] = _tw_parts(scheme, ptype)[0]
        got = _dash_parts(fig)[0]
        assert got and all(abs(g - want) <= 0.05 for g in got), (got, want)

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("ptype", ("rcapsym", "rconnected", "pccapsym",
                                       "pcarrow", "pcbarrow", "dropline"))
    def test_heads_and_markers(self, wd, mode, ptype):
        """The heads and marker outlines keep p# (1.2 under economist),
        as twoway draws them."""
        import test_scheme_linewidth as tsl
        fig = tsl._figure(mode, wd, _one_layer(ptype), "economist")
        _s, heads, marks = _dash_parts(fig)
        _t, tw_heads, tw_marks = _tw_parts("economist", ptype)
        if tw_heads:
            assert heads and all(abs(h - 1.2) <= 0.05 for h in heads), heads
        if tw_marks:
            assert marks and all(abs(m - 1.2) <= 0.05 for m in marks), marks


class TestTheOtherChain:

    def test_chain(self, wd):
        """`linewidth p#other' -> `pother' -> `p#' -> `p': a user scheme
        with only `linewidth pother vthick' draws every plot's other line
        vthick, and `linewidth p2other' beats it on plot 2 alone;
        `linewidth p#area' -> `parea' -> `p#' for rarea's outline."""
        tr = dr.OptionTranslator.translate_lwidth
        (wd / "oc1.scheme").write_text(
            "#include s2color\nlinewidth pother vthick\n", encoding="utf-8")
        sp = dr.SchemeParser("oc1")
        assert [sp.plot_line_width(i, "other") for i in range(15)] == \
            [tr("vthick")] * 15
        assert sp.plot_line_width(0, "") == sp.default_line_width
        (wd / "oc2.scheme").write_text(
            "#include s2color\nlinewidth p1 thick\nlinewidth p2other thin\n"
            "linewidth p3area vvthick\nlinewidth parea vthin\n",
            encoding="utf-8")
        sp = dr.SchemeParser("oc2")
        assert sp.plot_line_width(0, "other") == tr("thick")
        assert sp.plot_line_width(1, "other") == tr("thin")
        assert sp.plot_line_width(2, "other") == sp.default_line_width
        assert sp.p_area_line_widths[0] == tr("vthin")
        assert sp.p_area_line_widths[2] == tr("vvthick")
        assert len(sp.p_area_line_widths) == 15
        econ = dr.SchemeParser("economist")
        assert econ.plot_line_width(0, "other") == tr("thick")
        assert econ.p_area_line_widths[0] == tr("thin")

    def test_help(self):
        """dash.sthlp's scheme-file width sentence names the other stub
        and the types that take it."""
        with open(_HELP, encoding="utf-8") as fh:
            text = fh.read()
        para = " ".join(_between(text, "whose stub is the plot type's",
                                 "a bar's outline stops at").split())
        assert "{cmd:other} for the range, spike, drop-line and " \
            "paired-coordinate lines" in para
        assert "{cmd:area} for an area outline and {cmd:rarea}'s" in para
