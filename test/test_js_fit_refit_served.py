"""The served application's tests of test_js_fit_refit.py.

Split from test_js_fit_refit.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_js_fit_refit.py.
"""
import pytest  # noqa: F401

import test_js_fit_refit as _src
from split_helpers import helpers_of
from test_js_fit_refit import (  # noqa: F401
    _CI_COLS, _CI_SPECS, _DF, _E, _FP_SPECS, _LPCI_COLS, _LPCI_REFIT,
    _LP_REFIT, _MB_REFIT, _MOVES, _REFIT_SPECS, _ci_data, _fit_data,
    _fp_data, _lpci_data, _move, _render, _served_ci_after,
    _served_fit_after, _served_fp_after, _served_lpci_after, _spec, np,
    plot_for)

pytestmark = pytest.mark.batch


class TestTheSavedPageRefits(helpers_of(_src.TestTheSavedPageRefits)):
    @pytest.mark.parametrize("move", _MOVES, ids=[m[0] for m in _MOVES])
    @pytest.mark.parametrize("plots", [s[1] for s in _REFIT_SPECS],
                             ids=[s[0] for s in _REFIT_SPECS])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _fit_data(r.figures["g1"].renderers)
        _move(r, action)
        sx, sy = _fit_data(r.figures["g1"].renderers)
        vx, vy = _served_fit_after(spec, action)
        np.testing.assert_allclose(sx, vx, rtol=1e-9, atol=1e-9)
        np.testing.assert_allclose(sy, vy, rtol=1e-9, atol=1e-9)
        assert (built[1].shape != sy.shape
                or not np.allclose(built[1], sy)), "the move changed nothing"


class TestADateFitRefits(helpers_of(_src.TestADateFitRefits)):
    def test_td_x_round_trips(self):
        # A scatter first: a lone lfit's axis labels Stata days (WP-44
        # AX-18), and this is the fit on a date axis.
        spec = _spec([plot_for("scatter", yvar="mpg", xvar="when"),
                      plot_for("lfit", yvar="mpg", xvar="when")],
                     {"filter": _MOVES[1][1], "formats": {"when": "%td"}})
        r = _render(spec)
        cfg = [x for x in r.figures["g1"].renderers
               if hasattr(x, "_dash_agg_config")][0]._dash_agg_config
        assert cfg["xaxiskind"] == "td"
        _move(r, _MOVES[1][2])
        sx, sy = _fit_data(r.figures["g1"].renderers)
        vx, vy = _served_fit_after(spec, _MOVES[1][2])
        np.testing.assert_allclose(sx, vx, rtol=0, atol=1.0)
        np.testing.assert_allclose(sy, vy, rtol=1e-9)
        # Drawn in epoch milliseconds, over the kept rows' days.
        kept = _DF.query("price >= 4500 & price <= 11385")["when"]
        assert sx[0] == pytest.approx(kept.min() * 86_400_000.0 + _E)
        assert sx[-1] == pytest.approx(kept.max() * 86_400_000.0 + _E)


class TestTheSavedCiRefits(helpers_of(_src.TestTheSavedCiRefits)):
    @pytest.mark.parametrize("move", _MOVES, ids=[m[0] for m in _MOVES])
    @pytest.mark.parametrize("plots", [s[1] for s in _CI_SPECS],
                             ids=[s[0] for s in _CI_SPECS])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _ci_data(r.figures["g1"].renderers)
        _move(r, action)
        saved = _ci_data(r.figures["g1"].renderers)
        served = _served_ci_after(spec, action)
        for c in _CI_COLS:
            np.testing.assert_allclose(saved[c], served[c], rtol=1e-8,
                                       atol=1e-9, equal_nan=True, err_msg=c)
        assert (built["y_lower"].shape != saved["y_lower"].shape
                or not np.allclose(built["y_lower"], saved["y_lower"],
                                   equal_nan=True)), "the move changed nothing"


class TestTheSavedLpolyRefits(helpers_of(_src.TestTheSavedLpolyRefits)):
    @pytest.mark.parametrize("plots,move", [c[1:] for c in _LP_REFIT],
                             ids=["%s-%s" % (c[0], c[2][0])
                                  for c in _LP_REFIT])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _fit_data(r.figures["g1"].renderers)
        _move(r, action)
        sx, sy = _fit_data(r.figures["g1"].renderers)
        vx, vy = _served_fit_after(spec, action)
        np.testing.assert_allclose(sx, vx, rtol=1e-8, atol=1e-9)
        np.testing.assert_allclose(sy, vy, rtol=1e-8, atol=1e-9)
        assert (built[1].shape != sy.shape
                or not np.allclose(built[1], sy)), "the move changed nothing"


class TestTheSavedLpolyciRefits(helpers_of(_src.TestTheSavedLpolyciRefits)):
    @pytest.mark.parametrize("plots,move", [c[1:] for c in _LPCI_REFIT],
                             ids=["%s-%s" % (c[0], c[2][0])
                                  for c in _LPCI_REFIT])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _lpci_data(r.figures["g1"].renderers)
        _move(r, action)
        saved = _lpci_data(r.figures["g1"].renderers)
        served = _served_lpci_after(spec, action)
        for role, cols in (("line", _LPCI_COLS[:2]), ("band", _LPCI_COLS)):
            for c in cols:
                np.testing.assert_allclose(saved[role][c], served[role][c],
                                           rtol=1e-8, atol=1e-9,
                                           equal_nan=True,
                                           err_msg="%s %s" % (role, c))
        assert (built["line"]["y_lp"].shape != saved["line"]["y_lp"].shape
                or not np.allclose(built["line"]["y_lp"],
                                   saved["line"]["y_lp"])), \
            "the move changed nothing"


class TestTheExactFitIsMarked(helpers_of(_src.TestTheExactFitIsMarked)):
    def test_a_move_the_rule_of_thumb_survives_marks_nothing(self):
        # The range move leaves an inexact global fit: refitted, unmarked.
        spec = _spec([plot_for("scatter"), plot_for("lpoly")],
                     {"filter": _MOVES[1][1]})
        r = _render(spec)
        _move(r, _MOVES[1][2])
        f = r.figures["g1"]
        rends = [x for x in f.renderers
                 if getattr(x, "_dash_frozen", None) is not None]
        assert rends and not any(x.muted for x in rends)
        sx, sy = _fit_data(f.renderers)
        vx, vy = _served_fit_after(spec, _MOVES[1][2])
        np.testing.assert_allclose(sy, vy, rtol=1e-8, atol=1e-9)


class TestTheSavedMbandRefits(helpers_of(_src.TestTheSavedMbandRefits)):
    @pytest.mark.parametrize("move", _MOVES, ids=[m[0] for m in _MOVES])
    @pytest.mark.parametrize("plots", [s[1] for s in _MB_REFIT],
                             ids=[s[0] for s in _MB_REFIT])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _fit_data(r.figures["g1"].renderers)
        _move(r, action)
        sx, sy = _fit_data(r.figures["g1"].renderers)
        vx, vy = _served_fit_after(spec, action)
        np.testing.assert_allclose(sx, vx, rtol=1e-9, atol=1e-9)
        np.testing.assert_allclose(sy, vy, rtol=1e-9, atol=1e-9)
        assert (built[1].shape != sy.shape
                or not np.allclose(built[1], sy)), "the move changed nothing"

    def test_a_date_x(self):
        spec = _spec([plot_for("mspline", yvar="mpg", xvar="when")],
                     {"filter": _MOVES[1][1], "formats": {"when": "%td"}})
        r = _render(spec)
        _move(r, _MOVES[1][2])
        sx, sy = _fit_data(r.figures["g1"].renderers)
        vx, vy = _served_fit_after(spec, _MOVES[1][2])
        np.testing.assert_allclose(sx, vx, rtol=0, atol=1.0)
        np.testing.assert_allclose(sy, vy, rtol=1e-9)


class TestTheSavedFpRefits(helpers_of(_src.TestTheSavedFpRefits)):
    @pytest.mark.parametrize("move", _MOVES, ids=[m[0] for m in _MOVES])
    @pytest.mark.parametrize("plots", [s[1] for s in _FP_SPECS],
                             ids=[s[0] for s in _FP_SPECS])
    def test_saved_equals_served(self, plots, move):
        _, filt, action, _oracle = move
        spec = _spec(plots, {"filter": filt})
        r = _render(spec)
        built = _fp_data(r.figures["g1"].renderers)
        _move(r, action)
        saved = _fp_data(r.figures["g1"].renderers)
        served = _served_fp_after(spec, action)
        assert sorted(saved) == sorted(served)
        for c in saved:
            np.testing.assert_allclose(saved[c], served[c], rtol=1e-8,
                                       atol=1e-9, equal_nan=True, err_msg=c)
        assert (built["y_fp"].shape != saved["y_fp"].shape
                or not np.allclose(built["y_fp"], saved["y_fp"])), \
            "the move changed nothing"
