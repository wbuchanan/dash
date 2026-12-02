"""
test_legend_box_browser.py -- the legend's key-text frames, margins and
alignment drawn in a browser as twoway draws them (WP-43 LT-3, ruling
D69).

Bokeh 3.8 and 3.9 draw each key text as a ``.bk-label`` DOM element in
the Legend's shadow root; dash frames, pads and moves it with the
Legend's own stylesheet (``dash_legend_keytext``), so only the browser
lays it out.  Headless Chrome draws both modes' pages and reads each key
text's line box, its frame (the label's ``::before``) and its baseline
(from the font's metrics) against twoway's measured facts
(legend_box_truth.json): the frame is the text's extent, one text size
high with the baseline 0.85 of it from the top, the keys where they were
without box; margin(large) pads 8 units (2.304 text sizes) a side;
alignment(top) raises the text 0.151 of its size and leaves the frame.
Without Chrome these tests skip.
"""
import json
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

with open(os.path.join(_HERE, "fixtures", "legend_box_truth.json"),
          encoding="utf-8") as _fh:
    _TRUTH = json.load(_fh)
with open(os.path.join(_HERE, "fixtures", "legend_keyrow_truth.json"),
          encoding="utf-8") as _fh:
    _ROWS = json.load(_fh)

import responsive_probe  # noqa: E402
import by_axes_keys_helpers as bk  # noqa: E402
import by_axes_keys_browser_helpers as kb  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release

#: Each series legend's items: the item, its label, the text's line box,
#: the frame (the label's ::before, null without one), the baseline and
#: the font size (page px), and its grid's row gap, per legend in page
#: order.
_KEYS_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const R = (r) => [r.left, r.top, r.right, r.bottom];
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.type !== 'Legend' || !m.visible || !rv.grid_el) continue;
        const items = [...rv.grid_el.children].map(e => {
          const lab = e.querySelector('.bk-label');
          const rg = document.createRange(); rg.selectNodeContents(lab);
          const cs = getComputedStyle(lab);
          const bs = getComputedStyle(lab, '::before');
          const lr = lab.getBoundingClientRect();
          const tr = rg.getBoundingClientRect();
          const cv = document.createElement('canvas').getContext('2d');
          cv.font = cs.font;
          const mt = cv.measureText(lab.textContent);
          const a = mt.fontBoundingBoxAscent;
          // Flipped (S3 batch 3, D80): the range's rect is the text's
          // content area, the font's ascent and descent, whatever its
          // line box, so the baseline is its top plus the ascent; the old
          // reader added half the leading of the line box, right only
          // while the key texts' line-height was normal.
          return {item: R(e.getBoundingClientRect()), text: R(tr),
                  glyph: R(e.querySelector('.bk-glyph')
                           .getBoundingClientRect()),
                  fs: parseFloat(cs.fontSize),
                  base: tr.top + a,
                  frame: bs.content === 'none' ? null :
                    [lr.left, lr.top + parseFloat(bs.top), lr.right,
                     lr.bottom - parseFloat(bs.bottom)],
                  pad: parseFloat(cs.paddingLeft)};
        });
        const h = rv.el.getBoundingClientRect();
        const f = v.frame.bbox;
        const c = v.el.getBoundingClientRect();
        out.push({name: m.name || '', items, canvas: [c.left, c.top],
                  rowgap: parseFloat(getComputedStyle(rv.grid_el).rowGap),
                  host: [h.left, h.top, h.right, h.bottom],
                  frame: [f.x0, f.y0, f.x1, f.y1]});
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  const roots = (typeof Bokeh.index[Symbol.iterator] === 'function')
    ? [...Bokeh.index] : Object.values(Bokeh.index);
  roots.forEach(visit);
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}),
                     '*');
}, 3000));
</script>
"""

_THREE = [bk._p("scatter"), bk._p("scatter", y="headroom"),
          bk._p("scatter", y="rep78")]


def _legends(mode, *legends, by=None, plots=None):
    graphs = []
    for i, lg in enumerate(legends):
        go = {"legend": lg}
        if by:
            go["by"] = by
        graphs.append(bk._graph("g%d" % i, plots or _THREE, go, title=False))
    spec = bk._spec(graphs, scheme="s2color")
    return kb._measure(mode, spec, _KEYS_JS)[1400]["out"]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestKeyTextInChrome:

    def test_frames(self, mode):
        """box and holes(1) cols(1) box: each frame is its text's extent,
        one text size high, the baseline 0.85 of it below the top; the
        keys stay where the same legend without box puts them."""
        base, box, hbase, hbox = _legends(
            mode, "", "box", "holes(1) cols(1)", "holes(1) cols(1) box")
        def rel(rec, it):
            o = rec["items"][0]["item"]
            return [it["item"][i] - o[i % 2] for i in range(4)]
        for plain, framed in ((base, box), (hbase, hbox)):
            assert len(framed["items"]) == 3
            for p, it in zip(plain["items"], framed["items"]):
                f, t, fs = it["frame"], it["text"], it["fs"]
                assert f is not None
                assert abs(f[0] - t[0]) <= 1 and abs(f[2] - t[2]) <= 1
                assert abs((f[3] - f[1]) - fs) <= 1, it
                assert abs((it["base"] - f[1]) / fs - 0.85) < 0.05, it
                assert all(abs(a - b) <= 0.5 for a, b in zip(
                    rel(plain, p), rel(framed, it))), (p, it)

    def test_margin_and_alignment(self, mode):
        """box margin(large): 2.304 text sizes a side round the text;
        box alignment(top): the text 0.151 of its size up, the frame
        where box alone draws it."""
        box, marg, top = _legends(mode, "box", "box margin(large)",
                                  "box alignment(top)")
        for it in marg["items"]:
            f, t, fs = it["frame"], it["text"], it["fs"]
            assert abs((t[0] - f[0]) - 2.304 * fs) <= 1, it
            assert abs((f[3] - f[1]) - 5.608 * fs) <= 1, it
        for b, it in zip(box["items"], top["items"]):
            # The two legends sit side by side: compare each against its
            # own item.
            fb = [b["frame"][i] - b["item"][i % 2] for i in range(4)]
            ft = [it["frame"][i] - it["item"][i % 2] for i in range(4)]
            assert all(abs(x - y) <= 0.5 for x, y in zip(fb, ft)), (b, it)
            assert abs(((b["base"] - b["item"][1])
                        - (it["base"] - it["item"][1])) / it["fs"]
                       - 0.151) < 0.01

    def test_by_cell(self, mode):
        """by(foreign): the overall legend's cell frames its key texts."""
        (cell,) = [r for r in _legends(mode, "box", by="foreign")
                   if r["name"].endswith("_key")]
        assert len(cell["items"]) == 3
        for it in cell["items"]:
            f, t = it["frame"], it["text"]
            assert f is not None and abs(f[0] - t[0]) <= 1
            assert abs((f[3] - f[1]) - it["fs"]) <= 1

    def test_short_texts(self, mode):
        """S3 batch 3 (D80): box frames a key text of a letter or two at
        its own width, and its key is no wider than its text, with box or
        without, as twoway draws them (legend_box_truth.json box_short:
        "A" and "Bb" framed from their text 68.19 and 123.87 units wide,
        under the 150 of Bokeh's least label width, 20 px at the
        reference; short: the same legend box without box)."""
        row = _TRUTH["box_short"]
        frames = sorted((r for r in row["rects"]
                         if r["style"] == "fill:#D9E6EB"),
                        key=lambda r: (r["y"], r["x"]))
        texts = sorted(_key_texts("box_short"), key=lambda t: (t["y"], t["x"]))
        assert [t["text"] for t in texts[:2]] == ["A", "Bb"]
        for f, t in zip(frames[:2], texts[:2]):
            assert abs(f["x"] - t["x"]) < 0.01 and f["w"] < 150, (f, t)
        wide = [r["w"] for k in ("box_short", "short")
                for r in _TRUTH[k]["rects"] if r["style"] == "fill:#FFFFFF"
                and r["y"] > _TRUTH[k]["plot"]["bottom"]]
        assert len(wide) == 2 and wide[0] == wide[1]
        boxed, plain = _legends(mode, 'label(1 "A") label(2 "Bb") box',
                                'label(1 "A") label(2 "Bb")')
        for it in boxed["items"]:
            f, t = it["frame"], it["text"]
            assert abs(f[0] - t[0]) <= 1 and abs(f[2] - t[2]) <= 1, it
        for rec in (boxed, plain):
            # "Bb" is its column's one key: the column ends at its text.
            it = rec["items"][1]
            assert abs(it["item"][2] - it["text"][2]) <= 1, it
        assert abs((boxed["host"][2] - boxed["host"][0])
                   - (plain["host"][2] - plain["host"][0])) <= 1


#: twoway's SVG units of a text size (legend_box_truth.json: 99.99).
_SIZE = 99.99

#: _KEYS_JS with each key's drawn pixels as the page shows them (S3 batch
#: 11, D80): ``seen`` the top and bottom (page px, null when blank) of the
#: canvas's drawn rows inside its glyph's clip-path inset (the canvas
#: keeps what the clip hides).
_KEYS_INK_JS = _KEYS_JS.replace(
    "                  fs: parseFloat(cs.fontSize),",
    "                  seen: seen(e),\n"
    "                  fs: parseFloat(cs.fontSize),", 1).replace(
    "  const visit = (v) => {", r"""  const seen = (e) => {
    const c = e.querySelector('canvas'), g = e.querySelector('.bk-glyph');
    const x = c.getContext('2d'), W = c.width, H = c.height;
    if (!W || !H) return null;
    const d = x.getImageData(0, 0, W, H).data;
    let y0 = 1e9, y1 = -1;
    for (let yy = 0; yy < H; yy++) for (let xx = 0; xx < W; xx++)
      if (d[(yy * W + xx) * 4 + 3] > 60) {
        if (yy < y0) y0 = yy; if (yy > y1) y1 = yy; }
    if (y1 < 0) return null;
    const r = c.getBoundingClientRect(), k = r.height / H;
    const gr = g.getBoundingClientRect();
    const m = /inset\(([-0-9.]+)%/.exec(getComputedStyle(g).clipPath);
    const t = m ? parseFloat(m[1]) / 100 * gr.height : 0;
    return [Math.max(r.top + y0 * k, gr.top + t),
            Math.min(r.top + (y1 + 1) * k, gr.bottom - t)];
  };
  const visit = (v) => {""", 1)
assert "seen: seen(e)" in _KEYS_INK_JS and "const seen" in _KEYS_INK_JS


def _key_texts(key):
    """twoway's key texts in fixture row *key*, top to bottom (the x
    axis title, anchored middle, left out)."""
    return sorted((t for t in _TRUTH[key]["texts"]
                   if t["anchor"] == "start"), key=lambda t: t["y"])


def _legend_h(key):
    """The height of twoway's legend box in fixture row *key*: its white
    fill below the plot region."""
    row = _TRUTH[key]
    (box,) = [r for r in row["rects"] if r["style"] == "fill:#FFFFFF"
              and r["y"] > row["plot"]["bottom"]]
    return box["h"]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestKeyRowInChrome:

    def test_row_is_its_text(self, mode):
        """S3 batch 3 (D80): a key row is its text's lines, one text size
        each, and the rows are the legend's row gap apart, as twoway
        draws them (legend_box_truth.json cols1 and cols1_large: the key
        texts one size and legend_row_gap's 1.3888 units apart; two_line:
        the legend one size taller than ctl's for the second line)."""
        gap = 1.3888 * 28.8
        for key in ("cols1", "cols1_large"):
            t = _key_texts(key)
            assert len(t) == 3
            for a, b in zip(t, t[1:]):
                assert abs((b["y"] - a["y"] - gap) / a["size"] - 1) < 0.002
        assert abs(_legend_h("two_line") - _legend_h("ctl") - _SIZE) < 0.1
        plain, large, two = _legends(mode, "cols(1)", "cols(1) size(large)",
                                     'label(1 "Mileage" "(mpg)")')
        assert large["items"][0]["fs"] > plain["items"][0]["fs"] * 1.3
        for rec in (plain, large):
            its = rec["items"]
            assert len(its) == 3
            for it in its:
                assert abs((it["item"][3] - it["item"][1]) - it["fs"]) \
                    <= 0.5, (rec["name"], it)
            for a, b in zip(its, its[1:]):
                assert abs(b["item"][1] - a["item"][3] - rec["rowgap"]) \
                    <= 0.5, (rec["name"], a, b)
        # Two columns: "Mileage" "(mpg)" and Price, then Turn circle.
        its = two["items"]
        assert abs((its[0]["item"][3] - its[0]["item"][1])
                   - 2 * its[0]["fs"]) <= 0.5, its[0]
        assert abs((its[2]["item"][3] - its[2]["item"][1])
                   - its[2]["fs"]) <= 0.5, its[2]
        assert abs(its[2]["item"][1] - its[0]["item"][3] - two["rowgap"]) \
            <= 0.5, its


    def test_symysize(self, mode):
        """S3 batch 7 (D80): under symysize(6) a marker key's row stays its
        text's height and a line key's row is symysize() high, each row
        its own key's in a legend of both; a marker five times its size
        makes its own row its size, 2.2 text sizes, and no other marker's
        (legend_keyrow_truth.json s_cols1_symy6, l_cols1_symy6,
        m_cols1_symy6, s_cols1_msz5, m_cols1_msz5; beside it a line key's
        row is symysize()'s, checked since S3 batch 11).  Each key is
        centred on its row."""
        sc, ln = bk._p("scatter"), bk._p("line", y="headroom")
        big = bk._p("scatter", msize="*5")
        line = 6 / 3.4722
        mark = 5 * 44.06 / _SIZE
        for plots, opt, rows in (
                ([sc, sc, sc], "cols(1) symysize(6)", (1, 1, 1)),
                ([ln, ln, ln], "cols(1) symysize(6)", (line,) * 3),
                ([sc, ln, sc], "cols(1) symysize(6)", (1, line, 1)),
                ([big, sc, sc], "cols(1)", (mark, 1, 1)),
                ([big, ln, sc], "cols(1) symysize(6)", (mark, line, 1))):
            (rec,) = _legends(mode, opt, plots=plots)
            its = rec["items"]
            assert len(its) == 3
            for want, it in zip(rows, its):
                if want is None:
                    continue
                h = it["item"][3] - it["item"][1]
                assert abs(h - want * it["fs"]) <= 0.6, (rows, h, it)
                mid = (it["item"][1] + it["item"][3]) / 2
                g = it["glyph"]
                assert abs((g[1] + g[3]) / 2 - mid) <= 0.5, (rows, it)
            for a, b in zip(its, its[1:]):
                assert abs(b["item"][1] - a["item"][3] - rec["rowgap"]) \
                    <= 0.5, (rows, a, b)

    def test_line_or_area_beside_a_large_marker(self, mode):
        """S3 batch 11 (D80): beside a marker five times its size a line
        or area key's row is symysize() high -- 6 units, the text's at the
        default, 20 units -- the marker's row its size, in one column; in
        cols(2) and rows(1) a row is its tallest key's, symysize()'s for a
        line or area alone in its row; each key is centred on its row and
        an area is drawn symysize() high, as twoway's (legend_keyrow_truth
        .json m_cols1_msz5, m_cols1_msz5_def, m_cols1_msz5_symy20,
        a_cols1_msz5, m_cols2_msz5_b, a_cols2_msz5_b, m_rows1_msz5,
        a_rows1_msz5)."""
        sc, big = bk._p("scatter", y="rep78"), bk._p("scatter", msize="*5")
        ln, ar = bk._p("line", y="headroom"), bk._p("area", y="headroom")
        line, mark = 6 / 3.4722, 5 * 44.06 / _SIZE
        cases = (
            ([big, ln, sc], "cols(1) symysize(6)", (mark, line, 1), None),
            ([big, ar, sc], "cols(1) symysize(6)", (mark, line, 1), 2),
            ([big, ln, sc], "cols(1)", (mark, 1, 1), None),
            ([big, ln, sc], "cols(1) symysize(20)",
             (mark, 20 / 3.4722, 1), None),
            ([big, sc, ln], "cols(2) symysize(6)", (mark, mark, line), None),
            ([big, sc, ar], "cols(2) symysize(6)", (mark, mark, line), 3),
            ([big, ln, sc], "rows(1) symysize(6)", (mark,) * 3, None),
            ([big, ar, sc], "rows(1) symysize(6)", (mark,) * 3, 2))
        spec = bk._spec([bk._graph("g%d" % i, p, {"legend": lg},
                                   title=False)
                         for i, (p, lg, _r, _a) in enumerate(cases)],
                        scheme="s2color")
        out = kb._measure(mode, spec, _KEYS_INK_JS)[1400]["out"]
        assert len(out) == len(cases)
        for (_p, opt, rows, area), rec in zip(cases, out):
            its = rec["items"]
            assert len(its) == 3, opt
            for want, it in zip(rows, its):
                h = it["item"][3] - it["item"][1]
                assert abs(h - want * it["fs"]) <= 0.6, (opt, rows, h, it)
                mid = (it["item"][1] + it["item"][3]) / 2
                g = it["glyph"]
                assert abs((g[1] + g[3]) / 2 - mid) <= 0.5, (opt, it)
            tops = sorted({round(it["item"][1], 1) for it in its})
            for a, b in zip(tops, tops[1:]):
                above = max(it["item"][3] for it in its
                            if round(it["item"][1], 1) == a)
                assert abs(b - above - rec["rowgap"]) <= 0.5, (opt, its)
            if area:
                it = its[area - 1]
                top, bot = it["seen"]
                assert abs((bot - top) - line * it["fs"]) <= 1.0, (opt, it)
                mid = (it["item"][1] + it["item"][3]) / 2
                assert abs((top + bot) / 2 - mid) <= 0.5, (opt, it)


    def test_linegap(self, mode):
        """S3 batch 7 (D80): linegap(5) adds 5 units between a key text's
        lines and nothing to a one-line text: a one-line key row stays
        its text's height and its text where it was, a two-line row is
        two text sizes and the gap (legend_keyrow_truth.json lg5_cols1
        against s_cols1: pitch 139.97 alike; lg5_two_cols1 against
        two_cols1: the lines 244.04 apart, 144.05 more)."""
        t = [y for _t, y in sorted(
            (t["text"], t["y"]) for t in _ROWS["lg5_cols1"]["texts"]
            if t["anchor"] == "start")]
        b = [y for _t, y in sorted(
            (t["text"], t["y"]) for t in _ROWS["s_cols1"]["texts"]
            if t["anchor"] == "start")]
        assert t == b
        two = {t["text"]: t["y"] for t in _ROWS["lg5_two_cols1"]["texts"]}
        assert abs(two["(mpg)"] - two["Mileage"] - _SIZE - 5 * 28.8) < 0.1
        two_lab = 'label(1 "Mileage" "(mpg)")'
        plain, gap, two0, two5 = _legends(
            mode, "cols(1)", "cols(1) linegap(5)", "cols(1) " + two_lab,
            "cols(1) linegap(5) " + two_lab)
        g = 5 * 28.8 / _SIZE
        for rec, ref in ((gap, plain), (two5, two0)):
            for i, (it, it0) in enumerate(zip(rec["items"], ref["items"])):
                fs = it["fs"]
                h = it["item"][3] - it["item"][1]
                lines = 2 if rec is two5 and i == 0 else 1
                want = lines * fs + (lines - 1) * g * fs
                assert abs(h - want) <= 0.6, (rec["name"], i, h, want)
                if lines == 1:
                    assert abs((it["base"] - it["item"][1])
                               - (it0["base"] - it0["item"][1])) <= 0.5
            for a, b in zip(rec["items"], rec["items"][1:]):
                assert abs(b["item"][1] - a["item"][3] - rec["rowgap"]) \
                    <= 0.5


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestLayoutInChrome:

    def test_width_height(self, mode):
        """cols(1) width(60) and height(30): the box 60 (30) units plus
        its margins (legend_box_truth.json width60, height30: 62.4 and
        32.4 units), the keys centred in it, and the plot region gives
        way to the taller box."""
        base, wide, b2, tall = _legends(mode, "cols(1)", "cols(1) width(60)",
                                        "", "height(30)")
        u = 28.8 * wide["items"][0]["fs"] / _SIZE
        w = wide["host"][2] - wide["host"][0]
        assert abs(w - 62.4 * u) <= 2, (w, 62.4 * u)
        mid = (wide["host"][0] + wide["host"][2]) / 2
        its = wide["items"]
        span = (min(i["item"][0] for i in its), max(i["item"][2] for i in its))
        assert abs((span[0] + span[1]) / 2 - mid) <= 1
        h = tall["host"][3] - tall["host"][1]
        assert abs(h - 32.4 * u) <= 2, (h, 32.4 * u)
        assert (tall["frame"][3] - tall["frame"][1]) < \
            (b2["frame"][3] - b2["frame"][1]) - 50

    def test_style_zyx2(self, mode):
        """S3 batch 7 (D80): style(zyx2) under s2color is one column of
        rows one text size high with no row gap, its box the key gap's
        0.6945 units (tiny against vsmall) narrower than cols(1)'s; a line
        key is vhuge (9.7222 units) by medium (3.8194), its row medium
        high (legend_box_truth.json style_zyx2 against cols1;
        legend_keyrow_truth.json l_zyx2)."""
        sc, ln = bk._p("scatter"), bk._p("line", y="headroom")
        col, zyx = _legends(mode, "cols(1)", "style(zyx2)")
        (lines,) = _legends(mode, "style(zyx2)", plots=[ln, ln, ln])
        its = zyx["items"]
        assert len(its) == 3 and abs(zyx["rowgap"]) <= 0.01
        for a, b in zip(its, its[1:]):
            assert abs(b["item"][1] - a["item"][3]) <= 0.5, (a, b)
        for it in its:
            assert abs((it["item"][3] - it["item"][1]) - it["fs"]) <= 0.5
        u = its[0]["fs"] / 3.4722
        w0 = col["host"][2] - col["host"][0]
        w1 = zyx["host"][2] - zyx["host"][0]
        assert abs((w0 - w1) - (2.0833 - 1.3888) * u) <= 1, (w0, w1)
        # Each record's own text size (the pages are not one width), and
        # the key's whole px at the 4-inch reference (3.84 px a unit; the
        # key text 3.4722 units) times the page's factor.
        for it in lines["items"]:
            g, k = it["glyph"], it["fs"] / (3.4722 * 3.84)
            assert abs((g[2] - g[0]) - round(9.7222 * 3.84) * k) <= 0.5, it
            assert abs((it["item"][3] - it["item"][1])
                       - round(3.8194 * 3.84) * k) <= 0.5, it

    def test_offset(self, mode):
        """xoffset(5) yoffset(5): the box 5 units right and 5 up of where
        it is without them, the plot region unmoved (xoff5, yoff5)."""
        base, moved = _legends(mode, "", "xoffset(5) yoffset(5)")
        u = 28.8 * moved["items"][0]["fs"] / _SIZE
        bx, by = [base["host"][i] - base["canvas"][i] for i in (0, 1)]
        mx, my = [moved["host"][i] - moved["canvas"][i] for i in (0, 1)]
        assert abs((mx - bx) - 5 * u) <= 1, (mx - bx, 5 * u)
        assert abs((by - my) - 5 * u) <= 1, (by - my, 5 * u)
        assert [round(a - b, 1) for a, b in zip(base["frame"][1:],
                                                moved["frame"][1:])] == \
            [0.0, 0.0, 0.0]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestMarginsInChrome:

    def test_legend_four_sides(self, mode):
        """region(margin(1 20 1 1)): Bokeh 3.8 and 3.9 draw the four-sided
        padding; the box is 18.6 units wider than the default's and the
        width scale carries each side (legend_box_truth.json rm_1_20)."""
        base, four = _legends(mode, "", "region(margin(1 20 1 1))")
        u = 28.8 * four["items"][0]["fs"] / _SIZE
        dw = (four["host"][2] - four["host"][0]) - (base["host"][2]
                                                    - base["host"][0])
        assert abs(dw - 18.6 * u) <= 3, (dw, 18.6 * u)


#: The baselines' legend() texts (S3 batch 3; legend_box_truth.json).
_BM_BASE = {"ctl": "", "p3": "pos(3)", "p2": "pos(2) cols(1)",
            "p5": "pos(5) cols(1)", "p7": "pos(7) cols(1)",
            "p9": "pos(9) cols(1)", "p12": "pos(12)",
            "p1": "pos(1) cols(1)", "r0": "ring(0)",
            "r0_p5": "ring(0) pos(5) cols(1)",
            "r0_p11": "ring(0) pos(11) cols(1)", "pos0": "pos(0) cols(1)"}


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestBmarginInChrome:

    def test_sides(self, mode):
        """legend(bmargin()): the plot region gives way and the box moves
        as twoway's do, each side reserved (legend_box_truth.json
        bm_t20 .. pos0_bm), within 2.5 px at 1400 px."""
        import legend_box_helpers as lb
        opts = []
        for _r, base, opt in lb._BM_ROWS:
            opts += [_BM_BASE[base], opt]
        got = _legends(mode, *opts)
        assert len(got) == 2 * len(lb._BM_ROWS)
        for i, (row, base, _o) in enumerate(lb._BM_ROWS):
            b0, b1 = got[2 * i], got[2 * i + 1]
            u = 28.8 * b1["items"][0]["fs"] / _SIZE
            tw_plot, tw_move = lb._bm_twoway(row, base)
            f0, f1 = b0["frame"], b1["frame"]
            plot = (f1[0] - f0[0], f1[2] - f0[2], f1[3] - f0[3],
                    f1[1] - f0[1])
            move = tuple((b1["host"][j] - b1["canvas"][j])
                         - (b0["host"][j] - b0["canvas"][j])
                         for j in (0, 1))
            assert all(abs(a - b * u) <= 2.5 for a, b in zip(
                plot, tw_plot)), (row, plot, [v * u for v in tw_plot])
            assert all(abs(a - b * u) <= 2.5 for a, b in zip(
                move, tw_move)), (row, move, [v * u for v in tw_move])


#: Each series legend's key texts as the toolbar's PNG paints them (S3
#: batch 7, D80): the plot's ``export("png")`` -- what the save button
#: writes -- read over each key text's frame on the page (the label's
#: ::before): the share of the frame's inside in the box fill (#d9e6eb),
#: the darkest pixel of its top-left corner (the frame's line), and the
#: ink of its text (channel sum under 200) inside the frame, beside where
#: the page draws the text's ink (its Range, baseline and the font's
#: actual bounds).
_KEYS_PNG_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.type !== 'Legend' || !m.visible || !rv.grid_el) continue;
        const ce = v.canvas.el.getBoundingClientRect();
        const png = v.export('png').canvas;
        const pr = png.width / v.bbox.width;
        const d = png.getContext('2d').getImageData(0, 0, png.width,
                                                    png.height).data;
        const px = (x, y) => {
          const i = 4 * (Math.round(y) * png.width + Math.round(x));
          return [d[i], d[i + 1], d[i + 2]];
        };
        const labs = [...rv.grid_el.querySelectorAll('.bk-label')].map(lab => {
          const lr = lab.getBoundingClientRect();
          const rg = document.createRange(); rg.selectNodeContents(lab);
          const tr = rg.getBoundingClientRect();
          const cs = getComputedStyle(lab);
          const bs = getComputedStyle(lab, '::before');
          const cv = document.createElement('canvas').getContext('2d');
          cv.font = cs.font;
          const mt = cv.measureText(lab.textContent);
          const base = tr.top + mt.fontBoundingBoxAscent;
          const ink_want = [tr.left - mt.actualBoundingBoxLeft,
                            base - mt.actualBoundingBoxAscent];
          const f = [lr.left + parseFloat(bs.left) - ce.left,
                     lr.top + parseFloat(bs.top) - ce.top,
                     lr.right - parseFloat(bs.right) - ce.left,
                     lr.bottom - parseFloat(bs.bottom) - ce.top];
          const ow = parseFloat(bs.outlineWidth) || 0;
          let n = 0, k = 0, ink = null;
          for (let y = Math.ceil((f[1] + ow + 1) * pr);
               y < (f[3] - ow - 1) * pr; y++) {
            for (let x = Math.ceil((f[0] + ow + 1) * pr);
                 x < (f[2] - ow - 1) * pr; x++) {
              const [r, g, b] = px(x, y);
              n++;
              if (Math.abs(r - 217) <= 3 && Math.abs(g - 230) <= 3
                  && Math.abs(b - 235) <= 3) k++;
              if (r + g + b < 200) {
                if (ink == null) ink = [x, y];
                ink[0] = Math.min(ink[0], x); ink[1] = Math.min(ink[1], y);
              }
            }
          }
          let corner = [255, 255, 255];
          for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) {
            const c = px(f[0] * pr + x, f[1] * pr + y);
            if (c[0] + c[1] + c[2] < corner[0] + corner[1] + corner[2])
              corner = c;
          }
          return {fs: parseFloat(cs.fontSize), share: k / Math.max(1, n),
                  corner,
                  ink: ink && [ink[0] / pr + ce.left, ink[1] / pr + ce.top],
                  want: ink_want};
        });
        out.push({name: m.name || '', labs});
      }
    }
    for (const c of (v.child_views || [])) visit(c);
  };
  const roots = (typeof Bokeh.index[Symbol.iterator] === 'function')
    ? [...Bokeh.index] : Object.values(Bokeh.index);
  roots.forEach(visit);
  parent.postMessage('DASHPROBE' + JSON.stringify({W: innerWidth, out}),
                     '*');
}, 3000));
</script>
"""


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestKeyTextPng:
    """The toolbar's PNG paints the key texts as the page draws them (S3
    batch 7, D80): twoway's exported graph is the graph its window draws,
    so legend(box) keeps each key text's frame, in the scheme's text box
    fill and line (legend_box_truth.json box: #D9E6EB frames one text size
    high), margin(large) its 2.304 text sizes of room round the text, and
    alignment(top) the text moved up in its frame."""

    def test_frames_margins_and_moves(self, mode):
        assert [r for r in _TRUTH["box"]["rects"]
                if r["style"] == "fill:#D9E6EB"]
        graphs = [bk._graph("g%d" % i, _THREE, {"legend": lg}, title=False)
                  for i, lg in enumerate(("box", "box margin(large)",
                                          "box alignment(top)"))]
        got = kb._measure(mode, bk._spec(graphs, scheme="s2color"),
                          _KEYS_PNG_JS)[1400]["out"]
        assert len(got) == 3
        for rec in got:
            assert len(rec["labs"]) == 3, rec
            for lab in rec["labs"]:
                assert lab["share"] > 0.4, (rec["name"], lab)
                assert sum(lab["corner"]) < 200, (rec["name"], lab)
        # margin(large): the text where the page draws it, inside its room.
        for lab in got[1]["labs"]:
            assert lab["ink"] is not None, lab
            assert abs(lab["ink"][0] - lab["want"][0]) <= 1.5, lab
            assert abs(lab["ink"][1] - lab["want"][1]) <= 1.5, lab
