"""WP-30 P1.20b (section 47): the plot-region margin and inner box.

BUGS.md "plotregion(margin()) and the plot region's inner box options
have no effect": ``plotregion(margin(zero))`` kept twoway's 2.2% default
margin and ``plotregion(margin(l+10))`` and ``plotregion(ifcolor(red))``
changed nothing, with no note, in both modes.

Every expectation is twoway's own, from ``test/fixtures/margin_truth.json``
(``scripts/extract_margin_truth.do``): one test per (fixture, mode) loops
over every probe row and reports every mismatch.

While iterating: ``python3 -m pytest test/test_region_margins.py -q``.
"""
import glob
import json
import math
import os
import random
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import by_scales_helpers as tb  # noqa: E402
import default_axes_helpers as tda  # noqa: E402
from common_helpers import json_reader  # noqa: E402,F401

_FIXTURE = os.path.join(_HERE, "fixtures", "margin_truth.json")
_MODES = ("saved", "served")
_SC = tda._SC
_P = "plotregion"

#: probe -> (scheme, graph options, plots) as dash is given them.
_PROBES = {
    "DEF": ("s2color", {}, _SC),
    "ZERO": ("s2color", {_P: "margin(zero)"}, _SC),
    "BOGUS": ("s2color", {_P: "margin(bogus)"}, _SC),
    "L10": ("s2color", {_P: "margin(l+10)"}, _SC),
    "LM5": ("s2color", {_P: "margin(l-5)"}, _SC),
    "LEQ0": ("s2color", {_P: "margin(l=0)"}, _SC),
    "LEQ10": ("s2color", {_P: "margin(l=10)"}, _SC),
    "L5": ("s2color", {_P: "margin(l5)"}, _SC),
    "L5L5": ("s2color", {_P: "margin(l+5 l+5)"}, _SC),
    "LSP": ("s2color", {_P: "margin(l +10)"}, _SC),
    "Q3": ("s2color", {_P: "margin(1 2 3)"}, _SC),
    "Q4": ("s2color", {_P: "margin(1 2 3 4)"}, _SC),
    "Q5": ("s2color", {_P: "margin(1 2 3 4 5)"}, _SC),
    # S38's merge joins the copies in order (TR-38.6).
    "COPY": ("s2color", {_P: "margin(zero) margin(l+10)"}, _SC),
    "COPYR": ("s2color", {_P: "margin(l+10) margin(zero)"}, _SC),
    "MIX": ("s2color", {_P: "margin(zero) color(red) mar(t+5)"}, _SC),
    "XS": ("s2color", {"xsize": "10", "ysize": "3",
                       _P: "margin(l+10)"}, _SC),
    "REV": ("s2color", {"xscale": "reverse", _P: "margin(l+10)"}, _SC),
    "LOG": ("s2color", {"yscale": "log", _P: "margin(b+10)"}, _SC),
    "Y2": ("s2color", {_P: "margin(t+10)"}, tb.DUAL_Y),
    "ST_L10": ("stcolor", {_P: "margin(l+10)"}, _SC),
    "G1": ("s2color", {"graphregion": "margin(l+10)"}, _SC),
    "BY_B10": ("s2color", {"by": "foreign", _P: "margin(b+10)"}, _SC),
    "BY_ZERO": ("s2color", {"by": "foreign", _P: "margin(zero)"}, _SC),
    "I1": ("s2color", {_P: "ifcolor(red)"}, _SC),
    "I2": ("s2color", {_P: "icolor(red)"}, _SC),
    "I3": ("s2color", {_P: "ilcolor(red) ilwidth(thick)"}, _SC),
    "I4": ("s2color", {_P: "ifcolor(red%50) ilpattern(dash)"}, _SC),
    "I5": ("s2color", {_P: "istyle(none) ifcolor(red)"}, _SC),
    "I6": ("s2color", {_P: "ifcolor(red) margin(zero)"}, _SC),
    "I7": ("s2color", {_P: "ifc(red) ilc(blue)"}, _SC),
}
#: S3 batch 5: the layers' second axes and legend (margin_truth.json).
_L2 = [tb._plot("scatter", "mpg", "weight"),
       tb._plot("scatter", "turn", "weight")]
_L3 = _L2 + [tb._plot("scatter", "trunk", "weight")]
_L5 = _L3 + [tb._plot("scatter", "headroom", "weight"),
             tb._plot("scatter", "gear_ratio", "weight")]
_LAYERS = {
    "LG1": ("s2color", {_P: "margin(t+10)"}, _L2),
    "LG2": ("s2color", {_P: "margin(t+10)"}, _L3),
    "LG4": ("s2color", {_P: "margin(t+10)"}, _L5),
    "LG1C1": ("s2color", {"legend": "cols(1)", _P: "margin(t+10)"}, _L2),
    "LGP12": ("s2color", {"legend": "position(12)", _P: "margin(t+10)"},
              _L2),
    "LGOFF": ("s2color", {"legend": "off", _P: "margin(t+10)"}, _L2),
    "LGIN": ("s2color", {"legend": "ring(0)", _P: "margin(t+10)"}, _L2),
    "Y2OFF": ("s2color", {"legend": "off", _P: "margin(l+10)"}, tb.DUAL_Y),
    "X2OFF": ("s2color", {"legend": "off", _P: "margin(t+10)"}, tb.DUAL_X),
}
#: S3 batch 10: a legend beside the plot region, as wide as its columns
#: of keys and texts (margin_truth.json; the texts auto's labels, _meta
#: labels), and a ci layer's two keys below it.
_LONG = 'label(1 "A much longer text for the first key")'
_LINE = [tb._plot("line", "mpg", "weight", sort="sort"),
         tb._plot("scatter", "turn", "weight")]
_L10 = {_P: "margin(l+10)"}
_SIDE = {
    "LGP3": ("s2color", dict(_L10, legend="position(3)"), _L2),
    "LGP3C1": ("s2color", dict(_L10, legend="position(3) cols(1)"), _L2),
    "LGP3R2": ("s2color", dict(_L10, legend="position(3) rows(2)"), _L2),
    "LGP9": ("s2color", dict(_L10, legend="position(9)"), _L2),
    "LGP9C1": ("s2color", dict(_L10, legend="position(9) cols(1)"), _L2),
    "LGP4": ("s2color", dict(_L10, legend="position(4)"), _L2),
    "LGP3K1": ("s2color", dict(_L10, legend="on position(3)"), _SC),
    "LGP3K5": ("s2color", dict(_L10, legend="position(3)"), _L5),
    "LGP3K5C1": ("s2color", dict(_L10, legend="position(3) cols(1)"), _L5),
    "LGP3LONG": ("s2color", dict(_L10, legend="position(3) cols(1) " + _LONG),
                 _L2),
    "LGP3SHORT": ("s2color", dict(
        _L10, legend='position(3) label(1 "a") label(2 "b")'), _L2),
    "LGP3ORD": ("s2color", dict(
        _L10, legend='position(3) order(2 "Second" 1)'), _L2),
    "LGP3LINE": ("s2color", dict(_L10, legend="position(3) cols(1)"), _LINE),
    "LGP3SZ": ("s2color", dict(_L10, legend="position(3) size(small)"), _L2),
    "LGCI1": ("s2color", {_P: "margin(t+10)"},
              [tb._plot("lfitci", "mpg", "weight")]),
    "ST_LG1": ("stcolor", {_P: "margin(t+10)"}, _L2),
    "ST_LGOFF": ("stcolor", dict(_L10, legend="off"), _L2),
    "ST_LGL10": ("stcolor", dict(_L10), _L2),
    "ST_LGP9": ("stcolor", dict(_L10, legend="position(9)"), _L2),
    "ST_LGC2": ("stcolor", dict(_L10, legend="cols(2)"), _L2),
    "ST_LGLONG": ("stcolor", dict(_L10, legend=_LONG), _L2),
    "ST_LGK5": ("stcolor", dict(_L10), _L5),
}
_LAYERS.update(_SIDE)
#: S3 batch 10: an axis title typed away (the y axis untitled, as LGOFF's)
#: or typed on (titled, as DEF's).
_LAYERS.update({
    "YT0": ("s2color", dict(_L10, ytitle='""'), _SC),
    "YT1": ("s2color", dict(_L10, ytitle='"Y"', legend="off"), _L2),
})
_PROBES.update(_LAYERS)
for _n in getattr(dr.SchemeParser, "_MARGINSTYLES", {}):
    _PROBES["NM_" + _n.replace("-", "_")] = ("s2color",
                                             {_P: "margin(%s)" % _n}, _SC)
#: twoway's own drawing of these is not reproduced: allsides-ms is r(7)
#: in twoway and refused by dash (WP-31 D11).  Flipped (WP-31 D11): CAPL,
#: L+10, was a residual drawn as zeros; twoway draws L as medium on the
#: left and +10 on the right, and so does dash.
_RESIDUAL = {"NM_allsides_ms"}


_truth = json_reader(_FIXTURE)


def _spec(pid, filt=""):
    scheme, go, plots = _PROBES[pid]
    return tda._spec(plots, dict(go), scheme=scheme, filt=filt)


def _labels():
    """auto's variable labels as twoway drew them (margin_truth.json
    _meta labels; S3 batch 10), over the test frame's own."""
    return dict(tb._LABELS, **_truth()["_meta"]["labels"])


def _box(f):
    return [r for r in f.renderers + f.center
            if "dash_inner_box" in (getattr(r, "tags", None) or [])]


def _frame_fracs(f, letter, name="default"):
    """The page's (start side, end side) frame fractions on an axis: the
    distance from each end of the range to its inner hull over the span."""
    rng = tda._range(f, letter, name)
    ax = tda._axis(f, letter, name)
    log = type(ax).__name__ == "LogAxis"
    m = (f._dash_margin[letter] if name == "default"
         else f._dash_margin[letter])
    lo, hi = dr._dash_range_hull(rng, "log" if log else None, margin=m)
    tr = math.log10 if log else float
    s, e = tr(float(rng.start)), tr(float(rng.end))
    lo, hi = tr(lo), tr(hi)
    span = abs(e - s)
    if s <= e:
        return (lo - s) / span, (e - hi) / span
    return (s - hi) / span, (lo - e) / span


# ---------------------------------------------------------------------------
# The grammar, the ladder and the bounds (pure)
# ---------------------------------------------------------------------------

class TestTheMarginGrammar:
    def test_form(self):
        """Every form of D-47c against literal answers; measured forms as
        twoway draws them (margin_truth.json)."""
        sch = dr.SchemeParser("s2color")
        st = [2.2] * 4
        cases = [
            ("zero", [0, 0, 0, 0], None), ("sides", [3.5, 3.5, 0, 0], None),
            ("10-pt", [10 / 2.88] * 4, None),
            ("1 2 3 4", [1, 2, 3, 4], None), ("1 2 3", [1, 2, 3, 2.2], None),
            ("1 2 3 4 5", [5, 2, 3, 4], None),
            ("l+10", [12.2, 2.2, 2.2, 2.2], None),
            ("l +10", [12.2, 2.2, 2.2, 2.2], None),
            ("l-5", [-2.8, 2.2, 2.2, 2.2], None),
            ("l=0", [0, 2.2, 2.2, 2.2], None),
            ("l+5 l+5", [12.2, 2.2, 2.2, 2.2], None),
            ("t+5 b=1", [2.2, 2.2, 1, 7.2], None),
            ("", st, None),
            ("bogus", [0] * 4, "bogus"), ("l5", [0] * 4, "l5"),
            # Flipped (WP-31 D11): L+10 was zeros with a note; twoway
            # reads L as an unknown gsize (medium) and adds 10 on the right.
            ("L+10", [11 / 2.88, 12.2, 2.2, 2.2], None),
            ("1;x:y", [0] * 4, "1;x:y"),
            # Flipped (WP-31 D11b): a number past double precision set
            # alone is zero, silently, the other sides read (measured:
            # region_remainder_truth.json gmargin.1e400_1_1_1).
            ("1e400 1 1 1", [0, 1, 1, 1], None),
            ("x" * 3000, [0] * 4, "x" * 80),
        ]
        bad = []
        for text, want, note in cases:
            got, noted = dr._dash_margin_sides(text, st, sch, 4.0)
            if noted != note or any(abs(a - b) > 1e-9
                                    for a, b in zip(got, want)):
                bad.append((text[:20], got, noted))
        assert not bad, bad


class TestTheSchemeLadder:
    def test_styles(self):
        """The 28 marginstyles and the ladder equal Stata's files."""
        meta = _truth()["_meta"]
        bad = []
        for name, sides in meta["marginstyles"].items():
            ours = dr.SchemeParser._MARGINSTYLES.get(name)
            want = tuple(0 if v in ("0", "zero") else
                         ("pt", float(v[:-3])) if v.endswith("-pt") else v
                         for v in sides)
            if ours != want:
                bad.append((name, ours, want))
        if len(meta["marginstyles"]) != len(dr.SchemeParser._MARGINSTYLES):
            bad.append("count")
        for scheme, lad in meta["ladders"].items():
            if dr.SchemeParser(scheme).margin_ladder != lad:
                bad.append(scheme)
        assert not bad, bad

    def test_every_shipped_scheme_carries_it(self):
        files = sorted(glob.glob(os.path.join(_HERE, "..", "dash-*.scheme")))
        assert len(files) == 26
        bad = []
        for path in files:
            with open(path, encoding="utf-8") as fh:
                keys = {ln.split()[1] for ln in fh
                        if ln.startswith("gsize ") and len(ln.split()) > 2}
            missing = set(dr.SchemeParser._MARGIN_LADDER) - keys
            if missing:
                bad.append((os.path.basename(path), sorted(missing)))
        assert not bad, bad

    def test_a_scheme_override_changes_the_margin(self, tmp_path,
                                                 monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "mt47.scheme").write_text(
            "#include s2color\ngsize medsmmargin relative5\n",
            encoding="utf-8")
        sch = dr.SchemeParser("mt47")
        assert sch.margin_ladder["medsmmargin"] == 5.0
        assert sch.plot_margin_sides == [5.0] * 4
        m = dr._dash_plot_margin(sch, {})
        # Flipped (WP-45 ST-21 residual): 5% of the 4 in smaller side over
        # the plot region's estimated height (4 in less s2color's graph
        # margin and 11% of axis room), was 0.05 of the graph's height.
        assert m["y"] == pytest.approx((0.05 / (1 - 0.07 - 0.11),) * 2)


class TestTheHelpers:
    def test_padded_range_takes_a_pair(self):
        r = dr._dash_padded_range(10, 41, margin=(0.1, 0.02))
        whole = 31 / (1 - 0.12)
        assert r.start == pytest.approx(10 - 0.1 * whole, rel=1e-12)
        assert r.end == pytest.approx(41 + 0.02 * whole, rel=1e-12)
        assert r._dash_margin_f == (0.1, 0.02)
        rv = dr._dash_padded_range(10, 41, reverse=True, margin=(0.1, 0.02))
        assert (rv.start, rv.end) == (pytest.approx(41 + 0.1 * whole),
                                      pytest.approx(10 - 0.02 * whole))

    def test_range_hull_inverts_any_pair(self):
        rnd = random.Random(4705)
        bad = []
        for _ in range(200):
            pair = (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.4, 0.4))
            kind = rnd.choice([None, "log"])
            lo = rnd.uniform(0.5, 100.0)
            hi = lo * rnd.uniform(1.01, 50.0)
            rev = rnd.random() < 0.5
            r = dr._dash_padded_range(lo, hi, kind, rev, margin=pair)
            a, b = dr._dash_range_hull(r, kind)
            if abs(a - lo) > 1e-9 * hi or abs(b - hi) > 1e-9 * hi:
                bad.append((pair, kind, rev, lo, hi, a, b))
        assert not bad, bad[:3]

    def test_bounds(self):
        # Flipped (BUGS.md 12dec2026, procoverlay autoaspect): a side
        # was held to 45% and the two to 90%; twoway's aspectratio(500)
        # draws a plot region 20 px wide, 19 of them its margins, so a
        # side is held to 49% and the two to 98%.
        assert dr._dash_margin_pair((0.9, -0.9)) == (0.49, -0.49)
        a, b = dr._dash_margin_pair((0.49, 0.49))
        assert a + b == pytest.approx(0.98)
        assert dr._dash_margin_pair((0.6, 0.4)) == (0.49, 0.4)
        assert dr._dash_margin_pair(0.1) == (0.1, 0.1)
        assert dr._dash_margin_pair(float("nan")) is None


class TestHostileMargins:
    def test_bounded_and_fast(self):
        sch = dr.SchemeParser("s2color")
        for text, noted in (("l+1e308", False), ("l-1e308 l-1e308", False),
                            ("x" * 100000, True), ("l+" * 5000 + "1", True),
                            ("nan nan nan nan", True)):
            dr._dash_reset_notes()
            t0 = time.perf_counter()
            with pytest.warns(UserWarning) if noted else _no_warning():
                m = dr._dash_plot_margin(sch, {_P: "margin(%s)" % text})
            assert time.perf_counter() - t0 < 0.1, text[:20]
            for pair in m.values():
                assert all(math.isfinite(v) and -0.49 <= v <= 0.49
                           for v in pair) and sum(pair) <= 0.98 + 1e-12


class _no_warning:
    def __enter__(self):
        import warnings
        self._w = warnings.catch_warnings(record=True)
        self._caught = self._w.__enter__()
        warnings.simplefilter("always")

    def __exit__(self, *exc):
        self._w.__exit__(*exc)
        assert not [w for w in self._caught if "margin" in str(w.message)]
        return False


# ---------------------------------------------------------------------------
# Against twoway
# ---------------------------------------------------------------------------

class TestThePlotMargin:
    def test_probe(self):
        """A by() graph's _dash_plot_margin, as a fraction of min(W, H),
        equals twoway's margin_rel on every side within 0.0005; a lone
        graph's, a fraction of its frame, equals twoway's frame_frac
        within 0.002 and 2% (Flipped, WP-45 ST-21 residual: the lone
        graph's margin was over the graph's side, a frame fraction a
        little narrower than twoway's, L10 0.089 of the frame against
        0.101; now over the plot region's estimated side).  Flipped (S3
        batch 5): the estimate reads the plots too, so Y2's second axis
        and legend are in it (TestTheLayersRoom).  Flipped (S3 batch 10):
        and the page's variable labels, the keys' texts, so a legend
        beside the plot region is in it (LGP3, ST_LG1 and the side
        probes)."""
        rows, bad = _truth()["probes"], []
        labels = _labels()
        for pid, row in sorted(rows.items()):
            if pid in _RESIDUAL or pid not in _PROBES or row["rc"] != 0:
                continue
            scheme, go, plots = _PROBES[pid]
            sch = dr.SchemeParser(scheme)
            panels = len(row.get("panels") or [1])
            m = dr._dash_plot_margin(sch, go, panels=panels, plots=plots,
                                     var_labels=labels)
            w = float(go.get("xsize") or sch.graphsize_x)
            h = float(go.get("ysize") or sch.graphsize_y)
            short = min(w, h)
            for letter, ext in (("x", w), ("y", h)):
                if panels == 1:
                    if "frame_frac" not in (row.get(letter) or {}):
                        continue
                    want = row[letter]["frame_frac"]
                    for got, tw in zip(m[letter], (want["lo"], want["hi"])):
                        if abs(got - tw) > 2e-3 + 0.02 * abs(tw):
                            bad.append("%s %s dash %r twoway %r"
                                       % (pid, letter, m[letter], want))
                    continue
                if "margin_rel" not in (row.get(letter) or {}):
                    continue
                want = row[letter]["margin_rel"]
                got = [v * ext / short for v in m[letter]]
                if abs(got[0] - want["lo"]) > 5e-4 \
                        or abs(got[1] - want["hi"]) > 5e-4:
                    bad.append("%s %s dash %r twoway %r" % (pid, letter, got,
                                                            want))
        assert not bad, "\n".join(bad)


class TestTheLayersRoom:
    @pytest.mark.parametrize("mode", _MODES)
    def test_probe(self, mode, monkeypatch):
        """S3 batch 5 (BUGS.md "A lone graph's plot-region margin leaves
        out a second axis's and a legend's room"): the page's margin, a
        fraction of its frame, is twoway's frame_frac within 0.002 and 2%
        (TestThePlotMargin's bound: one axis's room is a constant) where
        the plot region is narrowed by a second axis, a legend above or
        below it, or graphregion(margin()) (margin_truth.json: Y2's
        second y axis takes 290 units at the right and its legend 255.6 at
        the bottom, 139.96 more a row; G1's l+10 288 units).  Before, the
        estimate read the graph options alone: Y2 0.0268 and 0.1488 of the
        frame's height where twoway's are 0.0297 and 0.1647.  S3 batch 10:
        and a legend beside it (_SIDE; the page's data carries auto's
        labels and _L5's variables): before, LGP3 0.1021 of the frame's
        width where twoway's is 0.2023, ST_LGL10 0.0821 where it is
        0.1030."""
        monkeypatch.setattr(tb, "_LABELS", _labels())
        frame = tda._frame

        def with_l5(which="auto"):
            # The test frame has no trunk, headroom or gear_ratio; their
            # values do not reach the margin, their labels do.
            df = frame(which)
            return df.assign(**{v: df["mpg"] for v in
                                ("trunk", "headroom", "gear_ratio")
                                if v not in df})
        monkeypatch.setattr(tda, "_frame", with_l5)
        rows, bad = _truth()["probes"], []
        for pid in ["Y2", "G1"] + sorted(_LAYERS):
            f = tda._figs(mode, _spec(pid))[0]
            for letter in ("x", "y"):
                want = rows[pid][letter]["frame_frac"]
                got = f._dash_margin[letter]
                for g, tw in zip(got, (want["lo"], want["hi"])):
                    if abs(g - tw) > 2e-3 + 0.02 * abs(tw):
                        bad.append("%s %s dash %r twoway %r"
                                   % (pid, letter, got, want))
        assert not bad, "\n".join(bad)


class TestTheLegendRoom:
    def test_probe(self):
        """S3 batch 10: _dash_legend_room_rs is the room twoway's legend
        takes from the plot region, in relative units of the graph's
        smaller side, within 0.05 (margin_truth.json, each probe's plot
        region against the same layers' under legend(off), LGOFF and
        ST_LGOFF): beside the plot region 5.40 plus each column's widest
        key, the key gap and its widest text by twoway's estimate, and a
        column gap between the cols() columns, empty ones too (LGP3 63.60:
        1831.6 of 2880 units' 100; LGP3K1's one key in two columns 36.51;
        LGP3LINE's line key 13 wide; ST_LGL10's stcolor column 32.00);
        below it 5.40 and a row a key, a ci layer two keys (LGCI1 8.87).
        dash is within 0.006 of every probe."""
        rows, bad, labels = _truth()["probes"], [], _labels()
        for pid, (scheme, go, plots) in sorted(_SIDE.items()):
            row = rows[pid]
            ref = rows["ST_LGOFF" if scheme == "stcolor" else "LGOFF"]
            rs = min(row["canvas"]) / 100.0
            pr, rp = row["x"]["plotregion"], ref["x"]["plotregion"]
            if "position(9)" in go.get("legend", ""):
                want_x = (pr[0] - rp[0]) / rs
            else:
                want_x = (rp[2] - pr[2]) / rs
            want_y = (rp[3] - pr[3]) / rs
            sch = dr.SchemeParser(scheme)
            got = dr._dash_legend_room_rs(sch, go, plots, var_labels=labels,
                                          short_in=min(sch.graphsize_x,
                                                       sch.graphsize_y))
            for g, w, letter in zip(got, (want_x, want_y), "xy"):
                if abs(g - w) > 0.05:
                    bad.append("%s %s dash %.3f twoway %.3f"
                               % (pid, letter, g, w))
        assert not bad, "\n".join(bad)


_RANGE_PROBES = ("ZERO", "L10", "COPY", "Q4", "REV", "LOG", "Y2", "XS")


class TestTheRangesTakeTheMargin:
    @pytest.mark.parametrize("mode", _MODES)
    def test_probe(self, mode):
        """Every range of the page leaves its figure's margin pair on each
        side, in visual order (REV: the l+10 side is the left), so a side
        twoway draws with no margin has none.  The pair is twoway's
        margin_rel (TestThePlotMargin) over the whole graph's side: a frame
        narrower than the graph, as twoway's plot region is, makes a wide
        margin a little narrower on the page than twoway's (residual;
        measured L10 left: 0.089 of the frame against twoway's 0.101)."""
        rows, bad = _truth()["probes"], []
        for pid in _RANGE_PROBES:
            f = tda._figs(mode, _spec(pid))[0]
            names = [("x", "default"), ("y", "default")] + [
                ("y", n) for n in f.extra_y_ranges]
            for letter, name in names:
                rng = tda._range(f, letter, name)
                m = f._dash_margin[letter]
                if tuple(rng._dash_margin_f) != tuple(m):
                    bad.append("%s %s carries %r" % (pid, letter,
                                                     rng._dash_margin_f))
                got = _frame_fracs(f, letter, name)
                if any(abs(a - b) > 1e-9 for a, b in zip(got, m)):
                    bad.append("%s %s page %r margin %r" % (pid, letter, got,
                                                            m))
                want = rows[pid][letter]["frame_frac"]
                for side, w in zip(got, (want["lo"], want["hi"])):
                    # twoway's zero is zero to its SVG's rounding.
                    if (abs(w) < 5e-4) != (abs(side) < 1e-12) or (
                            abs(w) >= 5e-4 and (side > 0) != (w > 0)):
                        bad.append("%s %s page %r twoway %r" % (
                            pid, letter, got, want))
        assert not bad, "\n".join(bad)


_MOVE = ("price, type(range)", "RangeSlider", (3291.0, 7075.5))


class TestAfterAFilterMove:
    @pytest.mark.parametrize("mode", _MODES)
    def test_margin_holds(self, mode):
        """After a move (saved: the page's callback under node) the
        re-finished ranges keep L10's per-side margin, and the Reset
        extent is the range."""
        f = tda._after(mode, _spec("L10", _MOVE[0]), *_MOVE[1:])[0]
        m = f._dash_margin["x"]
        got = _frame_fracs(f, "x")
        assert got == pytest.approx(m, abs=1e-9)
        rng = tda._range(f, "x")
        assert (rng.reset_start, rng.reset_end) == (rng.start, rng.end)


class TestByPanels:
    @pytest.mark.parametrize("mode", _MODES)
    def test_probe(self, mode):
        """by() scales a user margin with the default by f(G) (measured
        BY_B10: (2.2 + 10)% x .85): each panel's y frame fraction is its
        margin, which equals twoway's margin_rel within 0.0005."""
        rows, bad = _truth()["probes"], []
        for pid in ("BY_B10", "BY_ZERO"):
            figs = [f for f in tda._figs(mode, _spec(pid))
                    if hasattr(f, "_dash_margin")]
            want = rows[pid]["y"]["margin_rel"]
            sch = dr.SchemeParser("s2color")
            short = min(sch.graphsize_x, sch.graphsize_y)
            for f in figs:
                m = f._dash_margin["y"]
                got = [v * sch.graphsize_y / short for v in m]
                if abs(got[0] - want["lo"]) > 5e-4 \
                        or abs(got[1] - want["hi"]) > 5e-4:
                    bad.append("%s margin %r twoway %r" % (pid, got, want))
                if _frame_fracs(f, "y") != pytest.approx(m, abs=1e-9):
                    bad.append("%s page %r" % (pid, _frame_fracs(f, "y")))
        assert figs and not bad, "\n".join(bad)


# ---------------------------------------------------------------------------
# The inner box
# ---------------------------------------------------------------------------

def _hex(c):
    return None if c is None else str(c).lower()


class TestTheInnerBox:
    @pytest.mark.parametrize("mode", _MODES)
    def test_probe(self, mode):
        """I1-I7: one box at the axis hulls (twoway's inner rect), filled
        and outlined as twoway draws it."""
        rows, bad = _truth()["probes"], []
        thin = dr.OptionTranslator.translate_lwidth("thin")
        for pid in ("I1", "I2", "I3", "I4", "I5", "I6", "I7"):
            f = tda._figs(mode, _spec(pid))[0]
            boxes = _box(f)
            if len(boxes) != 1:
                bad.append("%s %d boxes" % (pid, len(boxes)))
                continue
            b = boxes[0]
            rects = rows[pid]["inner"]
            fill = [r for r in rects if r["fill"] not in (None, "none")]
            line = [r for r in rects if r["stroke"] not in (None, "none")]
            ref = (fill or line)[0]["data"]
            # A line-only box is read from its outline, which twoway
            # insets by half the line's width.
            tol = 0.002 if fill else 0.006
            for attr in ("left", "right", "bottom", "top"):
                span = 3240.0 if attr in ("left", "right") else 31.0
                if abs(getattr(b, attr) - ref[attr]) > tol * span:
                    bad.append("%s %s %r twoway %r" % (pid, attr,
                                                       getattr(b, attr),
                                                       ref[attr]))
            if fill:
                want_a = fill[0]["fill_opacity"] or 1.0
                if (_hex(b.fill_color), b.fill_alpha) != (fill[0]["fill"],
                                                          want_a):
                    bad.append("%s fill %r %r" % (pid, b.fill_color,
                                                  b.fill_alpha))
            elif b.fill_alpha != 0:
                bad.append("%s fill drawn" % pid)
            if line:
                want_w = line[0]["stroke_width"] / 5.76 * thin
                if _hex(b.line_color) != line[0]["stroke"] \
                        or b.line_alpha != 1.0 \
                        or abs(b.line_width - want_w) > 1e-9:
                    bad.append("%s line %r %r %r" % (pid, b.line_color,
                                                     b.line_alpha,
                                                     b.line_width))
            if ("ilpattern" in _PROBES[pid][1][_P]) != bool(b.line_dash):
                bad.append("%s dash %r" % (pid, b.line_dash))
        assert not bad, "\n".join(bad)

    @pytest.mark.parametrize("mode", _MODES)
    def test_follows_a_move(self, mode):
        """After a move the box's edges are the re-finished hulls (saved:
        written by the page's callback under node)."""
        f = tda._after(mode, _spec("I1", _MOVE[0]), *_MOVE[1:])[0]
        b = _box(f)[0]
        for letter, ends in (("x", ("left", "right")),
                             ("y", ("bottom", "top"))):
            lo, hi = tda._inner(f, letter)
            assert (getattr(b, ends[0]), getattr(b, ends[1])) \
                == pytest.approx((lo, hi), rel=1e-9)

    @pytest.mark.parametrize("mode", _MODES)
    def test_shared_by_ranges(self, mode):
        """Under by() every panel draws its own box over the one shared
        hull."""
        spec = tda._spec(_SC, {"by": "foreign", _P: "ifcolor(red)"},
                         scheme="s2color")
        figs = [f for f in tda._figs(mode, spec) if hasattr(f, "_dash_margin")]
        edges = set()
        for f in figs:
            b = _box(f)
            assert len(b) == 1
            assert (b[0].left, b[0].right) == pytest.approx(tda._inner(f, "x"))
            edges.add((b[0].left, b[0].right, b[0].bottom, b[0].top))
        assert len(figs) == 2 and len(edges) == 1


class TestNoBoxWithoutInnerOptions:
    @pytest.mark.parametrize("mode", _MODES)
    def test_no_annotation(self, mode):
        for go in ({}, {_P: "color(red) margin(zero)"},
                   {"graphregion": "ifcolor(red)"}):
            f = tda._figs(mode, tda._spec(_SC, go, scheme="s2color"))[0]
            assert not _box(f), go


class TestTheNotes:
    @pytest.mark.parametrize("mode", _MODES)
    def test_unknown_margin_noted_once(self, mode):
        """twoway's note for an unknown margin, once per graph although
        by() recomputes the margin per panel set."""
        spec = tda._spec(_SC, {"by": "foreign", _P: "margin(bogus)"},
                         scheme="s2color")
        _figs, msgs = tb._draw(mode, spec)
        notes = [m for m in msgs if "class margin" in m]
        # Flipped (D80 batch 7): twoway prints the note once a by() panel,
        # twice under by(foreign) (note_repeat_truth.json repeat
        # plotregion(margin(bogus))|by2), the second copy numbered for the
        # note channel; it was once a graph.
        assert sorted(notes) == [
            "dash twoway#2: named style bogus not found in class margin, "
            "default attributes used",
            "dash: named style bogus not found in class margin, "
            "default attributes used"], msgs
