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

_SCHEMES: dict = {}


def _scheme(name):
    """A parser for *name*; the extract script's own scheme from a
    folder of its own."""
    if name not in _SCHEMES:
        if name == "zarrowbk":
            d = tempfile.mkdtemp()
            with open(os.path.join(d, "scheme-zarrowbk.scheme"), "w",
                      encoding="utf-8") as fh:
                fh.write(_ZARROWBK)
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
            if not _near(got["size"], r["class_size"]):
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
        px, barb, glyph = _page_heads(mode, "economist", {"pstyle": "p1"})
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
    import test_bar_range_geometry as bg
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
    return px, float(cb.args["barb"]), type(hr.glyph).__name__
