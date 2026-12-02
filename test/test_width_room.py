"""S3 batch 10: an axis's room at three page widths against twoway's at the
size the page draws the graph, in headless Chrome (release tier).

twoway's truth is test/fixtures/width_room_truth.json
(scripts/extract_width_room_truth.do): each command drawn under s2color at
the size a dash page draws it in a 528, 900 and 1200 px window -- W/96
inches wide and W/96 x 4/5.5 tall, as the page keeps s2color's 5.5 x 4
shape -- and its plot region read from twoway's own SVG.  dash's page is
drawn at the same windows (saved and served) and read with
test_scale_frame.py's reader, unrounded: the graph region box's edge to
the frame's.  At every width each checked room is to be within 1.5 px of
twoway's: command A's left and bottom insets (the plain y and x axes and
the graph margin), and the room a second y axis (Y2's right) and a second
x axis (X2's top) add to command A's inset on their side, so the title
band above is not counted twice.

Measured 21nov2026 (BUGS.md "At a page wider than its reference an
axis's room is about 5 px more than twoway's at the drawn width"): twoway's
room grows exactly with the drawn width (A's left inset 52.11, 88.82 and
118.42 px, its right, the graph margin alone, 13.46, 22.95 and 30.60), and
dash's plain axes are within 0.9 px of it at all three widths (left 52.44,
88.89, 118.53; bottom 52.55, 89.64, 119.19).  The entry's 83 px was
twoway's room at the figure's 1138 px, the page's width less the graph
margin the graph region box draws round it.
"""
import functools
import json
import os
import sys
import tempfile
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import responsive_probe  # noqa: E402
from conftest import auto_df, load_app, make_data_json  # noqa: E402
from scale_frame_helpers import _INSETS_JS, _ScaleProbe, _spec  # noqa: E402

if responsive_probe.find_chrome() is None:
    pytest.skip("headless Chrome is not installed (set DASH_CHROME)",
                allow_module_level=True)

pytestmark = pytest.mark.release

_FIX = os.path.join(_HERE, "fixtures", "width_room_truth.json")
_WIDTHS = (528, 900, 1200)
_SIDES = ("top", "left", "bottom", "right")
#: auto's variable labels for the variables drawn, as twoway titles them.
_LABELS = {"mpg": "Mileage (mpg)", "weight": "Weight (lbs.)",
           "price": "Price"}
_SC = {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}
_COMMANDS = {
    "A": [_SC],
    "Y2": [_SC, {"type": "scatter", "yvar": "price", "xvar": "weight",
                 "options": {"yaxis": "2"}}],
    "X2": [_SC, {"type": "scatter", "yvar": "mpg", "xvar": "price",
                 "options": {"xaxis": "2"}}],
}
#: The axis sides each command checks.
_CHECKED = {"A": ("left", "bottom"), "Y2": ("right",), "X2": ("top",)}
#: test_scale_frame.py's reader without its rounding to whole px.
_EXACT_JS = _INSETS_JS.replace("].map(Math.round))", "])")
assert _EXACT_JS != _INSETS_JS
#: dash's inset within this many px of twoway's at each width.
_BOUND = 1.5


def _page(mode, command, wd):
    stem = os.path.join(wd, "%s_%s" % (mode, command))
    sp, dp, out = stem + "_s.json", stem + "_d.json", stem + ".html"
    with open(sp, "w") as fh:
        json.dump(_spec(_COMMANDS[command], {"title": '"T"'}), fh)
    with open(dp, "w") as fh:
        json.dump(make_data_json(auto_df.__wrapped__(),
                                 variable_labels=_LABELS), fh)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            html = dr.DashRenderer(sp, dp, out).render()
        else:
            from bokeh.document import Document
            from bokeh.embed import file_html
            from bokeh.io import curdoc
            from bokeh.resources import INLINE
            ap = stem + "_app.py"
            dr.ServerAppBuilder(sp, dp).build(ap)
            mod = load_app(ap, "_wr_app_%s" % command, draw=False)
            curdoc().clear()
            doc = Document()
            mod.make_document(doc)
            html = file_html(doc, resources=INLINE, title="width room")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html)
    return out


@functools.lru_cache(maxsize=None)
def _dash_insets(mode, command):
    """{width: {side: px}} of dash's page for *command* in *mode* (read
    once per run; never changed by a caller)."""
    wd = tempfile.mkdtemp(prefix="dash_width_room_")
    out = {}
    with _ScaleProbe(_page(mode, command, wd), timeout=120) as p:
        for w in _WIDTHS:
            p.viewport(w, 1400)
            p.wait_settled(10)
            b = json.loads(p._eval(_EXACT_JS))
            out[w] = {"top": b[4] - b[0], "left": b[5] - b[1],
                      "bottom": b[2] - b[6], "right": b[3] - b[7]}
        assert p.js_errors() == [], p.js_errors()
    return out


def _twoway_insets(command):
    """{width: {side: px}} of twoway's plot region drawn W px wide."""
    with open(_FIX, encoding="utf-8") as fh:
        d = json.load(fh)
    out = {}
    for w in _WIDTHS:
        r = d["%s:%d" % (command, w)]
        assert r["rc"] == 0
        p, cw, ch = r["plot"], r["canvas"]["w"], r["canvas"]["h"]
        f = w / cw
        out[w] = {s: v * f for s, v in (
            ("top", p["top"]), ("left", p["left"]),
            ("bottom", ch - p["bottom"]), ("right", cw - p["right"]))}
    return out


def _room(command, insets, base):
    """{width: {side: px}}: command A's insets as they are, another
    command's less command A's (*base*) on each side."""
    if command == "A":
        return insets
    return {w: {s: v - base[w][s] for s, v in sides.items()}
            for w, sides in insets.items()}


def _compare(command, twoway, dash):
    """["<command>:<side>:<width> twoway <px> / dash <px>", ...]: each
    checked side's room further than _BOUND from twoway's."""
    return ["%s:%s:%d twoway %.2f / dash %.2f px" % (
                command, s, w, twoway[w][s], dash[w][s])
            for s in _CHECKED[command] for w in _WIDTHS
            if abs(dash[w][s] - twoway[w][s]) > _BOUND]


class TestTheFixture:
    def test_twoways_room_grows_with_the_drawn_width(self):
        """twoway's whole picture scales with its size: each inset at 900
        and 1200 px is the 528 px one times W/528 (within 0.05 px)."""
        for command in _COMMANDS:
            tw = _twoway_insets(command)
            for w in _WIDTHS[1:]:
                for s in _SIDES:
                    assert tw[w][s] == pytest.approx(
                        tw[528][s] * w / 528.0, abs=0.05), (command, w, s)

    def test_the_comparison(self):
        tw = {w: {s: 10.0 * w / 528 for s in _SIDES} for w in _WIDTHS}
        base = {w: {s: 4.0 for s in _SIDES} for w in _WIDTHS}
        assert _room("A", tw, base) is tw
        assert _room("Y2", tw, base)[900]["right"] == pytest.approx(
            10.0 * 900 / 528 - 4.0)
        assert _compare("Y2", tw, tw) == []
        off = {w: dict(v, right=v["right"] + 4 * w / 528)
               for w, v in tw.items()}
        assert [x.split(" ")[0] for x in _compare("Y2", tw, off)] == [
            "Y2:right:528", "Y2:right:900", "Y2:right:1200"]


class TestDashAgainstTwoway:
    @pytest.mark.parametrize("mode", ("saved", "served"))
    @pytest.mark.parametrize("command", tuple(_COMMANDS))
    def test_the_insets(self, command, mode):
        got = _compare(
            command,
            _room(command, _twoway_insets(command), _twoway_insets("A")),
            _room(command, _dash_insets(mode, command),
                  _dash_insets(mode, "A")))
        assert got == [], got
