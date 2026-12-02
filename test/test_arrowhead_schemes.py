"""BUGS.md "pcarrow with pstyle(p1) draws its head at the arrow style's
size; twoway draws p1's" and "Under economist, a pcarrow in the plain p#
style has an open head; twoway's is filled and barbed" (D80 batch 15).

twoway's answers are test/fixtures/arrowhead_scheme_truth.json (scripts/
extract_arrowhead_scheme_truth.do), measured under every shipped scheme.
A head is drawn in the marker style its layer draws in: pcarrow's own,
markerstyle p#arrow -- ``symbolsize parrow`` long with no barb -- or,
under pstyle(p#), mstyle(p#) or a recast() name reached through its flags,
markerstyle p# -- ``symbolsize p#`` long and barbed ``symbolsize p#back``
deep (``.__SCHEME``'s ``pback``: zero in every shipped scheme but
economist, whose ``huge`` draws a filled polygon).  The half-angle is
28.64 degrees in every scheme and style; the fill and outline are the
style's colours at its width.  msize() and barbsize() take the style's
size as their default: ``msize(*2)`` over p1 is twice p1's,
``barbsize(*.5)`` over economist's p1 is half its ``huge`` (2.43) and
``barbsize(*2)`` on pcarrow's own head is twice zero, an open head.

pcarrow, pcarrowi, pcbarrow (both heads), pcspike recast(pcarrow) and
recast(pcbarrow) by name and through their flags are each drawn from the
command twoway ran, read back into the options dash.ado writes.
"""
import json
import math
import os
import re
import sys
import tempfile
import warnings

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from bokeh.models import ColumnDataSource, MultiLine, Patches  # noqa: E402
from bokeh.plotting import figure  # noqa: E402
from js_runner import requires_node  # noqa: E402

with open(os.path.join(_HERE, "fixtures", "arrowhead_scheme_truth.json"),
          encoding="utf-8") as _fh:
    FX = json.load(_fh)
P = FX["probes"]

#: dash's one unit: 1 relative size unit is 3.84 px (SchemeParser
#: _markersize_px).
RS = dr.OptionTranslator.PT_PER_RS * dr.OptionTranslator.PX_PER_PT

#: The extract script's rows, y1 x1 y2 x2.
ROWS = [(1.0, 1.0, 3.0, 2.0), (2.0, 4.0, 4.0, 3.0)]

#: The scheme of the extract script's own (s2color with one plot's back
#: size), written where dash reads a user's scheme.
_ZARROWBK = "#include s2color\nsymbolsize p2back large\n"

#: D80 batch 18: the extract script's scheme zarrownm, stcolor with the
#: keys a named markerstyle's size, back size and angle could read set.
_ZARROWNM = ("#include stcolor\nsymbolsize ci vhuge\n"
             "symbolsize histback tiny\nsymbolsize backsymbol vhuge\n"
             "symbolsize p1 tiny\nsymbolsize p1box vhuge\n"
             "anglestyle ci 45\n")

_OWN_SCHEMES = {"zarrowbk": _ZARROWBK, "zarrownm": _ZARROWNM}

_SCHEMES: dict = {}


def _scheme(name):
    """A parser for *name*; the extract script's own schemes each from a
    folder of its own."""
    if name not in _SCHEMES:
        if name in _OWN_SCHEMES:
            d = tempfile.mkdtemp()
            with open(os.path.join(d, "scheme-%s.scheme" % name), "w",
                      encoding="utf-8") as fh:
                fh.write(_OWN_SCHEMES[name])
            _SCHEMES[name] = dr.SchemeParser(name, ado_dirs=(d,))
        else:
            _SCHEMES[name] = dr.SchemeParser(name)
    return _SCHEMES[name]


def _layer(cmd):
    """(plot type, options) dash.ado writes for twoway's *cmd*: recast()
    by its name is that type, through its flags (two words) the type in
    the plain p# style (``typesfx generic``)."""
    ptype, _, rest = cmd.partition(" ")
    opts = dict(re.findall(r"(\w+)\(([^)]*)\)", rest.partition(",")[2]))
    rc = opts.pop("recast", "")
    if rc:
        words = rc.split()
        ptype = words[0]
        if len(words) > 1:
            opts["typesfx"] = "generic"
    return ptype, opts


def _draw(scheme, ptype, opts):
    """(head renderer, arrowhead script) of *ptype* drawn over ROWS."""
    gm = dr.GlyphMapper(scheme=_scheme(scheme))
    fig = figure()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if ptype == "pcarrowi":
            gm.map_pcarrowi(fig, [list(r) for r in ROWS], dict(opts))
        else:
            df = pd.DataFrame(ROWS, columns=["y1", "x1", "y2", "x2"])
            getattr(gm, "map_" + ptype)(fig, ColumnDataSource(df), "y1",
                                        "x1", "y2", "x2", dict(opts))
    [hr] = [r for r in fig.renderers if "dash-arrowhead" in (r.tags or [])]
    [cb] = [m for m in fig.references()
            if getattr(m, "name", "") == "dash_arrow_head"]
    return hr, cb


def _head(key):
    """dash's head for probe *key*: size, barb and outline width in
    relative units, the half-angle in degrees, filled, fill, outline."""
    row = P[key]
    ptype, opts = _layer(row["cmd"])
    hr, cb = _draw(row["scheme"], ptype, opts)
    g = hr.glyph
    filled = isinstance(g, Patches)
    assert filled or isinstance(g, MultiLine)
    return {"size": float(np.nanmedian(np.asarray(
                cb.args["src"].data[dr.GlyphMapper._HEAD_PX],
                dtype=float))) / RS,
            "barb": float(cb.args["barb"]) / RS,
            "angle": math.degrees(float(cb.args["ang"])),
            "filled": filled, "line_w": float(g.line_width) / RS,
            "fill": str(g.fill_color).lower() if filled else None,
            "line": str(g.line_color).lower()}


def _near(a, b, rel=0.01, abs_=0.005):
    return abs(a - b) <= max(abs_, rel * abs(b))


class TestTheFixture:
    def test_meta_and_every_scheme(self):
        meta = FX["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted",
                  "source"):
            assert meta.get(k), k
        assert meta["source"] == "scripts/extract_arrowhead_scheme_truth.do"
        assert set(FX["schemes"]) == set(dr.SchemeParser._BUILTIN_NAMES) \
            | {"zarrowbk"}
        for s in dr.SchemeParser._BUILTIN_NAMES:
            for p in ("", "-p1", "-p2", "-p3"):
                assert "pcarrow%s|%s" % (p, s) in P

    def test_every_probe_drew_in_silence(self):
        bad = [k for k, r in P.items() if r["rc"] or r["notes"]
               or r.get("open_heads", 0) + r.get("filled_heads", 0) == 0]
        assert not bad, bad

    def test_twoways_rule(self):
        """The class values are what the SVG draws: a head with a back
        size is filled, one without is two open strokes."""
        bad = []
        for k, r in P.items():
            filled = r["filled_heads"] > 0
            if filled != (r["class_backsize"] != 0):
                bad.append((k, "filled"))
            if not _near(r["size_rs"], r["class_size"], 0.01):
                bad.append((k, "size", r["size_rs"], r["class_size"]))
            if filled and not _near(r["barb_rs"], r["class_backsize"], 0.01):
                bad.append((k, "barb", r["barb_rs"], r["class_backsize"]))
        assert not bad, bad


class TestTheStyleSize:
    """BUGS.md "pcarrow with pstyle(p1) draws its head at the arrow
    style's size; twoway draws p1's"."""

    def test_the_head_is_the_styles_size(self):
        """Every probe: the head's length and half-angle are its style's
        (stcolor's p# small where p#arrow's is medium, economist's large,
        s1manual's 2.2), and msize() takes that size as its default."""
        bad = []
        for k, r in sorted(P.items()):
            got = _head(k)
            # D80 batch 18: a flat head (angle 0, barbed: no area) draws
            # no ink, so its length is not seen; its angle is checked.
            if not r.get("flat_heads") and \
                    not _near(got["size"], r["class_size"]):
                bad.append((k, "size", round(got["size"], 4),
                            r["class_size"]))
            if not _near(got["angle"], r["class_angle"], 0, 0.01):
                bad.append((k, "angle", got["angle"], r["class_angle"]))
        assert not bad, "\n".join(map(str, bad[:40])) + f"\n({len(bad)})"

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_the_page_draws_p1s_size(self, mode):
        """stcolor's pcarrow pstyle(p1) in the page: p1's small head
        (1.04166 against the arrow's own 1.52778)."""
        px = _page_heads(mode, "stcolor", {"pstyle": "p1"})[0] / RS
        assert _near(px, P["pcarrow-p1|stcolor"]["class_size"])


class TestTheStyleBarb:
    """BUGS.md "Under economist, a pcarrow in the plain p# style has an
    open head; twoway's is filled and barbed"."""

    def test_the_barb_and_fill_are_the_styles(self):
        """Every probe: filled where twoway's head has a back size, at
        its depth, in the style's fill and outline at its width;
        barbsize() takes the style's back size as its default."""
        bad = []
        for k, r in sorted(P.items()):
            got = _head(k)
            want_f = r["filled_heads"] > 0
            if got["filled"] != want_f:
                bad.append((k, "filled", got["filled"], want_f))
            if not _near(got["barb"], r["class_backsize"]):
                bad.append((k, "barb", round(got["barb"], 4),
                            r["class_backsize"]))
            # D80 batch 18: a flat head (angle 0, barbed: no area) draws
            # no ink, so its stroke and colours are not seen; that it is
            # filled and its barb are checked.
            if r.get("flat_heads"):
                continue
            if not _near(got["line_w"], r["class_line_w"]):
                bad.append((k, "line_w", round(got["line_w"], 4),
                            r["class_line_w"]))
            if got["line"] not in r["outline"]:
                bad.append((k, "outline", got["line"], r["outline"]))
            if want_f and got["fill"] not in r["fill"]:
                bad.append((k, "fill", got["fill"], r["fill"]))
        assert not bad, "\n".join(map(str, bad[:40])) + f"\n({len(bad)})"

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_the_page_draws_economists_filled_head(self, mode):
        """economist's pcarrow pstyle(p1) in the page: a filled head
        barbed ``huge`` (4.8611) deep."""
        px, barb, glyph, _a, _la = _page_heads(mode, "economist",
                                               {"pstyle": "p1"})
        assert glyph == "Patches"
        assert _near(barb / RS, P["pcarrow-p1|economist"]["class_backsize"])


class TestTheBackSize:
    def test_each_shipped_schemes_back_size(self):
        """``symbolsize pback`` as .__SCHEME holds it, for each shipped
        scheme: the table dash reads when its copy has no such key."""
        bad = []
        for s in sorted(dr.SchemeParser._BUILTIN_NAMES):
            want = FX["schemes"][s]["symbolsize pback"]
            if dr._DASH_P_BACKSIZE.get(s) != want:
                bad.append((s, dr._DASH_P_BACKSIZE.get(s), want))
            sp = _scheme(s)
            for i in range(3):
                if not _near(sp.default_back_size(i),
                             sp._markersize_px(want)):
                    bad.append((s, i, sp.default_back_size(i)))
        assert not bad, bad

    def test_the_schemes_own_p_back_key_wins(self):
        """``symbolsize p2back large`` on a scheme of the user's own sets
        p2's barb alone, as twoway reads it (chain-p1..p3)."""
        sp = _scheme("zarrowbk")
        assert sp.default_back_size(0) == 0.0
        assert _near(sp.default_back_size(1) / RS,
                     P["chain-p2|zarrowbk"]["class_backsize"])
        assert sp.default_back_size(2) == 0.0
        # Stata's own key, read along the ado-path, before the table.
        eco = dr.SchemeParser("economist")
        eco._props = dict(eco._props, **{"@stata symbolsize pback": "small"})
        assert eco.default_back_size(0) == pytest.approx(
            eco._markersize_px("small"))


class TestTheNamedStyles:
    """BUGS.md "pcarrow mstyle(ci) draws open heads where twoway draws
    none" (D80 batch 18).  A head drawn in a named markerstyle other than
    p# is barbed as twoway's class holds it (arrowhead_scheme_truth.json
    named-*): ci's back size is ``symbolsize ci`` (ci2's too),
    histogram's ``histback``, none's ``backsymbol`` and p#box's and
    p#dot's ``symbolsize p#``; ci, ci2, histogram and none have angle 0,
    so a barbed head is a filled polygon with A, B and C on the axis --
    no area, no ink -- where p#box's and p#dot's are filled triangles."""

    def test_each_named_style_is_twoways(self):
        """Every named-* probe: the style's back size and half-angle in
        its bundle (SchemeParser._style_head), under stcolor, s2color,
        economist and zarrownm, whose own keys move each as twoway's."""
        bad = []
        keys = [k for k in P if k.startswith("named-")
                and "mangle" not in k]
        assert len(keys) == 24
        for k in sorted(keys):
            r = P[k]
            style = k.split("|")[0][len("named-"):]
            b = _scheme(r["scheme"]).style_bundle("marker", style)
            if not _near(b["back_size"] / RS, r["class_backsize"]):
                bad.append((k, "back", b["back_size"] / RS,
                            r["class_backsize"]))
            ang = dr._DASH_ARROW_ANGLE_DEG if b["angle"] is None \
                else b["angle"]
            if not _near(ang, r["class_angle"], 0, 0.01):
                bad.append((k, "angle", b["angle"], r["class_angle"]))
        assert not bad, bad

    def test_each_shipped_schemes_named_back_keys(self):
        """``symbolsize histback`` and ``backsymbol`` as .__SCHEME holds
        them, for each shipped scheme: the table dash reads when its copy
        has no such key (vlarge and large but economist's huge)."""
        bad = []
        for s in sorted(dr.SchemeParser._BUILTIN_NAMES):
            for key in ("histback", "backsymbol"):
                want = FX["schemes"][s]["symbolsize " + key]
                got = dr._DASH_NAMED_BACKSIZE[key].get(
                    s, dr._DASH_NAMED_BACKSIZE[key]["*"])
                if got != want:
                    bad.append((s, key, got, want))
        assert not bad, bad

    def test_a_flat_head_is_drawn_whole_with_no_area(self):
        """Each flat probe: dash's head is barbed, at angle 0, drawn
        whole and unstroked (its outline covers it); mangle() over the
        style opens it to a kite, as twoway draws it."""
        assert len(_FLAT) == 16
        for k in _FLAT:
            hr, cb = _draw(P[k]["scheme"], *_layer(P[k]["cmd"]))
            assert isinstance(hr.glyph, Patches), k
            assert float(cb.args["ang"]) == 0.0, k
            assert float(cb.args["barb"]) > 0, k
            assert float(hr.glyph.line_alpha) == 0.0, k
            assert "band" not in cb.args, k
        hr, cb = _draw("stcolor", *_layer(
            P["named-ci-mangle_45|stcolor"]["cmd"]))
        assert math.degrees(float(cb.args["ang"])) == pytest.approx(45.0)
        assert P["named-ci-mangle_45|stcolor"].get("flat_heads") is None

    @requires_node
    def test_the_script_draws_no_area(self):
        """The head script's polygon for mstyle(ci) and mstyle(histogram)
        under stcolor: A, B and C on the axis (B past A for histogram,
        3.125 behind a 1.94444 head), so the fill has no area."""
        for k in ("named-ci|stcolor", "named-histogram|stcolor"):
            r = P[k]
            out = _run_head_js(r["class_size"] * RS,
                               r["class_backsize"] * RS,
                               r["class_angle"], r["class_line_w"] * RS)
            pts = list(zip(out["xs"][0], out["ys"][0]))
            assert len(pts) == 4 and _area(pts) < 1e-6, (k, pts)

    @pytest.mark.parametrize("mode", ("saved", "served"))
    def test_the_page_draws_no_ink_for_ci(self, mode):
        """stcolor's pcarrow mstyle(ci) in the page (the pair
        pcarrow-mstyle-ci): ci's medium head, barbed medium at angle 0,
        drawn unstroked -- twoway's flat head; before the fix an open
        head 28.64 degrees wide."""
        px, barb, glyph, ang, la = _page_heads(mode, "stcolor",
                                               {"mstyle": "ci"})
        r = P["named-ci|stcolor"]
        assert glyph == "Patches"
        assert _near(px / RS, r["class_size"])
        assert _near(barb / RS, r["class_backsize"])
        assert ang == 0.0 and la == 0.0


def cert_head(specpath, datapath):
    """For test_wp49_truth.cscript's S3B15-arrow-1: the head of a
    registered graph's one arrow layer in its saved page, into Stata's
    globals q15_size and q15_barb (relative units) and q15_glyph (the head
    glyph's type)."""
    from bokeh.models import CustomJS
    from sfi import Macro
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = dr.DashRenderer(specpath, datapath)
        r.render()
    cbs = {m.id: m for f in r.figures.values() for m in f.references()
           if isinstance(m, CustomJS) and m.name == "dash_arrow_head"}
    [cb] = cbs.values()
    a = cb.args
    hpx = float(np.nanmedian(np.asarray(a["src"].data[a["hpx"]],
                                        dtype=float)))
    Macro.setGlobal("q15_size", "%.6f" % (hpx / RS))
    Macro.setGlobal("q15_barb", "%.6f" % (float(a["barb"]) / RS))
    Macro.setGlobal("q15_glyph", type(a["hr"].glyph).__name__)


def _page_heads(mode, scheme, opts):
    """(head px, barb px, head glyph type) of a pcarrow layer drawn in
    *mode* under *scheme*."""
    import bar_range_geometry_helpers as bg
    from conftest import drawn_renderers
    df = pd.DataFrame(ROWS, columns=["y1", "x1", "y2", "x2"])
    plot = {"type": "pcarrow", "y1var": "y1", "x1var": "x1",
            "y2var": "y2", "x2var": "x2", "options": dict(opts)}
    figs, _ = bg._figs(mode, tempfile.mkdtemp(),
                       bg._spec([plot], bo={"scheme": scheme}), df)
    rs = drawn_renderers(figs[0])
    seg = [r for r in rs if type(r.glyph).__name__ == "Segment"][0]
    hr = [r for r in figs[0].renderers
          if "dash-arrowhead" in (r.tags or [])][0]
    [cb] = [m for m in figs[0].references()
            if getattr(m, "name", "") == "dash_arrow_head"]
    px = float(np.nanmedian(np.asarray(
        seg.data_source.data[dr.GlyphMapper._HEAD_PX], dtype=float)))
    return px, float(cb.args["barb"]), type(hr.glyph).__name__, \
        float(cb.args["ang"]), float(hr.glyph.line_alpha)


# ---------------------------------------------------------------------------
# BUGS.md "A filled arrowhead's outline is drawn half outside the head;
# twoway strokes it inside" (D80 batch 17)
# ---------------------------------------------------------------------------

def _run_head_js(hpx, barb, ang_deg, lw, k=1.0, band=False):
    """_DASH_ARROW_HEAD_JS once under node over the arrow (100, 100) ->
    (200, 300) (identity scales: data units are screen px), its head
    glyph's stroke drawn ``lw * k`` px wide, as the width scale (D66)
    writes it at a drawn scale *k*, against the page's own *lw*
    (``lw0``), the outline a band of its own (*band*) or not.  Returns
    the head source it wrote."""
    from js_runner import run_js
    src = """
const id = {compute: (v) => v, invert: (s) => s};
const view = {frame: {x_scales: new Map([["default", id]]),
                      y_scales: new Map([["default", id]]),
                      x_scale: id, y_scale: id},
              canvas_view: {el: {}}};
const Bokeh = {index: {find_one: () => ({plot_view: view})}};
const heads = {tags: [], data: {xs: [], ys: [], row: []}};
const args = {src: {data: {x1: [100], y1: [100], x2: [200], y2: [300],
                           hp: [%r]}},
              heads: heads,
              hr: {x_range_name: "default", y_range_name: "default",
                   glyph: {line_width: %r}},
              x1: "x1", y1: "y1", x2: "x2", y2: "y2", hpx: "hp",
              ends: 1, barb: %r, ang: %r, lw0: %r%s};
const f = new Function("Bokeh", ...Object.keys(args), %s);
f(Bokeh, ...Object.values(args));
console.log(JSON.stringify(heads.data));
""" % (float(hpx), float(lw) * float(k), float(barb),
       math.radians(float(ang_deg)), float(lw),
       ", band: true" if band else "", json.dumps(dr._DASH_ARROW_HEAD_JS))
    return run_js(src)


def _offset(pts, d):
    """The polygon *pts* with each edge moved *d* px inward (outward for
    d < 0), each vertex where its two moved edges meet (a miter join);
    a vertex between two edges in one line is moved along their normal."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1]
               - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sg = 1.0 if area > 0 else -1.0
    lines = []
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        ex, ey = q[0] - p[0], q[1] - p[1]
        ln = math.hypot(ex, ey)
        nx, ny = -sg * ey / ln, sg * ex / ln
        lines.append(((p[0] + nx * d, p[1] + ny * d), (ex, ey), (nx, ny)))
    out = []
    for i in range(n):
        (p1, e1, n1), (p2, e2, _n2) = lines[i - 1], lines[i]
        den = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(den) < 1e-9 * math.hypot(*e1) * math.hypot(*e2):
            out.append((pts[i][0] + n1[0] * d, pts[i][1] + n1[1] * d))
            continue
        t = ((p2[0] - p1[0]) * e2[1] - (p2[1] - p1[1]) * e2[0]) / den
        out.append((p1[0] + t * e1[0], p1[1] + t * e1[1]))
    return out


def _twoway_polygon(row, k=1.0):
    """twoway's filled head T, A, B, C for fixture probe *row* (its SVG's
    stroke length, half-angle and barb depth), in px at dash's unit times
    *k*, on the arrow (100, 100) -> (200, 300)."""
    s = row["size_rs"] * RS * k
    h = math.radians(row["half_angle"])
    tb = row["barb_rs"] * math.cos(h) * RS * k
    phi = math.atan2(200.0, 100.0) + math.pi
    T = (200.0, 300.0)
    return [T, (T[0] + s * math.cos(phi + h), T[1] + s * math.sin(phi + h)),
            (T[0] + tb * math.cos(phi), T[1] + tb * math.sin(phi)),
            (T[0] + s * math.cos(phi - h), T[1] + s * math.sin(phi - h))]


def _drawn_outline(out, i, lw, band=False):
    """The outer edge of head *i* of *out* as the canvas paints it: the
    polygon grown by half its stroke where the stroke is drawn (*band*, a
    miter join), the polygon itself where it is not."""
    pts = list(zip(out["xs"][i], out["ys"][i]))
    return _offset(pts, -lw / 2.0) if band else pts


def _depth(pts):
    """How far *pts* can be moved in before it turns inside out (an
    edge reversed), by bisection over _offset."""
    def ok(d):
        q = _offset(pts, d)
        n = len(pts)
        return all((pts[(i + 1) % n][0] - pts[i][0])
                   * (q[(i + 1) % n][0] - q[i][0])
                   + (pts[(i + 1) % n][1] - pts[i][1])
                   * (q[(i + 1) % n][1] - q[i][1]) > 0 for i in range(n))
    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid) else (lo, mid)
    return lo


_FILLED = sorted(k for k, r in P.items()
                 if r["filled_heads"] and not r.get("flat_heads"))
#: D80 batch 18: the flat heads (a named markerstyle at angle 0 with a
#: back size: A, B and C on the axis, a polygon of no area, no ink).
_FLAT = sorted(k for k, r in P.items() if r.get("flat_heads"))
#: Each filled probe drawn as dash draws it, unstroked; and, stroked as
#: well, each whose outline does not cover it (a band of its own colour).
_DRAWN = [(k, False) for k in _FILLED + _FLAT] + [
    (k, True) for k in _FILLED
    if not dr._dash_arrow_band(P[k]["class_size"] * RS,
                               P[k]["class_backsize"] * RS,
                               math.radians(P[k]["class_angle"]),
                               P[k]["class_line_w"] * RS)]


class TestTheOutlineInside:
    """twoway strokes a filled head's polygon at twice its line width,
    clipped to the polygon (arrowhead_scheme_truth.json outline_w_rs
    2.4003 for class_line_w 1.2): nothing lies outside the polygon, and
    a band one line width deep inside its edge is the outline's colour --
    the whole head when the polygon is no deeper than that.  dash draws
    the polygon whole and unstroked where the band is the fill's colour
    or covers the head, and else strokes it moved half the stroke in;
    either way at the drawn size."""

    def test_the_band_covers_the_head_as_twoways_geometry_says(self):
        """_dash_arrow_band against each filled probe's own polygon (its
        SVG's size, half-angle and barb) moved in until it turns inside
        out: covered when that depth is the line width or less."""
        bad = []
        for key in _FILLED:
            row = P[key]
            want = _depth(_twoway_polygon(row)) <= row["class_line_w"] * RS
            got = dr._dash_arrow_band(row["class_size"] * RS,
                                      row["class_backsize"] * RS,
                                      math.radians(row["class_angle"]),
                                      row["class_line_w"] * RS)
            if got != want:
                bad.append((key, got, want))
        assert not bad, bad
        # economist's p1 head is covered (1.022 rs deep, a 1.2 rs line);
        # stcolor's barbsize(medium) p1 head is not (0.39 rs, 0.3 rs).
        assert dr._dash_arrow_band(2.4306, 4.8611, math.radians(28.64), 1.2)
        assert not dr._dash_arrow_band(1.04166, 1.52778,
                                       math.radians(28.64), 0.3)
        for args in ((0, 1, 0.5, 1), (1, -1, 0.5, 1), (1, 1, 0.5, "x")):
            assert dr._dash_arrow_band(*args)

    @requires_node
    @pytest.mark.parametrize("key,band", _DRAWN)
    def test_the_drawn_head_is_twoways_polygon(self, key, band):
        """Unstroked, the polygon itself; stroked (where its band is not
        covered), the polygon moved half the stroke in, so the stroke's
        outer edge is the polygon's."""
        row = P[key]
        lw = row["class_line_w"] * RS
        out = _run_head_js(row["class_size"] * RS,
                           row["class_backsize"] * RS,
                           row["class_angle"], lw, band=band)
        assert out["row"] == [0]
        got = _drawn_outline(out, 0, lw, band)
        want = _twoway_polygon(row)
        tol = 0.01 * row["size_rs"] * RS
        bad = [(j, g, w) for j, (g, w) in enumerate(zip(got, want))
               if math.hypot(g[0] - w[0], g[1] - w[1]) > tol]
        assert not bad, (key, bad)

    @requires_node
    @pytest.mark.parametrize("key,band", (("pcarrow-p1|economist", False),
                                          ("opt-p1-barb_medium|stcolor",
                                           True)))
    def test_the_head_follows_the_drawn_scale(self, key, band):
        """The width scale (D66) draws the page at k times its own sizes:
        the head is k times as long, as twoway's sizes are in units of
        the picture (the pair arrowhead-outline at 211 px: dash's head
        was 133% larger, its size fixed in the page's px)."""
        row = P[key]
        lw = row["class_line_w"] * RS
        for k in (0.549, 1.25, 2.0):
            out = _run_head_js(row["class_size"] * RS,
                               row["class_backsize"] * RS,
                               row["class_angle"], lw, k=k, band=band)
            got = _drawn_outline(out, 0, lw * k, band)
            want = _twoway_polygon(row, k)
            tol = 0.01 * row["size_rs"] * RS * k
            bad = [(j, g, w) for j, (g, w) in enumerate(zip(got, want))
                   if math.hypot(g[0] - w[0], g[1] - w[1]) > tol]
            assert not bad, (key, k, bad)

    @requires_node
    def test_an_open_head_follows_the_drawn_scale(self):
        """pcarrow's own open head too: its strokes are k times msize()."""
        out = _run_head_js(1.52778 * RS, 0.0, 28.64, 0.3 * RS, k=1.25)
        A, T, C = list(zip(out["xs"][0], out["ys"][0]))
        for Q in (A, C):
            assert math.hypot(Q[0] - T[0], Q[1] - T[1]) == pytest.approx(
                1.25 * 1.52778 * RS, rel=1e-6)

    @pytest.mark.parametrize("scheme,opts,fill,alpha,band", (
        # economist's p1 head, its fill the outline's: unstroked.
        ("economist", {"pstyle": "p1"}, "#3e647d", 0.0, False),
        # mfcolor() under economist: the band covers the head, which is
        # the outline's colour.
        ("economist", {"pstyle": "p1", "mfcolor": "red"}, "#3e647d", 0.0,
         False),
        # stcolor's barbsize(medium) head with mfcolor(): a band.
        ("stcolor", {"pstyle": "p1", "barbsize": "medium",
                     "mfcolor": "red"}, "#ff0000", 1.0, True)))
    def test_the_glyph(self, scheme, opts, fill, alpha, band):
        hr, cb = _draw(scheme, "pcarrow", opts)
        g = hr.glyph
        assert isinstance(g, Patches) and g.line_join == "miter"
        assert str(g.fill_color).lower() == fill
        assert float(g.line_alpha) == alpha
        assert cb.args.get("band", False) is band
        # The script runs again when the width scale draws the stroke.
        assert cb in g.js_property_callbacks["change:line_width"]
        # The page's own stroke width, for the drawn scale.
        dr._dash_arrow_head_hooks([hr])
        fig = figure()
        fig.renderers.append(hr)
        dr._dash_arrow_head_hooks([fig])
        assert cb.args["lw0"] == pytest.approx(float(g.line_width))


#: The page in headless Chrome: per filled head script, the drawn scale
#: (the glyph's stroke over ``lw0``, and the plot's own ``--dash-k``, the
#: width scale's), whether it strokes a band, the head source's vertices
#: in canvas px, the shaft ends, and round the tip the box and amount of
#: the canvas's magenta ink (red less green) and cyan ink (green less
#: red), a pixel half the colour or more in the box; and every CSP
#: violation.
_FILLED_JS = r"""
<script>
document.addEventListener('securitypolicyviolation', (e) => {
  (window.__v = window.__v || []).push(e.violatedDirective); });
addEventListener('load', () => setTimeout(() => {
  const out = [];
  try {
    for (const doc of Bokeh.documents) {
      for (const m of doc._all_models.values()) {
        if (m.type !== 'CustomJS' || m.name !== 'dash_arrow_head') continue;
        const a = m.args;
        if (!(Number(a.barb) > 0)) continue;
        const view = Bokeh.index.find_one(a.hr).plot_view;
        // Painted now, as the browser paints at its next frame (headless
        // Chrome under a virtual time budget runs no animation frame, and
        // BokehJS paints in one: the canvas kept an earlier picture).
        view.invalidate_painters();
        view.repaint();
        const xs = view.frame.x_scale, ys = view.frame.y_scale;
        const d = a.src.data, h = a.heads.data;
        const lw = a.hr.glyph.line_width;
        const cv = view.canvas_view.primary.canvas;
        const ctx = cv.getContext('2d');
        const r = cv.width / cv.getBoundingClientRect().width;
        const shafts = Array.from(d[a.x1], (_, i) => [
            xs.compute(d[a.x1][i]), ys.compute(d[a.y1][i]),
            xs.compute(d[a.x2][i]), ys.compute(d[a.y2][i])]);
        const inks = shafts.map((s) => {
          const x0 = Math.max(0, Math.floor((s[2] - 60) * r));
          const y0 = Math.max(0, Math.floor((s[3] - 60) * r));
          const w = Math.min(cv.width - x0, Math.ceil(120 * r));
          const hh = Math.min(cv.height - y0, Math.ceil(120 * r));
          const px = ctx.getImageData(x0, y0, w, hh).data;
          const res = {};
          for (const [nm, sg] of [['magenta', 1], ['cyan', -1]]) {
            let a0 = 1e9, b0 = 1e9, a1 = -1, b1 = -1, area = 0;
            for (let yy = 0; yy < hh; yy++) for (let xx = 0; xx < w; xx++) {
              const o = (yy * w + xx) * 4;
              const c = sg * (px[o] - px[o + 1]) / 255;
              if (c > 0.1) area += Math.min(1, c);
              if (c > 0.5) {
                if (xx < a0) a0 = xx; if (xx > a1) a1 = xx;
                if (yy < b0) b0 = yy; if (yy > b1) b1 = yy; } }
            res[nm] = a1 < 0 ? null : [(x0 + a0) / r, (y0 + b0) / r,
                                       (x0 + a1 + 1) / r, (y0 + b1 + 1) / r,
                                       area / (r * r)];
          }
          return res;
        });
        out.push({lw: Number(typeof lw === 'object' ? lw.value : lw),
                  lw0: Number(a.lw0), band: a.band === true,
                  la: (() => { const v = a.hr.glyph.line_alpha;
                    return Number(v !== null && typeof v === 'object' ? v.value : v); })(),
                  css: parseFloat(getComputedStyle(view.el).getPropertyValue('--dash-k')),
                  heads: h.xs.map((x, k) => x.map((v, j) =>
                      [xs.compute(v), ys.compute(h.ys[k][j])])),
                  shafts: shafts, inks: inks});
      }
    }
  } catch (e) { out.push({err: String(e)}); }
  parent.postMessage('DASHPROBE' + JSON.stringify(
    {W: innerWidth, out, V: window.__v || []}), '*');
}, 3000));
</script>
"""


def _filled_page(mode, tmp):
    """economist's pcarrow pstyle(p1) in magenta (pcarrow-p1|economist,
    the pair arrowhead-outline: its outline covers it) and with msize(*2)
    filled magenta and outlined cyan (opt-p1-msize_x2|economist: a cyan
    band round a magenta inside), as the saved page or the served app's
    document written by file_html."""
    import bar_range_geometry_helpers as bg
    from conftest import load_app
    df = pd.DataFrame({"y1": [1.0], "x1": [1.0], "y2": [3.0], "x2": [2.0],
                       "ya": [3.0], "xa": [3.0], "yb": [1.0], "xb": [2.5]})
    plots = [{"type": "pcarrow", "y1var": "y1", "x1var": "x1",
              "y2var": "y2", "x2var": "x2",
              "options": {"pstyle": "p1", "mcolor": "255 0 255",
                          "lcolor": "gs8"}},
             {"type": "pcarrow", "y1var": "ya", "x1var": "xa",
              "y2var": "yb", "x2var": "xb",
              "options": {"pstyle": "p1", "msize": "*2",
                          "mfcolor": "255 0 255", "mlcolor": "0 255 255",
                          "lcolor": "gs8"}}]
    spec = bg._spec(plots, bo={"scheme": "economist"})
    sp, dp = bg._write(tmp, spec, df)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            return dr.DashRenderer(sp, dp).render()
        from bokeh.document import Document
        from bokeh.embed import file_html
        from bokeh.io import curdoc
        from bokeh.resources import INLINE
        ap = os.path.join(str(tmp), "app_arrow.py")
        dr.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_arrow_outline_app", draw=False)
        curdoc().clear()
        doc = Document()
        mod.make_document(doc)
        return file_html(doc, INLINE, "served")


def _chrome_ok():
    try:
        import responsive_probe as rp
        return rp.find_chrome() is not None
    except ImportError:
        return False


def _box(pts):
    return [min(p[0] for p in pts), min(p[1] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts)]


def _area(pts):
    n = len(pts)
    return 0.5 * abs(sum(pts[j][0] * pts[(j + 1) % n][1]
                         - pts[(j + 1) % n][0] * pts[j][1]
                         for j in range(n)))


@pytest.mark.release
@pytest.mark.skipif(not _chrome_ok(), reason="headless Chrome is not "
                    "installed (set DASH_CHROME); a skip is red under "
                    "DASH_STRICT=1")
@pytest.mark.parametrize("mode", ("saved", "served"))
def test_the_page_draws_twoways_filled_head(mode, tmp_path):
    """In Chrome at 900 px each filled head is drawn at the width scale's
    k (the plot's ``--dash-k``): its ink is twoway's polygon at that size
    and nothing outside it.  economist's p1 head is magenta whole,
    unstroked; msize(*2)'s is cyan to the polygon's edge (the stroke's
    outer edge) and magenta inside the polygon moved one line width in,
    twoway's band."""
    import responsive_probe as rp
    page = _filled_page(mode, tmp_path)
    mp = pytest.MonkeyPatch()
    mp.setattr(rp, "PROBE_JS", _FILLED_JS)
    try:
        got = rp.measure_many(page, (900,))[900]
    finally:
        mp.undo()
    assert got["V"] == [], got["V"]
    layers = got["out"]
    assert len(layers) == 2 and not any("err" in g for g in layers), layers
    for g, key, band in zip(layers, ("pcarrow-p1|economist",
                                     "opt-p1-msize_x2|economist"),
                            (False, True)):
        k = g["css"]
        assert k > 0 and abs(k - 1.0) > 0.05, g
        assert g["lw"] / g["lw0"] == pytest.approx(k, rel=1e-3)
        assert g["band"] is band and (g["la"] > 0) is band, (key, g)
        row = P[key]
        X1, Y1, X2, Y2 = g["shafts"][0]
        s = row["size_rs"] * RS * k
        hf = math.radians(row["half_angle"])
        tb = row["barb_rs"] * math.cos(hf) * RS * k
        phi = math.atan2(Y1 - Y2, X1 - X2)
        want = [(X2, Y2),
                (X2 + s * math.cos(phi + hf), Y2 + s * math.sin(phi + hf)),
                (X2 + tb * math.cos(phi), Y2 + tb * math.sin(phi)),
                (X2 + s * math.cos(phi - hf), Y2 + s * math.sin(phi - hf))]
        pts = [tuple(p) for p in g["heads"][0]]
        drawn = _offset(pts, -g["lw"] / 2.0) if band else pts
        assert all(math.hypot(a[0] - b[0], a[1] - b[1]) < 0.3
                   for a, b in zip(drawn, want)), (key, drawn, want)
        ink = g["inks"][0]
        outer = ink["cyan"] if band else ink["magenta"]
        assert outer is not None, (key, ink)
        assert all(abs(i - b) <= 1.5 for i, b in zip(outer[:4], _box(want))), \
            (key, outer, _box(want))
        if not band:
            assert ink["cyan"] is None, (key, ink)
            assert outer[4] == pytest.approx(_area(want), rel=0.05), \
                (key, outer, _area(want))
            continue
        inner = _offset(want, g["lw"])
        mag = ink["magenta"]
        assert mag is not None, (key, ink)
        assert all(abs(i - b) <= 1.5 for i, b in zip(mag[:4], _box(inner))), \
            (key, mag, _box(inner))
        assert mag[4] + outer[4] == pytest.approx(_area(want), rel=0.08), \
            (key, ink, _area(want))
