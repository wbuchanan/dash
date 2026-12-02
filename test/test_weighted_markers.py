"""Weighted markers (WP-31 C9).

The defect (GAPS3 C9): ``dash scatter mpg weight [aw=price]`` drew every
marker at one size and named the weight in the note, where twoway sizes
each marker by its weight.  Measured on StataNow 19.5 from twoway's own SVG
export (test/fixtures/weighted_markers_truth.json, written by
scripts/extract_weighted_markers_truth.do; yxview.class
``_draw_weighted_points``):

* marker i is drawn at ``scale * sqrt(w_i)`` times the marker's own size --
  msize() included (W03: ``msize(huge)`` multiplies) -- where ``scale`` is
  ``1.5 / sqrt(w_min)``, cut to ``10 / sqrt(w_max)`` when the largest would
  pass ``max_wted_symsize`` (10) times the size (W04);
* aweight, fweight and pweight alike (W02);
* a weight at or below zero anywhere makes ``1.5 / sqrt(w_min)`` missing,
  so the cap's scale is used (W05, W06); a negative weight's marker is not
  drawn, a zero or missing weight's is drawn at size zero; no message;
* no positive weight at all: twoway stops, r(198), without a word (W06);
* marker labels (mlabel()) take twoway's labelled path, which draws every
  marker at its own size (W11_mlabel); a point symbol keeps its size;
* every marker type is sized: connected, dot (its marker, not its dot
  rows), dropline, rscatter, rcapsym, rconnected, pcscatter, pccapsym
  (W08-W10); the markerless types take the weight and say nothing (W07).
"""

import json
import os
import re
import sys
import warnings

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, REPO)

import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from js_runner import requires_node  # noqa: E402
from server_layer_defects_helpers import plot_for  # noqa: E402
from conftest import drawn_renderers  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "weighted_markers_truth.json")
with open(FIXTURE, encoding="utf-8") as _fh:
    _FIX = json.load(_fh)

MODES = ["saved", "served"]
#: The marker types twoway sizes by the weight (W08-W10).
MARKER_TYPES = ["scatter", "connected", "dot", "dropline", "rscatter",
                "rcapsym", "rconnected", "pcscatter", "pccapsym",
                # WP-31 B1: the y3 markers (rangept_truth.json
                # draw.rpcap_weight, wexp.*, wzero.*, wmlabel.*, wpoint.*).
                "rpcap", "rpspike"]
#: A stroke radius of a marker drawn at size zero in twoway's SVG.
_ZERO_R = 0.25


def _read(name):
    with open(os.path.join(REPO, name), encoding="utf-8") as fh:
        return fh.read()


def _page_sizes(w, base, max_mult=10.0):
    """The page's dash_weighted_sizes (the rule's one definition, which
    _weight_markers runs through dash_rescale_wsizes): a float array."""
    return np.asarray(dr._dash_js(
        "dash_weighted_sizes", np.asarray(w, dtype=float).reshape(-1),
        float(base), float(max_mult), arrays="numpy"), dtype=float)


def _rule(w, cap=10.0):
    """twoway's multiplier, written out here independently of the
    renderer: scale = 1.5/sqrt(min), else max/sqrt(max)."""
    w = np.asarray(w, dtype=float)
    fin = w[np.isfinite(w)]
    wmin, wmax = fin.min(), fin.max()
    scale = 1.5 / np.sqrt(wmin) if wmin > 0 else np.inf
    if scale * np.sqrt(wmax) > cap:
        scale = cap / np.sqrt(wmax)
    out = np.full(len(w), np.nan)
    ok = np.isfinite(w) & (w >= 0)
    out[ok] = scale * np.sqrt(w[ok])
    out[~np.isfinite(w)] = 0.0
    return out


# ---------------------------------------------------------------------------
# The fixture
# ---------------------------------------------------------------------------
class TestTheFixture:
    def test_meta_is_stamped(self):
        meta = _FIX["_meta"]
        assert sorted(meta) == ["born_date", "dash_commit", "extracted",
                                "source", "stata_version"]
        assert meta["source"] == "scripts/extract_weighted_markers_truth.do"
        assert re.fullmatch(r"[0-9a-f]{40}", meta["dash_commit"])

    def test_the_return_codes(self):
        for k, rec in _FIX.items():
            if k in ("_meta", "data"):
                continue
            want = 0
            if k in ("W06_allzero", "W06_allmis", "W06_allneg",
                     "W06_twolayers"):
                want = 198
            elif k.startswith("A5b_lowess") or k in ("A5b_mspline_expr",
                                                    "A5b_mband_expr"):
                want = 101
            elif k.startswith("A5b_lpoly"):
                want = 2000
            elif k.startswith("X_"):
                continue  # test_weight_expressions.TestTheYxviewWeightText
            assert rec["rc"] == want, k

    def test_twoway_says_nothing_of_a_marker_weight(self):
        for k, rec in _FIX.items():
            if k.startswith(("W", "R_")):
                assert rec["lines"] == [], (k, rec["lines"])


# ---------------------------------------------------------------------------
# The rule
# ---------------------------------------------------------------------------
class TestTheRule:
    def test_arithmetic(self):
        got = _page_sizes([1.0, 4.0, 9.0], 10.0)
        assert np.allclose(got, [15.0, 30.0, 45.0])

    def test_cap(self):
        got = _page_sizes([1.0, 10000.0], 1.0)
        assert np.allclose(got, [0.1, 10.0])
        got = _page_sizes([1.0, 10000.0], 1.0, max_mult=5.0)
        assert np.allclose(got, [0.05, 5.0])

    def test_missing(self):
        got = _page_sizes([np.nan, 4.0, 9.0], 1.0)
        assert np.allclose(got, [0.0, 1.5, 2.25])

    def test_zero_and_negative(self):
        got = _page_sizes([0.0, 4.0, 100.0], 1.0)
        assert np.allclose(got, [0.0, 2.0, 10.0])
        got = _page_sizes([-1.0, 4.0, 100.0], 1.0)
        assert np.isnan(got[0]) and np.allclose(got[1:], [2.0, 10.0])

    def test_no_positive_weight_draws_nothing(self):
        for w in ([0.0, 0.0], [np.nan, np.nan], [-1.0, -2.0], []):
            got = _page_sizes(w, 1.0)
            assert len(got) == len(w) and np.isnan(got).all()

    def test_the_drawn_rows_are_the_page_s(self):
        """_weight_markers sizes the rows the renderer draws -- finite x
        and y, inside its view -- and leaves the others NaN, by the page's
        dash_rescale_wsizes (ARCH-4 5a); a field that is not numeric drops
        no row."""
        from bokeh.models import BooleanFilter, CDSView, ColumnDataSource
        from bokeh.plotting import figure
        m = dr.GlyphMapper(dr.SchemeParser())
        for yv, want in (
                ([1.0, np.nan, 3.0, 4.0, np.inf], [12.0, None, 36.0, None,
                                                   None]),
                (["a", "b", "c", "d", "e"], [12.0, 24.0, 36.0, None,
                                             60.0])):
            src = ColumnDataSource({"x": [1.0, 2.0, 3.0, 4.0, 5.0],
                                    "y": yv,
                                    "w": [1.0, 4.0, 9.0, 16.0, 25.0]})
            r = figure().scatter(x="x", y="y", source=src, size=8)
            r.view = CDSView(filter=BooleanFilter(
                [True, True, True, False, True]))
            m._weight_markers(r, {"weight": "aweight", "wexp": "w"},
                              "scatter")
            got = [None if v != v else float(v)
                   for v in src.data[dr._DASH_RP + "_wsize"]]
            assert got == want, (yv, got)

    @pytest.mark.parametrize("probe,col,ref", [
        ("W01", "price", "R_med"), ("W02_pw", "price", "R_med"),
        ("W02_fw", "rep78", "R_med"), ("W03_huge", "price", "R_huge"),
        ("W04_cap", "wbig", "R_med"), ("W05_neg", "wneg", "R_med"),
        ("W06_zero", "wz", "R_med"), ("W06_mis", "wmis", "R_med")])
    def test_matches_twoway(self, probe, col, ref):
        d = _FIX["data"]
        price = np.array(d["price"], dtype=float)
        rep = np.array([np.nan if v is None else v for v in d["rep78"]])
        cols = {"price": price, "rep78": rep,
                "wbig": np.where(np.arange(8) == 0, 10000.0, 1.0),
                "wz": np.where(np.arange(8) == 0, 0.0, price),
                "wmis": np.where(np.arange(8) == 0, np.nan, price),
                "wneg": np.where(np.arange(8) == 0, -1.0, price)}
        base = _FIX[ref]["radii"][0]
        got = _page_sizes(cols[col], base)
        drawn = [g for g in got if not np.isnan(g)]
        radii = _FIX[probe]["radii"]
        assert len(drawn) == len(radii)
        for g, r in zip(drawn, radii):
            if r == _ZERO_R:
                assert g == 0.0
            else:
                assert abs(g - r) <= 0.02 * r, (probe, g, r)


# ---------------------------------------------------------------------------
# The renderers
# ---------------------------------------------------------------------------
def _figs(mode, spec):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if mode == "saved":
            r, _ = tp._standalone(spec)
            return list(r.figures.values()), r
        doc, _ = tp._served(spec)
    from bokeh.models import Plot
    return [m for root in doc.roots for m in root.select({"type": Plot})], doc


def _markers(figs):
    """Every marker renderer drawn from the data: Scatter glyphs, without
    dot rows and colorvar swatches."""
    out = []
    for f in figs:
        for r in drawn_renderers(f):
            g = getattr(r, "glyph", None)
            if type(g).__name__ != "Scatter":
                continue
            if "dash_dots" in (r.tags or []) or dr._dash_is_swatch(r):
                continue
            # A range cap is a line, as wide as the unweighted marker
            # (rpcap, WP-31 B1).
            if "dash_cap" in (r.tags or []):
                continue
            out.append(r)
    return out


def _sizes(r):
    """The weighted size column the glyph reads.  Flipped (WP-47 DG-12):
    a bare column name was wrong because the size is drawn through a
    transform (the outline's alignment and the size-zero dot's floor,
    _DASH_ZERO_WEIGHT_PX); the column holds twoway's sizes."""
    s = r.glyph.size
    f = s if isinstance(s, str) else dr._dash_spec_field(s)
    if f:
        return np.asarray(r.data_source.data[f], dtype=float)
    return None


def _wspec(ptype, wt="aweight", wexp="price", filt="", **o):
    opts = dict(o)
    if wt:
        opts.update(weight=wt, wexp=wexp)
    return tp._spec([plot_for(ptype, opts)],
                    {"filter": filt} if filt else None)


def _base(mode, ptype, **o):
    """The marker size the unweighted layer draws."""
    figs, _ = _figs(mode, _wspec(ptype, wt="", **o))
    sizes = {float(r.glyph.size) for r in _markers(figs)}
    assert len(sizes) == 1, sizes
    return sizes.pop()


def _want(base, w):
    return np.sort(base * _rule(w))


@pytest.mark.parametrize("mode", MODES)
class TestScatter:
    def test_size_field(self, mode):
        figs, _ = _figs(mode, _wspec("scatter"))
        (r,) = _markers(figs)
        got = _sizes(r)
        assert got is not None, "the marker size is one number"
        want = _want(_base(mode, "scatter"), tp._DF["price"])
        assert np.allclose(np.sort(got), want)

    def test_every_weight_type(self, mode):
        base = _base(mode, "scatter")
        for wt in ("fweight", "pweight"):
            figs, _ = _figs(mode, _wspec("scatter", wt=wt, wexp="rep"))
            (r,) = _markers(figs)
            assert np.allclose(np.sort(_sizes(r)),
                               _want(base, tp._DF["rep"])), wt

    def test_brushed_copies_carry_the_size(self, mode):
        figs, _ = _figs(mode, _wspec("scatter"))
        (r,) = _markers(figs)
        for attr in ("nonselection_glyph", "muted_glyph"):
            g = getattr(r, attr)
            if g is None or g == "auto":
                continue
            assert g.size == r.glyph.size, attr

    def test_msize_rule(self, mode):
        """W03: msize() is the size the weight multiplies."""
        figs, _ = _figs(mode, _wspec("scatter", msize="huge"))
        (r,) = _markers(figs)
        want = _want(_base(mode, "scatter", msize="huge"), tp._DF["price"])
        assert np.allclose(np.sort(_sizes(r)), want)

    def test_marker_labels_keep_one_size(self, mode):
        """W11_mlabel: twoway's labelled path draws no weighted marker."""
        figs, _ = _figs(mode, _wspec("scatter", mlabel="rep"))
        (r,) = _markers(figs)
        assert _sizes(r) is None

    def test_a_point_keeps_its_size(self, mode):
        """W11_point: a point is drawn at its size whatever the weight."""
        figs, _ = _figs(mode, _wspec("scatter", msymbol="p"))
        (r,) = _markers(figs)
        assert _sizes(r) is None


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("ptype", MARKER_TYPES[1:])
class TestEveryMarkerType:
    def test_sized(self, mode, ptype):
        figs, _ = _figs(mode, _wspec(ptype))
        rs = _markers(figs)
        assert rs
        base = _base(mode, ptype)
        want = _want(base, tp._DF["price"])
        for r in rs:
            got = _sizes(r)
            assert got is not None, (ptype, "one size")
            # Both ends in one renderer: each row's weight twice.
            w = (np.sort(np.concatenate([want, want]))
                 if len(got) == 2 * len(want) else want)
            assert np.allclose(np.sort(got), w), ptype
        if ptype in ("rscatter", "rcapsym", "rconnected", "pcscatter",
                     "pccapsym"):
            assert sum(len(_sizes(r)) for r in rs) == 2 * len(tp._DF)


@pytest.mark.parametrize("mode", MODES)
class TestBadWeights:
    def _drawn(self, mode, w):
        df = tp._DF.copy()
        old = tp._DF
        tp._DF = df.assign(wt=w)
        try:
            figs, _ = _figs(mode, _wspec("scatter", wexp="wt"))
        finally:
            tp._DF = old
        (r,) = _markers(figs)
        return _sizes(r)

    def test_negative(self, mode):
        w = list(tp._DF["price"])
        w[0] = -1.0
        got = self._drawn(mode, w)
        assert np.isnan(got).sum() == 1
        base = _base(mode, "scatter")
        assert np.allclose(np.sort(got[~np.isnan(got)]),
                           np.sort(base * _rule(w)[1:]))

    def test_missing(self, mode):
        w = list(tp._DF["price"])
        w[0] = np.nan
        got = self._drawn(mode, w)
        assert len(got) == len(w) and (got == 0.0).sum() == 1

    def test_zero(self, mode):
        w = list(tp._DF["price"])
        w[0] = 0.0
        got = self._drawn(mode, w)
        base = _base(mode, "scatter")
        assert np.allclose(np.sort(got), np.sort(base * _rule(w)))
        assert got.max() == pytest.approx(10.0 * base)

    def test_none_positive(self, mode):
        got = self._drawn(mode, [0.0] * len(tp._DF))
        assert np.isnan(got).all()


@pytest.mark.parametrize("mode", MODES)
class TestTheMarkerlessTypes:
    @pytest.mark.parametrize("ptype", ["line", "area", "bar", "spike",
                                       "rspike", "rcap", "rline", "rarea",
                                       "rbar", "pcspike", "pcarrow"])
    def test_nothing_sized_nothing_said(self, mode, ptype):
        spec = _wspec(ptype)
        if mode == "saved":
            r, said = tp._standalone(spec)
            figs = list(r.figures.values())
        else:
            doc, said = tp._served(spec)
            from bokeh.models import Plot
            figs = [m for root in doc.roots
                    for m in root.select({"type": Plot})]
        assert not [s for s in said if "weight" in s.lower()], said
        for f in figs:
            for r in drawn_renderers(f):
                src = getattr(r, "data_source", None)
                if src is not None:
                    assert not [c for c in src.data
                                if c.startswith("__dash_wsize")]


class TestAfterAMove:
    _FILT = "foreign, type(dropdown)"


    def test_saved_is_not_marked(self):
        """The saved page rescales the sizes after a move (WP-31 H1), so a
        layer drawing every row of its source is not marked.
        Flipped (WP-31 H1, DECISIONS A23): the stale cue was M8's stand-in
        until the page recomputed the sizes; it now does."""
        r, _ = tp._standalone(_wspec("scatter", filt=self._FILT))
        (mk,) = _markers(r.figures.values())
        assert getattr(mk, "_dash_frozen", None) is None
        reg = r._collect_frozen_layers()
        assert not any(mk in rends for groups in reg.values()
                       for _t, rends in groups)

    @requires_node
    def test_saved_page_shows_no_cue(self):
        """Under node, the page's own script: a move that removes rows
        leaves the weighted markers and the caption as they were.
        Flipped (WP-31 H1, DECISIONS A23): the move dimmed them and showed
        the caption while the page kept the build's sizes."""
        import saved_stale_cue_helpers as sc
        from saved_filter_layers_helpers import _render
        r = _render(_wspec("scatter", filt=self._FILT))
        assert not [m for m in r._last_layout_root.references()
                    if "dash_stale_cue" in (getattr(m, "tags", None) or [])]
        sc._act(r, ("Select", "Foreign"))
        (mk,) = _markers(r.figures.values())
        assert mk.muted is False

    def test_saved(self):
        """The saved page recomputes the size column from the kept rows
        (test_saved_page_errors.py::TestWeightedSizesTwin runs it).
        Flipped (WP-31 H1, DECISIONS A23): xfail(strict) until the page
        had the twin of _dash_rescale_wsizes."""
        assert "function dash_rescale_wsizes(" in dr._FILTER_JS
        r, _ = tp._standalone(_wspec("scatter", filt=self._FILT))
        (mk,) = _markers(r.figures.values())
        assert any(str(t).startswith("dash_wsize=")
                   for t in (mk.data_source.tags or []))


class TestTheAdoText:
    def test_lists(self):
        ado = _read("dash.ado")
        m = re.search(r'local _wt_markers "([^"]*)"', ado)
        assert m and m.group(1).split() == MARKER_TYPES
        m = re.search(r'local _wt_honoured "([^"]*)"', ado)
        assert m and m.group(1).split() == [
            "lfit", "qfit", "lfitci", "qfitci", "lpoly", "lpolyci", "fpfit",
            "fpfitci", "histogram", "kdensity", "mspline", "mband",
            "`_wt_markers'"]
        assert "_seg_wtok" not in ado
        for t in MARKER_TYPES:
            assert dr._DASH_WEIGHT_ACCEPTS[t] == ("aw", "fw", "pw"), t


class TestScheme:
    def test_max_wted_symsize(self, tmp_path, monkeypatch):
        assert dr.SchemeParser("s2color").max_wted_symsize == 10.0
        from scheme_review_fixes_helpers import _user_scheme
        _user_scheme(tmp_path, monkeypatch, "wcap.scheme",
                     ["#include s2color", "numstyle max_wted_symsize 5"])
        assert dr.SchemeParser("wcap").max_wted_symsize == 5.0
