"""test_legend_box.py -- the legend's box and its key texts' text boxes,
as twoway draws them (WP-43 section 43-03: LT-2, LT-3, LT-6, LT-7,
LT-10).

LT-2: twoway's ``legend(nobox)`` and ``legend(box)`` are the key texts'
textbox options (legend_options.sthlp): nobox leaves the legend as the
default draws it, box frames each key's text; neither touches the region
box, which only the scheme and region() draw.

Ground truth: test/fixtures/legend_box_truth.json, written by
scripts/extract_legend_box_truth.do from twoway's SVG export (SVG user
units, 720 per inch; three scatters; s2color unless the row says).
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402
import test_legend_geometry as G  # noqa: E402

MODES = ("saved", "served")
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


def _key_frames(key):
    """The rects of row *key* that hold one key text's anchor and no
    other: twoway's frame round each key text (fill and line)."""
    texts = [t for t in TRUTH[key]["texts"] if t["text"] in KEYS]
    out = []
    for r in _rects(key):
        # A line is drawn inside the fill: up to half its width in.
        inside = [t for t in texts if r[0] - 15 <= t["x"] <= r[2] + 1
                  and r[1] <= t["y"] <= r[3] + 1]
        if len(inside) == 1:
            out.append(r)
    return out


def _legend_region(key):
    """The legend's region box (fill and line) of row *key*: the rects
    holding every key text."""
    texts = [t for t in TRUTH[key]["texts"] if t["text"] in KEYS]
    return [r for r in _rects(key)
            if all(r[0] <= t["x"] <= r[2] and r[1] <= t["y"] <= r[3]
                   for t in texts)]


class TestTheFixture:

    def test_complete(self):
        meta = TRUTH["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source", "base", "units"):
            assert meta.get(k), k
        assert meta["source"] == "scripts/extract_legend_box_truth.do"
        for k, row in TRUTH.items():
            if k != "_meta":
                assert row["rc"] == 0, (k, row["lines"])

    def test_nobox_is_the_default(self):
        """nobox draws the default; box and box nobox frame each key text
        and leave the region box (s2color and stcolor)."""
        for sfx in ("", "_st"):
            ctl = TRUTH["ctl" + sfx]
            assert TRUTH["nobox" + sfx]["rects"] == ctl["rects"]
            assert TRUTH["nobox" + sfx]["texts"] == ctl["texts"]
            assert _legend_region("box" + sfx) == _legend_region("ctl" + sfx)
            assert len(_key_frames("box" + sfx)) == 2 * len(KEYS)
        assert _key_frames("box_nobox") == _key_frames("box")


@pytest.mark.parametrize("mode", MODES)
class TestNobox:

    @pytest.mark.parametrize("scheme", ["s2color", "stcolor"])
    def test_changes_nothing(self, mode, scheme):
        """legend(nobox) and legend(box): the region box's line and fill
        are the default's (legend_box_truth.json nobox, box)."""
        _f, ref, _ = G._fig_legend(mode, G.THREE, "", scheme=scheme)
        for opt in ("nobox", "box"):
            _f, lg, caught = G._fig_legend(mode, G.THREE, opt,
                                           scheme=scheme)
            assert lg.border_line_color == ref.border_line_color, opt
            assert lg.background_fill_color == ref.background_fill_color, \
                opt
            assert lg.padding == ref.padding, opt
            assert not [w for w in caught if opt in w], caught


class TestTheRegionIsOpaque:
    """S3 batch 17: twoway draws the legend's region fill and line opaque
    (legend_box_truth.json ctl, ctl_st, reg_lstyle_p1: no opacity in their
    style).  dash left Bokeh's own line alpha 0.5 and fill alpha 0.95: its
    box was 0.5 px off twoway's height (25.33 px against 24.85 at 528 x
    384, measured in headless Chrome), but its half-drawn line read as
    fill, so the image pairs legend-pos-1e400, legend-pos-1e308 and
    legend-box-height read a box 4 px taller."""

    def test_the_fixture(self):
        for key in ("ctl", "ctl_st", "reg_lstyle_p1"):
            boxes = _legend_region(key)
            assert boxes, key
            for r in boxes:
                assert "opacity" not in r[4], (key, r)

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("scheme", ["s2color", "stcolor"])
    def test_drawn_opaque(self, mode, scheme):
        for opt in ("", 'region(fcolor("255 0 255"))', "position(12)"):
            _f, lg, _ = G._fig_legend(mode, G.THREE, opt, scheme=scheme)
            assert lg.border_line_alpha == 1.0, (opt, scheme)
            assert lg.background_fill_alpha == 1.0, (opt, scheme)


# ---------------------------------------------------------------------------
# LT-3: the key texts' textbox options
# ---------------------------------------------------------------------------

def _frame_of(key, text):
    """``(fill rect, line rect, text)`` of twoway's frame round the key
    text *text* in row *key*."""
    t = [x for x in TRUTH[key]["texts"] if x["text"] == text][0]
    fr = [r for r in _key_frames(key) if r[0] - 15 <= t["x"] <= r[2]
          and r[1] <= t["y"] <= r[3] + 1]
    fill = [r for r in fr if "fill:none" not in r[4]]
    line = [r for r in fr if "fill:none" in r[4]]
    return (fill[0] if fill else None), (line[0] if line else None), t


def _style(r, name):
    for kv in r[4].split(";"):
        if kv.startswith(name + ":"):
            return kv.split(":", 1)[1].lower()
    return None


def _sheet(lg, tag="dash_legend_keytext"):
    return "".join(ss.css for ss in lg.stylesheets
                   if tag in (getattr(ss, "tags", None) or []))


def _font_pt(lg):
    return dr.OptionTranslator.css_to_pt(lg.label_text_font_size)


def _em(css, prop, rule="label"):
    """The em value of *prop* in the key-text sheet's label rule (or
    its ::before rule), or None."""
    import re
    sel = ".bk-label::before{" if rule == "before" else ".bk-label{"
    i = css.find(sel)
    if i < 0:
        return None
    body = css[i + len(sel):css.index("}", i)]
    for decl in body.split(";"):
        if decl.startswith(prop + ":"):
            return decl.split(":", 1)[1]
    return None


class TestKeyTextFixture:

    def test_measured(self):
        """The fixture's facts the drawing follows: the frame is the
        text's extent, one text size high (baseline - 0.85 size to + 0.15),
        no margin by default, the line inside, in the scheme's text box
        fill; justification() moves no text; alignment() moves the text,
        not its frame; margin(large) is 8 units each side; linegap(5)
        adds 5 units to the line pitch; a dashed lpattern() draws no
        line."""
        f, line, t = _frame_of("box", "Mileage (mpg)")
        assert abs(f[0] - t["x"]) < 0.01
        assert abs((f[3] - f[1]) - t["size"]) < 0.05
        assert abs((t["y"] - f[1]) / t["size"] - 0.85) < 0.01
        assert _style(f, "fill") == "#d9e6eb"
        assert _style(line, "stroke") == "#000000"
        f, _l, _t = _frame_of("box_st", "Mileage (mpg)")
        assert _style(f, "fill") == "#ffffff"
        for k in ("just_right", "just_center"):
            for a, b in zip(TRUTH[k]["texts"], TRUTH["cols1"]["texts"]):
                if a["text"] in KEYS:
                    w = {"start": 0, "middle": 0.5, "end": 1}[a["anchor"]]
                    assert a["y"] == b["y"]
        ctl_y = [t["y"] for t in TRUTH["ctl"]["texts"] if t["text"] in KEYS]
        for k, d in (("align_top", -15.09), ("align_bottom", -15.09),
                     ("align_middle", 0.0), ("align_baseline", 14.97)):
            ys = [t["y"] for t in TRUTH[k]["texts"] if t["text"] in KEYS]
            assert all(abs(y - c - d) < 0.05 for y, c in zip(ys, ctl_y)), k
        assert _frame_of("box_align_top", "Price")[0] == \
            _frame_of("box", "Price")[0]
        f, _l, t = _frame_of("box_margin_large", "Price")
        assert abs((t["x"] - f[0]) - 8 * 28.8) < 0.2
        assert abs((f[3] - f[1]) - t["size"] - 16 * 28.8) < 0.2
        two = [t["y"] for t in TRUTH["linegap5"]["texts"]
               if t["text"] in ("Mileage", "(mpg)")]
        assert abs((two[1] - two[0]) - 99.99 - 5 * 28.8) < 0.2
        _f, line, _t = _frame_of("box_lpattern", "Price")
        assert _style(line, "stroke-opacity") == "0.00"


@pytest.mark.parametrize("mode", MODES)
class TestKeyText:

    @pytest.mark.parametrize("opt", [
        "box", "bcolor(gs14)", "box bcolor(gs14)", "box fcolor(red)",
        "box bfcolor(red)", "box lcolor(red) lwidth(thick)",
        "box lpattern(dash)", "justification(right)", "alignment(top)",
        "margin(large)", "linegap(5)", "tstyle(heading)"])
    def test_no_note(self, mode, opt):
        """Every key-text textbox option is drawn: no note names it."""
        _f, _lg, caught = G._fig_legend(mode, G.THREE, opt)
        assert not [w for w in caught if "not implemented" in w
                    or "legend(" in w], caught

    def test_native(self, mode):
        """tstyle(heading) sizes and colours the key texts in the
        scheme's heading style, size() and color() winning; justification()
        changes nothing (twoway's key text box is its text's width)."""
        sch = dr.SchemeParser.resolve_or_fallback("s2color", "test")
        size, colour = sch.textbox_style("heading")
        _f, lg, _ = G._fig_legend(mode, G.THREE, "tstyle(heading)")
        assert _font_pt(lg) == pytest.approx(
            dr.OptionTranslator.css_to_pt(size), abs=0.01)
        assert lg.label_text_color == colour
        _f, small, _ = G._fig_legend(mode, G.THREE,
                                     "tstyle(heading) size(small)")
        _f, ref, _ = G._fig_legend(mode, G.THREE, "size(small)")
        assert small.label_text_font_size == ref.label_text_font_size
        _f, j, _ = G._fig_legend(mode, G.THREE, "cols(1) justification(right)")
        assert _sheet(j) == ""

    @pytest.mark.parametrize("opt,fill,line", [
        ("box", "#d9e6eb", "#000000"),
        ("box bcolor(gs14)", "#e0e0e0", "#e0e0e0"),
        ("box fcolor(red)", "#ff0000", "#000000"),
        ("box lcolor(red)", "#d9e6eb", "#ff0000"),
        ("holes(1) cols(1) box", "#d9e6eb", "#000000")])
    def test_frames(self, mode, opt, fill, line):
        """box frames every key text behind it, in the scheme's text box
        fill and line or bcolor()/fcolor()/lcolor() (legend_box_truth.json
        box, box_bcolor, box_fcolor, holes_box)."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, opt)
        css = _sheet(lg)
        assert _em(css, "background-color", "before") == fill
        assert line in (_em(css, "outline", "before") or "")
        assert _em(css, "z-index", "before") == "-1"

    def test_frame_line(self, mode):
        """lwidth(thick) lines the frame inside at thick's width; a
        dashed lpattern() draws no line (box_lcolor, box_lpattern)."""
        T = dr.OptionTranslator
        _f, lg, _ = G._fig_legend(mode, G.THREE, "box lwidth(thick)")
        css = _sheet(lg)
        w = float(_em(css, "outline", "before").split()[0][:-2])
        want = T.translate_lwidth("thick", None, 4.0) / (
            _font_pt(lg) * T.PX_PER_PT)
        assert w == pytest.approx(want, rel=0.01)
        assert _em(css, "outline-offset", "before") == "-%s" % \
            _em(css, "outline", "before").split()[0]
        _f, lg, _ = G._fig_legend(mode, G.THREE, "box lpattern(dash)")
        assert _em(_sheet(lg), "outline", "before") is None

    @pytest.mark.parametrize("scheme,fill", [("stcolor", "#ffffff")])
    def test_scheme_fill(self, mode, scheme, fill):
        _f, lg, _ = G._fig_legend(mode, G.THREE, "box", scheme=scheme)
        assert _em(_sheet(lg), "background-color", "before") == fill

    def test_no_frame_without_box(self, mode):
        """bcolor() without box draws nothing (bcolor_only)."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, "bcolor(gs14)")
        assert "::before" not in _sheet(lg)

    def test_margin_reserved(self, mode):
        """margin(large) pads every key text 8 units a side, in em of
        the key text, so the keys and the box grow as twoway's do
        (box_margin_large); without box too (margin_large)."""
        T = dr.OptionTranslator
        for opt in ("margin(large)", "box margin(large)"):
            _f, lg, _ = G._fig_legend(mode, G.THREE, opt)
            em = 8 * T.PT_PER_RS / _font_pt(lg)
            pad = _em(_sheet(lg), "padding").split()
            assert [float(p[:-2]) for p in pad] == pytest.approx([em] * 4,
                                                                 rel=0.01)

    @pytest.mark.parametrize("opt,shift", [
        ("alignment(top)", -0.151), ("alignment(bottom)", -0.151),
        ("alignment(baseline)", 0.1497), ("alignment(middle)", None)])
    def test_alignment(self, mode, opt, shift):
        """alignment() moves the text by its measured share of the text
        size (align_top/_bottom up, align_baseline down, middle the
        default); with box the frame stays (box_align_top)."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, opt)
        css = _sheet(lg)
        if shift is None:
            assert _em(css, "top") is None
        else:
            assert float(_em(css, "top")[:-2]) == pytest.approx(shift,
                                                                abs=0.002)
        _f, lg, _ = G._fig_legend(mode, G.THREE, "box " + opt)
        if shift is not None:
            css = _sheet(lg)
            assert "%.4gem" % (-shift) in _em(css, "top", "before")

    def test_linegap(self, mode):
        """linegap(5) spreads a key text's lines 5 units further than
        the text size (linegap5)."""
        T = dr.OptionTranslator
        _f, lg, _ = G._fig_legend(mode, G.THREE, "linegap(5)")
        want = 1.0 + 5 * T.PT_PER_RS / _font_pt(lg)
        assert float(_em(_sheet(lg), "line-height")) == pytest.approx(
            want, rel=0.001)

    def test_linegap_between_lines_only(self, mode):
        """S3 batch 7 (D80): linegap(5) adds its gap between a key text's
        lines only, so the label takes back half of it at each end (a
        negative margin-block), and a one-line text keeps its height
        (legend_keyrow_truth.json lg5_cols1 == s_cols1; lg5_two_cols1)."""
        T = dr.OptionTranslator
        _f, lg, _ = G._fig_legend(mode, G.THREE, "linegap(5)")
        half = 5 * T.PT_PER_RS / _font_pt(lg) / 2
        assert _em(_sheet(lg), "margin-block") == "%.4gem" % -half
        _f, lg, _ = G._fig_legend(mode, G.THREE, "margin(large)")
        assert _em(_sheet(lg), "margin-block") is None

    def test_by_cell(self, mode):
        """by()'s legend cell carries the key-text sheet."""
        figs = G.tp._figures_in(mode, G.tp._spec(
            G.THREE, {"scheme": "s2color"},
            {"by": "foreign", "legend": "box"}))[0]
        from bokeh.models import Legend
        cells = [m for f in figs for m in f.select({"type": Legend})
                 if str(m.name or "").endswith("_key")]
        assert cells and all("::before" in _sheet(c) for c in cells)

    def test_key_row_one_em(self, mode):
        """S3 batch 3 (D80): every series legend sets each key text's line
        box to one em (its dash_legend_keyrow sheet), so a key row is its
        text's lines one text size each, as twoway's (cols1, cols1_large,
        two_line); linegap()'s line-height, in the key-text sheet after
        it, still wins; by()'s legend cell copies it."""
        def tags(lg):
            return [(getattr(ss, "tags", None) or [""])[0]
                    for ss in lg.stylesheets]
        for opt in ("", "box", "linegap(5)"):
            _f, lg, _ = G._fig_legend(mode, G.THREE, opt)
            assert _sheet(lg, "dash_legend_keyrow") == \
                ".bk-grid .bk-item .bk-label{line-height:1;}"
            t = tags(lg)
            assert t.count("dash_legend_keyrow") == 1, t
            if opt:
                assert t.index("dash_legend_keyrow") < \
                    t.index("dash_legend_keytext"), t
        figs = G.tp._figures_in(mode, G.tp._spec(
            G.THREE, {"scheme": "s2color"}, {"by": "foreign"}))[0]
        from bokeh.models import Legend
        cells = [m for f in figs for m in f.select({"type": Legend})
                 if str(m.name or "").endswith("_key")]
        assert cells and all("line-height:1" in _sheet(
            c, "dash_legend_keyrow") for c in cells)


# ---------------------------------------------------------------------------
# S3 batch 7 (D80): a key row's height under symysize()
# ---------------------------------------------------------------------------

def _row_texts(key):
    """twoway's key texts in legend_keyrow_truth.json row *key*, top to
    bottom, as (text, y)."""
    return sorted(((t["text"], t["y"]) for t in ROWS[key]["texts"]
                   if t["anchor"] == "start"), key=lambda t: t[1])


def _row_box(key):
    """The legend's white fill below the plot region in row *key*."""
    row = ROWS[key]
    (box,) = [r for r in row["rects"] if r["style"] == "fill:#FFFFFF"
              and r["y"] > row["plot"]["bottom"]]
    return box


def _key_rule(lg, n, part, prop):
    """Item *n*'s (1-based) *prop* in the key-box sheet's *part* rule
    (glyph or label), None for none."""
    import re
    m = re.search(r"nth-child\(%d\) \.bk-%s\{([^}]*)\}" % (n, part),
                  _sheet(lg, "dash_legend_keybox"))
    for decl in (m.group(1).split(";") if m else ()):
        if decl.startswith(prop + ":"):
            return decl.split(":", 1)[1]
    return None


def _trimmed(lg):
    """The items (1-based) whose canvas adds nothing to their row."""
    return [n for n in range(1, len(lg.items) + 1)
            if _key_rule(lg, n, "glyph", "margin-block") == "-5000px"]


#: One relative unit in fixture SVG units; s2color's text and row gap.
_U, _TEXT, _GAP = 28.8, 99.99, 1.3888 * 28.8


class TestKeyRowSymysizeFixture:

    def test_measured(self):
        """twoway's marker key row is its text's height whatever
        symysize() says (6 and 20: the legend as cols(1)'s), and a marker
        larger than the text its marker's size (msize(*5): 5 times the
        outline's centre line, 44.06); a line or area key row is
        symysize() high (6 units); in a legend of both each row is its
        own key's (legend_keyrow_truth.json)."""
        base = _row_texts("s_cols1")
        for k in ("s_cols1_symy6", "s_cols1_symy20"):
            assert _row_texts(k) == base, k
            assert _row_box(k) == _row_box("s_cols1"), k
        for k in ("l_cols1_symy6", "a_cols1_symy6"):
            ys = [y for _t, y in _row_texts(k)]
            for a, b in zip(ys, ys[1:]):
                assert abs((b - a) - (6 * _U + _GAP)) < 0.2, k
        ys = [y for _t, y in _row_texts("m_cols1_symy6")]
        for a, b in zip(ys, ys[1:]):
            assert abs((b - a) - (_TEXT / 2 + _GAP + 3 * _U)) < 0.2
        ys = [y for _t, y in _row_texts("s_cols1_msz5")]
        assert abs((ys[1] - ys[0]) - (5 * 44.06 / 2 + _GAP + _TEXT / 2)) \
            < 0.5
        assert abs((ys[2] - ys[1]) - (_TEXT + _GAP)) < 0.05
        ys = [y for _t, y in _row_texts("m_cols1_msz5")]
        assert abs((ys[1] - ys[0]) - (5 * 44.06 / 2 + _GAP + 3 * _U)) < 0.5
        assert abs((ys[2] - ys[1]) - (3 * _U + _GAP + _TEXT / 2)) < 0.2

    def test_measured_beside_a_large_marker(self):
        """S3 batch 11 (D80): beside a marker five times its size (220.3
        units) a line or area key's row is symysize() high whatever the
        marker -- 172.8 under symysize(6), the text's 99.99 at the
        default, 576 under symysize(20) -- and the marker's row its size;
        in two columns or one row a row is its tallest key's, the marker's
        beside a line or area in its row, symysize()'s for a row of a line
        or area alone; the line is centred on its text (35.03 units above
        the baseline) and the area is symysize() high, centred there
        (legend_keyrow_truth.json, D80 batch 11 rows)."""
        mk = 5 * 44.06 / 2
        for k in ("m_cols1_msz5", "a_cols1_msz5"):
            ys = [y for _t, y in _row_texts(k)]
            assert abs((ys[1] - ys[0]) - (mk + _GAP + 3 * _U)) < 0.5, k
            assert abs((ys[2] - ys[1]) - (3 * _U + _GAP + _TEXT / 2)) < 0.2
        for k in ("m_cols1_msz5_def", "a_cols1_msz5_def"):
            ys = [y for _t, y in _row_texts(k)]
            assert abs((ys[1] - ys[0]) - (mk + _GAP + _TEXT / 2)) < 0.5, k
            assert abs((ys[2] - ys[1]) - (_TEXT + _GAP)) < 0.05, k
        ys = [y for _t, y in _row_texts("m_cols1_msz5_symy20")]
        assert abs((ys[1] - ys[0]) - (mk + _GAP + 10 * _U)) < 0.5
        assert abs((ys[2] - ys[1]) - (10 * _U + _GAP + _TEXT / 2)) < 0.2
        # cols(2): the line beside the marker in its row; alone in its own.
        ys = sorted({y for _t, y in _row_texts("m_cols2_msz5")})
        assert abs((ys[1] - ys[0]) - (mk + _GAP + _TEXT / 2)) < 0.5
        for k in ("m_cols2_msz5_b", "a_cols2_msz5_b"):
            ys = sorted({y for _t, y in _row_texts(k)})
            assert abs((ys[1] - ys[0]) - (mk + _GAP + 3 * _U)) < 0.5, k
        # rows(1): the row is the marker's, symysize()'s without it.
        for k in ("m_rows1_msz5", "a_rows1_msz5"):
            assert abs(_row_box(k)["h"] - _row_box("m_rows1")["h"]
                       - (2 * mk - 6 * _U)) < 0.5, k
        for k, n in (("m_cols1_msz5", "Price"), ("m_rows1_msz5", "Price"),
                     ("m_cols2_msz5_b", "Price")):
            row = ROWS[k]
            (ln,) = [e for e in row["svg_lines"]
                     if e["style"].startswith("stroke:#90353B")
                     or (k == "m_cols2_msz5_b"
                         and e["style"].startswith("stroke:#55752F"))]
            (y,) = [t["y"] for t in row["texts"] if t["text"] == n]
            assert abs(y - ln["y1"] - 35.03) < 0.05, k
        for k, n in (("a_cols1_msz5", "Price"), ("a_rows1_msz5", "Price"),
                     ("a_cols2_msz5_b", "Price")):
            row = ROWS[k]
            (y,) = [t["y"] for t in row["texts"] if t["text"] == n]
            (box,) = [r for r in row["rects"] if r["w"] == 374.34
                      and r["style"].startswith("fill:#")]
            assert abs(box["h"] - 6 * _U) < 0.1, k
            assert abs(y - (box["y"] + box["h"] / 2) - 35.03) < 0.05, k


@pytest.mark.parametrize("mode", MODES)
class TestKeyRowSymysize:
    """S3 batch 7 (D80): symysize() does not grow a marker key's row: a
    legend of markers is as tall as its tallest marker, and in a legend
    whose canvas is taller (a line or area key's symysize(), a larger
    marker) each marker's canvas is trimmed to its marker
    (``margin-block`` in the key-box sheet), so its row is its text's or
    its marker's height (legend_keyrow_truth.json)."""

    def test_markers(self, mode):
        _f, lg, _ = G._fig_legend(mode, G.THREE, "cols(1) symysize(6)")
        assert lg.glyph_height == lg.glyph_width == 7
        assert "margin-block" not in _sheet(lg, "dash_legend_keybox")

    def test_lines(self, mode):
        _f, lg, _ = G._fig_legend(mode, [G._ln(), G._ln("price"),
                                         G._ln("rep")], "cols(1) symysize(6)")
        assert lg.glyph_height == G._px(6) == 23
        assert "margin-block" not in _sheet(lg, "dash_legend_keybox")

    def test_mixed(self, mode):
        """A line key's symysize(6) canvas: the markers' rows are their
        texts'; at the default symysize() nothing is trimmed."""
        plots = [G._sc(), G._ln("price"), G._sc("rep")]
        _f, lg, _ = G._fig_legend(mode, plots, "cols(1) symysize(6)")
        assert lg.glyph_height == 23
        assert _trimmed(lg) == [1, 3]
        assert _key_rule(lg, 1, "label", "min-height") is None
        _f, lg, _ = G._fig_legend(mode, plots, "cols(1)")
        assert _trimmed(lg) == []

    def test_large_marker(self, mode):
        """msize(*5): its row is its marker's size (a least height of its
        size in em of the key text), the other markers' their texts'."""
        fig, lg, _ = G._fig_legend(mode, [G._sc(msize="*5"), G._sc("price"),
                                          G._sc("rep")], "cols(1)")
        g = G.drawn_renderers(fig)[0].glyph
        assert lg.glyph_height == int(round(g.size + g.line_width)) > 13
        assert _trimmed(lg) == [1, 2, 3]
        fs = _font_pt(lg) * dr.OptionTranslator.PX_PER_PT
        assert float(_key_rule(lg, 1, "label", "min-height")[:-2]) == \
            pytest.approx(g.size / fs, abs=0.001)
        assert _key_rule(lg, 2, "label", "min-height") is None

    def test_line_or_area_beside_a_large_marker(self, mode):
        """S3 batch 11 (D80): beside a marker five times its size a line
        or an area key's canvas adds nothing to its row, which is
        symysize()'s height or its text's when that is larger (a least
        height of symysize() in em of the key text), and the canvas is
        clipped to that row, so an area is drawn no taller than it
        (legend_keyrow_truth.json m_cols1_msz5, a_cols1_msz5,
        m_cols1_msz5_def, a_cols1_msz5_def)."""
        area = G.plot_for("area", {}, yvar="price", xvar="weight")
        for mid in (G._ln("price"), area):
            plots = [G._sc(msize="*5"), mid, G._sc("rep")]
            _f, lg, _ = G._fig_legend(mode, plots, "cols(1) symysize(6)")
            gh, sy = lg.glyph_height, G._px(6)
            assert gh > sy == 23
            assert _trimmed(lg) == [1, 2, 3]
            fs = _font_pt(lg) * dr.OptionTranslator.PX_PER_PT
            assert float(_key_rule(lg, 2, "label", "min-height")[:-2]) == \
                pytest.approx(sy / fs, abs=0.001)
            assert _key_rule(lg, 2, "glyph", "clip-path") == \
                "inset(%.4g%% 0%%)" % (100.0 * (gh - sy) / 2 / gh)
            # The default symysize(), 13 px, is under the text: the row
            # is the text's, the clip to it.
            _f, lg, _ = G._fig_legend(mode, plots, "cols(1)")
            gh = lg.glyph_height
            assert _trimmed(lg) == [1, 2, 3]
            assert _key_rule(lg, 2, "label", "min-height") is None
            fs = _font_pt(lg) * dr.OptionTranslator.PX_PER_PT
            assert G._px(3.4722) < fs
            assert _key_rule(lg, 2, "glyph", "clip-path") == \
                "inset(%.4g%% 0%%)" % (100.0 * (gh - fs) / 2 / gh)

    def test_by_cell(self, mode):
        """by()'s legend cell carries the trims."""
        figs = G.tp._figures_in(mode, G.tp._spec(
            [G._sc(), G._ln("price"), G._sc("rep")], {"scheme": "s2color"},
            {"by": "foreign", "legend": "cols(1) symysize(6)"}))[0]
        from bokeh.models import Legend
        cells = [m for f in figs for m in f.select({"type": Legend})
                 if str(m.name or "").endswith("_key")]
        assert cells and all(_trimmed(c) == [1, 3] for c in cells)


# ---------------------------------------------------------------------------
# LT-6: the legend's layout and region style sub-options
# ---------------------------------------------------------------------------

def _region_box(key):
    """The legend's fill rect in row *key* (the smallest filled rect
    holding every key text), as (x0, y0, x1, y1)."""
    rs = [r for r in _legend_region(key) if "fill:none" not in r[4]]
    return min(rs, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]))[:4] \
        if rs else None


def _layout_decl(lg, prop):
    css = _sheet(lg, "dash_legend_layout")
    i = css.find(":host{")
    if i < 0:
        return None
    for d in css[i + 6:css.index("}", i)].split(";"):
        if d.startswith(prop + ":"):
            return d.split(":", 1)[1]
    return None


class TestLayoutFixture:

    def test_measured(self):
        """style(column) is cols(1); style(bogus) is noted and drawn as
        the default; width(60) and height(30) make the box 60 and 30
        units plus its margins (1.2 units a side), the keys centred in
        it; xoffset(5) moves the box 5 units right, yoffset(5) 5 up, the
        plot region unmoved; showindex writes "n:" before each key text;
        region(style(none)) draws no box; region(lstyle(p1)) lines it
        #1A476F at medium; lalign(outside) draws the line outside the
        fill, inside is the default."""
        assert TRUTH["style_column"]["rects"] == TRUTH["cols1"]["rects"]
        assert TRUTH["style_bogus"]["rects"] == TRUTH["ctl"]["rects"]
        assert any("legendstyle" in ln for ln in TRUTH["style_bogus"]["lines"])
        b0 = _region_box("ctl")
        bw = _region_box("width60")
        bh = _region_box("height30")
        assert abs((bw[2] - bw[0]) - (60 + 2.4) * 28.8) < 0.5
        assert abs((bh[3] - bh[1]) - (30 + 2.4) * 28.8) < 0.5
        assert abs((bw[0] + bw[2]) / 2 - (b0[0] + b0[2]) / 2) < 0.5
        bx, by = _region_box("xoff5"), _region_box("yoff5")
        assert abs((bx[0] - b0[0]) - 5 * 28.8) < 0.1
        assert abs((b0[1] - by[1]) - 5 * 28.8) < 0.2
        for k in ("xoff5", "yoff5"):
            assert TRUTH[k]["plot"] == TRUTH["ctl"]["plot"]
        texts = [t["text"] for t in TRUTH["showindex"]["texts"]
                 if ":" in t["text"]]
        assert texts == ["1:Mileage (mpg)", "2:Price",
                         "3:Turn circle (ft.)"]
        # Only the graph region's outline holds the keys.
        assert [r for r in _legend_region("reg_style_none")
                if r[2] - r[0] < 3900] == []
        line = [r for r in _legend_region("reg_lstyle_p1")
                if "fill:none" in r[4] and r[2] - r[0] < 3900][0]
        assert _style(line, "stroke") == "#1a476f"
        assert _style(line, "stroke-width") == "8.64"
        out = [r for r in _rects("reg_thick_out") if "fill:none" in r[4]
               and "23.04" in r[4]][0]
        inn = [r for r in _rects("reg_thick_in") if "fill:none" in r[4]
               and "23.04" in r[4]][0]
        assert abs((inn[0] - out[0]) - 23.04) < 0.05
        assert _rects("reg_thick_in") == _rects("reg_thick")


@pytest.mark.parametrize("mode", MODES)
class TestLayout:

    def test_style(self, mode):
        """style(column) lays the keys in one column; style(default) is
        the default; style(bogus) is noted with twoway's words."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, "style(column)")
        assert lg.ncols == 1 and lg.nrows == 3
        _f, lg, caught = G._fig_legend(mode, G.THREE, "style(default)")
        assert lg.ncols == 2 and not caught
        _f, lg, caught = G._fig_legend(mode, G.THREE, "style(bogus)")
        assert lg.ncols == 2
        assert any("named style bogus not found in class legendstyle"
                   in w for w in caught), caught

    def test_width_height(self, mode):
        """width(60) and height(30): the box's least size is the size
        plus its margins, the keys centred, in px at the 4-inch reference
        times the width scale's factor."""
        T = dr.OptionTranslator
        _f, lg, caught = G._fig_legend(mode, G.THREE, "width(60) height(30)")
        assert not [w for w in caught if "legend(" in w], caught
        pad = lg.padding
        w = 60 * T.PT_PER_RS * T.PX_PER_PT + 2 * pad
        h = 30 * T.PT_PER_RS * T.PX_PER_PT + 2 * pad
        assert _layout_decl(lg, "min-width") == \
            "calc(%.4gpx * var(--dash-k, 1))" % w
        assert _layout_decl(lg, "min-height") == \
            "calc(%.4gpx * var(--dash-k, 1))" % h
        assert _layout_decl(lg, "justify-content") == "center"
        assert _layout_decl(lg, "box-sizing") == "border-box"

    def test_offset(self, mode):
        """xoffset(5) moves the box 5 units right, yoffset(5) 5 up."""
        T = dr.OptionTranslator
        u = 5 * T.PT_PER_RS * T.PX_PER_PT
        _f, lg, _ = G._fig_legend(mode, G.THREE, "xoffset(5) yoffset(5)")
        assert _layout_decl(lg, "translate") == (
            "calc(%.4gpx * var(--dash-k, 1)) calc(%.4gpx * var(--dash-k, 1))"
            % (u, -u))

    def test_showindex(self, mode):
        _f, lg, _ = G._fig_legend(mode, G.THREE, "showindex")
        assert [G._text(i) for i in lg.items][:2] == ["1:mpg", "2:price"]

    @pytest.mark.parametrize("case", ["none", "lstyle", "outside", "inside"])
    def test_region_styles(self, mode, case):
        T = dr.OptionTranslator
        _f, ref, _ = G._fig_legend(mode, G.THREE, "region(lwidth(thick))")
        opt = {"none": "region(style(none))",
               "lstyle": "region(lstyle(p1))",
               "outside": "region(lwidth(thick) lalign(outside))",
               "inside": "region(lwidth(thick) lalign(inside))"}[case]
        _f, lg, caught = G._fig_legend(mode, G.THREE, opt)
        assert not [w for w in caught if "legend(" in w], caught
        if case == "none":
            assert lg.border_line_color is None
            assert lg.background_fill_color is None
        elif case == "lstyle":
            assert lg.border_line_color == "#1a476f"
            assert lg.border_line_width == pytest.approx(
                T.translate_lwidth("medium", None, 4.0))
        elif case == "outside":
            assert lg.padding == ref.padding + round(lg.border_line_width)
        else:
            assert lg.padding == ref.padding

    def test_by_cell(self, mode):
        """by()'s legend cell carries the layout sheet."""
        figs = G.tp._figures_in(mode, G.tp._spec(
            G.THREE, {"scheme": "s2color"},
            {"by": "foreign", "legend": "xoffset(5)"}))[0]
        from bokeh.models import Legend
        cells = [m for f in figs for m in f.select({"type": Legend})
                 if str(m.name or "").endswith("_key")]
        assert cells and all("translate" in _sheet(c, "dash_legend_layout")
                             for c in cells)


# ---------------------------------------------------------------------------
# S3 batch 7 (D80): legend(style(zyx2)), the scheme's zyx2 grid, gaps and
# key size (legendstyle-zyx2.style)
# ---------------------------------------------------------------------------

#: The seven scheme keys legendstyle-zyx2.style reads in place of the
#: legend_* keys, and the gsize ones among them.
_ZYX2_KEYS = ("zyx2rows", "zyx2cols", "zyx2rowgap", "zyx2colgap",
              "zyx2legend_key_gap", "zyx2legend_key_xsize",
              "zyx2legend_key_ysize")
_ZYX2_GSIZE = _ZYX2_KEYS[2:]


def _gsize_units(v):
    lad = dr.OptionTranslator._GSIZE_RS
    return float(lad[v]) if v in lad else float(v)


class TestZyx2Fixture:

    def test_measured(self):
        """style(zyx2) is one column at the scheme's zyx2 gaps and key
        size: under s2color its key texts one text size apart (zyx2rowgap
        zero) and the box 19.93 units (the key gap's tiny against vsmall)
        narrower than cols(1)'s; under stcolor (zyx2rowgap tiny) cols(1)'s
        rows; cols(2), keygap() and rowgap() win; a line key is vhuge
        (9.7222 units) wide and medium (3.8194) high, its row 110.02
        units apart (legend_box_truth.json style_zyx2*,
        legend_keyrow_truth.json l_zyx2, a_zyx2, l_zyx2_st)."""
        def pitch(rows, key):
            ys = sorted(t["y"] for t in rows[key]["texts"]
                        if t["anchor"] == "start")
            return [round(b - a, 2) for a, b in zip(ys, ys[1:])]
        assert pitch(TRUTH, "style_zyx2") == [99.99, 100.0]
        w = _region_box("cols1")[2] - _region_box("cols1")[0]
        z = _region_box("style_zyx2")[2] - _region_box("style_zyx2")[0]
        assert abs((w - z) - (2.0833 - 1.3888) * 28.8) < 0.1
        assert pitch(TRUTH, "style_zyx2_st") == pitch(TRUTH, "cols1_st")
        assert pitch(TRUTH, "style_zyx2_kg") == [186.37, 186.38]
        assert pitch(TRUTH, "style_zyx2_c2") == [0.0, 100.0]
        assert pitch(ROWS, "l_zyx2") == [110.02, 110.01]
        assert pitch(ROWS, "l_zyx2_st") == [168.75, 168.75]
        key = [r for r in ROWS["a_zyx2"]["rects"] if abs(r["h"] - 110) < 0.2]
        assert len(key) == 3
        assert all(abs(r["w"] - 9.7222 * 28.8) < 0.1 for r in key)
        assert all(abs(r["h"] - 3.8194 * 28.8) < 0.2 for r in key)
        lb, zb = _row_box("l_cols1"), _row_box("l_zyx2")
        assert abs((lb["w"] - zb["w"])
                   - (13 - 9.7222 + 2.0833 - 1.3888) * 28.8) < 0.1

    def test_scheme_truth(self):
        """scheme_truth.json carries the zyx2 keys of every scheme, as
        Stata's files set them: s2color's, and zyx2rowgap tiny under
        stcolor, stmono1 and stmono2."""
        names = [k for k in SCHEMES if k != "_meta"]
        assert len(names) == 26
        assert tuple(SCHEMES["s2color"][k] for k in _ZYX2_KEYS) == (
            0, 1, "zero", "large", "tiny", "vhuge", "medium")
        for n in names:
            assert SCHEMES[n]["zyx2rowgap"] in ("zero", "tiny"), n
        for n in ("stcolor", "stmono1", "stmono2"):
            assert SCHEMES[n]["zyx2rowgap"] == "tiny", n


class TestZyx2Scheme:

    @pytest.mark.parametrize("name", sorted(k for k in SCHEMES
                                            if k != "_meta"))
    def test_parsed(self, name):
        """Every shipped scheme file carries the zyx2 keys, and
        SchemeParser and the legend's chrome read them as the fixture
        says."""
        sp = dr.SchemeParser.resolve_or_fallback(name, "test")
        e = SCHEMES[name]
        assert (sp.zyx2rows, sp.zyx2cols) == (e["zyx2rows"], e["zyx2cols"])
        for k in _ZYX2_GSIZE:
            assert sp._props.get("gsize " + k) == e[k], (name, k)
            assert getattr(sp, k) == pytest.approx(_gsize_units(e[k])), k
        chrome = dr._dash_scheme_chrome(sp)
        assert all(chrome[k] == getattr(sp, k) for k in _ZYX2_KEYS)

    def test_fallback(self):
        """A scheme without them, and the last-resort fallback, read
        s2color's."""
        sp = dr.SchemeParser.fallback()
        assert tuple(getattr(sp, k) for k in _ZYX2_KEYS) == pytest.approx(
            (0, 1, 0.0, 4.8611, 1.3888, 9.7222, 3.8194))


@pytest.mark.parametrize("mode", MODES)
class TestZyx2:
    """style(zyx2) lays the keys out as legendstyle-zyx2.style does:
    the scheme's zyx2rows and zyx2cols, zyx2rowgap, zyx2colgap,
    zyx2legend_key_gap and zyx2legend_key_xsize/ysize in place of the
    legend_* keys, rows(), cols() and the size options winning."""

    def test_markers(self, mode):
        _f, lg, caught = G._fig_legend(mode, G.THREE, "style(zyx2)")
        assert not [w for w in caught if "zyx2" in w or "legend(" in w], \
            caught
        assert (lg.ncols, lg.nrows) == (1, 3)
        assert lg.spacing == 0
        assert lg.label_standoff == G._px(1.3888) == 5

    def test_lines(self, mode):
        lines = [G._ln(), G._ln("price"), G._ln("rep")]
        _f, lg, _ = G._fig_legend(mode, lines, "style(zyx2)")
        assert (lg.glyph_width, lg.glyph_height) == (
            G._px(9.7222), G._px(3.8194)) == (37, 15)
        _f, lg, _ = G._fig_legend(mode, lines, "style(zyx2) symxsize(5)")
        assert lg.glyph_width == G._px(5)

    def test_options_win(self, mode):
        _f, lg, _ = G._fig_legend(mode, G.THREE, "style(zyx2) cols(2)")
        assert (lg.ncols, lg.nrows) == (2, 2)
        _f, lg, _ = G._fig_legend(mode, G.THREE,
                                  "style(zyx2) keygap(5) rowgap(3)")
        assert (lg.label_standoff, lg.spacing) == (G._px(5), G._px(3))
        _f, lg, _ = G._fig_legend(mode, G.THREE, "style(zyx2) style(default)")
        assert (lg.ncols, lg.spacing, lg.label_standoff) == (
            2, G._px(1.3888), G._px(2.0833))

    def test_stcolor(self, mode):
        _f, lg, _ = G._fig_legend(mode, G.THREE, "style(zyx2)",
                                  scheme="stcolor")
        assert (lg.ncols, lg.spacing, lg.label_standoff) == (
            1, G._px(1.3888), G._px(1.3888))


# ---------------------------------------------------------------------------
# LT-7: bexpand (measured; not drawn -- BUGS.md, no route under D69)
# ---------------------------------------------------------------------------

class TestBexpandFixture:

    def test_measured(self):
        """title("T", box bexpand) and note("N", box bexpand) span the
        plot region, height and plot region unchanged; legend(bexpand)
        below the plot spans it less 1.2 units a side; at 3 o'clock
        (stcolor) it widens the legend and narrows the plot region."""
        for k, box in (("t_bexpand", "t_box"), ("n_bexpand", "n_box")):
            pr = TRUTH[k]["plot"]
            fills = [r for r in _rects(k) if "#D9E6EB" in r[4].upper()
                     and "fill:none" not in r[4]]
            assert len(fills) == 1
            f = fills[0]
            assert abs(f[0] - pr["left"]) < 0.05
            assert abs(f[2] - pr["right"]) < 0.05
            f0 = [r for r in _rects(box) if "#D9E6EB" in r[4].upper()
                  and "fill:none" not in r[4]][0]
            assert abs((f[3] - f[1]) - (f0[3] - f0[1])) < 0.05
            assert TRUTH[k]["plot"] == TRUTH[box]["plot"]
        b = _region_box("bexpand")
        pr = TRUTH["bexpand"]["plot"]
        assert abs((b[0] - pr["left"]) - 1.2 * 28.8) < 0.1
        assert abs((pr["right"] - b[2]) - 1.2 * 28.8) < 0.1
        assert TRUTH["bexpand"]["plot"] == TRUTH["ctl"]["plot"]
        st = _region_box("bexpand_st")
        st0 = _region_box("ctl_st")
        assert (st[2] - st[0]) > 2 * (st0[2] - st0[0])
        assert TRUTH["bexpand_st"]["plot"]["right"] < \
            TRUTH["ctl_st"]["plot"]["right"] - 1000


def test_bexpand_help_item():
    """dash.sthlp documents LT-7 (D72) as item 16 of Differences from
    twoway, with the measured box (t_bexpand) and the stcolor legend's
    growth (bexpand_st against ctl_st: 1305.6 units)."""
    help_path = os.path.join(os.path.dirname(_HERE), "dash.sthlp")
    with open(help_path, encoding="utf-8") as fh:
        text = fh.read()
    a = text.index("{marker bexpand}")
    item = text[a:text.index("{marker subcommands}", a)]
    assert a > text.index("{marker differences}")
    assert "{phang2}16.  {ul:bexpand is not drawn.}" in item
    pr = TRUTH["t_bexpand"]["plot"]
    assert "(%.1f\n    to %.1f units" % (pr["left"], pr["right"]) in item
    grow = TRUTH["ctl_st"]["plot"]["right"] - TRUTH["bexpand_st"]["plot"][
        "right"]
    assert abs(grow - (2265 - 959)) < 1
    assert "from 959 to 2265 units" in item


@pytest.mark.parametrize("mode", G.MODES)
class TestBexpandNamed:
    """LT-7 documented (ruling D72, 05nov2026): dash does not draw bexpand
    on title(), subtitle(), note(), caption() or legend() and names it in
    the note, where it was taken in silence (twoway widens the box to the
    plot region: t_bexpand, n_bexpand, bexpand, bexpand_st; and moves a
    justified text to its edge: scratch probes, title("T", bexpand
    justification(left)) at x 408 against 2078.6 without bexpand).
    nobexpand, which draws twoway's default, stays silent."""

    @pytest.mark.parametrize("opt", ["title", "subtitle", "note",
                                     "caption", "t1title"])
    @pytest.mark.parametrize("sub", ["box bexpand", "bexpand"])
    def test_title_family(self, mode, opt, sub):
        import test_textbox_placement as tp
        _f, caught = tp._fig(mode, {opt: '"T", %s' % sub})
        named = [str(w) for w in caught if "not implemented" in str(w)
                 and "bexpand" in str(w)]
        assert len(named) == 1 and ("%s()" % opt) in named[0], caught

    def test_title_nobexpand_silent(self, mode):
        import test_textbox_placement as tp
        _f, caught = tp._fig(mode, {"title": '"T", box nobexpand'})
        assert not [w for w in caught if "bexpand" in str(w)], caught

    def test_legend(self, mode):
        _fig, _lg, caught = G._fig_legend(mode, G.TWO, "bexpand")
        named = [str(w) for w in caught if "not implemented" in str(w)
                 and "bexpand" in str(w)]
        assert len(named) == 1 and "legend()" in named[0], caught
        _fig, _lg, caught = G._fig_legend(mode, G.TWO, "nobexpand")
        assert not [w for w in caught if "bexpand" in str(w)], caught


# ---------------------------------------------------------------------------
# LT-10: every marginstyle form; the legend's region margin per side
# ---------------------------------------------------------------------------

_U = 28.8          # SVG units a Stata unit
_PXU = 2.88 * 4.0 / 3.0   # px a Stata unit at dash's 4-inch reference


class TestMarginsFixture:

    def test_measured(self):
        """A margin form sets the sides it names over the default:
        title("T", box margin(l=20)) widens the box by 20 less the
        default's 0.6 units, margin(1 2 3 4) sets all four, margin(l+5)
        adds 5; legend(region(margin(l=20))) widens the box by 20 less
        1.2 units, region(margin(1 20 1 1)) by 21 less 2.4 and is 0.4
        units shorter."""
        def fill(k):
            return [r for r in _rects(k) if "#D9E6EB" in r[4].upper()
                    and "fill:none" not in r[4]][0]
        w0 = fill("t_box")[2] - fill("t_box")[0]
        assert abs((fill("t_margin_l20")[2] - fill("t_margin_l20")[0]) - w0
                   - 19.4 * _U) < 0.2
        assert abs((fill("t_margin_lplus")[2] - fill("t_margin_lplus")[0])
                   - w0 - 5 * _U) < 0.2
        f4 = fill("t_margin_4")
        assert abs((f4[2] - f4[0]) - (w0 - 1.2 * _U + 3 * _U)) < 0.2
        b0, bl, b4 = (_region_box(k) for k in ("ctl", "rm_l20", "rm_1_20"))
        assert abs((bl[2] - bl[0]) - (b0[2] - b0[0]) - 18.8 * _U) < 0.2
        assert abs((b4[2] - b4[0]) - (b0[2] - b0[0]) - 18.6 * _U) < 0.2
        assert abs((b4[3] - b4[1]) - (b0[3] - b0[1]) + 0.4 * _U) < 0.2


@pytest.mark.parametrize("mode", MODES)
class TestMargins:

    @pytest.mark.parametrize("form,sides", [
        ("l=20", (20, 0.6, 0.6, 0.6)), ("1 2 3 4", (1, 2, 3, 4)),
        ("l+5", (5.6, 0.6, 0.6, 0.6))])
    def test_textbox_forms(self, mode, form, sides):
        """title("T", box margin(<form>)): read, no note; the Title's
        padding is each side in px (left, right, bottom, top)."""
        fig, caught = G._build(mode, [G._sc()], go={
            "title": '"T", box margin(%s)' % form})
        assert not [w for w in caught if "margin" in w], caught
        p = fig.title.padding
        got = (p["left"], p["right"], p["bottom"], p["top"])
        assert got == tuple(int(round(s * _PXU)) for s in sides)

    def test_legend_four_sides(self, mode):
        """region(margin(l=20)) and region(margin(1 20 1 1)): the
        legend's padding is (left, right, top, bottom), each side kept."""
        _f, lg, caught = G._fig_legend(mode, G.THREE, "region(margin(l=20))")
        assert not [w for w in caught if "margin" in w], caught
        assert lg.padding == (int(round(20 * _PXU)), 5, 5, 5)
        _f, lg, _ = G._fig_legend(mode, G.THREE, "region(margin(1 20 1 1))")
        assert lg.padding == (int(round(_PXU)), int(round(20 * _PXU)),
                              int(round(_PXU)), int(round(_PXU)))
        _f, lg, _ = G._fig_legend(mode, G.THREE, "region(margin(zero))")
        assert lg.padding == 0

    def test_legend_sides_scale(self, mode):
        """scale(1.5) multiplies each side of a four-sided padding."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, "region(margin(l=20))",
                                  go={"scale": "1.5"})
        assert lg.padding == tuple(int(round(v * 1.5)) for v in
                                   (int(round(20 * _PXU)), 5, 5, 5))

    def test_text_margin(self, mode):
        """text(30 3000 "Peak", box margin(l=10)): read, no note; the
        Label's left padding is 10 units (x_box_ml10)."""
        import test_added_text as tat
        caught = []
        spec = tat._spec([tat._at(30, 3000, ["Peak"], "box margin(l=10)")])
        (fig,) = tat._figs(spec, mode, None, caught)
        assert not [w for w in caught if "margin" in str(w)], caught
        (lab,) = tat._labels(fig)
        assert lab.padding["left"] >= int(round(10 * _PXU))


# ---------------------------------------------------------------------------
# S3 batch 3: bmargin() per side (BUGS.md "legend(bmargin()) and a title's
# bmargin() keep only the largest side; twoway reserves each side")
# ---------------------------------------------------------------------------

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


class TestBmarginFixture:

    def test_measured(self):
        """twoway's bmargin() sets each side it names over the legend's
        box margin (s2color's small, 1.2 units a side) and reserves each:
        across its panel the plot region gives way by the sides' change
        (bmargin(t=20) below the plot: 18.8 units, the box unmoved;
        b=20: the box 18.8 up), and the box moves by the change of the
        sides it faces -- half the difference when centred
        (bmargin(l=20): 9.4 units right), the whole of a side it is
        anchored to (pos(5) bmargin(r=20): 18.8 left); inside the plot
        region (ring(0), pos(0)) only the box moves.  scale(1.5) makes
        the reservation 1.5 times (bm_t20_sc)."""
        want = {
            "bm_t20": ((0, 0, -18.8, 0), (0, 0)),
            "bm_b20": ((0, 0, -18.8, 0), (0, -18.8)),
            "bm_l20": ((0, 0, 0, 0), (9.4, 0)),
            "bm_4": ((0, 0, -12.6, 0), (-9.5, -3.8)),
            "p3_bm_t20": ((0, 0, 0, 0), (0, 9.4)),
            "p3_bm_r20": ((0, -18.8, 0, 0), (-18.8, 0)),
            "p3_bm_l20": ((0, -18.8, 0, 0), (0, 0)),
            "p2_bm_l20": ((0, -18.8, 0, 0), (0, 0)),
            "p5_bm_r20": ((0, 0, 0, 0), (-18.8, 0)),
            "p5_bm_t20": ((0, 0, -18.8, 0), (0, 0)),
            "p7_bm_l20": ((0, 0, 0, 0), (18.8, 0)),
            "p9_bm_r20": ((18.8, 0, 0, 0), (0, 0)),
            "p12_bm_b20": ((0, 0, 0, 18.8), (0, 0)),
            "p1_bm_t20": ((0, 0, 0, 18.8), (0, 18.8)),
            "r0_bm": ((0, 0, 0, 0), (9.4, 0)),
            "r0_p5_bm": ((0, 0, 0, 0), (-18.8, -8.8)),
            "r0_p11_bm": ((0, 0, 0, 0), (18.8, 8.8)),
            "pos0_bm": ((0, 0, 0, 0), (9.4, -4.4)),
        }
        for row, base, _opt in _BM_ROWS:
            sides, move = _bm_twoway(row, base)
            ws, wm = want[row]
            assert all(abs(a - b) < 0.02 for a, b in zip(sides, ws)), (
                row, sides)
            assert all(abs(a - b) < 0.02 for a, b in zip(move, wm)), (
                row, move)
            assert TRUTH[row]["lines"] == [], row
        # scale(1.5): the gap between the x axis title and the box grows
        # by 1.5 times bm_t20's 18.8 units over 1.5 times ctl's gap.
        def gap(k):
            xt = [t for t in TRUTH[k]["texts"] if t["text"] == "Weight (lbs.)"]
            return _region_box(k)[1] - xt[0]["y"]
        assert abs(gap("bm_t20_sc") - 1.5 * gap("ctl")
                   - 1.5 * 18.8 * _U) < 1.0


def _bm_translate(lg):
    """The layout sheet's translate, in 4-inch px (0, 0 for none)."""
    import re
    got = _layout_decl(lg, "translate")
    if got is None:
        return 0.0, 0.0
    vals = [float(v) for v in re.findall(r"calc\((-?[0-9.e+-]+)px", got)]
    assert len(vals) == 2, got
    return tuple(vals)


def _bm_bokeh(fig, lg, lg0):
    """Where BokehJS 3.8 and 3.9 put *lg* against *lg0* (the same legend
    without bmargin()): its panel is the box plus two margins across it,
    so the plot region gives way by twice the margin's change; a box
    anchored to an edge (a location's left, right, top or bottom) sits
    the margin from it, a centred one in the middle; then the layout
    sheet's translate.  Returns the plot region's sides (left, right,
    bottom, top; y down) and the box's move (dx, dy), in px."""
    side = next((s for s in ("below", "above", "left", "right")
                 if lg in list(getattr(fig, s))), "center")
    loc = str(lg.location)
    loc = {"top": "top_center", "bottom": "bottom_center",
           "left": "center_left", "right": "center_right",
           "center": "center_center"}.get(loc, loc)
    vy, hx = loc.split("_")
    dm = lg.margin - lg0.margin
    tx, ty = _bm_translate(lg)
    tx0, ty0 = _bm_translate(lg0)
    plot = {"below": (0, 0, -2 * dm, 0), "above": (0, 0, 0, 2 * dm),
            "left": (2 * dm, 0, 0, 0), "right": (0, -2 * dm, 0, 0),
            "center": (0, 0, 0, 0)}[side]
    face = {"left": dm, "right": -dm, "top": dm, "bottom": -dm,
            "center": 0}
    dx = face[hx] if side not in ("left", "right") else (
        dm if side == "left" else -dm)
    dy = face[vy] if side not in ("above", "below") else (
        dm if side == "above" else -dm)
    # BokehJS's own offset, measured in headless Chrome (3.8 and 3.9): a
    # box above or below the plot sits lower by the margin's change
    # times 1 - its y anchor, one on the left further left by the change
    # times its x anchor.
    if side in ("above", "below"):
        dy += dm * {"top": 1.0, "center": 0.5}.get(vy, 0.0)
    elif side == "left":
        dx -= dm * {"center": 0.5, "right": 1.0}.get(hx, 0.0)
    return plot, (dx + tx - tx0, dy + ty - ty0)


@pytest.mark.parametrize("mode", MODES)
class TestBmargin:

    @pytest.mark.parametrize("row,base,opt", _BM_ROWS,
                             ids=[r[0] for r in _BM_ROWS])
    def test_sides(self, mode, row, base, opt):
        """legend(bmargin()): no note, and the panel BokehJS lays out
        and the box it places reserve each side as twoway does, within
        1 px at dash's 4-inch reference."""
        base_opt = {"ctl": "", "p3": "pos(3)", "p2": "pos(2) cols(1)",
                    "p5": "pos(5) cols(1)", "p7": "pos(7) cols(1)",
                    "p9": "pos(9) cols(1)", "p12": "pos(12)",
                    "p1": "pos(1) cols(1)", "r0": "ring(0)",
                    "r0_p5": "ring(0) pos(5) cols(1)",
                    "r0_p11": "ring(0) pos(11) cols(1)",
                    "pos0": "pos(0) cols(1)"}[base]
        fig, lg, caught = G._fig_legend(mode, G.THREE, opt)
        _f0, lg0, _ = G._fig_legend(mode, G.THREE, base_opt)
        assert not [w for w in caught if "bmargin" in w or "margin" in w], \
            caught
        plot, move = _bm_bokeh(fig, lg, lg0)
        tw_plot, tw_move = _bm_twoway(row, base)
        assert all(abs(a - b * _PXU) <= 1.0 for a, b in zip(plot, tw_plot)), \
            (plot, [v * _PXU for v in tw_plot])
        assert all(abs(a - b * _PXU) <= 1.0 for a, b in zip(move, tw_move)), \
            (move, [v * _PXU for v in tw_move])

    def test_scale(self, mode):
        """scale(1.5) multiplies the margin and the box's move."""
        _f, lg, _ = G._fig_legend(mode, G.THREE, "bmargin(b=20)")
        _f, lg2, _ = G._fig_legend(mode, G.THREE, "bmargin(b=20)",
                                   go={"scale": "1.5"})
        assert abs(lg2.margin - 1.5 * lg.margin) <= 1
        (x1, y1), (x2, y2) = _bm_translate(lg), _bm_translate(lg2)
        assert y1 < 0 and abs(y2 - 1.5 * y1) <= 0.5 and x1 == x2 == 0

    def test_offset_adds(self, mode):
        """xoffset() and yoffset() add to bmargin()'s move."""
        T = dr.OptionTranslator
        u = 5 * T.PT_PER_RS * T.PX_PER_PT
        _f, lg, _ = G._fig_legend(mode, G.THREE, "bmargin(l=20)")
        _f, lg2, _ = G._fig_legend(mode, G.THREE,
                                   "bmargin(l=20) xoffset(5) yoffset(5)")
        (x1, y1), (x2, y2) = _bm_translate(lg), _bm_translate(lg2)
        assert abs(x2 - x1 - u) < 0.01 and abs(y2 - y1 + u) < 0.01


#: (row, baseline row, graph option, value): the title family's
#: bmargin() without box (legend_box_truth.json): twoway draws each as
#: without it.
_TBM_PLAIN = [
    ("t_bm_t20", "t_plain", "title", '"T", bmargin(t=20)'),
    ("t_bm_b20", "t_plain", "title", '"T", bmargin(b=20)'),
    ("t_bm_5", "t_plain", "title", '"T", bmargin(5 5 5 5)'),
    ("t_bm_large", "t_plain", "title", '"T", bmargin(large)'),
    ("t_bm_l40", "t_plain", "title", '"T", bmargin(l=40)'),
    ("c_bm_t20", "c_plain", "caption", '"C", bmargin(t=20)'),
    ("c_bm_b20", "c_plain", "caption", '"C", bmargin(b=20)'),
    ("n_bm_t20", "n_plain", "note", '"N", bmargin(t=20)'),
    ("l1_bm_r20", "l1_plain", "l1title", '"L", bmargin(r=20)'),
]

#: (row, baseline row, graph option, value, the two sides across its
#: panel in units): with box twoway reserves both.
_TBM_BOX = [
    ("t_box_bm_tb", "t_box", "title", '"T", box bmargin(t=20 b=10)', 30),
    ("t_box_bm_t20", "t_box", "title", '"T", box bmargin(t=20)', 20),
    ("c_box_bm_tb", "c_box", "caption", '"C", box bmargin(t=10 b=20)', 30),
    ("l1_box_bm", "l1_box", "l1title", '"L", box bmargin(l=10 r=20)', 30),
]


class TestTitleBmarginFixture:

    def test_measured(self):
        """Without box, twoway's bmargin() on title(), caption(), note()
        and l1title() draws the graph as without it; with box the plot
        region gives way by both sides across the box's panel (30 units
        for t=20 b=10) and the box sits its far side from the edge."""
        for row, base, _o, _v in _TBM_PLAIN:
            a, b = dict(TRUTH[row]), dict(TRUTH[base])
            a.pop("command"), b.pop("command")
            assert a == b, row
        for row, base, _o, _v, n in _TBM_BOX:
            pa, pb = TRUTH[base]["plot"], TRUTH[row]["plot"]
            moved = sum(abs(pb[s] - pa[s]) for s in pa) / _U
            assert abs(moved - n) < 0.02, (row, moved)


def _title_model(fig, option, text):
    from bokeh.models import Title
    ms = [fig.title] + [m for s in ("above", "below", "left", "right")
                        for m in getattr(fig, s)]
    return [m for m in ms if isinstance(m, Title)
            and str(m.text) == text][0]


@pytest.mark.parametrize("mode", MODES)
class TestTitleBmargin:

    @pytest.mark.parametrize("row,base,option,value", _TBM_PLAIN,
                             ids=[r[0] for r in _TBM_PLAIN])
    def test_without_box(self, mode, row, base, option, value):
        """Without box: no note, and the box's room is the plain one's."""
        text = value[1]
        fig, caught = G._build(mode, [G._sc()], go={option: value})
        fig0, _ = G._build(mode, [G._sc()], go={option: '"%s"' % text})
        assert not [w for w in caught if "margin" in w], caught
        m, m0 = _title_model(fig, option, text), _title_model(
            fig0, option, text)
        assert (m.standoff, m.padding) == (m0.standoff, m0.padding)

    @pytest.mark.parametrize("row,base,option,value,n", _TBM_BOX,
                             ids=[r[0] for r in _TBM_BOX])
    def test_box_reserves_both_sides(self, mode, row, base, option, value,
                                     n):
        """With box: the box's room grows by both sides across its panel
        (the standoff), within 1 px and the part of Bokeh's line box
        over the size that the plain box's standoff, clamped at 0, could
        not take back (_DASH_TITLE_LINE_EXCESS)."""
        text = value[1]
        fig, caught = G._build(mode, [G._sc()], go={option: value})
        fig0, _ = G._build(mode, [G._sc()],
                           go={option: '"%s", box' % text})
        assert not [w for w in caught if "margin" in w], caught
        m, m0 = _title_model(fig, option, text), _title_model(
            fig0, option, text)
        fs = dr.OptionTranslator.css_to_pt(m.text_font_size) * 4.0 / 3.0
        tol = 1.0 + dr._DASH_TITLE_LINE_EXCESS * fs
        assert abs((m.standoff - m0.standoff) - n * _PXU) <= tol, (
            m.standoff, m0.standoff, n * _PXU)
        assert m.standoff >= m0.standoff + n * _PXU - tol
