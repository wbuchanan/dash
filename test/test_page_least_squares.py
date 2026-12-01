"""The page's least squares against Stata on an ill-conditioned design (BUGS.md
"The page's least squares kept every column of a nearly collinear design
and solved the normal equations, off Stata's df and band").

The page refits a fitted line after a filter move with dash_wls and reads
its band with dash_fitci_se.  On hourly date-times in milliseconds (an
offset of 1.9e12 against a range of 2.6e8) with the design [1, x/1e8,
(x/1e8)^2], Stata's regress omits a column for collinearity (df 70) and
predict gives the fit and stdp below (measured 23sep2026; the same values
test_statistical_helpers.py holds for the build).  The page kept all three
columns (df 69) and solved the normal equations of the centred design: a
band up to 48% off Stata's.  Its fp search ranked the power pairs by each
pair's full-rank rss, which is not the rss least squares gives a pair it
cuts to rank 2: on hourly %tc (tc2) its curve was 26% of its span from
Stata's, and with the rank cut alone it chose other powers on all four
date cases (112 to 647 times the edge test's tolerance).  Run in the engine
the build uses,
so no node is needed (found 01dec2026 by ARCH-4 option B's comparison of
the two copies).
"""
import json
import os
import sys

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(_HERE, "..")))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from test_statistical_helpers import _ILLCOND_Y  # noqa: E402

_FIT = [14.6034335722325, 15.157056096501, 15.7106859888736, 16.2643232493647,
        16.8179678779707, 17.3716198746806, 17.9252792395091, 18.4789459724416,
        19.0326200734926, 19.5863015426512, 20.1399903799247]
_STDP = [.21141500476388, .181283009260115, .153684600808918, .130240893293414,
         .11355541756077, .106843292015803, .111914078608432, .127368568902372,
         .150031887119091, .17715899053931, .207002604655714]


def _design():
    x = 1.8934560e12 + 3.6e6 * np.arange(72.0)
    return np.column_stack([np.ones(72), x / 1e8, (x / 1e8) ** 2])


class TestThePageSRegressIsStatas:

    def test_it_omits_the_collinear_column_as_regress_does(self):
        fit = dr._dash_js("dash_wls", _design(), np.array(_ILLCOND_Y), None, None)
        assert fit["df"] == 70 and fit["rank"] == 2

    def test_its_fit_and_band_are_statas(self):
        X = _design()
        fit = dr._dash_js("dash_wls", X, np.array(_ILLCOND_Y), None, None)
        Xg = X[::7]
        np.testing.assert_allclose(Xg @ np.asarray(fit["beta"]), _FIT,
                                   rtol=0, atol=2e-5 * 5.54)
        np.testing.assert_allclose(
            dr._dash_js("dash_fitci_se", Xg, fit, "stdp"), _STDP, rtol=5e-5)


@pytest.mark.parametrize("name", ["tc", "tc2", "d30", "d90"])
def test_its_fp_search_draws_statas_curve_and_band(name):
    """fpfitci on hourly %tc, two %tc spans and daily %td x
    (fixtures/fp_edge_truth.json, measured 23sep2026): the page's search,
    least squares and band at twoway's plotted x, to the tolerance
    test_statistical_helpers gives these cases (Stata's own power choice
    rests on its rounding there)."""
    with open(os.path.join(_HERE, "fixtures", "fp_edge_truth.json"),
              encoding="utf-8") as fh:
        case = json.load(fh)["cases"][name]
    x = np.array(case["x"], dtype=float)
    y = np.array(case["y"], dtype=float)
    ok = np.isfinite(x) & np.isfinite(y)
    fit = dr._dash_js("dash_fp_fit", x[ok], y[ok], None, None,
                      list(dr.GlyphMapper._FP_POWERS))
    ci = case["stata"]["ci"]
    xg = np.asarray(ci["fit_x"], dtype=float)
    Xg = dr._dash_js("dash_fp_design", (xg + fit["shift"]) / fit["scale"],
                     fit["p1"], fit["p2"])
    yg = np.asarray(Xg) @ np.asarray(fit["beta"])
    half = (dr._dash_js("dash_t_ppf", 0.975, fit["df"])
            * np.asarray(dr._dash_js("dash_fitci_se", Xg, fit, "stdp")))
    want = np.asarray(ci["fit"], dtype=float)
    tol = 1e-3 * float(np.ptp(want)) + 2e-7 * float(np.max(np.abs(want)))
    np.testing.assert_allclose(yg, want, rtol=0, atol=tol)
    lower = np.asarray(ci["lower"], dtype=float)
    upper = np.asarray(ci["upper"], dtype=float)
    btol = 2e-3 * (upper - want) + tol
    assert np.all(np.abs(yg - half - lower) <= btol)
    assert np.all(np.abs(yg + half - upper) <= btol)


_POWERS = list(dr.GlyphMapper._FP_POWERS)


def _screen(xx, y):
    return {tuple(p) for p in dr._dash_js("dash_fp_screen", xx, y, None, None,
                                          _POWERS)}


def _full_search_winner(xx, y):
    best, win = np.inf, None
    for i, p1 in enumerate(_POWERS):
        for p2 in _POWERS[i:]:
            X = np.asarray(dr._dash_js("dash_fp_design", xx, p1, p2))
            if not np.all(np.isfinite(X)):
                continue
            f = dr._dash_js("dash_wls", X, y, None, None)
            if f is not None and f["rss"] < best:
                best, win = f["rss"], (p1, p2)
    return win


class TestThePageSFpScreen:
    """dash_fp_screen rules out only pairs that cannot have the smallest
    rss dash_wls gives them (_fp_screen's rule, D-28.a), on the designs
    where dash_wls cuts the rank: date-time and date x, x offset by 1e6,
    an x with two values (its other rules are _fp_screen's, tested in
    test_estimator_cost.py)."""

    @pytest.mark.parametrize("name", ["tc", "tc2", "d30", "d90", "xoff", "binx"])
    def test_it_keeps_the_full_search_s_winner(self, name):
        with open(os.path.join(_HERE, "fixtures", "fp_edge_truth.json"),
                  encoding="utf-8") as fh:
            case = json.load(fh)["cases"][name]
        x = np.array(case["x"], dtype=float)
        y = np.array(case["y"], dtype=float)
        ok = np.isfinite(x) & np.isfinite(y)
        x, y = x[ok], y[ok]
        pr = dr._dash_js("dash_fp_prepare", x)
        xx = (x + pr["shift"]) / pr["scale"]
        assert _full_search_winner(xx, y) in _screen(xx, y)
