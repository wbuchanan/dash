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
from statistical_helpers_helpers import _ILLCOND_Y  # noqa: E402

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


# ---------------------------------------------------------------------------
# ARCH-4 TR-B5: the forms the large-data builds use give the same numbers
# ---------------------------------------------------------------------------

def _big_xy(n=600, seed=7):
    rng = np.random.default_rng(seed)
    x = np.round(rng.normal(3000, 700, n))
    y = 40 - x / 150 + rng.normal(0, 2, n)
    return x, y


class TestTheLargeDataFormsAreTheRules:
    """The typed-array and column forms the builds on large data run
    (dash_lpoly_rows and the rows form of dash_lpoly_kw and
    dash_lpoly_local, dash_lstsq in place, dash_wls and dash_qfit_design on
    columns, dash_median's numeric sort) give, bit for bit, what the plain
    forms give."""

    KERNELS = ("epanechnikov", "epan2", "biweight", "cosine", "gaussian",
               "parzen", "rectangle", "triangle")

    @pytest.mark.parametrize("kernel", KERNELS)
    def test_the_rows_hold_every_weighted_row_in_order(self, kernel):
        x, _y = _big_xy()
        for x0, h in ((3000.0, 150.0), (1500.0, 40.0), (3000.0, 1e9),
                      (2999.5, 0.5), (3000.0, float("nan"))):
            rows = [int(i) for i in dr._dash_js("dash_lpoly_rows", x, x0, h,
                                                kernel, np.zeros(len(x)))]
            kw = np.asarray(dr._dash_js("dash_lpoly_kw", x, x0, h, kernel),
                            dtype=float)
            assert rows == sorted(set(rows))
            assert set(np.flatnonzero(~(kw == 0))) <= set(rows), (x0, h)
            if kernel == "gaussian" or h != h:
                assert rows == list(range(len(x)))

    def test_a_missing_x_is_no_row_of_a_bounded_kernel(self):
        x = [1.0, float("nan"), 2.0, 50.0]
        assert [int(i) for i in dr._dash_js(
            "dash_lpoly_rows", x, 1.5, 1.0, "epanechnikov",
            np.zeros(4))] == [0, 2]

    def test_the_weights_at_the_rows_are_the_weights(self):
        x, _y = _big_xy()
        full = dr._dash_js("dash_lpoly_kw", x, 3000.0, 150.0, "biweight")
        rows = [10.0, 11.0, 400.0]
        part = dr._dash_js("dash_lpoly_kw", x, 3000.0, 150.0, "biweight",
                           [-1.0] * len(x), rows)
        assert [part[int(i)] for i in rows] == [full[int(i)] for i in rows]
        assert part[0] == -1.0

    @pytest.mark.parametrize("degree", [1, 2, 3])
    def test_the_local_fit_on_rows_is_the_local_fit(self, degree):
        x, y = _big_xy()
        x0, h = 3100.0, 400.0
        kw = dr._dash_js("dash_lpoly_kw", x, x0, h, "epanechnikov")
        a = dr._dash_js("dash_lpoly_local", x, y, kw, x0, h, degree)
        rows = dr._dash_js("dash_lpoly_rows", x, x0, h, "epanechnikov",
                           np.zeros(len(x)))
        b = dr._dash_js("dash_lpoly_local", x, y, kw, x0, h, degree,
                        [float(i) for i in rows])
        assert [int(i) for i in b["pos"]] == [int(i) for i in a["pos"]]
        assert list(b["Z"]) == [v for row in a["Z"] for v in row]
        for key in ("Ainv", "beta", "K"):
            assert b[key] == a[key], key

    def test_least_squares_in_place_is_least_squares(self):
        x, y = _big_xy(60)
        cols = [[1.0] * 60, list(x / 1000), list((x / 1000) ** 2)]
        assert dr._dash_js("dash_lstsq", cols, list(y), True) == \
            dr._dash_js("dash_lstsq", cols, list(y))

    @pytest.mark.parametrize("wtype", [None, "aweight", "fweight", "pweight"])
    def test_regress_on_columns_is_regress_on_rows(self, wtype):
        x, y = _big_xy(200)
        X = np.column_stack([np.ones(200), x / 1000, (x / 1000) ** 2])
        w = None if wtype is None else np.arange(1.0, 201.0) % 5 + 1
        rows = dr._dash_js("dash_wls", X, y, w, wtype)
        cols = dr._dash_js("dash_wls", {"cols": [X[:, j].copy() for j in
                                                 range(3)], "n": 200.0},
                           y, w, wtype)
        assert cols == rows
        got = dr._dash_wls(X, y, w, wtype)
        assert got["beta"].tolist() == rows["beta"]
        assert got["resid"].tolist() == rows["resid"]

    def test_regress_on_no_rows_is_none_in_both_forms(self):
        assert dr._dash_js("dash_wls", {"cols": [[], []], "n": 0.0}, [],
                           None, None) is None
        with pytest.raises(np.linalg.LinAlgError):
            dr._dash_wls(np.zeros((0, 2)), np.zeros(0))

    @pytest.mark.parametrize("x", [
        [1760.0, 2040.0, 3200.0, 4840.0, 2040.0],   # the quadratic
        [3.0, 9.0, 3.0, 9.0],                        # two values, x^2 kept
        [-0.5, 0.5, 0.5],                            # two values, x kept
        [0.0, -0.0, 5.0, 0.0],                       # +0 and -0 are one
        [7.0, 7.0],                                  # one value
    ])
    def test_the_design_on_columns_is_the_design(self, x):
        xg = [x[0], 2000.0]
        rows = dr._dash_js("dash_qfit_design", x, xg)
        cols = dr._dash_js("dash_qfit_design", x, xg, True)
        assert cols["Xg"] == rows["Xg"]
        assert cols["X"]["n"] == len(x)
        assert [list(r) for r in zip(*cols["X"]["cols"])] == rows["X"]
        X, Xg = dr._qfit_design(np.asarray(x), np.asarray(xg))
        assert X.tolist() == rows["X"] and Xg.tolist() == rows["Xg"]

    @pytest.mark.parametrize("v", [
        [3.0, 1.0, 2.0], [4.0, 1.0, 3.0, 2.0], [5.0], [],
        [0.0, -0.0, 0.0], [-0.0, 0.0], [2.0, float("nan"), 1.0],
        [1e300, -1e300, 0.5, 0.25],
    ])
    def test_the_median_is_the_comparisons(self, v):
        import math
        got = dr._dash_js("dash_median", v)
        s = sorted(v, key=lambda e: (e != e, e))
        if not v:
            assert got != got
        elif any(e != e for e in v) or any(
                e == 0 and math.copysign(1, e) < 0 for e in v):
            # the comparison's own order, as before: only that a value comes
            assert got != got or got in v or got == 0
        else:
            m = len(s)
            want = s[(m - 1) // 2] if m % 2 else (s[m // 2 - 1] + s[m // 2]) / 2
            assert got == want and math.copysign(1, got) == math.copysign(1, want)
