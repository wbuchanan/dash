"""The served application's tests of test_date_units.py.

Split from test_date_units.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_units.py.
"""
import pytest  # noqa: F401

import test_date_units as _src
from split_helpers import helpers_of
from test_date_units import (  # noqa: F401
    _ALL60, _MODES, _bars, _build, _first_paint_cards, _hist, _kd,
    _kpi_def, _kpi_spec, _line, _obs_frame, _rel, _served_move, _spec,
    _truth, _two, _want, ms_td, np, tsd)


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_served_layers_after_a_move(self, tmp_path):
        T = _truth()
        # The histogram, re-binned from the kept rows.
        fig, _w, doc = _build("served", tmp_path / "h",
                              _spec([_hist("date")]))
        _served_move(doc, 1200.0)
        left, _r, top, _x = _bars(tsd._served_fig(doc))
        t = T["histogram"]["td:default:if"]
        assert len(top) == t["bin"] and _rel(top, t["heights"], 1e-9), (
            top.tolist(), t["heights"])
        assert abs(left[0] - ms_td(t["start"])) <= 1.0
        # The density.
        fig, _w, doc = _build("served", tmp_path / "k", _spec(
            [_kd("date", range="14900 15400", n=5)]))
        _served_move(doc, 1200.0)
        _x, y, _r = _line(tsd._served_fig(doc))
        assert _rel(y, T["kdensity"]["td:range:default:if"]["y"], 1e-9), y
        # lpoly.
        fig, _w, doc = _build("served", tmp_path / "l", _spec(
            [_two("lpoly", "close", "date", bwidth=30, n=5)]))
        _served_move(doc, 1200.0)
        _x, y, _r = _line(tsd._served_fig(doc), "x_lp", "y_lp")
        assert _rel(y, T["lpoly"]["td:bw30:if"]["y"], 1e-9), y

    @pytest.mark.parametrize("case", ["mixed-numeric", "lone-date"])
    def test_served_redraw_uses_the_live_figures_axis(self, tmp_path, case):
        if case == "mixed-numeric":
            plots = [_two("scatter", "close", "obs"),
                     _two("lfit", "close", "date")]
            lo, hi = 14977.0, 15340.0
        else:
            # Flipped (WP-44 AX-18): a scatter first keeps the date axis; a
            # lone lfit's axis is numeric, as twoway labels it.
            plots = [_two("scatter", "close", "date"),
                     _two("lfit", "close", "date")]
            lo, hi = ms_td(14977), ms_td(15340)
        fig, _w, doc = _build("served", tmp_path, _spec(plots), _obs_frame())
        for moved in (False, True):
            if moved:
                _served_move(doc, 1200.0)
            x, _y, _r = _line(tsd._served_fig(doc))
            x = x[np.isfinite(x)]
            assert x.size and x.min() >= lo - 1e-6 and x.max() <= hi + 1e-6, (
                moved, x.min() if x.size else None)


class TestKpiOfADate(helpers_of(_src.TestKpiOfADate)):
    # One worker for the 120 first-paint cards, so the module's pair of
    # renders is made once, not once per worker (WP-30 test performance
    # A4; measured 07oct2026: 1.9 s on seven workers).
    @pytest.mark.xdist_group(name="date-units-first-paint")
    @pytest.mark.parametrize("var,stat", _ALL60,
                             ids=["%s-%s" % vs for vs in _ALL60])
    @pytest.mark.parametrize("mode", _MODES)
    def test_first_paint(self, _first_paint_cards, mode, var, stat):
        got = _first_paint_cards[mode].get("k_%s_%s" % (stat, var))
        assert got == _want("all", var, stat), (got, _want("all", var, stat))

    def test_the_sum_note_names_the_units(self, tmp_path):
        spec = _kpi_spec([_kpi_def("sum", "date")])
        _f, ws, _r = _build("saved", tmp_path / "a", spec)
        _f, wv, _d = _build("served", tmp_path / "b", spec)
        ns = [x for x in ws if "adds up dates" in x]
        nv = [x for x in wv if "adds up dates" in x]
        assert len(ns) == 1 and "days since 01jan1960" in ns[0], ws
        assert nv == ns, (nv, ns)
