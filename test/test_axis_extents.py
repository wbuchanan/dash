"""
test_axis_extents.py -- WP-28 section 18 (GAPS2 B2): the extent of an axis.

What was wrong (measured on auto's mpg, 12 to 41, before this section):

* ``ylabel(0(20)100)`` drew the axis to 42 and never showed 60-100: a
  label value only set a FixedTicker and never widened the axis.
* ``yscale(range(100))`` drew the axis from 100 DOWN to 41 (an inverted
  Range1d), ``range(20 30)`` hid every point outside 20-30, and
  ``range(0)`` ended the axis exactly at the data's maximum.
* ``yscale(r(0 100))`` and ``yscale(rev)`` were named as not implemented,
  and so was ``norescale``.
* The served app autoranged its x axis over a fit's 10%-extended grid,
  where the saved page limited it to the scatter.

twoway's rule (axis_label_options.sthlp:344-350, axis_scale_options.sthlp:
144-148 and 336-341): label and tick values widen the axis unless
``norescale``; ``range()`` lists values the axis is widened to include and
"never narrows the scale of an axis or causes data to be omitted"; missing
values are ignored; ``r()`` and ``rev`` are the abbreviations.  dash now
spans the hull of the drawn data, the positions and the range() values,
padded 5% of the hull a side (in log space on a log axis), the same number
in both modes.  Stata's own margin is 2.2% of the canvas, so the fixture
comparisons are of the INNER hull (``_dash_range_hull``), never the drawn
extent.

Truth: ``test/fixtures/axis_truth.json``, group ``b2_extent``, written by
``scripts/extract_axis_truth.do``.
"""
import itertools
import json
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, ".."))

import dash_render as dr  # noqa: E402
import mode_parity_helpers as tp  # noqa: E402
from conftest import make_data_json, load_app  # noqa: E402

_FIXTURE = os.path.join(_HERE, "fixtures", "axis_truth.json")
_SEQ = itertools.count()
_MODES = ("saved", "served")
_DAY = 86_400_000.0


def hull(rng, kind=None):
    return dr._dash_range_hull(rng, kind)


@pytest.fixture(scope="module")
def truth():
    with open(_FIXTURE, encoding="utf-8") as fh:
        t = json.load(fh)
    if not any(p.get("group") == "b2_extent" for p in t["probes"].values()):
        pytest.fail("axis_truth.json has no b2_extent group: section 18 "
                    "task 18-03 must land first")
    return t


def _auto():
    """auto's extremes: mpg 12-41, weight 1760-4840, price 3291-15906."""
    n = 74
    return pd.DataFrame({
        "mpg": np.linspace(12, 41, n),
        "weight": np.linspace(1760, 4840, n),
        "price": np.linspace(3291, 15906, n),
        "foreign": np.array([0.0, 1.0] * 37)[:n],
    })


def _spec(plots, go, formats=None):
    g = dict(go, name="g1", title='"t"')
    return {"graphs": [{"plots": plots, "graph_options": g,
                        "if_expr": "", "in_expr": ""}],
            "kpis": [],
            "build_options": {"layout": "auto", "link": "", "filter": "",
                              "theme": "", "scheme": "", "session_scheme": "",
                              "title": "", "subtitle": "", "registry": "g1",
                              "tabs": "", "filter_position": "top",
                              "csv": "0", "level": "95",
                              "formats": dict(formats or {}), "limits": {}}}


def _figures(mode, tmp_path, df, plots, go, formats=None, notes=None):
    """The figures one mode draws; *notes*, a list, collects its warnings."""
    from bokeh.document import Document
    from bokeh.plotting import figure as _fig_cls
    tag = next(_SEQ)
    sp = tmp_path / ("spec_%d.json" % tag)
    dp = tmp_path / ("data_%d.json" % tag)
    sp.write_text(json.dumps(_spec(plots, go, formats)), encoding="utf-8")
    dp.write_text(json.dumps(make_data_json(df)), encoding="utf-8")
    caught = []
    if mode == "saved":
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr._dash_reset_notes()
            r = dr.DashRenderer(str(sp), str(dp))
            figs = r._build_figures()
            out = [figs[k] for k in sorted(figs)]
    else:
        ap = str(tmp_path / ("app_%d.py" % tag))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(str(sp), str(dp)).build(ap)
            mod = load_app(ap, "_ext_app_%d" % tag, draw=False)
        # What the served session says: its own document build.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            doc = Document()
            mod.make_document(doc)
            seen, out = set(), []
            for root in doc.roots:
                for m in root.references():
                    if isinstance(m, _fig_cls) and m.id not in seen:
                        seen.add(m.id)
                        out.append(m)
            out.sort(key=lambda f: str(f.title.text if f.title else ""))
    if notes is not None:
        notes.extend(str(w.message) for w in caught)
    return out


def _sc(y="mpg", x="weight", **opts):
    return {"type": "scatter", "yvar": y, "xvar": x, "options": opts}


def _one(mode, tmp_path, go, plots=None, df=None, formats=None, notes=None):
    figs = _figures(mode, tmp_path, _auto() if df is None else df,
                    plots or [_sc()], go, formats, notes)
    assert len(figs) == 1, len(figs)
    return figs[0]


def _is(rng, name):
    return type(rng).__name__ == name


def _page_hull(fig, e, ticks=(), span=()):
    """The page's dash_axis_hull for axis entry *e* of *fig* over the
    build's plan of it (_dash_axis_plan_entry; ARCH-4 option B: the build
    reaches the hull through the page's dash_axis_group): the axis's
    explicit values, *e*'s data and bases, the placed *ticks*, a
    histogram's *span* and each bar over its view; None when nothing is
    finite."""
    index, models = {}, []
    a = dr._dash_axis_plan_entry(fig, e, index, models, build=True)[0]
    plain = dr._dash_axis_columns(models, a["layers"], a["bars"])
    if span:
        a["layers"].append({"src": len(plain), "filt": -1, "fk": "",
                            "fields": [], "consts": [], "bfields": [],
                            "bconsts": [], "units": [], "hfields": ["s"]})
        plain.append({"data": {"s": [float(v) for v in span]}})
    h = dr._dash_js("dash_axis_hull", a, [float(v) for v in ticks],
                    e.get("lo"), e.get("hi"), plain,
                    [float(v) for v in e.get("bases") or ()])
    return None if h is None else tuple(h)


def _approx(pair, want, rel=1e-6, abs_=1e-6):
    return pair == pytest.approx(want, rel=rel, abs=abs_)


# ---------------------------------------------------------------------------
# Label and tick values widen the axis (BR-18.1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", _MODES)
class TestLabelValuesWidenTheAxis:

    def test_ylabel_0_20_100_reaches_100(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"ylabel": "0(20)100"})
        assert _is(fig.y_range, "Range1d"), type(fig.y_range).__name__
        assert _approx(hull(fig.y_range), (0.0, 100.0))

    def test_norescale_draws_the_labels_and_keeps_the_extent(self, mode,
                                                             tmp_path):
        """A list with norescale (probe b2_ylab_list_nr: twoway's axis
        stays 12-41 with the labels drawn outside it)."""
        notes = []
        fig = _one(mode, tmp_path,
                   {"ylabel": "0 20 40 60 80 100, norescale"}, notes=notes)
        (ax,) = fig.yaxis
        assert list(ax.ticker.ticks) == [0.0, 20.0, 40.0, 60.0, 80.0, 100.0]
        # WP-30 P1.3a: a DataRange1d was wrong because every axis now
        # spans its data's hull (twoway's 12-41 here), plus the margin.
        assert _is(fig.y_range, "Range1d")
        assert _approx(hull(fig.y_range), (12.0, 41.0))
        assert not [n for n in notes if "norescale" in n], notes

    def test_a_lone_rule_drops_norescale_as_twoway_does(self, mode,
                                                        tmp_path):
        """twoway records ylabel(0(20)100, norescale) as
        '.major.range_ticks 0 100 20', without norescale, and draws the
        axis widened (probe b2_ylab_0_100_nr, measured 30sep2026)."""
        notes = []
        fig = _one(mode, tmp_path, {"ylabel": "0(20)100, norescale"},
                   notes=notes)
        assert _approx(hull(fig.y_range), (0.0, 100.0))
        assert not [n for n in notes if "norescale" in n], notes

    def test_ytick_50_widens_and_norescale_does_not(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"ytick": "50"})
        assert _is(fig.y_range, "Range1d")
        # WP-30 P1.3a: 12 was wrong because the default axis's natscale
        # ticks (10(10)40) join the hull, as twoway's scale spans them.
        assert _approx(hull(fig.y_range), (10.0, 50.0))
        notes = []
        fig = _one(mode, tmp_path, {"ytick": "50, norescale"}, notes=notes)
        assert _approx(hull(fig.y_range), (10.0, 41.0))
        assert not [n for n in notes if "norescale" in n], notes

    def test_a_labelled_pair_widens(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"ylabel": '0 "zero" 60 "sixty"'})
        assert _approx(hull(fig.y_range), (0.0, 60.0))

    def test_xlabel_widens_x(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"xlabel": "0(1000)6000"})
        assert _approx(hull(fig.x_range), (0.0, 6000.0))


# ---------------------------------------------------------------------------
# range() only ever widens (BR-18.2)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", _MODES)
class TestRangeOnlyWidens:

    def test_range_100_widens_up_and_never_inverts(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "range(100)"})
        assert fig.y_range.start < fig.y_range.end, (
            fig.y_range.start, fig.y_range.end)
        # Flipped (WP-34 AX-1): range() widens only the scale on a default
        # axis, so the ticks stay 10(10)40 and the 10 joins the hull
        # (axis_truth b2_range_100: curmin 10, curmax 100); 12 was the
        # data minimum under the old 20(20)100 ticks.
        assert _approx(hull(fig.y_range), (10.0, 100.0))

    def test_range_20_30_never_narrows(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "range(20 30)"})
        # WP-30 P1.3a: 12 was wrong because the natscale ticks join the hull.
        assert _approx(hull(fig.y_range), (10.0, 41.0))

    def test_range_0_reaches_0_and_keeps_the_top(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "range(0)"})
        assert _approx(hull(fig.y_range), (0.0, 41.0))
        assert fig.y_range.end > 41.0

    def test_r_is_range(self, mode, tmp_path):
        notes = []
        fig = _one(mode, tmp_path, {"yscale": "r(0 100)"}, notes=notes)
        assert _is(fig.y_range, "Range1d")
        assert _approx(hull(fig.y_range), (0.0, 100.0))
        assert not [n for n in notes if "yscale()" in n], notes

    def test_rev_is_reverse(self, mode, tmp_path):
        notes = []
        fig = _one(mode, tmp_path, {"yscale": "rev"}, notes=notes)
        assert dr._dash_range_reversed(fig.y_range)
        assert not [n for n in notes if "yscale()" in n], notes

    @pytest.mark.parametrize("given", ["range(. 60)", "range(60 .)"])
    def test_missing_values_are_ignored(self, mode, tmp_path, given):
        notes = []
        fig = _one(mode, tmp_path, {"yscale": given}, notes=notes)
        # WP-30 P1.3a: 12 was wrong because the natscale ticks join the hull.
        assert _approx(hull(fig.y_range), (10.0, 60.0))
        assert not [n for n in notes if "yscale" in n], notes

    @pytest.mark.parametrize("given", ["range(100 0)", "range(0 50 100)"])
    def test_any_count_in_any_order(self, mode, tmp_path, given):
        fig = _one(mode, tmp_path, {"yscale": given})
        assert fig.y_range.start < fig.y_range.end
        assert _approx(hull(fig.y_range), (0.0, 100.0))

    def test_a_non_number_is_named_once_and_the_axis_left_alone(
            self, mode, tmp_path):
        notes = []
        fig = _one(mode, tmp_path, {"yscale": "range(abc)"}, notes=notes)
        # WP-30 P1.3a: a DataRange1d was wrong because every axis now spans
        # its data and ticks; the bad value leaves that hull alone.
        assert _approx(hull(fig.y_range), (10.0, 41.0))
        want = "dash: yscale(range()) ignores abc, which is not a number"
        assert [n for n in notes if "range()" in n] == [want], notes


class TestTheReader:

    @pytest.mark.parametrize("raw,want", [
        ("range(0 100)", [0.0, 100.0]),
        ("r(5)", [5.0]),
        ("ra(. 3)", [3.0]),
        ("range(1,2,3)", [1.0, 2.0, 3.0]),
        ("range(0(50)100)", [0.0, 50.0, 100.0]),
        ("range()", []),
        ("log", []),
        ("range(1 2) r(3)", [3.0]),
        ("log r(100 . 0,50)", [100.0, 0.0, 50.0]),
    ])
    def test_parse_scale_range_forms(self, raw, want):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            assert dr._parse_scale_range(raw, "yscale") == want

    def test_scale_names(self):
        assert [dr._dash_scale_name(t) for t in
                ("r(1)", "ra(1)", "range(1)", "rev", "reve", "reverse",
                 "log", "noline", "re")] == [
            "range", "range", "range", "reverse", "reverse", "reverse",
            "log", "noline", "re"]


# ---------------------------------------------------------------------------
# Log and date axes, a degenerate hull (BR-18.4)
# ---------------------------------------------------------------------------

def _td_frame(days):
    return pd.DataFrame({"date": [float(d) for d in days],
                         "close": [float(i + 1) for i in range(len(days))]})


@pytest.mark.parametrize("mode", _MODES)
class TestLogAndDateAxes:

    def test_a_log_hull_is_padded_in_log_space(self, mode, tmp_path):
        from bokeh.models import LogAxis
        fig = _one(mode, tmp_path, {"yscale": "log range(1000 20000)"},
                   plots=[_sc("price")])
        assert any(isinstance(a, LogAxis) for a in fig.yaxis)
        assert _approx(hull(fig.y_range, "log"), (1000.0, 20000.0))
        # Padded in log space by twoway's margin f / (1 - 2f) of the decades
        # a side (WP-30 P1.3a: the old 5% was wrong because twoway's
        # plot-region margin is r x min(W, H), a frame fraction f).
        # Flipped (WP-30 P1.20b): the margin is a per-side pair; the
        # scheme's default is the same on both sides.
        f = fig._dash_margin["y"][0]
        lo, hi = math.log10(1000.0), math.log10(20000.0)
        assert fig.y_range.start == pytest.approx(
            10 ** (lo - f / (1 - 2 * f) * (hi - lo)))

    def test_a_td_range_is_in_milliseconds(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"xscale": "range(14900 15400)"},
                   plots=[{"type": "line", "yvar": "close", "xvar": "date",
                           "options": {}}],
                   df=_td_frame([14977, 14979, 14985]),
                   formats={"date": "%td"})
        ep = dr._STATA_EPOCH_UNIX_MS
        # Flipped: test_a_td_range_is_in_milliseconds -- the range() ends
        # alone were wrong because twoway ticks a default date axis by
        # tsnatscale over its data and spans its ticks and range() (P1.3b,
        # M1; measured 08oct2026: range() does not join a default date
        # axis's ticks).
        lo, hi = ep + 14900 * _DAY, ep + 15400 * _DAY
        ticks = dr._dash_axis_count_ticks(ep + 14977 * _DAY,
                                          ep + 14985 * _DAY, 5, "td")
        assert [float(t) for t in fig.xaxis[0].ticker.ticks] == ticks
        assert _approx(hull(fig.x_range),
                       (min(ticks + [lo]), max(ticks + [hi])), rel=1e-9)

    def test_a_degenerate_hull_is_widened_by_one_unit(self, mode, tmp_path):
        df = pd.DataFrame({"mpg": [20.0], "weight": [3000.0]})
        fig = _one(mode, tmp_path, {"yscale": "range(20 20)"}, df=df)
        assert _is(fig.y_range, "Range1d")
        assert fig.y_range.start < 20.0 < fig.y_range.end
        # WP-30 P1.3a: natscale on one value gives [19, 21] (reached), and
        # the hull is padded by twoway's margin, not 5%.
        # Flipped (WP-30 P1.20b): a side of the per-side margin pair.
        m = fig._dash_margin["y"][0]
        p = m / (1 - 2 * m) * 2.0
        assert fig.y_range.start == pytest.approx(19.0 - p)
        assert fig.y_range.end == pytest.approx(21.0 + p)


# ---------------------------------------------------------------------------
# reverse (BR-18.5)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", _MODES)
class TestReverse:

    def test_reverse_with_a_range_is_start_above_end(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "reverse range(0 50)"})
        assert _is(fig.y_range, "Range1d")
        assert fig.y_range.start > fig.y_range.end
        assert _approx(hull(fig.y_range), (0.0, 50.0))

    def test_reverse_alone_keeps_the_flipped_datarange(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "reverse"})
        # WP-30 P1.3a: a flipped DataRange1d was wrong because every axis is
        # now a Range1d over its hull; reversed, it runs high to low.
        assert _is(fig.y_range, "Range1d")
        assert fig.y_range.start > fig.y_range.end
        assert _approx(hull(fig.y_range), (10.0, 41.0))


# ---------------------------------------------------------------------------
# #N over the widened scale (BR-18.6)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", _MODES)
class TestCountTicksOverTheHull:

    def test_hash5_with_range_100_ticks_over_the_widened_scale(
            self, mode, tmp_path, truth):
        gs = truth["probes"]["b2_hash5_range100"]["graph_scale"]["y"]
        lo, hi, step = gs["major_min"], gs["major_max"], gs["major_delta"]
        want = [lo + i * step for i in range(int(round((hi - lo) / step)) + 1)]
        fig = _one(mode, tmp_path, {"ylabel": "#5", "yscale": "range(100)"})
        (ax,) = fig.yaxis
        assert list(ax.ticker.ticks) == pytest.approx(want)
        h = hull(fig.y_range)
        assert h[0] <= min(want) + 1e-9 and h[1] >= max(want) - 1e-9


# ---------------------------------------------------------------------------
# The second axes (BR-18.7)
# ---------------------------------------------------------------------------

_Y2 = [_sc(), _sc("price", yaxis="2")]


@pytest.mark.parametrize("mode", _MODES)
class TestSecondAxes:

    def test_yscale2_range_widens_only(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale2": "range(0 20000)"}, plots=_Y2)
        assert _approx(hull(fig.extra_y_ranges["y2"]), (0.0, 20000.0))
        fig = _one(mode, tmp_path, {"yscale2": "range(5000 6000)"}, plots=_Y2)
        # WP-30 P1.3a: 3291 was wrong because the second axis's default
        # natscale ticks (0(5000)15000, twoway's P17) join its hull.
        assert _approx(hull(fig.extra_y_ranges["y2"]), (0.0, 15906.0))

    def test_ylabel2_positions_widen_y2(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"ylabel2": "0(10000)30000"}, plots=_Y2)
        assert _approx(hull(fig.extra_y_ranges["y2"]), (0.0, 30000.0))

    def test_norescale_on_ylabel2(self, mode, tmp_path):
        notes = []
        fig = _one(mode, tmp_path,
                   {"ylabel2": "0 10000 20000 30000, norescale"},
                   plots=_Y2, notes=notes)
        assert _approx(hull(fig.extra_y_ranges["y2"]), (3291.0, 15906.0))
        assert not [n for n in notes if "norescale" in n], notes

    def test_yscale2_reverse_swaps(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale2": "rev range(0 20000)"},
                   plots=_Y2)
        rng = fig.extra_y_ranges["y2"]
        assert rng.start > rng.end
        assert _approx(hull(rng), (0.0, 20000.0))


# ---------------------------------------------------------------------------
# by() panels share one hull (BR-18.8)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode", _MODES)
class TestByPanels:

    def test_by_with_range_0_gives_every_panel_one_hull(self, mode,
                                                         tmp_path):
        figs = _figures(mode, tmp_path, _auto(), [_sc()],
                        {"by": "foreign", "yscale": "range(0)"})
        assert len(figs) == 2
        ends = {(f.y_range.start, f.y_range.end) for f in figs}
        assert len(ends) == 1, ends
        for f in figs:
            assert _is(f.y_range, "Range1d")
            assert _approx(hull(f.y_range), (0.0, 41.0))


# ---------------------------------------------------------------------------
# Computed layers and bars (BR-18.3)
# ---------------------------------------------------------------------------

def _glyph_renderers(fig, name):
    return [r for r in fig.renderers
            if type(getattr(r, "glyph", None)).__name__ == name]


@pytest.mark.parametrize("mode", _MODES)
class TestComputedLayers:

    def test_a_fit_beside_a_scatter_with_range_0(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"yscale": "range(0)"},
                   plots=[_sc(), {"type": "lfit", "yvar": "mpg",
                                  "xvar": "weight", "options": {}}])
        lo, hi = hull(fig.y_range)
        assert lo == pytest.approx(0.0)
        fit_y = []
        for r in fig.renderers:
            if r.data_source is not None and "y" in r.data_source.data \
                    and type(r.glyph).__name__ == "Line":
                fit_y.extend(float(v) for v in r.data_source.data["y"])
        assert fit_y and hi >= max(fit_y) - 1e-9
        # WP-30 P1.3a: an x autorange limited to the scatter was wrong
        # because every axis is now a Range1d over every drawn layer.
        assert _is(fig.x_range, "Range1d")


@pytest.mark.parametrize("mode", _MODES)
class TestBars:

    def test_a_bar_keeps_its_outer_half_width(self, mode, tmp_path):
        fig = _one(mode, tmp_path, {"xscale": "range(0)"},
                   plots=[{"type": "bar", "yvar": "mpg", "xvar": "weight",
                           "options": {}}])
        (r,) = _glyph_renderers(fig, "VBar")
        w = r.glyph.width
        if isinstance(w, (int, float)):
            half = float(w) / 2.0
        else:
            field = w if isinstance(w, str) else w.get("field") \
                if isinstance(w, dict) else w.field
            half = float(np.nanmax(np.asarray(r.data_source.data[field],
                                              dtype=float))) / 2.0
        lo, hi = hull(fig.x_range)
        assert lo == pytest.approx(0.0)
        # WP-30 P1.3a: the bar's outer half-width is in the hull; the
        # natscale ticks (to 5000) now reach past it, as twoway's do.
        assert hi == pytest.approx(max(4840.0 + half, 5000.0))
        assert hi > 4840.0 + half - 1e-9


# ---------------------------------------------------------------------------
# Both modes limit their autoranges to the same renderers (BR-18.10)
# ---------------------------------------------------------------------------

class TestPrimaryRenderersInBothModes:

    def test_the_served_datarange_is_limited_like_the_saved_one(self,
                                                                 tmp_path):
        """The saved page's half (the served application's is in
        test_axis_extents_served.py)."""
        plots = [_sc(), {"type": "lfit", "yvar": "mpg", "xvar": "weight",
                         "options": {}}]
        fig = _one("saved", tmp_path, {}, plots=plots)
        # WP-30 P1.3a: a renderer list was wrong because the axis is
        # now a Range1d over every drawn layer.
        assert type(fig.x_range).__name__ == "Range1d"


    def test_the_parity_profile_records_renderers_and_direction(self,
                                                                tmp_path):
        fig = _one("saved", tmp_path, {"yscale": "reverse range(0 50)"})
        prof = tp._axes(fig)
        assert "renderers" in prof["x_range"] and "reversed" in prof["x_range"]
        assert prof["y_range"]["reversed"] is True


# ---------------------------------------------------------------------------
# The helpers
# ---------------------------------------------------------------------------

class TestTheHelpers:

    @pytest.mark.parametrize("kind", [None, "log", "td"])
    @pytest.mark.parametrize("reverse", [False, True])
    def test_range_hull_inverts_padded_range(self, kind, reverse):
        lo, hi = (1000.0, 20000.0) if kind == "log" else (-3.0, 41.0)
        rng = dr._dash_padded_range(lo, hi, kind, reverse)
        assert type(rng).__name__ == "Range1d"
        assert (rng.start > rng.end) is reverse
        assert _approx(dr._dash_range_hull(rng, kind), (lo, hi), rel=1e-9)

    @pytest.mark.parametrize("year", [1500, 2000, 2400])
    @pytest.mark.parametrize("kind,months,days", [
        ("tw", 0, 7), ("tm", 1, 0), ("tq", 3, 0), ("th", 6, 0),
        ("ty", 12, 0)])
    def test_a_one_value_period_hull_is_widened_by_one_period(
            self, year, kind, months, days):
        # ARCH-4 option B: the ends are the page's dash_axis_pad, which
        # widens a one-value hull on a %tw-%ty axis by one whole period in
        # every year (dash_axis_shift).  Flipped: one day each side outside
        # pandas' years 1677-2262 (the build's pandas DateOffset raised
        # there) was wrong because the rule is one period and the page
        # after a move widened such an axis by one period.
        import datetime as _dt
        ep = _dt.datetime(1970, 1, 1)

        def ms(d):
            return (d - ep) / _dt.timedelta(milliseconds=1)

        at = _dt.datetime(year, 3, 31, 6)
        if days:
            want = (ms(at) - days * _DAY, ms(at) + days * _DAY)
        else:
            def shift(k):
                m = at.month - 1 + k
                y, mo = at.year + m // 12, m % 12 + 1
                last = ((_dt.date(y + mo // 12, mo % 12 + 1, 1)
                         - _dt.date(y, mo, 1)).days)
                return ms(at.replace(year=y, month=mo,
                                     day=min(at.day, last)))
            want = (shift(-months), shift(months))
        rng = dr._dash_padded_range(ms(at), ms(at), kind, margin=(0.0, 0.0))
        assert (rng.start, rng.end) == want
        assert [rng.start, rng.end] == dr._dash_js(
            "dash_axis_pad", ms(at), ms(at), kind, False, [0.0, 0.0])

    def test_entry_ticks_of_a_log_axis_of_dates_are_the_pages(self):
        # ARCH-4 option B: a log axis of dates is ticked on their calendar
        # in Stata units, less the ticks at or below 0 -- the page's own
        # dash_axis_ticks_of, its tkind leading.
        # The build reaches it through dash_axis_group with Stata's answers
        # (_dash_js_stata).
        e = {"kind": "log", "tkind": "su:td"}
        got = dr._dash_js_stata(None, "dash_axis_ticks_of", e, -40.0, 900.0,
                                5, None)
        assert got == dr._dash_js("dash_axis_ticks_of", e, -40.0, 900.0, 5,
                                  None)
        assert got and min(got) > 0
        assert dr._dash_js_stata(None, "dash_axis_ticks_of", e, -40.0, -1.0,
                                 5, None) is None

    def test_the_finish_writes_the_pages_dash_axis_group(self):
        # ARCH-4 option B: the build's finish is the page's own flow,
        # dash_axis_group over the build's plan of the axes (a #N
        # placeholder that is no FixedTicker yet counts; a DataRange1d is a
        # range); Python writes what it gives: the #N ticks, and the padded
        # hull of each range in place of the build's DataRange1d.
        from bokeh.models import BasicTicker
        from bokeh.plotting import figure
        fig = figure()
        fig.scatter([1760.0, 4840.0], [12.0, 41.0])
        fig._dash_margin = {"x": 0.0, "y": 0.05}
        fig.yaxis[0].ticker = BasicTicker(desired_num_ticks=5,
                                          tags=[dr._DASH_COUNT_TAG + "5"])
        es = dr._dash_count_axes(fig, every_axis=True)
        index, models = {}, []
        plan = [dr._dash_axis_plan_entry(fig, e, index, models,
                                         build=True)[0] for e in es]
        assert [a["mode"] for a in plan if a["letter"] == "y"] == ["count"]
        plain = dr._dash_axis_columns(
            models, [L for a in plan for L in a["layers"]],
            [B for a in plan for B in a["bars"]])
        got = dr._dash_js("dash_axis_group",
                          {"share": [], "panels": [{"axes": plan}]}, plain,
                          False, {}, {})
        dr._dash_finish_count_ticks(fig)
        iy = [i for i, e in enumerate(es) if e["letter"] == "y"][0]
        assert list(fig.yaxis[0].ticker.ticks) == \
            got["st"][0][iy]["ticks"] == [10.0, 20.0, 30.0, 40.0]
        assert len(got["hulls"]) == 2
        for h in got["hulls"]:
            letter = es[int(h["at"][0][1])]["letter"]
            rng = fig.y_range if letter == "y" else fig.x_range
            assert _is(rng, "Range1d")
            assert [rng.start, rng.end] == h["se"]
        assert sorted((x["letter"], x["lo"], x["hi"])
                      for x in fig._dash_hull_entries) == [
            ("x", 1760.0, 4840.0), ("y", 10.0, 41.0)]

    def test_a_rescaled_panel_keeps_its_xmtick_positions_in_its_hull(
            self, tmp_path):
        # ARCH-4 option B: a by() graph's common step runs the page's flow
        # over the panels; a panel's own (rescaled) letter keeps the
        # xtick(#N) marks its own finish placed, so the xmtick(#N)
        # positions placed with them still widen its scale (WP-31 D1), as
        # before the conversion (a re-placing of the marks dropped them).
        df = _auto()
        df.loc[df["foreign"] == 1.0, "weight"] = df["weight"] * 0.5
        figs = _figures("saved", tmp_path, df, [_sc()],
                        {"by": "foreign, xrescale", "xtick": "#3",
                         "xmtick": "#7"})
        assert len(figs) == 2
        for f in figs:
            mx = dict(f.xaxis[0].ticker.args)["mextra"]
            h = [x for x in f._dash_hull_entries if x["letter"] == "x"][0]
            assert h["lo"] <= min(mx) and h["hi"] >= max(mx)
        h0 = [x for x in figs[0]._dash_hull_entries if x["letter"] == "x"]
        assert h0[0]["lo"] == 1500.0

    def test_a_refinish_keeps_the_xmtick_positions_beside_xtick_marks(
            self, tmp_path):
        # BUGS.md "After a move an axis with xtick(#N) dropped its
        # xmtick(#N) positions from its scale": the xmtick(#N) positions a
        # first finish places once widen the scale (WP-31 D1); the page's
        # re-finish re-placed the xtick(#N) marks (dash_axis_every) and
        # with them overwrote every held position, so with no row moved
        # the x range shrank (1433-5067 to 1698-5062 on auto-like data).
        figs = _figures("saved", tmp_path, _auto(), [_sc()],
                        {"xtick": "#3", "xmtick": "#7"})
        f = figs[0]
        first = (f.x_range.start, f.x_range.end)
        k = "g1"
        plan_json, models = dr._dash_axis_plan({k: f}, {}, zoom=False)
        tg = dr._dash_js_on_models("dash_axis_compute",
                                   json.loads(plan_json), models)
        again = tg["ranges"][str(models.index(f.x_range))]
        assert tuple(again) == first

    def test_an_axis_past_stata_dates_takes_the_builds_ticks(self):
        # ARCH-4 option B: while the build runs the page's tick rule
        # (_dash_js_stata), a date axis past Stata's dates, where the page's
        # dash_axis_ticks gives none, takes the build's off-date ticks
        # (_dash_off_date_answer, _dash_off_date_ticks); a page holds them.
        E = float(dr._STATA_EPOCH_UNIX_MS)
        lo, hi = 14977 * 86400000.0 + E, 100000000 * 86400000.0 + E
        want = dr._dash_off_date_ticks(lo, hi, 5, "td")
        assert want
        assert dr._dash_off_date_answer(lo, hi, 5, "td") == want
        assert dr._dash_js_stata(None, "dash_axis_ticks", lo, hi, 5, "td",
                                 None) == want
        # the page alone gives none there
        assert dr._dash_js("dash_axis_ticks", lo, hi, 5, "td", None) is None
        # within Stata's dates, or on an axis of no date kind: no answer
        assert dr._dash_off_date_answer(E, E + 86400000.0 * 30, 5,
                                        "td") is None
        assert dr._dash_off_date_answer(lo, hi, 5, "su:td") is None

    def test_a_count_rule_joins_the_listed_values(self):
        # ARCH-4 option B: "#5 50 'fifty'" draws the #N ticks and the
        # listed values, each once and in order -- the page's own
        # dash_axis_join; no tick and no value leaves what the axis held.
        join = lambda extra, t, cur=None: dr._dash_js(  # noqa: E731
            "dash_axis_join", {"extra": extra}, t, cur)
        assert join([50.0, 10.0], [10.0, 20.0, 30.0]) == [10.0, 20.0, 30.0,
                                                           50.0]
        assert join([5.0], None) == [5.0]
        assert join([], None, [1.0]) == [1.0]
        assert join([], [2.0, 4.0]) == [2.0, 4.0]
        # The build's finish (the page's dash_axis_group): the #N ticks
        # joined with the listed value; under add's norescale the hull
        # reads the ticks without it (WP-30 P1.18b).
        from bokeh.models import BasicTicker
        from bokeh.plotting import figure
        fig = figure()
        fig.scatter([1.0, 2.0], [12.0, 41.0])
        ax = fig.yaxis[0]
        ax.ticker = BasicTicker(desired_num_ticks=5,
                                tags=[dr._DASH_COUNT_TAG + "5"])
        ax._dash_extra_ticks = [50.0]
        ax._dash_extra_norescale = True
        dr._dash_finish_count_ticks(fig)
        assert list(ax.ticker.ticks) == [10.0, 20.0, 30.0, 40.0, 50.0]
        assert [(h["lo"], h["hi"]) for h in fig._dash_hull_entries
                if h["letter"] == "y"] == [(10.0, 41.0)]
        ax._dash_extra_norescale = False
        dr._dash_finish_count_ticks(fig)
        assert [(h["lo"], h["hi"]) for h in fig._dash_hull_entries
                if h["letter"] == "y"] == [(10.0, 50.0)]

    def test_the_finishing_rules_are_the_pages(self):
        # ARCH-4 option B: the finish's rules are the page's own -- the
        # tick input (dash_axis_tick_input), a by() graph's tick range and
        # hull (dash_axis_by_ticks, dash_axis_by_hull), one range's hull
        # (dash_axis_span) and the empty form (dash_axis_empty).
        js = dr._dash_js
        a = {"kind": None, "dflt": False, "byg": False,
             "scale": [0.0, 100.0]}
        assert js("dash_axis_tick_input", a, 12.0, 41.0, None) == [0.0, 100.0]
        # a default axis outside by(), and a default date axis, read their
        # data alone (WP-34 AX-1, WP-30 P1.3b)
        assert js("dash_axis_tick_input", dict(a, dflt=True), 12.0, 41.0,
                  None) == [12.0, 41.0]
        assert js("dash_axis_tick_input", dict(a, dflt=True, byg=True), 12.0,
                  41.0, None) == [0.0, 100.0]
        assert js("dash_axis_tick_input", dict(a, kind="td", dflt=True,
                                               byg=True), 12.0, 41.0,
                  None) == [12.0, 41.0]
        # a log axis: every finite value, the positive range() values
        assert js("dash_axis_tick_input", dict(a, kind="log",
                                               scale=[0.5, -1.0]),
                  12.0, 41.0, [-5.0, 41.0]) == [-5.0, 41.0]
        assert js("dash_axis_tick_input", dict(a, scale=[]), None, None,
                  None) == [None, None]
        assert js("dash_axis_by_ticks", [12.0, None, 14.0],
                  [40.0, None, 41.0]) == [12.0, 41.0]
        assert js("dash_axis_by_ticks", [12.0], [40.0]) is None
        assert js("dash_axis_by_ticks", [None, None], [None, None]) is None
        hulls = [[1.0, 5.0], [2.0, 6.0]]
        assert js("dash_axis_by_hull", hulls, [], False) == [1.0, 6.0]
        assert js("dash_axis_by_hull", hulls, [], True) is None
        assert js("dash_axis_by_hull", hulls, [0.0, 7.0], True) == [0.0, 7.0]
        assert js("dash_axis_by_hull", [], [0.0], False) is None
        assert js("dash_axis_span", hulls) == [1.0, 6.0]
        assert js("dash_axis_empty", "log", False) == [1.0, 10.0]
        assert js("dash_axis_empty", None, True) == [1.0, 0.0]

    def test_range_reversed(self):
        from bokeh.models import DataRange1d, Range1d
        assert dr._dash_range_reversed(Range1d(start=5, end=1)) is True
        assert dr._dash_range_reversed(Range1d(start=1, end=5)) is False
        assert dr._dash_range_reversed(DataRange1d(flipped=True)) is True
        assert dr._dash_range_reversed(DataRange1d()) is False

    def test_axis_hull_returns_none_without_an_explicit_value(self,
                                                              tmp_path):
        # WP-30 P1.3a: None was wrong because every axis has a hull (its
        # data and ticks); None is left for an axis where nothing is finite.
        # ARCH-4 option B: the page's dash_axis_hull, which the build
        # reaches through dash_axis_group: each axis's hull is drawn.
        fig = _one("saved", tmp_path, {"ylabel": "#5"})
        entries = dr._dash_count_axes(fig, every_axis=True)
        assert entries
        assert sorted(h["key"] for h in fig._dash_hull_entries) == sorted(
            (e.get("name", "default"), e["letter"]) for e in entries)
        a = {"kind": None, "explicit": [], "mode": "none", "xnr": False,
             "held": [], "layers": [], "bars": []}
        assert dr._dash_js("dash_axis_hull", a, [], None, None, [],
                           []) is None

    def test_axis_hull_spans_each_bar_over_its_view(self):
        # ARCH-4 option B: the page's dash_axis_hull reads each bar's centre
        # and width over the rows its view keeps (an index or a boolean
        # filter), a constant width or centre for every kept row; a bar
        # whose column is missing draws none.
        from bokeh.models import (BooleanFilter, CDSView, ColumnDataSource,
                                  IndexFilter)
        from bokeh.plotting import figure
        fig = figure()
        s = ColumnDataSource({"x": [1.0, 5.0, 9.0], "w": [2.0, 4.0, 6.0],
                              "y": [1.0, 1.0, 1.0]})
        r1 = fig.vbar(x="x", top="y", width="w", source=s)
        r1.view = CDSView(filter=IndexFilter([0, 1]))
        s2 = ColumnDataSource({"x": [20.0, 30.0], "y": [1.0, 1.0]})
        r2 = fig.vbar(x="x", top="y", width=0.5, source=s2)
        r2.view = CDSView(filter=BooleanFilter([False, True]))
        r3 = fig.vbar(x=60.0, top="y", width=1.0, source=s2)
        r3.view = CDSView(filter=BooleanFilter([False, False]))
        fig.vbar(x="gone", top="y", width=1.0, source=s2)
        e = {"ax": fig.xaxis[0], "kind": None, "letter": "x",
             "name": "default", "lo": None, "hi": None, "bases": [],
             "key": ("below", 0), "base": None, "every": None}
        assert _page_hull(fig, e) == (0.0, 30.25)
        r3.view = CDSView(filter=BooleanFilter([True, False]))
        assert _page_hull(fig, e) == (0.0, 60.5)
        lone = figure()
        lone.vbar(x="gone", top="y", width=1.0, source=s2)
        assert _page_hull(lone, dict(e, ax=lone.xaxis[0])) is None

    def test_axis_hull_reads_its_values_on_a_log_axis(self):
        # ARCH-4 option B: label positions, the data, a histogram's span,
        # the placed #N ticks (under add's norescale the ticks without the
        # added values) and a bar's ends join the hull; on a log axis no
        # value at or below 0 does.
        from bokeh.models import ColumnDataSource, FixedTicker
        from bokeh.plotting import figure
        fig = figure()
        s = ColumnDataSource({"x": [1.0, 5.0], "w": [2.0, 4.0],
                              "y": [1.0, 1.0]})
        fig.vbar(x="x", top="y", width="w", source=s)
        ax = fig.xaxis[0]
        ax._dash_hull_ticks = [-1.0, 100.0]
        e = {"ax": ax, "kind": "log", "letter": "x", "name": "default",
             "lo": -5.0, "hi": 3.0, "bases": [0.0], "key": ("below", 0),
             "base": None, "every": None}
        span = [0.5, 40.0]
        assert _page_hull(fig, e, span=span) == (0.5, 100.0)
        ax.ticker = FixedTicker(ticks=[0.1, 50.0],
                                tags=[dr._DASH_COUNT_TAG + "5"])
        e["base"] = ax.ticker
        assert _page_hull(fig, e, ax.ticker.ticks, span) == (0.1, 100.0)
        # add's norescale (the placed ticks without the added values) is
        # test_a_count_rule_joins_the_listed_values's.
        assert _page_hull(fig, dict(e, kind=None), ax.ticker.ticks,
                          span) == (-5.0, 100.0)

    def test_limit_ranges_to_primary(self):
        from bokeh.models import ColumnDataSource, DataRange1d
        from bokeh.plotting import figure
        fig = figure()
        a, b = ColumnDataSource({"x": [1], "y": [1]}), \
            ColumnDataSource({"x": [2], "y": [2]})
        ra = fig.scatter("x", "y", source=a)
        fig.line("x", "y", source=b)
        rb = fig.renderers[1]
        dr._dash_limit_ranges_to_primary(fig, a)
        assert isinstance(fig.x_range, DataRange1d)
        # WP-30 P1.3a: [ra] was wrong because twoway's scale spans every
        # drawn layer, the second source's line included.
        assert list(fig.x_range.renderers) == [ra, rb]
        assert list(fig.y_range.renderers) == [ra, rb]

    def test_hull_ranges_empties_an_axis_without_a_hull(self, tmp_path):
        # WP-30 P1.3a: an axis with data now has a hull.  Flipped (WP-32):
        # keeping the DataRange1d of an axis whose entries draw nothing
        # finite was wrong because twoway draws an empty scale and the
        # saved page cannot swap a range object after a move: the axis
        # takes the fixed empty extent as a Range1d.
        # ARCH-4 option B: the page's dash_axis_group gives the empty form
        # (dash_axis_empty), which _dash_hull_ranges writes.
        from bokeh.models import DataRange1d
        from bokeh.plotting import figure
        fig = figure()
        fig.scatter([float("nan")], [float("nan")])
        fig.y_range = DataRange1d()
        fig.x_range = DataRange1d()
        dr._dash_finish_count_ticks(fig)
        assert _is(fig.y_range, "Range1d") and _is(fig.x_range, "Range1d")
        assert (fig.y_range.start, fig.y_range.end) == \
            dr._DASH_EMPTY_SCALE["linear"]
        assert fig._dash_hull_entries == []
        # the writer alone: a DataRange1d takes the empty form given
        fig.y_range = DataRange1d()
        es = [e for e in fig._dash_hull_axes if e["letter"] == "y"]
        dr._dash_hull_ranges(fig, [(("default", "y"), es, {
            "lo": None, "hi": None, "se": [1.0, 0.0]})])
        assert (fig.y_range.start, fig.y_range.end) == (1.0, 0.0)
        assert all(e["rng"] is fig.y_range for e in es)


# ---------------------------------------------------------------------------
# Against twoway's own drawing (axis_truth.json, group b2_extent)
# ---------------------------------------------------------------------------

#: probe id -> (plots, graph options, axis, kind) for the probes dash draws
#: from the same command on an auto-like frame.
_SAME = {
    "b2_ylab_0_100": ([_sc()], {"ylabel": "0(20)100"}, "y", None),
    "b2_ylab_pair": ([_sc()], {"ylabel": '0 "zero" 60 "sixty"'}, "y", None),
    "b2_ylab_0_100_nr": ([_sc()], {"ylabel": "0(20)100, norescale"}, "y",
                         None),
    "b2_ytick_rule_nr": ([_sc()], {"ytick": "0(20)100, norescale"}, "y",
                         None),
    "b2_ytick_50": ([_sc()], {"ytick": "50"}, "y", None),
    "b2_range_100": ([_sc()], {"yscale": "range(100)"}, "y", None),
    "b2_range_0": ([_sc()], {"yscale": "range(0)"}, "y", None),
    "b2_range_20_30": ([_sc()], {"yscale": "range(20 30)"}, "y", None),
    "b2_r_0_100": ([_sc()], {"yscale": "r(0 100)"}, "y", None),
    "b2_range_dot_60": ([_sc()], {"yscale": "range(. 60)"}, "y", None),
    "b2_range_60_dot": ([_sc()], {"yscale": "range(60 .)"}, "y", None),
    "b2_range_unsorted": ([_sc()], {"yscale": "range(100 0)"}, "y", None),
    "b2_range_three": ([_sc()], {"yscale": "range(0 50 100)"}, "y", None),
    "b2_log_range": ([_sc("price")], {"yscale": "log range(1000 20000)"},
                     "y", "log"),
    "b2_log_r_one": ([_sc("price")], {"yscale": "log r(100000)"}, "y",
                     "log"),
    "b2_rev_range": ([_sc()], {"yscale": "reverse range(0 50)"}, "y", None),
    "b2_xlab_wide": ([_sc()], {"xlabel": "0(1000)6000"}, "x", None),
}


def _b2(truth):
    return {k: v for k, v in truth["probes"].items()
            if v.get("group") == "b2_extent"}


class TestAgainstTwoway:

    def test_every_probe_contains_its_requested_hull(self, truth):
        rule = truth["findings"]["range_rule"]["per_probe"]
        probes = _b2(truth)
        assert len(probes) == 27, sorted(probes)
        verified = 0
        for pid, p in probes.items():
            if p.get("rc") != 0 or rule[pid].get("unverified"):
                continue
            verified += 1
            assert rule[pid]["contains_requested"] is True, (pid, rule[pid])
            assert rule[pid]["narrower_than_data"] is False, (pid, rule[pid])
        assert verified >= 23, verified
        assert truth["findings"]["range_rule"]["all_contain_requested"]

    @pytest.mark.parametrize("mode", _MODES)
    @pytest.mark.parametrize("pid", sorted(_SAME))
    def test_dashs_hull_is_the_requested_hull(self, truth, tmp_path, mode,
                                              pid):
        plots, go, axis, kind = _SAME[pid]
        req = truth["probes"][pid]["requested"][axis]
        fig = _one(mode, tmp_path, go, plots=plots)
        rng = fig.y_range if axis == "y" else fig.x_range
        # WP-30 P1.3a: the requested hull alone was wrong because the axis's
        # placed ticks join the hull, as twoway's scale spans them.
        ax = (fig.yaxis if axis == "y" else fig.xaxis)[0]
        t = ax.ticker
        t = (t.args or {}).get("base", t) if hasattr(t, "args") else t
        ticks = [float(v) for v in getattr(t, "ticks", None) or []
                 if kind != "log" or v > 0]
        want = (min([req[0]] + ticks), max([req[1]] + ticks))
        assert _approx(hull(rng, kind), want, rel=1e-6), (pid, req)

    @pytest.mark.parametrize("mode", _MODES)
    def test_dashs_hull_is_statas_inner_hull_where_ticks_stay_inside(
            self, truth, tmp_path, mode):
        checked = 0
        for pid, (plots, go, axis, kind) in sorted(_SAME.items()):
            p = truth["probes"][pid]
            if not p.get("stata_inner_is_requested", {}).get(axis):
                continue
            inner = p["stata_inner"][axis]
            fig = _one(mode, tmp_path, go, plots=plots)
            rng = fig.y_range if axis == "y" else fig.x_range
            lo, hi = hull(rng, kind)
            span = inner[1] - inner[0]
            assert abs(lo - inner[0]) <= 1e-3 * span, (pid, lo, inner)
            assert abs(hi - inner[1]) <= 1e-3 * span, (pid, hi, inner)
            checked += 1
        assert checked >= 3, checked

    def test_norescale_probes_were_not_widened_by_twoway(self, truth):
        """A list with norescale is not widened; a lone a(b)c rule loses
        norescale in twoway and is (the rule dash follows)."""
        rr = truth["findings"]["range_rule"]
        assert rr["norescale_not_widened"] is True
        assert rr["norescale_dropped_by_a_lone_rule"] is True
        for pid in ("b2_ylab_list_nr", "b2_ytick_50_nr", "b2_xtick_nr"):
            assert rr["per_probe"][pid]["widened_vs_default"] is False, pid
        for pid in ("b2_ylab_0_100_nr", "b2_ytick_rule_nr"):
            assert rr["per_probe"][pid]["widened_vs_default"] is True, pid

    def test_the_graph_scale_verdict_is_recorded(self, truth):
        g = truth["findings"]["graph_scale_matches_svg"]
        print("graph_scale_matches_svg verdict:", g["verdict"],
              "inner:", g["verdict_inner"])
        answers = ("min/max", "curmin/curmax", "both", "none", "mixed")
        assert g["verdict"] in answers and g["verdict_inner"] in answers

    def test_the_fixture_meta_carries_the_four_provenance_keys(self, truth):
        m = truth["_meta"]
        for k in ("stata_version", "born_date", "dash_commit", "extracted"):
            assert k in m, k
        assert "scheme_in_force" in m
