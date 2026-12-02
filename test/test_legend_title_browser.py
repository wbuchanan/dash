"""
test_legend_title_browser.py -- legend(title()) and legend(subtitle())
drawn in a browser as twoway draws them (WP-43 LT-15, ruling D69).

The legend's title is a DOM text in the Legend's shadow root; dash draws
the title beside a subtitle, its place and its box with the legend's own
stylesheet (``.bk-title`` and ``.bk-title::first-line``).  Only the browser
lays that out, so headless Chrome draws both modes' pages and the title's
box, its first line's size and its frame are read against the legend's
keys.  Measured truth: test/fixtures/legend_title_truth.json (sub_under,
title_pos_5, title_box; control, title_box_margin, title_box_mzero and
title_margin for the legend's and the plot's heights, S3 batch 3;
title_box_pos6 and the frames' gap to the keys, S3 batch 7).
Without Chrome these tests skip.
"""
import json
import os
import re
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import responsive_probe  # noqa: E402
import by_axes_keys_helpers as bk  # noqa: E402
import by_axes_keys_browser_helpers as kb  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME); "
                "the browser check is skipped", allow_module_level=True)

# Headless Chrome: the release tier (WP-30 D), never the batch gate.
pytestmark = pytest.mark.release

with open(os.path.join(_HERE, "fixtures", "legend_title_truth.json"),
          encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)

#: Each legend's title box, keys box and title fonts (page px).
_TITLE_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.type !== 'Legend' || !m.visible || !m.title || !rv.title_el)
          continue;
        const t = rv.title_el.getBoundingClientRect();
        const g = rv.grid_el.getBoundingClientRect();
        const cs = getComputedStyle(rv.title_el);
        const e = rv.el.getBoundingClientRect();
        const rg = document.createRange();
        rg.selectNodeContents(rv.title_el);
        const cv = document.createElement('canvas').getContext('2d');
        cv.font = cs.font;
        const asc = cv.measureText(rv.title_el.textContent)
          .fontBoundingBoxAscent;
        out.push({title: [t.left, t.top, t.right, t.bottom],
                  base: rg.getBoundingClientRect().top + asc,
                  grid: [g.left, g.top, g.right, g.bottom],
                  legend: [e.left, e.top, e.right, e.bottom],
                  frame_h: v.frame.bbox.height,
                  font: parseFloat(cs.fontSize),
                  first: parseFloat(getComputedStyle(rv.title_el,
                                                     '::first-line').fontSize),
                  border: parseFloat(cs.borderTopWidth),
                  fill: cs.backgroundColor});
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


def _legends(mode, legend):
    spec = bk._spec([bk._graph("g1", bk._TWO, {"legend": legend},
                               title=False)], scheme="s2color")
    return kb._measure(mode, spec, _TITLE_JS)[1400]["out"]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestTitleInChrome:

    def test_title_over_subtitle(self, mode):
        """T in the title's size above S, the block centred over the keys
        (sub_under: T and S on the keys' centre line)."""
        rec = TRUTH["sub_under"]
        (lg,) = _legends(mode, 'title("T") subtitle("S")')
        assert abs(lg["first"] / lg["font"]
                   - rec["T"]["size"] / rec["S"]["size"]) < 0.02
        cx = (lg["title"][0] + lg["title"][2]) / 2.0
        gx = (lg["grid"][0] + lg["grid"][2]) / 2.0
        assert abs(cx - gx) <= 1.5, lg
        assert lg["title"][3] <= lg["grid"][1] + 0.5

    def test_position_5(self, mode):
        """position(5): below the keys at their right end."""
        (lg,) = _legends(mode, 'title("T", position(5))')
        assert lg["title"][1] >= lg["grid"][3] - 0.5, lg
        assert abs(lg["title"][2] - lg["grid"][2]) <= 1.5, lg

    def test_box(self, mode):
        """box: the scheme's text box frame round the title."""
        (lg,) = _legends(mode, 'title("T", box)')
        assert lg["border"] > 0
        assert lg["fill"] == "rgb(217, 230, 235)", lg


def _box_height(rec, tall):
    """twoway's legend box (*tall* False) or plot region (True) height,
    SVG px, from a legend_title_truth.json record."""
    return [r["h"] for r in rec["rects"] if r["fill"] == "#ffffff"
            and (r["h"] > 1000) == tall][0]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestTitleSpace:
    """The title's frame sits in the title's own space, which follows
    margin() with or without the frame (S3 batch 3): twoway's legend is
    360.99 SVG px tall with title("T") and with title("T", box), 787.2
    with margin(large) with or without box, and 326.34 with box
    margin(zero); the plot region gives or takes the same height."""

    def _grow(self, mode, legend):
        """(legend growth, plot growth) in page px against title("T"),
        and twoway's, scaled to the page by the title's size."""
        (ctl,) = _legends(mode, 'title("T")')
        (lg,) = _legends(mode, legend)
        h = lambda r: r["legend"][3] - r["legend"][1]  # noqa: E731
        px = ctl["font"] / TRUTH["control"]["T"]["size"]
        return ((h(lg) - h(ctl), lg["frame_h"] - ctl["frame_h"]), px)

    def test_box_keeps_the_heights(self, mode):
        """title(, box): the legend and the plot as without box."""
        (leg, plot), _px = self._grow(mode, 'title("T", box)')
        for k in ("title_box",):
            assert _box_height(TRUTH[k], False) == _box_height(
                TRUTH["control"], False)
            assert _box_height(TRUTH[k], True) == _box_height(
                TRUTH["control"], True)
        assert abs(leg) <= 0.5 and abs(plot) <= 0.5, (leg, plot)

    @pytest.mark.parametrize("key,legend", (
        ("title_box_margin", 'title("T", box margin(large))'),
        ("title_margin", 'title("T", margin(large))'),
        ("title_box_mzero", 'title("T", box margin(zero))')))
    def test_margin_moves_the_heights(self, mode, key, legend):
        """margin(): the legend grows (or shrinks) by twoway's change
        and the plot by the opposite, within 2 page px (the plot within
        3: it is drawn in whole px)."""
        (leg, plot), px = self._grow(mode, legend)
        want = (_box_height(TRUTH[key], False)
                - _box_height(TRUTH["control"], False)) * px
        assert abs(leg - want) <= 2.0, (leg, want)
        want = (_box_height(TRUTH[key], True)
                - _box_height(TRUTH["control"], True)) * px
        # Flipped (S3 batch 7): 2.0 -> 3.0.  Bokeh sizes the plot region
        # in whole px; since 3c5605d0 (key rows one text size, 17.67 px at
        # 1400 px) the legend's height is not whole, so the plot's change
        # rounds up to 1 px off the legend's (title_margin: the legend
        # 152.25 px taller, the plot 153 shorter, twoway's 150.64; it was
        # 152 while the legend was 131.00 px tall, as at 97c7f283).
        assert abs(plot - want) <= 3.0, (plot, want)


def _tw_gap(key):
    """twoway's gap, SVG px, between a boxed title's frame and the key
    rows in legend_title_truth.json row *key*: from the frame's bottom to
    the rows' top when the title is above them, from the rows' bottom to
    the frame's top when it is below.  A key row is its text, one text
    size high with the baseline 0.85 of it from the top
    (legend_box_truth.json box)."""
    rec = TRUTH[key]
    (fr,) = [r for r in rec["rects"] if r["fill"] == "#d9e6eb"]
    keys = [t for t in rec["texts"] if t["anchor"] is None]
    top = min(t["y"] - 0.85 * t["size"] for t in keys)
    bottom = max(t["y"] + 0.15 * t["size"] for t in keys)
    if fr["y"] > bottom:
        return fr["y"] - bottom
    return top - (fr["y"] + fr["h"])


#: The gap legends (S3 batch 7): each control, then its boxed titles.
_GAP_LEGENDS = ('title("T")', 'title("T", box)',
                'title("T", box margin(large))',
                'title("T", box margin(zero))', 'title("T", position(6))',
                'title("T", box position(6))')


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestTitleGap:
    """S3 batch 7 (D80): a boxed title's frame stops short of the keys by
    twoway's gap, above them or below, at any drawn size, the legend's
    height and the title's text kept: twoway's frame ends 8.71 SVG px
    above the key rows (legend_title_truth.json title_box,
    title_box_margin, title_box_mzero) and starts 8.51 below them
    (title_box_pos6), where dash's frame reached into the keys once the
    graph was drawn wide (Bokeh's 5 px title standoff does not scale);
    the frame gives way only where it would come closer than that."""

    def test_frame_stops_short_of_the_keys(self, mode):
        rows = {"title_box": 1, "title_box_margin": 2, "title_box_mzero": 3,
                "title_box_pos6": 5}
        for key in rows:
            assert _tw_gap(key) > 8, key
        spec = bk._spec([bk._graph("g%d" % i, bk._TWO, {"legend": lg},
                                   title=False)
                         for i, lg in enumerate(_GAP_LEGENDS)],
                        scheme="s2color")
        got = kb._measure(mode, spec, _TITLE_JS, (1400, 2800))
        for w in (1400, 2800):
            out = got[w]["out"]
            assert len(out) == len(_GAP_LEGENDS)
            for key, i in rows.items():
                lg = out[i]
                want = _tw_gap(key) * lg["font"] / TRUTH[key]["T"]["size"]
                gap = (lg["title"][1] - lg["grid"][3] if key.endswith("pos6")
                       else lg["grid"][1] - lg["title"][3])
                if w == 2800:
                    # Drawn wide (a 33 px title) the frame's own margin
                    # would reach past the gap: it ends at twoway's.
                    assert abs(gap - want) <= 0.5, (w, key, gap, want)
                else:
                    # At a 16.5 px title Bokeh's standoff leaves more
                    # room than twoway's gap: the frame keeps its margin.
                    assert gap >= want - 0.5, (w, key, gap, want)
            # Chrome draws the frame's line in whole px (1 px for the
            # 0.68 px of a 16.5 px title), so the legend may grow by that
            # rounding at each edge: within 1 px.
            h = lambda r: r["legend"][3] - r["legend"][1]  # noqa: E731
            for c, b in ((0, 1), (4, 5)):
                ctl, box = out[c], out[b]
                assert abs(h(box) - h(ctl)) <= 1.0, (w, ctl, box)
                assert abs((box["base"] - box["legend"][1])
                           - (ctl["base"] - ctl["legend"][1])) <= 1.0, (
                    w, ctl, box)


#: Each titled legend's title as the toolbar's PNG paints it (S3 batch 3,
#: D83): the plot's ``export("png")`` -- what the save button writes --
#: read over the title's box on the page.  Ink is a pixel darker than the
#: box fill and the legend's white (channel sum under 500); each run of
#: inked rows is one line's glyphs.  Only the box's inside is read for ink,
#: so the frame's line is not counted.
_PNG_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.type !== 'Legend' || !m.visible || !m.title || !rv.title_el)
          continue;
        const ce = v.canvas.el.getBoundingClientRect();
        const t = rv.title_el.getBoundingClientRect();
        const cs = getComputedStyle(rv.title_el);
        const fl = getComputedStyle(rv.title_el, '::first-line');
        const png = v.export('png').canvas;
        const pr = png.width / v.bbox.width;
        const g = png.getContext('2d');
        const bw = Math.ceil(parseFloat(cs.borderTopWidth) * pr);
        const x0 = Math.floor((t.left - ce.left) * pr);
        const y0 = Math.floor((t.top - ce.top) * pr);
        const w = Math.ceil(t.width * pr), h = Math.ceil(t.height * pr);
        const d = g.getImageData(x0, y0, w, h).data;
        const px = (x, y) => Array.from(d.slice(4 * (y * w + x),
                                                4 * (y * w + x) + 3));
        let fill = 0;
        const runs = [];
        let run = null;
        for (let y = 0; y < h; y++) {
          let dark = null;
          for (let x = 0; x < w; x++) {
            const [r, gg, b] = px(x, y);
            if (Math.abs(r - 217) <= 3 && Math.abs(gg - 230) <= 3
                && Math.abs(b - 235) <= 3) fill++;
            const inside = x > bw + 1 && x < w - bw - 2 && y > bw + 1
              && y < h - bw - 2;
            if (inside && r + gg + b < 500
                && (dark == null || r + gg + b < dark[0] + dark[1] + dark[2]))
              dark = [r, gg, b];
          }
          if (dark != null) {
            if (run == null) { run = {top: y, h: 0, rgb: dark}; runs.push(run); }
            run.h = y - run.top + 1;
            const s = dark[0] + dark[1] + dark[2];
            if (s < run.rgb[0] + run.rgb[1] + run.rgb[2]) run.rgb = dark;
          } else {
            run = null;
          }
        }
        out.push({font: parseFloat(cs.fontSize),
                  first: parseFloat(fl.fontSize), first_color: fl.color,
                  color: cs.color, border: parseFloat(cs.borderTopWidth),
                  fill: cs.backgroundColor,
                  fill_share: fill / (w * h),
                  // Flipped (S3 batch 7): the darkest of the top bw + 2
                  // rows, not row bw / 2 alone.  Since 3c5605d0 (key rows
                  // one text size) the title's box starts 0.87 px into a
                  // pixel at 1400 px (863.87; 859.12 at 97c7f283), so the
                  // frame's 2 px line straddles three rows and its middle
                  // row read 118, 121, 122.
                  edge: Array.from({length: bw + 2},
                                   (_, k) => px(Math.floor(w / 2), k))
                    .reduce((a, b) => (b[0] + b[1] + b[2] < a[0] + a[1] + a[2]
                                       ? b : a)),
                  runs: runs.map((r) => ({h: r.h / pr, rgb: r.rgb}))});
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


def _pngs(mode, legend):
    spec = bk._spec([bk._graph("g1", bk._TWO, {"legend": legend},
                               title=False)], scheme="s2color")
    return kb._measure(mode, spec, _PNG_JS)[1400]["out"]


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestTitlePng:
    """The toolbar's PNG paints the legend's title as the page draws it
    (S3 batch 3, D83): twoway's exported graph is the graph its window
    draws, so the title's own line keeps its size and colour above a
    subtitle (sub_under: T at 139.96 SVG px over S at 110.02) and a boxed
    title its fill and frame (title_box: #d9e6eb, a black line)."""

    def test_title_over_subtitle(self, mode):
        """Line 1 in the title's size and colour, line 2 in the
        subtitle's: the glyphs' heights in the page's font ratio."""
        rec = TRUTH["sub_under"]
        assert rec["T"]["size"] > rec["S"]["size"]
        (lg,) = _pngs(mode, 'title("T", color(red)) subtitle("T")')
        assert lg["first"] > lg["font"] and lg["first_color"] != lg["color"]
        assert len(lg["runs"]) == 2, lg
        one, two = lg["runs"]
        assert abs(one["h"] / two["h"] - lg["first"] / lg["font"]) < 0.08, lg
        r, g, b = one["rgb"]
        assert r > 180 and g < 90 and b < 90, lg
        r, g, b = two["rgb"]
        assert not (r > 180 and g < 90 and b < 90), lg

    def test_box(self, mode):
        """The box's fill under the text and its line along the top."""
        rec = TRUTH["title_box"]
        assert [r for r in rec["rects"] if r["fill"] == "#d9e6eb"]
        (lg,) = _pngs(mode, 'title("T", box)')
        assert lg["fill"] == "rgb(217, 230, 235)" and lg["border"] > 0
        assert lg["fill_share"] > 0.5, lg
        assert sum(lg["edge"]) < 150, lg
        assert len(lg["runs"]) == 1, lg


#: Each titled legend's title as Save as SVG writes it (S3 batch 7, D80):
#: the plot's ``export("svg")`` -- the layer the Save as SVG action turns
#: into its file -- read back as SVG: each <text> of a title line (its
#: size in px, its fill) and every element filled or stroked within the
#: title's box, beside the title's computed style on the page.
_SVG_JS = r"""
<script>
addEventListener('load', () => setTimeout(() => {
  const out = [];
  const px = (v) => v == null ? null : (/pt$/.test(v) ? parseFloat(v) * 4 / 3
                                        : parseFloat(v));
  const visit = (v) => {
    if (!v) return;
    if (v.frame && v.renderer_views) {
      for (const [m, rv] of v.renderer_views) {
        if (m.type !== 'Legend' || !m.visible || !m.title || !rv.title_el)
          continue;
        const ce = v.canvas.el.getBoundingClientRect();
        const t = rv.title_el.getBoundingClientRect();
        const box = [t.left - ce.left, t.top - ce.top, t.right - ce.left,
                     t.bottom - ce.top];
        const cs = getComputedStyle(rv.title_el);
        const fl = getComputedStyle(rv.title_el, '::first-line');
        const svg = v.export('svg').ctx.get_serialized_svg(true);
        const doc = new DOMParser().parseFromString(svg, 'image/svg+xml');
        const lines = rv.title_el.textContent.split('\n');
        const texts = [...doc.querySelectorAll('text')]
          .filter((e) => lines.indexOf(e.textContent) >= 0
                  && e.getAttribute('fill') !== 'none'
                  && +e.getAttribute('x') >= box[0] - 2
                  && +e.getAttribute('x') <= box[2] + 2
                  && +e.getAttribute('y') >= box[1] - 2
                  && +e.getAttribute('y') <= box[3] + 2)
          .map((e) => ({text: e.textContent, y: +e.getAttribute('y'),
                        size: px(e.getAttribute('font-size')),
                        fill: e.getAttribute('fill')}))
          .sort((a, b) => a.y - b.y);
        const paints = [...doc.querySelectorAll('path, rect')]
          .map((e) => ({fill: e.getAttribute('fill'),
                        stroke: e.getAttribute('stroke'),
                        d: e.getAttribute('d') || ''}))
          .filter((e) => {
            const n = e.d.match(/-?[0-9.]+/g) || [];
            return n.length >= 2 && Math.abs(+n[0] - box[0]) < 3
              && Math.abs(+n[1] - box[1]) < 3;
          });
        out.push({font: parseFloat(cs.fontSize),
                  first: parseFloat(fl.fontSize), first_color: fl.color,
                  color: cs.color, border: parseFloat(cs.borderTopWidth),
                  fill: cs.backgroundColor, texts, paints});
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


def _svgs(mode, *legends):
    spec = bk._spec([bk._graph("g%d" % i, bk._TWO, {"legend": lg},
                               title=False) for i, lg in enumerate(legends)],
                    scheme="s2color")
    return kb._measure(mode, spec, _SVG_JS)[1400]["out"]


def _rgb(c):
    """(r, g, b) of an SVG paint: #rrggbb or rgb(r, g, b)."""
    c = str(c or "").strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", c):
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    m = re.fullmatch(r"rgba?\(([0-9]+),\s*([0-9]+),\s*([0-9]+).*\)", c)
    return tuple(int(v) for v in m.groups()) if m else None


@pytest.mark.parametrize("mode", ("saved", "served"))
class TestTitleSvg:
    """Save as SVG writes the legend's title as the page draws it (S3 batch
    7, D80), as the toolbar's PNG paints it: twoway's exported graph is the
    graph its window draws, the title's own line in its size and colour
    above a subtitle (sub_under: T at 139.96 SVG px over S at 110.01) and a
    boxed title in its fill and frame (title_box: #d9e6eb, a black line)."""

    def test_title_over_subtitle_and_box(self, mode):
        rec = TRUTH["sub_under"]
        assert rec["T"]["size"] > rec["S"]["size"]
        assert [r for r in TRUTH["title_box"]["rects"]
                if r["fill"] == "#d9e6eb"]
        two, box = _svgs(mode, 'title("T", color(red)) subtitle("T")',
                         'title("T", box)')
        assert two["first"] > two["font"]
        assert len(two["texts"]) == 2, two
        one, sub = two["texts"]
        assert abs(one["size"] - two["first"]) < 0.05, two
        assert abs(sub["size"] - two["font"]) < 0.05, two
        assert _rgb(one["fill"]) == (255, 0, 0), two
        assert _rgb(sub["fill"]) == _rgb(two["color"]), two
        assert len(box["texts"]) == 1, box
        assert abs(box["texts"][0]["size"] - box["font"]) < 0.05, box
        fills = {_rgb(p["fill"]) for p in box["paints"]}
        strokes = {_rgb(p["stroke"]) for p in box["paints"]}
        assert (217, 230, 235) in fills, box
        assert (0, 0, 0) in strokes, box
