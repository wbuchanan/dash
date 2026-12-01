"""Marker shapes, empty bins, dot rows, zero weights and the dot floor as
twoway draws them (WP-47 47-06: PIC-2, PIC-9, PIC-10, DG-12, PIC-16).

Measured in StataNow 19.5 (`graph export' SVG):

- test/fixtures/symbol_pattern_truth.json (scripts/extract_symbol_pattern_
  truth.do) holds each symbol's path: D is a square on its point, as wide
  as it is tall (sym.D bbox 62.37 x 62.37); V an open three-vertex path
  (closed false, filled false), its wide side 2/3 of its height above the
  marker's centre; + two crossed lines; arrow/a an open head on a shaft,
  arrowf/A a filled closed head on a shaft;
- test/fixtures/marker_fidelity_truth.json (scripts/extract_marker_
  fidelity_truth.do) S17: msymbol(invisible) prints "named style
  invisible not found in class symbol, default attributes used" and draws
  what the default symbol draws.

dash drew Bokeh's diamond (2/3 as wide), a closed inverted triangle for
V, Bokeh's filled 12-vertex plus for +, a triangle with no shaft for the
arrows, and nothing at all for invisible.
"""

import json
import os
import re
import sys

import pytest
from bokeh.models import CustomJS, GlyphRenderer, Plot

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import dash_render as dr  # noqa: E402
import page_calls  # noqa: E402
import test_mode_parity as tp  # noqa: E402
from js_runner import run_js  # noqa: E402
from test_scheme_resolution import MODES, _draw  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402
from conftest import drawn_renderers  # noqa: E402

# WP-47 MS-15: the marker labels are Text glyph renderers; a reader of the
# LabelSets they were reads them as conftest.MarkerLabels, beside any
# other LabelSet.
from bokeh.models import LabelSet  # noqa: E402
from conftest import MarkerLabels, mlabel_sets  # noqa: E402
_MLS = (LabelSet, MarkerLabels)


def _mls_center(fig):
    return list(fig.center) + mlabel_sets(fig)


def _mls_select(doc):
    return list(doc.select({"type": LabelSet})) + mlabel_sets(doc)


def _mls_all(objs):
    objs = list(objs)
    return objs + mlabel_sets(objs)


_FIX = os.path.join(os.path.dirname(__file__), "fixtures")
with open(os.path.join(_FIX, "symbol_pattern_truth.json"),
          encoding="utf-8") as _fh:
    SYM = json.load(_fh)
with open(os.path.join(_FIX, "marker_fidelity_truth.json"),
          encoding="utf-8") as _fh:
    TRUTH = json.load(_fh)

#: The marker dash draws each Stata name with (D-47-06.a).
CUSTOM = {
    **dict.fromkeys(("D", "d", "Dh", "dh", "diamond", "smdiamond",
                     "diamond_hollow", "smdiamond_hollow"), "@dash_diamond"),
    **dict.fromkeys(("V", "v", "smv"), "@dash_chevron"),
    **dict.fromkeys(("arrow", "a"), "@dash_arrow"),
    **dict.fromkeys(("arrowf", "A"), "@dash_arrowf"),
    **dict.fromkeys(("+", "plus", "smplus"), "cross"),
}
#: Each shape's height and width at size 1 (r = 1/2): the bodies of
#: dr._DASH_MARKER_DEFS and BokehJS's cross.
SHAPE_HW = {"@dash_diamond": (1.0, 1.0),
            "@dash_chevron": (1.0, 2.0 / 3 ** 0.5),
            "@dash_arrow": (1.0, 2.0 / 3.0),
            "@dash_arrowf": (1.0, 0.5),
            "cross": (1.0, 1.0)}
#: The fixture record of each name (the diamond's long names are D's,
#: the small ones d's; msymbol(v) is smv).
REC = {"diamond": "D", "diamond_hollow": "Dh", "smdiamond_hollow": "dh"}


def _rec(name):
    return SYM["sym." + REC.get(name, name)]


def _drawn(mode, plots, scheme="s2color"):
    d = _draw(tp._spec(plots, {"scheme": scheme}), mode)
    rs = [r for r in drawn_renderers(d.figures[0])
          if isinstance(r, GlyphRenderer) and not dr._dash_is_swatch(r)
          and type(r.glyph).__name__ == "Scatter"]
    return rs, d.warnings


def _sc(**o):
    return plot_for("scatter", o)


def _vertices(d):
    """(vertex count, closed) of a fixture path's first subpath."""
    first = re.split(r"(?=M)", d.strip())
    first = [s for s in first if s][0]
    return len(re.findall(r"[ML]", first)), "Z" in first


def _run_body(body, r=10.0):
    """Run one defs body the way BokehJS compiles it (CustomJS
    _compile_function: new Function(...names, cb_obj, cb_data,
    cb_context, code)) with a recording ctx."""
    src = """
const calls = [];
const ctx = {moveTo: (x, y) => calls.push(["M", x, y]),
             lineTo: (x, y) => calls.push(["L", x, y]),
             closePath: () => calls.push(["Z"])};
const visuals = {fill: {apply: () => calls.push(["fill"])},
                 hatch: {apply: () => calls.push(["hatch"])},
                 line: {apply: () => calls.push(["line"])}};
const out = new Function("cb_obj", "cb_data", "cb_context", %s)(
  null, {ctx, i: 0, r: %r, visuals}, {});
console.log(JSON.stringify({calls, out: out === undefined ? null : 1}));
""" % (json.dumps(body), r)
    return run_js(src)


class TestShapes:
    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("name", sorted(CUSTOM))
    def test_custom_marker(self, mode, name):
        """Each symbol is drawn with its twoway-shaped marker, whose defs
        entry the glyph carries."""
        (r,), _ = _drawn(mode, [_sc(msymbol=name)])
        want = CUSTOM[name]
        assert r.glyph.marker == want
        if want.startswith("@"):
            assert want in dict(r.glyph.defs)
            assert isinstance(dict(r.glyph.defs)[want], CustomJS)

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("name", sorted(CUSTOM))
    def test_width_and_height(self, mode, name):
        """Drawn height and width against O's are twoway's within 5%."""
        (o,), _ = _drawn(mode, [_sc(msymbol="O")])
        (r,), _ = _drawn(mode, [_sc(msymbol=name)])
        h1, w1 = SHAPE_HW.get(r.glyph.marker, (None, None))
        assert h1 is not None, r.glyph.marker
        o_d = SYM["sym.O"]["bbox_h"]
        want_h, want_w = _rec(name)["bbox_h"] / o_d, _rec(name)["bbox_w"] / o_d
        got_h = r.glyph.size * h1 / o.glyph.size
        got_w = r.glyph.size * w1 / o.glyph.size
        assert got_h == pytest.approx(want_h, rel=0.05), name
        assert got_w == pytest.approx(want_w, rel=0.05), name

    @pytest.mark.parametrize("mode", MODES)
    def test_plus_is_two_lines(self, mode):
        assert SYM["sym.+"]["tags"] == ["line", "line"]
        assert SYM["sym.+"]["filled"] is False
        for name in ("+", "plus", "smplus"):
            (r,), _ = _drawn(mode, [_sc(msymbol=name)])
            assert r.glyph.marker == "cross", name

    @pytest.mark.parametrize("mode", MODES)
    def test_invisible_is_noted(self, mode):
        """twoway notes invisible and draws the default symbol (S17)."""
        rec = TRUTH["S17"]
        assert rec["rc"] == 0 and rec["equals_default"] is True
        assert rec["note"] == ("named style invisible not found in class "
                               "symbol, default attributes used")
        (r,), msgs = _drawn(mode, [_sc(msymbol="invisible")])
        (ref,), _ = _drawn(mode, [_sc()])
        assert (r.glyph.marker, r.glyph.size, r.glyph.fill_alpha,
                r.glyph.line_alpha) == (ref.glyph.marker, ref.glyph.size,
                                        ref.glyph.fill_alpha,
                                        ref.glyph.line_alpha)
        hits = [m for m in msgs if "invisible" in m and "symbol" in m]
        assert len(hits) == 1, msgs
        assert "invisible" not in dr.OptionTranslator._MARKER_MAP
        assert "invisible" not in dr.OptionTranslator._INVISIBLE_SYMBOLS

    @pytest.mark.parametrize("name,marker", [
        ("D", "@dash_diamond"), ("V", "@dash_chevron"),
        ("arrow", "@dash_arrow"), ("arrowf", "@dash_arrowf")])
    def test_defs_in_node(self, name, marker):
        """Each body, compiled as BokehJS compiles a function-form
        CustomJS, draws the fixture's vertex count and closedness, fills
        exactly the filled shapes and strokes once."""
        out = _run_body(dr._DASH_MARKER_DEFS[marker])
        calls = out["calls"]
        assert out["out"] is None
        rec = _rec(name)
        assert calls.count(["line"]) == 1
        assert (["fill"] in calls) is bool(rec["filled"])
        pts = [c for c in calls if c[0] in ("M", "L")]
        if rec["d"]:
            n, closed = _vertices(rec["d"][0])
            assert (["Z"] in calls) is closed
            assert len(pts) == len(re.findall(r"[ML]", rec["d"][0]))
        else:   # D: a polygon of four corners
            assert len(pts) == 4 and ["Z"] in calls
            xs = [p[1] for p in pts]
            ys = [p[2] for p in pts]
            assert max(xs) - min(xs) == pytest.approx(max(ys) - min(ys))

    def test_chevron_geometry(self):
        """V's three vertices, against its centre, are twoway's: the wide
        side 2/3 of the height above, the point 1/3 below."""
        out = _run_body(dr._DASH_MARKER_DEFS["@dash_chevron"], r=22.03)
        got = [(round(c[1], 1), round(c[2], 1)) for c in out["calls"]
               if c[0] in ("M", "L")]
        nums = [float(v) for v in re.findall(r"-?\d+\.\d+",
                                             SYM["sym.V"]["d"][0])]
        a = SYM["sym.a"]["d"][0]
        cy = (float(re.findall(r"-?\d+\.\d+", a)[3])
              + float(re.findall(r"-?\d+\.\d+", a)[-1])) / 2.0
        cx = nums[2]
        want = [(round(x - cx, 1), round(y - cy, 1))
                for x, y in zip(nums[0::2], nums[1::2])]
        for (gx, gy), (wx, wy) in zip(got, want):
            assert gx == pytest.approx(wx, abs=0.3)
            assert gy == pytest.approx(wy, abs=0.3)

    def test_function_form(self):
        """Every body is a function body (no ES module, which would be
        compiled from a blob: URL the pages' CSP refuses) and every
        CustomJS is module=False."""
        for name in dr._DASH_MARKER_DEFS:
            defs = dr._dash_marker_defs(name)
            assert list(defs) == [name]
            cb = defs[name]
            assert isinstance(cb, CustomJS) and cb.module is False
            assert not [ln for ln in cb.code.splitlines()
                        if ln.lstrip().startswith(("export", "import"))]
            assert "import(" not in cb.code and "Path2D" not in cb.code
        assert dr._dash_marker_defs("circle") == {}
        assert dr._dash_marker_defs("cross") == {}
        a, b = dr._dash_marker_defs("@dash_diamond"), \
            dr._dash_marker_defs("@dash_diamond")
        assert a["@dash_diamond"] is not b["@dash_diamond"]

    @pytest.mark.parametrize("mode", MODES)
    def test_brushed_copies_share_defs(self, mode):
        (r,), _ = _drawn(mode, [_sc(msymbol="D")])
        for attr in ("nonselection_glyph", "muted_glyph"):
            copy = getattr(r, attr)
            assert copy.marker == "@dash_diamond"
            assert "@dash_diamond" in dict(copy.defs), attr

    @pytest.mark.parametrize("mode", MODES)
    def test_hollow_chevron_never_fills(self, mode):
        (r,), _ = _drawn(mode, [_sc(msymbol="V", mfcolor="red")])
        assert r.glyph.fill_alpha == 0.0
        assert "fill.apply" not in dr._DASH_MARKER_DEFS["@dash_chevron"]
        assert "fill.apply" not in dr._DASH_MARKER_DEFS["@dash_arrow"]


# ---------------------------------------------------------------------------
# DG-12: zero- and missing-weight markers (47-06-05)
# ---------------------------------------------------------------------------
with open(os.path.join(_FIX, "weighted_markers_truth.json"),
          encoding="utf-8") as _fh:
    WMT = json.load(_fh)


def _weighted(mode, w):
    """The marker renderer of ``scatter mpg weight [aw=wt]`` drawn with the
    weights *w* (one per row of the parity frame)."""
    import numpy as np  # noqa: F401
    old = tp._DF
    tp._DF = old.assign(wt=w)
    try:
        rs, _ = _drawn(mode, [plot_for("scatter", {"weight": "aweight",
                                                   "wexp": "wt"})])
    finally:
        tp._DF = old
    (r,) = rs
    return r


def _size_spec(glyph):
    """(column, CustomJSTransform or None) of a field size spec."""
    s = glyph.size
    if isinstance(s, str):
        return s, None
    return dr._dash_spec_field(s), getattr(s, "transform", None)


def _drawn_sizes(r):
    """The sizes BokehJS draws the renderer's markers at: its size column
    through its transform's v_func, run in node as CustomJSTransform
    compiles it (new Function(...args, "xs", v_func))."""
    col, tf = _size_spec(r.glyph)
    xs = [None if v != v else float(v) for v in r.data_source.data[col]]
    if tf is None or type(tf).__name__ == "UnspecifiedType" \
            or not hasattr(tf, "v_func"):
        return [float("nan") if v is None else v for v in xs]
    args = dict(tf.args)
    src = ("const f = new Function(...%s, 'xs', %s);\n"
           "const xs = %s.map((v) => v === null ? NaN : v);\n"
           "const out = Array.from(f(...%s, xs));\n"
           "console.log(JSON.stringify(out.map((v) => Number.isNaN(v) ? "
           "null : v)));\n" % (json.dumps(list(args)),
                               json.dumps(tf.v_func), json.dumps(xs),
                               json.dumps(list(args.values()))))
    return [float("nan") if v is None else v for v in run_js(src)]


@pytest.mark.parametrize("mode", MODES)
class TestZeroWeights:
    """twoway draws a marker whose weight is zero or missing at size zero:
    a stroked circle of radius 0.25 with the marker's outline width over a
    fill circle half a width wider -- a dot as wide as its outline
    (weighted_markers_truth.json W06_zero, W06_mis: radii 0.25, fill
    radii 4.57, against R_med's 22.03 and 26.35).  dash wrote size 0,
    which BokehJS draws as nothing at all: a stroke round a circle of no
    radius paints no pixel (Chrome, test_csp_browser.py
    test_zero_weights_paint)."""

    @pytest.mark.parametrize("probe", ["W06_zero", "W06_mis"])
    def test_minimal_dot(self, mode, probe):
        import numpy as np
        w = list(tp._DF["price"].astype(float))
        w[0] = 0.0 if probe == "W06_zero" else np.nan
        r = _weighted(mode, w)
        col, _ = _size_spec(r.glyph)
        raw = np.asarray(r.data_source.data[col], dtype=float)
        # The column keeps twoway's size zero (the rescalers' value).
        assert raw[0] == 0.0
        drawn = _drawn_sizes(r)
        lw = float(r.glyph.line_width)
        rec, ref = WMT[probe], WMT["R_med"]
        # px per SVG unit: the layer's nominal size is twoway's nominal
        # ring's diameter.
        k = float(r._dash_wsize_base) / (2.0 * ref["radii"][0])
        want_w = 2.0 * (rec["fill_radii"][0] - rec["radii"][0]) * k
        want_outer = 2.0 * rec["fill_radii"][0] * k
        assert lw == pytest.approx(want_w, abs=0.2)
        # Drawn, not size 0: BokehJS strokes nothing round no radius.
        assert drawn[0] > 0, drawn[:3]
        assert drawn[0] + lw == pytest.approx(want_outer, abs=0.2)
        # The other markers are drawn at their weighted sizes.
        assert np.allclose(drawn[1:], raw[1:])

    def test_negative_still_draws_nothing(self, mode):
        import numpy as np
        w = list(tp._DF["price"].astype(float))
        w[0] = -1.0
        r = _weighted(mode, w)
        assert np.isnan(_drawn_sizes(r)[0])

    def test_js_twin_writes_zero(self, mode):
        """The saved page's rescale after a move writes 0, never NaN, for
        a drawn row whose weight is zero or missing (the transform then
        floors it)."""
        js = dr._FILTER_JS
        body = js[js.index("function dash_weighted_sizes("):
                  js.index("// ---- WP-31 F1: the fit layers' shared helpers")]
        src = body + """
const src = {data: {x: [1, 2, 3, 4], y: [1, 2, 3, NaN],
                    w: [0, null, 4, 9], c: [9, 9, 9, 9]},
             tags: ["dash_wsize=c|w|x|y|6.5|10|"],
             change: {emit: () => {}}};
dash_rescale_wsizes(src);
console.log(JSON.stringify(src.data.c.map((v) => Number.isNaN(v) ? "nan" : v)));
"""
        out = run_js(src)
        assert out[0] == 0 and out[1] == 0
        assert out[2] > 0 and out[3] == "nan"


class TestTheHelpDG12:
    def test_zero_weight_dot(self):
        """HR-19: the help's zero-weight sentence is what dash draws."""
        with open(os.path.join(os.path.dirname(__file__), "..",
                               "dash.sthlp"), encoding="utf-8") as fh:
            text = " ".join(fh.read().split())
        assert ("a zero or missing weight's is drawn at size zero -- a dot "
                "as wide as its outline, as {cmd:twoway} draws it") in text


# ---------------------------------------------------------------------------
# basic:PT-15: the documented plain-type differences (47-06-07)
# ---------------------------------------------------------------------------
def _pt15(mode, plots, df=None, bo=None):
    """The drawing of *plots* over *df* (the parity frame by default)."""
    old = tp._DF
    if df is not None:
        tp._DF = df
    try:
        return _draw(tp._spec(plots, bo or {}), mode)
    finally:
        tp._DF = old


def _finite_xy(r):
    import numpy as np
    d = r.data_source.data
    gx, gy = r.glyph.x, r.glyph.y
    x = np.asarray([np.nan if v is None else v for v in d[gx]], dtype=float)
    y = np.asarray([np.nan if v is None else v for v in d[gy]], dtype=float)
    return int((np.isfinite(x) & np.isfinite(y)).sum())


def _label_rows(fig):
    """How many marker labels the LabelSets of *fig* draw (finite x and
    y)."""
    import numpy as np
    n = 0
    for a in _mls_center(fig):
        if type(a).__name__ not in ("LabelSet", "MarkerLabels"):
            continue
        d = a.source.data
        fx, fy = dr._dash_spec_field(a.x), dr._dash_spec_field(a.y)
        if fx not in d or fy not in d:
            continue
        xs = np.asarray([np.nan if v is None else v for v in d[fx]],
                        dtype=float)
        ys = np.asarray([np.nan if v is None else v for v in d[fy]],
                        dtype=float)
        n += int((np.isfinite(xs) & np.isfinite(ys)).sum())
    return n


@pytest.mark.parametrize("mode", MODES)
class TestPT15:
    """twoway's behaviour on the basic:PT-15 cases, measured in
    marker_fidelity_truth.json (scripts/extract_marker_fidelity_truth.do,
    MF_ONLY=PT15): H01/H02 a pc row missing its second point keeps its
    first point's marker and label; A01 mlabangle(400) on pcarrow prints
    twoway's line and draws the arrows without labels; L01 a %td variable
    with value labels labels a labelled value with its label and any
    other value with its number; I01/I02 trailing immediate values are
    dropped in silence."""

    @pytest.mark.parametrize("ptype,probe", [("pcscatter", "H01"),
                                             ("pccapsym", "H02")])
    def test_pc_half_missing(self, mode, ptype, probe):
        import numpy as np
        rec = TRUTH[probe]
        assert rec["rc"] == 0 and rec["lines"] == []
        # five rows, the second missing its second point: 5 + 4 markers
        # and five labels in twoway.
        assert rec["markers"] == 9 and len(rec["labels"]) == 5
        df = tp._DF.iloc[:5].copy()
        df["x2"] = [1.0, np.nan, 3.0, 4.0, 5.0]
        d = _pt15(mode, [plot_for(ptype, {"mlabel": "rep"}, x2var="x2")], df)
        f = d.figures[0]
        mk = [r for r in drawn_renderers(f)
              if type(getattr(r, "glyph", None)).__name__ == "Scatter"
              and not dr._dash_is_swatch(r)]
        assert sum(_finite_xy(r) for r in mk) == rec["markers"]
        assert _label_rows(f) == len(rec["labels"])
        if ptype == "pccapsym":
            segs = [r for r in drawn_renderers(f)
                    if type(getattr(r, "glyph", None)).__name__ == "Segment"]
            want = sum(1 for s in rec["segments"] if s["kind"] == "line")
            got = 0
            for r in segs:
                dd = r.data_source.data
                g = r.glyph
                arr = [np.asarray([np.nan if v is None else v
                                   for v in dd[getattr(g, k)]], dtype=float)
                       for k in ("x0", "y0", "x1", "y1")]
                got += int(np.all([np.isfinite(a) for a in arr], axis=0)
                           .sum())
            assert got == want

    @pytest.mark.parametrize("ptype", ["pcarrow", "pcbarrow"])
    def test_pcarrow_mlabangle_out_of_range(self, mode, ptype):
        rec = TRUTH["A01"]
        assert rec["rc"] == 0 and rec["labels"] == []
        line = "textangle must be between -360.000 and 360.000"
        assert rec["lines"] == [line]
        d = _pt15(mode, [plot_for(ptype, {"mlabel": "rep",
                                          "mlabangle": "400"})])
        assert _label_rows(d.figures[0]) == 0
        hits = [m for m in d.warnings if "textangle" in m or
                "mlabangle" in m]
        # twoway's line, through the note channel ("dash: ").
        assert hits == ["dash: " + line], d.warnings
        # The arrows are drawn: the same shafts as without labels.
        ref = _pt15(mode, [plot_for(ptype)])
        segs = lambda fig: sorted(type(r.glyph).__name__
                                  for r in drawn_renderers(fig))
        assert segs(d.figures[0]) == segs(ref.figures[0])

    def test_date_mlabel_value_label(self, mode, monkeypatch):
        rec = TRUTH["L01"]
        assert rec["texts"][:5] == ["first", "14977", "third", "14979",
                                    "14980"]
        monkeypatch.setattr(tp, "_VALUE_LABELS", {
            **tp._VALUE_LABELS, "wl": {"15340": "first", "15342": "third"}})
        monkeypatch.setattr(tp, "_LABEL_NAMES",
                            {**tp._LABEL_NAMES, "when": "wl"})
        d = _pt15(mode, [plot_for("scatter", {"mlabel": "when"})],
                  bo={"formats": {"when": "%td"}})
        f = d.figures[0]
        col = dr._DASH_MLABEL_PREFIX + "when"
        texts = None
        for r in f.renderers:
            dd = getattr(getattr(r, "data_source", None), "data", {}) or {}
            if col in dd:
                texts = list(dd[col])
        assert texts is not None
        # twoway's rule on the frame's dates 15340.. (labels on two).
        want = ["first", "15341", "third"] + [str(v) for v in
                                              range(15343, 15350)]
        assert texts == want


class TestPT15Ado:
    def test_no_trailing_note(self):
        """I01/I02: twoway drops trailing immediate values in silence."""
        for k in ("I01", "I02"):
            assert TRUTH[k]["rc"] == 0 and TRUTH[k]["lines"] == []
        with open(os.path.join(os.path.dirname(__file__), "..", "dash.ado"),
                  encoding="utf-8") as fh:
            ado = fh.read()
        assert "ignored '\", st_local(\"_pci_left\")" not in ado
# PIC-9: an empty histogram bin draws nothing
# ---------------------------------------------------------------------------

#: The bar glyphs a histogram layer draws with: its fill and, under
#: lalign(inside) or (outside), its outline-only ``dash_outline`` Quad.
_BAR_GLYPHS = ("Quad", "VBar", "HBar")


def _hist_bars(fig):
    return [r for r in fig.renderers if isinstance(r, GlyphRenderer)
            and type(r.glyph).__name__ in _BAR_GLYPHS
            and not dr._dash_is_swatch(r)]


def _count_edge(r):
    """``(column, transform)`` of the bar edge a bin's count sets -- the
    one whose partner edge is the base: ``top`` upright, ``right`` turned;
    an outline reads its fill's specs (``sp``/``tf`` of its expressions)."""
    g = r.glyph
    for lo, hi in (("bottom", "top"), ("left", "right")):
        v = getattr(g, hi, None)
        e = getattr(v, "expr", None)
        if e is not None and "sp" in (getattr(e, "args", None) or {}):
            sp, tf = e.args["sp"], e.args["tf"]
            if hi in sp and sp[hi][0] and not sp[lo][0]:
                return sp[hi][0], tf.get(hi)
            continue
        if hasattr(g, lo) and isinstance(
                dr._dash_spec_value(getattr(g, lo)), (int, float)) \
                and dr._dash_spec_field(v):
            t = getattr(v, "transform", None)
            return dr._dash_spec_field(v), (
                None if t is None or "Unspecified" in type(t).__name__
                else t)
    raise AssertionError("no count edge on %r" % (r.tags,))


def _run_transform(tf, xs):
    """*tf*'s ``v_func`` and ``func`` over *xs*, compiled as BokehJS's
    CustomJSTransform compiles them (``new Function(...args, "xs", body)``)
    -- each value ``None`` where the result is not finite."""
    names = sorted(tf.args)
    src = """
const xs = %s.map((v) => v === null ? NaN : v);
const vals = [%s];
const v = new Function(%s, "xs", %s)(...vals, xs);
const one = new Function(%s, "x", %s);
const f = (a) => Array.from(a, (t) => Number.isFinite(t) ? t : null);
console.log(JSON.stringify({v: f(v), s: f(xs.map((x) => one(...vals, x)))}));
""" % (json.dumps([None if x != x else float(x) for x in xs]),
       ", ".join(json.dumps(tf.args[k]) for k in names),
       ", ".join(json.dumps(k) for k in names + ["xs"])[:-6],
       json.dumps(tf.v_func),
       ", ".join(json.dumps(k) for k in names + ["x"])[:-5],
       json.dumps(tf.func))
    out = run_js(src)
    assert out["v"] == out["s"], out
    return out["v"]


def _bins_drawn(r):
    """Per bin, does *r* draw it: its count edge after the edge's
    transform is a number (BokehJS's quad draws no bar whose edge is not
    finite)."""
    col, tf = _count_edge(r)
    top = [float(v) for v in r.data_source.data[col]]
    vals = top if tf is None else _run_transform(tf, top)
    return top, [v is not None and v == v for v in vals]


def _strokes(r):
    """Does *r* stroke its bars at all (a width and alpha above 0)?"""
    g = r.glyph
    lw = dr._dash_spec_value(g.line_width)
    la = dr._dash_spec_value(g.line_alpha)
    return bool(lw) and lw > 0 and isinstance(la, (int, float)) and la > 0


class TestEmptyBins:
    """B01 (marker_fidelity_truth.json): twoway's histogram mpg, bin(30)
    draws 21 bars -- 42 elements, a fill and an outline each -- and not
    one element of zero height: an empty bin draws nothing.  dash drew a
    zero-height quad for each empty bin, stroked along the base."""

    def test_twoway_draws_nothing_for_an_empty_bin(self):
        rec = TRUTH["B01"]
        assert rec["rc"] == 0 and rec["zero_height"] == 0
        assert rec["elements"] == 2 * rec["bars"] and rec["bars"] < 30

    @pytest.mark.parametrize("mode", MODES)
    @pytest.mark.parametrize("opts", [
        {}, {"lalign": "center"}, {"lalign": "outside"},
        {"horizontal": "horizontal"}, {"discrete": "discrete",
                                       "mwidth": "3"}],
        ids=["inside", "center", "outside", "horizontal", "mwidth"])
    def test_zero_bins_are_unstroked(self, mode, opts):
        """Exactly one renderer of the layer strokes (the outline under
        inside and outside, the fill under center), and it draws no bar
        for an empty bin and every other bar."""
        d = _draw(tp._spec([plot_for("histogram", dict(
            {"bin": "30"} if "discrete" not in opts else {}, **opts))],
            {"scheme": "s2color"}), mode)
        rs = _hist_bars(d.figures[0])
        live = [r for r in rs if _strokes(r)]
        assert len(live) == 1, [r.tags for r in rs]
        top, drawn = _bins_drawn(live[0])
        assert 0.0 in top and any(t > 0 for t in top)
        assert drawn == [t != 0 for t in top], list(zip(top, drawn))

    @pytest.mark.parametrize("mode", MODES)
    def test_the_key_keeps_its_stroke(self, mode):
        """start(0) leaves bin 0 empty, and BokehJS draws a legend item
        with its renderers' visuals at row 0 (GlyphRendererView.
        draw_legend, get_reference_point() ?? 0): the stroke's alpha and
        width stay one number, so the key keeps the bars' outline."""
        from bokeh.models import Legend
        d = _draw(tp._spec([plot_for("histogram", {"bin": "30",
                                                   "start": "0"}),
                            plot_for("scatter")],
                           {"scheme": "s2color"}), mode)
        fig = d.figures[0]
        live = [r for r in _hist_bars(fig) if _strokes(r)]
        assert len(live) == 1
        top, drawn = _bins_drawn(live[0])
        assert top[0] == 0 and not drawn[0]
        items = [it for leg in fig.select(type=Legend) for it in leg.items
                 if live[0] in list(it.renderers or ())]
        assert len(items) == 1

    @pytest.mark.parametrize("mode", MODES)
    def test_after_a_move(self, mode):
        """The saved page's recount (its own filter script, under node)
        and the served recount rewrite the bins' counts: a bin emptied by
        the move draws nothing, and one filled again draws its bar."""
        import js_runner
        spec = tp._spec([plot_for("histogram", {"bin": "6"})],
                        {"scheme": "s2color",
                         "filter": "foreign, type(dropdown)"})
        if mode == "standalone":
            r, _ = tp._standalone(spec)
            fig = list(r.figures.values())[0]
            (w, cb), = [(w, cb) for w, cb in zip(r.filter_widgets,
                                                 r.filter_callbacks)
                        if type(w).__name__ == "Select"]
            session = js_runner.JsSession(r.filter_callbacks)

            def move(label):
                session.set(w, tp._move_widget_value(w, "Select", label))
                session.run(cb)
        else:
            doc, _ = tp._served(spec)
            fig = [p for p in doc.select(dict(type=Plot))
                   if "dash_key_cell" not in (p.tags or [])][0]
            w, = [w for w in tp._widgets_of(doc)
                  if type(w).__name__ == "Select"]

            def move(label):
                tp._fire(w, [v for v, lab in w.options if lab == label][0])
        live, = [r for r in _hist_bars(fig) if _strokes(r)]
        seen = []
        for label in ("Foreign", "Domestic", "All"):
            move(label)
            top, drawn = _bins_drawn(live)
            assert drawn == [t != 0 for t in top], (label, top, drawn)
            seen.append(top)
        # A bin is empty under one move and filled under another.
        assert any(a[i] == 0 and b[i] > 0 or a[i] > 0 and b[i] == 0
                   for a, b in zip(seen, seen[1:])
                   for i in range(min(len(a), len(b))))


# ---------------------------------------------------------------------------
# PIC-10: a dot row for an observation whose y is missing
# ---------------------------------------------------------------------------

def _sp500_45():
    """sysuse sp500 in 1/45 with close missing in row 3, as
    scripts/extract_marker_fidelity_truth.do draws R01/R02 (the dates are
    any 45 distinct days: they place the rows, not the dots)."""
    import numpy as np
    import pandas as pd
    sp = pd.read_csv(os.path.join(_FIX, "data", "sp500.csv")).iloc[:45]
    close = sp["close"].to_numpy(dtype=float).copy()
    close[2] = np.nan
    return pd.DataFrame({"close": close,
                         "date": 14977.0 + np.arange(45, dtype=float)})


def _dot_layer(mode, tmp_path, options):
    import test_bar_range_geometry as bg
    p = {"type": "dot", "yvar": "close", "xvar": "date",
         "options": dict(options)}
    figs, _ = bg._figs(mode, tmp_path, bg._spec([p]), _sp500_45())
    (r,) = [r for r in figs[0].renderers
            if "dash_dots" in (getattr(r, "tags", None) or ())]
    return r


def _js_dots():
    js = dr._DASH_AXIS_FINISH_JS
    a = js.index("function dash_dot_positions(")
    b = js.index("// WP-31 D15:", a)
    return js[a:b]


_DOT_MODES = ("saved", "served")


class TestDotRows:
    """R01/R02 (marker_fidelity_truth.json): twoway's dot close date in
    1/45 (sp500, close missing in row 3) draws 45 rows of 75 dots, 3375 in
    all -- the missing close's row too (yxview_dot_draw.ado
    draw_full_dots loops over every observation, x only) -- and under
    dotextend(no) 1854 dots in 44 rows.  dash drew 44 rows, 3300 dots."""

    @pytest.mark.parametrize("mode", _DOT_MODES)
    def test_count_matches_twoway(self, mode, tmp_path):
        rec = TRUTH["R01"]
        assert rec == {"dots": 3375, "rc": 0, "rows": 45}
        d = _dot_layer(mode, tmp_path, {"ndots": "75"}).data_source.data
        assert (len(d["y"]), len(set(d["x"]))) == (rec["dots"], rec["rows"])

    @pytest.mark.parametrize("mode", _DOT_MODES)
    def test_extend_no_keeps_twoways_count(self, mode, tmp_path):
        rec = TRUTH["R02"]
        d = _dot_layer(mode, tmp_path, {"ndots": "75", "dotextend": "no"}
                       ).data_source.data
        assert (len(d["y"]), len(set(d["x"]))) == (rec["dots"], rec["rows"])

    @pytest.mark.parametrize("mode", _DOT_MODES)
    def test_missing_y_keeps_its_row(self, mode, tmp_path):
        """The missing close's row (its date, 14979) runs the whole scale,
        as every other row does."""
        d = _dot_layer(mode, tmp_path, {}).data_source.data
        runs = {}
        for x, y in zip(d["x"], d["y"]):
            runs.setdefault(float(x), []).append(float(y))
        assert 14979.0 in runs
        assert sorted(runs[14979.0]) == sorted(runs[14977.0])

    def test_extend_words(self):
        """_dash_dot_extends reads dotextend() as twoway's yesno does."""
        for v in ("", "yes", "y", "on", "No", "anything"):
            assert dr._dash_dot_extends({"dotextend": v}), v
        for v in ("n", "no", "off", "f", "fa", "fal", "fals", "false"):
            assert not dr._dash_dot_extends({"dotextend": v}), v
        assert dr._dash_dot_extends(None)

    def test_python_rule(self):
        pos, rows, _ = page_calls.dot_positions(
            0, 1, [0.5, float("nan")], True, 11)
        assert sorted(set(rows.tolist())) == [0, 1]
        assert list(rows).count(1) == list(rows).count(0) > 0

    def test_js_twin_agrees(self):
        """dash_dot_positions and dash_fill_dots (_DASH_AXIS_FINISH_JS):
        under extend the missing value's row is drawn; under
        dotextend(no) it is not; a missing x draws no row either way."""
        src = _js_dots() + r"""
function dash_axis_same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
const out = {};
out.pos = dash_dot_positions(0, 1, [0.5, NaN], true, 11, Infinity)[1];
out.posno = dash_dot_positions(0, 1, [0.5, NaN], false, 11, Infinity)[1];
for (const ext of [true, false]) {
  const ds = {data: {}};
  const ms = {data: {y: [0.5, null, 0.25], x: [1, 2, null]}};
  dash_fill_dots({dots: [{dsrc: 0, msrc: 1, along: "y", across: "x",
                          mfilt: -1, extend: ext, ndots: 11, max: 1e18}]},
                 [ds, ms], 0, 1);
  out[ext ? "fill" : "fillno"] = Array.from(new Set(ds.data.x));
}
console.log(JSON.stringify(out));
"""
        got = run_js(src)
        assert sorted(set(got["pos"])) == [0, 1]
        assert sorted(set(got["posno"])) == [0]
        assert got["fill"] == [1, 2] and got["fillno"] == [1]


# ---------------------------------------------------------------------------
# PIC-16: a dot plot's dot floored on its fill plus outline
# ---------------------------------------------------------------------------

with open(os.path.join(_FIX, "dot_truth.json"), encoding="utf-8") as _fh:
    DOT = json.load(_fh)


class TestDotFloor:
    """dot_truth.json D01 (``dot mpg weight in 1/5``, the default dot):
    twoway strokes a ring of radius 1.49 with a 5.76-wide outline (SVG
    units on its 3960 x 2880 canvas), 8.74 across -- 0.30 rs, 1.52
    outline widths.  dash floored the fill to 1 px before adding the
    0.768 px outline: 1.77 px, 2.30 widths."""

    @pytest.mark.parametrize("mode", MODES)
    def test_outer_diameter(self, mode):
        rec = DOT["D01"]
        (w,) = rec["dot_stroke_width"]
        outer = 2 * rec["dot_r"] + w
        assert outer / (min(rec["canvas"]) / 100) == pytest.approx(
            0.30, abs=0.01)
        d = _draw(tp._spec([plot_for("dot")], {"scheme": "s2color"}), mode)
        (r,) = [r for r in d.figures[0].renderers
                if "dash_dots" in (r.tags or [])]
        g = r.glyph
        drawn = (float(g.size) + float(g.line_width)) / float(g.line_width)
        assert drawn == pytest.approx(outer / w, abs=0.02)

    @pytest.mark.parametrize("mode", MODES)
    def test_at_least_one_pixel(self, mode):
        """With no outline the dot keeps the floor: 1 px across."""
        d = _draw(tp._spec([plot_for("dot", {"dlwidth": "none"})],
                           {"scheme": "s2color"}), mode)
        (r,) = [r for r in d.figures[0].renderers
                if "dash_dots" in (r.tags or [])]
        assert float(r.glyph.size) + float(r.glyph.line_width) \
            == pytest.approx(1.0)


class TestTheHelp:
    """The help's claims PIC-16 and PIC-17 make."""

    _HELP = open(os.path.join(os.path.dirname(__file__), "..", "dash.sthlp"),
                 encoding="utf-8").read()

    @staticmethod
    def _flat(text):
        return " ".join(text.split())

    def test_dot_floor_includes_the_outline(self):
        assert ("a dot is drawn at least one pixel across, its outline "
                "included") in self._flat(self._HELP)

    def test_dot_patterns_whole_pixel(self):
        """PIC-17: Bokeh's DashPattern takes whole pixels, so the
        rounding stays, documented as a difference from twoway."""
        flat = self._flat(self._HELP)
        i = flat.index("{title:Differences from twoway}")
        j = flat.index("{marker subcommands}", i)
        assert ("A line pattern's dashes are drawn to the whole pixel (the "
                "browser library takes whole pixels), so {cmd:dot} and "
                "{cmd:tight_dot} are coarser than {cmd:twoway}'s"
                ) in flat[i:j]


# ---------------------------------------------------------------------------
# S3 batch 6 (D80): a scheme file twoway refuses
# ---------------------------------------------------------------------------

#: twoway's lines for a scheme with none of the four style keys
#: (marker_fidelity_truth.json K01, MF_ONLY=S3B6 K02-K13).
_K_NOTES = [
    "(note:  graphstyle graph not found in scheme, default attributes used)",
    "(note:  graphstyle not found in scheme, default attributes used)",
    "(note:  plotregionstyle twoway not found in scheme, default attributes "
    "used)",
    "(note:  plotregionstyle not found in scheme, default attributes used)",
    "option seriesid() not allowed"]


class TestSchemeRefusal:
    """K01 "color p1 navy", K02 a comment, K03 graphsize x and y, K05 an
    #include of K01's file, K10 seriesstyle p1, and K01's file on line
    (K12) and two plots (K13): twoway prints the same four notes, once,
    and stops, r(198); K06 #include s2color and K07 an #include nothing
    resolves draw.  dash.ado refuses the first kind in those words
    (_dash_scheme_lacks; test_custom_scheme.cscript SP-09 runs both)."""

    @pytest.mark.parametrize("key", ["K01", "K02", "K03", "K05", "K10",
                                     "K12", "K13"])
    def test_twoway_refuses(self, key):
        assert TRUTH[key]["rc"] == 198
        assert TRUTH[key]["lines"] == _K_NOTES

    def test_twoway_draws_an_include(self):
        assert (TRUTH["K06"]["rc"], TRUTH["K06"]["lines"]) == (0, [])
        assert TRUTH["K07"]["rc"] == 0
        assert TRUTH["K07"]["lines"] == [
            "(note: scheme q6nosuch not found, using s2color)"]

    def test_a_partial_file_is_refused_after_other_notes(self):
        """K04, K08, K09, K11: a file with some of the four keys; twoway
        refuses it after other notes, which dash does not repeat."""
        for key in ("K04", "K08", "K09", "K11"):
            assert TRUTH[key]["rc"] == 198
            assert TRUTH[key]["lines"][-1] == _K_NOTES[-1]
            assert TRUTH[key]["lines"][:-1] != _K_NOTES[:-1]

    def test_dash_prints_twoways_lines(self):
        # Flipped (S3 batch 8, D80): the four notes are no longer a list in
        # dash.ado.  dash_parse.mata's _dash_sch_get writes the note of each
        # key twoway looks up and does not find, and dash.ado's
        # _dash_scheme_check the closing line; test_custom_scheme.cscript
        # SP-09 and SP-10 run twoway and dash on each file.
        here = os.path.dirname(__file__)
        with open(os.path.join(here, "..", "dash.ado"), encoding="utf-8") as fh:
            ado = fh.read()
        with open(os.path.join(here, "..", "dash_parse.mata"),
                  encoding="utf-8") as fh:
            mata = fh.read()
        m = re.search(r"program define _dash_scheme_check\n(.*?)\nend\n", ado,
                      re.S)
        assert m, "dash.ado's scheme refusal is not where it was"
        assert ('display as error "%s"' % _K_NOTES[-1]) in m.group(1)
        assert "exit 198" in m.group(1)
        assert '" not found in scheme, default attributes used"' in mata
        for k in ("graphstyle", "plotregionstyle"):
            assert '_dash_sch_get(A, "%s"' % k in mata


# ---------------------------------------------------------------------------
# S3 batch 8 (D80): scheme files holding some of twoway's keys
# ---------------------------------------------------------------------------

#: The keys twoway's graph style default reads, in order, each noted with
#: its class default when no line holds it (K11; dash_parse.mata
#: _dash_sch_sub).
_DEFAULT_KEYS = (
    ["areastyle graph", "areastyle inner_graph"]
    + [k for w in ("title", "subtitle", "caption", "note", "legend",
                   "zyx2legend")
       for k in ("clockdir %s_position" % w, "yesno %s_span" % w)]
    + ["yesno alt_xaxes", "yesno alt_yaxes", "yesno x2axis_ontop",
       "yesno y2axis_onright", "compass2dir graph_aspect",
       "yesno adj_xmargins", "yesno adj_ymargins", "plotregionstyle graph"])


def _miss(key):
    return "(note:  %s not found in scheme, default attributes used)" % key


class TestSchemeKeys:
    """K14-K52 (MF_ONLY=S3B8): what twoway looks up in a scheme file
    holding some of its keys, which dash_parse.mata's
    _dash_scheme_refusal follows (test_custom_scheme.cscript SP-10 runs
    twoway and dash on such files and compares every line)."""

    def test_default_reads_its_keys_then_twoway(self):
        want = [n for k in _DEFAULT_KEYS for n in (_miss(k),
                                                   _miss(k.split()[0]))]
        want += [_miss("plotregionstyle twoway"), _miss("plotregionstyle"),
                 _K_NOTES[-1]]
        assert (TRUTH["K11"]["rc"], TRUTH["K11"]["lines"]) == (198, want)
        # Flipped (S3 batch 14, D80): the keys are a row of
        # _dash_sch_table, every shipped style's, not literals of their own.
        assert _s14_table()[("graphstyle", "default")] == list(_DEFAULT_KEYS)

    @pytest.mark.parametrize("key,rc,lines", [
        ("K14", 198, ["(note:  named style . not found in class numstyle, "
                      "default attributes used)"]),
        ("K15", 198, ["(note:  named style abc not found in class numstyle, "
                      "default attributes used)"]),
        ("K16", 198, []), ("K18", 198, []), ("K17", 0, None)])
    def test_pcycle_over_s2color(self, key, rc, lines):
        """numstyle pcycle after #include s2color: no number is two notes,
        0 or less none, then the refusal; 1.5 is drawn."""
        assert TRUTH[key]["rc"] == rc
        if lines is not None:
            if lines:
                lines = lines + ["(note:  named style 1 not found in class "
                                 "numstyle, default attributes used)"]
            assert TRUTH[key]["lines"] == lines + [_K_NOTES[-1]]

    def test_a_pcycle_beside_default_goes_on(self):
        """K19 (pcycle 15) and K21 (numstyle p 15): twoway reads past the
        plot region and refuses in other words.  Flipped (S3 batch 14,
        D80): dash now prints them and refuses (_dash_sch_tail;
        test_custom_scheme.cscript SP-11)."""
        assert TRUTH["K19"]["lines"] == TRUTH["K21"]["lines"]
        assert TRUTH["K19"]["lines"][:46] == TRUTH["K11"]["lines"][:46]
        assert TRUTH["K19"]["rc"] == 198
        assert TRUTH["K19"]["lines"][-1] == "option plotregion1 not allowed"
        assert len(TRUTH["K19"]["lines"]) == 60

    def test_a_style_is_read_once_a_graph(self):
        """plotregionstyle graph and twoway both twoway (K22), or twoway as
        the class default (K47): its two areastyle keys are noted once."""
        for key, n in (("K22", 47), ("K47", 49)):
            ln = TRUTH[key]["lines"]
            assert len(ln) == n
            assert ln.count(_miss("areastyle twoway_plotregion")) == 1

    @pytest.mark.parametrize("key,same", [
        ("K48", "K04"), ("K49", "K08"), ("K51", "K11"), ("K52", "K01"),
        ("K36", "K01"), ("K31", "K11"), ("K44", "K11"), ("K50", "K20")])
    def test_other_routes_print_the_graphs_lines(self, key, same):
        """set scheme naming a file no graph has used (K48a-K52a rc 0,
        nothing printed), a file shadowing s1mono first on the ado-path
        (K36), an #include of such a file (K31) and both graphstyle lines
        (K44): the lines of the same keys under scheme()."""
        assert (TRUTH[key]["rc"], TRUTH[key]["lines"]) == (
            TRUTH[same]["rc"], TRUTH[same]["lines"])
        if key in ("K48", "K49", "K51", "K52"):
            assert (TRUTH[key + "a"]["rc"], TRUTH[key + "a"]["lines"]) == (0, [])

    def test_a_name_scheme_used_is_kept_under_set_scheme(self):
        """K35: set scheme naming a file scheme() has used this session
        prints the plot region's notes only.  Flipped (S3 batch 14, D80):
        dash reads the scheme twoway loaded last, .__SCHEME.scheme_name,
        and prints the same (S14Z_*; test_custom_scheme.cscript SP-11)."""
        assert TRUTH["K35"]["lines"] == [
            _miss("plotregionstyle twoway"), _miss("plotregionstyle"),
            _K_NOTES[-1]]
        assert TRUTH["K37"] == {"rc": 0, "lines": []}


def _s14_keys(lines):
    """The keys a record's notes look up, in order: "class id" for a
    key and its class default's note, "class" for a class default alone."""
    out, i = [], 0
    while i < len(lines):
        m = re.match(r"\(note:  (\S+) (\S+) not found in scheme", lines[i])
        if m:
            out.append(m.group(1) + " " + m.group(2))
            i += 2
            continue
        m = re.match(r"\(note:  (\S+) not found in scheme", lines[i])
        assert m, lines[i]
        out.append(m.group(1))
        i += 1
    return out


def _s14_table():
    """dash_parse.mata _dash_sch_table's rows: {(class, style): keys}."""
    with open(os.path.join(os.path.dirname(__file__), "..",
                           "dash_parse.mata"), encoding="utf-8") as fh:
        mata = fh.read()
    rows = re.findall(r'T = T \\ \("(\w+)", "([\w#]+)", "([^"]*)"\)', mata)
    return {(c, v): [k for k in ks.split(";") if k] for c, v, ks in rows}


class TestStyleKeys:
    """S3 batch 14 (D80), MF_ONLY=S3B14: the keys each shipped style reads
    (S14G_*, S14P_*, S14A_*, S14L_*, S14S_*) are dash_parse.mata's table,
    p# measured at p1 and p2; test_custom_scheme.cscript SP-11 runs twoway
    and dash on such files and compares every line."""

    #: key prefix, class, the notes before and after the style's own
    _GROUPS = (("S14G_", "graphstyle", [], ["plotregionstyle twoway"]),
               ("S14P_", "plotregionstyle", ["graphstyle graph"], []),
               ("S14A_", "areastyle", ["graphstyle graph"],
                ["areastyle twoway_iplotregion"]),
               ("S14L_", "linestyle", ["graphstyle graph", "linestyle"],
                ["shadestyle plotregion", "areastyle twoway_iplotregion"]),
               ("S14S_", "shadestyle", ["graphstyle graph", "linestyle",
                                        "linestyle plotregion"],
                ["areastyle twoway_iplotregion"]))
    #: styles a plotregionstyle names direct (=areastyle ...)
    _DIRECT = {("plotregionstyle", "graphbg"): ["=areastyle background",
                                                "areastyle inner_plotregion"],
               ("plotregionstyle", "transparent"): ["=areastyle none",
                                                    "=areastyle none"]}

    def test_the_table_is_the_measurement(self):
        table = _s14_table()
        n = 0
        for pre, cls, before, after in self._GROUPS:
            for key in sorted(k for k in TRUTH if k.startswith(pre)):
                rec = TRUTH[key]
                assert rec["rc"] == 198
                assert rec["lines"][-1] == _K_NOTES[-1]
                got = _s14_keys(rec["lines"][:-1])
                assert got[:len(before)] == before, key
                got = got[len(before):len(got) - len(after)]
                v = key[len(pre):]
                m = re.match(r"^p([12])([a-z]*)$", v)
                if m:
                    v = "p#" + m.group(2)
                    got = [k.replace("p" + m.group(1), "p#") for k in got]
                want = table[(cls, v)]
                if (cls, v) in self._DIRECT:
                    assert want == self._DIRECT[(cls, v)], key
                else:
                    assert got == want, key
                n += 1
        assert n == 5 + 21 + 31 + 83 + 32

    def test_past_the_plot_region(self):
        """S14T_*: a pcycle above 0 beside graphstyle graph default reads
        each plot's pstyle, the axes and the legend, then "option
        plotregion1 not allowed", r(198), on every plot type."""
        for key in (k for k in TRUTH if k.startswith("S14T_")):
            assert TRUTH[key]["rc"] == 198, key
            assert TRUTH[key]["lines"][-1] == "option plotregion1 not allowed", key
        for t, stub in (("scatter", ""), ("line", "line"), ("area", "area"),
                        ("bar", "bar"), ("pcarrow", "arrow")):
            assert _miss("pstyle p1" + stub) in TRUTH["S14T_" + t]["lines"]

    def test_the_scheme_twoway_keeps(self):
        """S14Z_*: set scheme loads nothing (.__SCHEME keeps its name); a
        graph in c(scheme) loads it, and the next graph prints only the
        keys it looks up; scheme() always loads afresh."""
        assert TRUTH["S14Z_04"]["lines"] == ["scheme_name q14z1"]
        assert TRUTH["S14Z_06"]["lines"] == ["scheme_name q14z2"]
        assert len(TRUTH["S14Z_05"]["lines"]) == 7
        assert TRUTH["S14Z_07"]["lines"] == [
            _miss("graphstyle graph"), _miss("graphstyle"), _K_NOTES[-1]]
        assert len(TRUTH["S14Z_09"]["lines"]) == 47
        assert len(TRUTH["S14Z_12"]["lines"]) == 7



def _s18_own(target, base, lines):
    """The notes a style's keys print: the record less its class's
    baseline, where the target key's lookup notes (each a key and its
    class default's, or a class default alone) stand; a key looked up
    again once it resolves prints nothing."""
    cls = target.split()[0]
    pair = [_miss(target), _miss(cls)] if " " in target else [_miss(target)]
    n = len(pair)
    at = [i for i in range(len(base) - n + 1) if base[i:i + n] == pair]
    assert at, target
    head, rest, i = base[:at[0]], [], at[0] + n
    while i < len(base):
        if base[i:i + n] == pair:
            i += n
            continue
        rest.append(base[i])
        i += 1
    assert lines[:len(head)] == head, target
    assert lines[len(lines) - len(rest):] == rest, target
    return lines[len(head):len(lines) - len(rest)]


class TestStyleKeysPast:
    """S3 batch 18 (D80), MF_ONLY=S3B18: the keys each shipped style of
    the classes a drawn plot type reaches past the plot region reads
    (S18_<class>_<style>, beside its class's baseline S18_<class>) are
    dash_parse.mata's table, p# measured at p1 and p2; recast() reads its
    type's pstyle and p() is read as pstyle() (S18R_*, S18Q_*, S18Y_*).
    test_custom_scheme.cscript S3B18-sch5-1 to -3 run twoway and dash on
    such files and compare every line."""

    #: code: (the key the chain resolves to the style, its class)
    _TARGET = {"sr": "pstyle p1", "mk": "markerstyle p1",
               "lb": "labelstyle p1", "cn": "connectstyle p1",
               "tb": "textboxstyle axis_title",
               "ax": "axisstyle vertical_default",
               "tk": "ticksetstyle major_vert_default",
               "lg": "legendstyle", "cl": "clegendstyle",
               "zy": "zyx2style p1", "tc": "tickstyle default",
               "gr": "gridstyle major"}
    _CLASS = {"sr": "seriesstyle", "mk": "markerstyle", "lb": "labelstyle",
              "cn": "connectstyle", "tb": "textboxstyle", "ax": "axisstyle",
              "tk": "ticksetstyle", "lg": "legendstyle",
              "cl": "clegendstyle", "zy": "zyx2style", "tc": "tickstyle",
              "gr": "gridstyle"}

    @staticmethod
    def _expand(table, keys):
        """A row's keys with each style it names direct (=class style)
        replaced by that style's keys."""
        out = []
        for k in keys:
            if k.startswith("="):
                c, v = k[1:].split()
                out += TestStyleKeysPast._expand(table, table[(c, v)])
            else:
                out.append(k)
        return out

    def test_the_table_is_the_measurement(self):
        table = _s14_table()
        n = 0
        for key in sorted(k for k in TRUTH if re.match(r"S18_[a-z]{2}_", k)):
            code, v = re.match(r"S18_([a-z]{2})_(.+)$", key).groups()
            if code not in self._TARGET:
                continue
            rec = TRUTH[key]
            assert rec["rc"] == 198, key
            assert rec["lines"][-1] == "option plotregion1 not allowed", key
            own = _s18_own(self._TARGET[code],
                           TRUTH["S18_" + code]["lines"], rec["lines"])
            if (code, v) == ("cn", "stepstair"):
                # graph query lists it; Stata finds no style of that name,
                # notes it and looks the class default up
                assert own == ["(note:  named style stepstair not found in"
                               " class connectstyle, default attributes"
                               " used)", _miss("connectstyle")]
                continue
            got = _s14_keys(own)
            m = re.match(r"^p([12])([a-z]*)$", v)
            if m:
                v = "p#" + m.group(2)
                got = [k.replace("p" + m.group(1), "p#") for k in got]
            want = self._expand(table, table[(self._CLASS[code], v)])
            assert got == want, key
            n += 1
        assert n == 185

    def test_symbol_and_zyx2rule_read_none(self):
        """A symbol or zyx2rule line that resolves prints no note of its
        own; under symbol p1 the marker's back symbol, symbol p1back, is
        silent too."""
        base = TRUTH["S18_sy"]["lines"]
        quiet = [x for x in base if x not in (
            _miss("symbol p1"), _miss("symbol p1back"), _miss("symbol"))]
        n = 0
        for key in (k for k in TRUTH if k.startswith("S18_sy_")):
            assert TRUTH[key]["lines"] == quiet, key
            n += 1
        assert n == 28
        base = TRUTH["S18_zr"]["lines"]
        for key in (k for k in TRUTH if k.startswith("S18_zr_")):
            assert TRUTH[key]["lines"] == [
                x for x in base if x not in (_miss("zyx2rule contour"),
                                             _miss("zyx2rule"))], key
        mata = open(os.path.join(os.path.dirname(__file__), "..",
                                 "dash_parse.mata"), encoding="utf-8").read()
        assert '"numstyle", "symbol", "zyx2rule"), cls)) return(1)' in mata

    def test_recast_reads_the_drawn_types_pstyle(self):
        for key, stub in (("S18R_sl", "line"), ("S18R_ls", ""),
                          ("S18R_sa", "area"), ("S18R_sb", "bar"),
                          ("S18R_sc", ""), ("S18R_ss", ""),
                          ("S18R_rr", "line"), ("S18R_rb", "bar"),
                          ("S18R_pa", "arrow"), ("S18R_lf", "")):
            lines = TRUTH[key]["lines"]
            assert TRUTH[key]["rc"] == 198 and lines[-1] == "option plotregion1 not allowed"
            assert [x for x in lines if x.startswith("(note:  pstyle p")] \
                == [_miss("pstyle p1" + stub)], key
        assert [x for x in TRUTH["S18R_s2"]["lines"]
                if x.startswith("(note:  pstyle p")] == [
                    _miss("pstyle p1line"), _miss("pstyle p2line")]

    def test_p_is_read_as_pstyle(self):
        """p(p3) reads seriesstyle p3 as pstyle(p3) does, and over a
        pstyle() beside it."""
        assert TRUTH["S18Q_l3"]["lines"] == TRUTH["S14T_p3"]["lines"]
        assert TRUTH["S18Q_pp"]["lines"] == TRUTH["S18Q_p3"]["lines"]
        assert TRUTH["S18Q_ci"]["lines"] == TRUTH["S14T_pci2"]["lines"]

    def test_a_name_no_style_has(self):
        """pstyle(foo): its note, then pstyle's class default looked up."""
        lines = TRUTH["S18Y_foo"]["lines"]
        i = lines.index(_miss("pstyle p1"))
        assert lines[i:i + 4] == [
            _miss("pstyle p1"), _miss("pstyle"),
            "(note:  named style foo not found in class seriesstyle,"
            " default attributes used)", _miss("pstyle")]
        assert TRUTH["S18Y_none"]["lines"] == [
            x.replace("style foo", "style none") for x in lines]
