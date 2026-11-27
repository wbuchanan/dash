"""The served application's tests of test_help_claims_6.py.

Split from test_help_claims_6.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_6.py.
"""
import pytest  # noqa: F401

import test_help_claims_6 as _src
from split_helpers import helpers_of
from test_help_claims_6 import (  # noqa: F401
    _AUTO, _DATA, _DEFAULT_BASE, _LFITCI_RANGE_ENDS, _LFIT_RANGE,
    _LPOLY_TRUTH, _MODES, _QFITCI_RANGE_ENDS, _QFIT_RANGE_ENDS, _both,
    _data_with, _fixture, _one, _twoway_lpoly_by_panels, np, os, pd)

pytestmark = pytest.mark.batch


class TestRangeOnTheFits(helpers_of(_src.TestRangeOnTheFits)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_lfit_is_drawn_over_the_range_given(self, tmp_path, mode):
        got = _both(tmp_path, [{"type": "lfit", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"range": "1000 6000"}}],
                    "lfitr")[mode][0]
        d = _one(got, "x", "y")
        assert d["x"][0] == pytest.approx(1000.0)
        assert d["x"][-1] == pytest.approx(6000.0)
        # dash draws the same line at n() = 100 points; every twoway point
        # lies on it.
        for x0, y0 in _LFIT_RANGE:
            assert np.interp(x0, d["x"], d["y"]) == pytest.approx(y0, rel=1e-6)

    @pytest.mark.parametrize("mode", _MODES)
    def test_qfit_is_drawn_over_the_range_given(self, tmp_path, mode):
        got = _both(tmp_path, [{"type": "qfit", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"range": "1000 6000"}}],
                    "qfitr")[mode][0]
        d = _one(got, "x", "y")
        assert len(d["x"]) == 100
        for (x0, y0), i in zip(_QFIT_RANGE_ENDS, (0, -1)):
            assert d["x"][i] == pytest.approx(x0)
            assert d["y"][i] == pytest.approx(y0, rel=1e-6)

    @pytest.mark.parametrize("layer,want", [("lfitci", _LFITCI_RANGE_ENDS),
                                            ("qfitci", _QFITCI_RANGE_ENDS)])
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_band_is_drawn_over_the_range_given(self, tmp_path, mode,
                                                    layer, want):
        got = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"range": "1000 6000"}}],
                    layer + "r")[mode][0]
        d = _one(got, "x_fit", "y_fit", "y_lower", "y_upper")
        assert len(d["x_fit"]) == 100
        for (x0, fit, lo, hi), i in zip(want, (0, -1)):
            assert d["x_fit"][i] == pytest.approx(x0)
            assert d["y_fit"][i] == pytest.approx(fit, rel=1e-6)
            assert d["y_lower"][i] == pytest.approx(lo, rel=1e-5, abs=1e-6)
            assert d["y_upper"][i] == pytest.approx(hi, rel=1e-5)

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_two_numbers_may_come_in_either_order(self, tmp_path, mode):
        # twoway lfit mpg weight, range(6000 1000): the same three points,
        # 1000 first.
        got = _both(tmp_path, [{"type": "lfit", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"range": "6000 1000"}}],
                    "lfitrr")[mode][0]
        d = _one(got, "x", "y")
        assert d["x"][0] == pytest.approx(1000.0)
        assert d["x"][-1] == pytest.approx(6000.0)

    @pytest.mark.parametrize("mode", _MODES)
    def test_n_counts_the_points_over_the_range(self, tmp_path, mode):
        # twoway lfit mpg weight, range(1000 6000) n(7): seven points,
        # 1000 to 6000 in equal steps.
        got = _both(tmp_path, [{"type": "lfit", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"range": "1000 6000", "n": "7"}}],
                    "lfitrn")[mode][0]
        d = _one(got, "x", "y")
        np.testing.assert_allclose(d["x"], np.linspace(1000, 6000, 7))

    @pytest.mark.parametrize("mode", _MODES)
    def test_function_draws_a_high_then_low_range_as_low_then_high(
            self, tmp_path, mode):
        # twoway function y = x^2, range(1 0) plots range(0 1)'s points
        # (HC6-22).
        def pts(rng, tag):
            got = _both(tmp_path, [{"type": "function", "expr": "x^2",
                                    "options": {"range": rng}}],
                        tag)[mode][0]
            d = _one(got, "x_fn", "y_fn")
            order = np.argsort(d["x_fn"])
            return d["x_fn"][order], d["y_fn"][order]
        a, b = pts("1 0", "fnrr"), pts("0 1", "fnr")
        np.testing.assert_allclose(a[0], b[0], atol=1e-12)
        np.testing.assert_allclose(a[1], b[1], atol=1e-12)


class TestKdensityRangeAndWidth(helpers_of(_src.TestKdensityRangeAndWidth)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_a_high_then_low_range_is_the_same_span(self, tmp_path, mode):
        # twoway kdensity mpg, range(50 0) draws the curve range(0 50) draws
        # (measured: the two sersets agree to 1.1e-13 in x, 1.4e-15 in y).
        a = _one(_both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                   "options": {"range": "50 0"}}],
                       "kdrr")[mode][0], "x", "y")
        b = _one(_both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                   "options": {"range": "0 50"}}],
                       "kdr")[mode][0], "x", "y")
        np.testing.assert_allclose(a["x"], b["x"])
        np.testing.assert_allclose(a["y"], b["y"])
        assert a["x"][0] == 0.0 and a["x"][-1] == 50.0

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_default_span_is_the_plots_sample(self, tmp_path, mode):
        # twoway kdensity mpg if foreign: 300 points from 14, the foreign
        # cars' minimum, to 41 (HC6-13).
        got = _both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                "if_expr": "foreign==1", "options": {}}],
                    "kdif")[mode][0]
        x = _one(got, "x", "y")["x"]
        assert (len(x), x[0], x[-1]) == (300, 14.0, 41.0)

    @pytest.mark.parametrize("mode", _MODES)
    def test_width_is_the_bandwidth(self, tmp_path, mode):
        # twoway kdensity mpg, width(2) and bwidth(2): identical sersets.
        a = _one(_both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                   "options": {"width": "2"}}],
                       "kdw")[mode][0], "x", "y")
        b = _one(_both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                   "options": {"bwidth": "2"}}],
                       "kdbw")[mode][0], "x", "y")
        c = _one(_both(tmp_path, [{"type": "kdensity", "var": "mpg",
                                   "options": {}}],
                       "kd0")[mode][0], "x", "y")
        np.testing.assert_allclose(a["y"], b["y"], rtol=1e-12)
        assert not np.allclose(a["y"], c["y"]), (
            "width(2) drew the default bandwidth's curve")


class TestDroplineBase(helpers_of(_src.TestDroplineBase)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_drops_start_at_base(self, tmp_path, mode):
        got = _both(tmp_path, [{"type": "dropline", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"base": "10"}}],
                    "dlb")[mode][0]
        d = _one(got, "x", "y", "y0")
        assert np.all(d["y0"] == 10.0)
        np.testing.assert_allclose(np.sort(d["y"]), np.sort(_AUTO.mpg))

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_default_is_zero(self, tmp_path, mode):
        """Flipped: was ``y0 == 0.0`` -- twoway draws a default base as 0
        clamped into the axis's scale (P1.17b): 10 for `dropline mpg
        weight' (fixture default_base_truth.json auto.dropline)."""
        got = _both(tmp_path, [{"type": "dropline", "yvar": "mpg",
                                "xvar": "weight", "options": {}}],
                    "dl0")[mode][0]
        d = _one(got, "x", "y", "y0")
        assert np.all(d["y0"] == _DEFAULT_BASE["dropline"]["drawn_base"])


class TestFpfitciStdp(helpers_of(_src.TestFpfitciStdp)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_band_is_the_default_band(self, tmp_path, mode):
        a = _both(tmp_path, [{"type": "fpfitci", "yvar": "mpg",
                              "xvar": "weight",
                              "options": {"stdp": "stdp"}}], "fpci1")[mode]
        b = _both(tmp_path, [{"type": "fpfitci", "yvar": "mpg",
                              "xvar": "weight", "options": {}}],
                  "fpci0")[mode]
        keys = ("x_fp", "y_fp", "y_lower", "y_upper")
        da, db = _one(a[0], *keys), _one(b[0], *keys)
        for k in keys:
            np.testing.assert_array_equal(da[k], db[k])
        assert not [m for m in a[1] if "stdp" in m], a[1]


class TestFpfitReportsTheSmoothingOptions(helpers_of(_src.TestFpfitReportsTheSmoothingOptions)):
    @pytest.mark.parametrize("layer", ["fpfit", "fpfitci"])
    @pytest.mark.parametrize("opt,val", [("bwidth", "1"), ("degree", "2"),
                                         ("kernel", "gaussian")])
    @pytest.mark.parametrize("mode", _MODES)
    def test_each_is_named_as_ignored(self, tmp_path, mode, layer, opt, val):
        _r, w = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                  "xvar": "weight", "options": {opt: val}}],
                      f"fp{layer}{opt}")[mode]
        assert any(f"does not accept {opt}()" in m and "ignored" in m
                   for m in w), w

    @pytest.mark.parametrize("mode", _MODES)
    def test_the_curve_is_the_plain_curve(self, tmp_path, mode):
        a = _one(_both(tmp_path, [{"type": "fpfit", "yvar": "mpg",
                                   "xvar": "weight",
                                   "options": {"kernel": "gaussian"}}],
                       "fpk")[mode][0], "x_fp", "y_fp")
        b = _one(_both(tmp_path, [{"type": "fpfit", "yvar": "mpg",
                                   "xvar": "weight", "options": {}}],
                       "fp0")[mode][0], "x_fp", "y_fp")
        np.testing.assert_array_equal(a["y_fp"], b["y_fp"])


class TestOptionsTwowayIgnoresAreIgnored(helpers_of(_src.TestOptionsTwowayIgnoresAreIgnored)):
    @pytest.mark.parametrize("layer,keys", [
        ("fpfitci", ("x_fp", "y_fp", "y_lower", "y_upper")),
        ("mband", ("x_mb", "y_mb"))])
    @pytest.mark.parametrize("mode", _MODES)
    def test_n_changes_nothing(self, tmp_path, mode, layer, keys):
        a = _one(_both(tmp_path, [{"type": layer, "yvar": "mpg",
                                   "xvar": "weight", "options": {"n": "5"}}],
                       layer + "n5")[mode][0], *keys)
        b = _one(_both(tmp_path, [{"type": layer, "yvar": "mpg",
                                   "xvar": "weight", "options": {}}],
                       layer + "n0")[mode][0], *keys)
        for k in keys:
            np.testing.assert_array_equal(a[k], b[k])


class TestLpolyGrid(helpers_of(_src.TestLpolyGrid)):
    @pytest.mark.parametrize("layer", ["lpoly", "lpolyci"])
    @pytest.mark.parametrize("mode", _MODES)
    def test_a_by_panel_keeps_the_fifty_point_grid(self, tmp_path, mode,
                                                   layer):
        got = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"bwidth": "400"}}],
                    layer + "by", graph_options={"by": "foreign"})[mode][0]
        # WP-29 P0.9: lpolyci's band has a source of its own beside the
        # line's (it is drawn only where the standard error is defined), so
        # the curve is the source without y_lower.
        lines = [r for r in got if "y_lower" not in r.data_source.data]
        xs = [d["x_lp"] for d in _data_with(lines, "x_lp", "y_lp")
              if len(d["x_lp"])]
        assert len(xs) == 2, f"{len(xs)} panels drew a curve"
        spans = sorted((len(x), float(x[0]), float(x[-1])) for x in xs)
        want = sorted(_twoway_lpoly_by_panels().values())
        assert spans == [(n, lo, hi) for n, lo, hi in want]

    @pytest.mark.parametrize("mode", _MODES)
    def test_an_if_keeps_the_fifty_point_grid(self, tmp_path, mode):
        # twoway lpoly mpg weight if foreign, bwidth(400): 50 points over
        # the foreign cars' 1760 to 3420 (HC6-16).
        got = _both(tmp_path, [{"type": "lpoly", "yvar": "mpg",
                                "xvar": "weight", "if_expr": "foreign==1",
                                "options": {"bwidth": "400"}}],
                    "lpif")[mode][0]
        x = _one(got, "x_lp", "y_lp")["x_lp"]
        assert (len(x), x[0], x[-1]) == (50, 1760.0, 3420.0)

    @pytest.mark.parametrize("mode", _MODES)
    def test_a_missing_grid_point_is_skipped_and_the_line_joins(
            self, tmp_path, mode):
        """lpoly mpg weight, bwidth(5) on auto: Stata's grid has 4
        non-missing points of 50 (fixture lpoly auto:bwidth5, ngrid 4), and
        twoway's plotted serset holds only the non-missing points, which
        its line joins (lpoly_twoway: census's serset is its 7 of 50).
        dash draws the same four, and no missing value between them."""
        got = _both(tmp_path, [{"type": "lpoly", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"bwidth": "5"}}],
                    "lpnull")[mode][0]
        d = _one(got, "x_lp", "y_lp")
        want = _fixture()["lpoly"]["auto:bwidth5"]["ngrid"]
        assert want == 4
        assert len(d["y_lp"]) == want and np.all(np.isfinite(d["y_lp"]))

    @pytest.mark.parametrize("mode", _MODES)
    def test_a_bandwidth_too_narrow_for_any_window_draws_nothing(
            self, tmp_path, mode):
        """lpoly death pop, bwidth(5) on census: ngrid 0 in Stata."""
        df = pd.read_csv(os.path.join(_DATA, "census.csv")).dropna()
        df = df.astype(float)
        assert _fixture()["lpoly"]["census:bwidth5"]["ngrid"] == 0
        got = _both(tmp_path, [{"type": "lpoly", "yvar": "death",
                                "xvar": "pop", "options": {"bwidth": "5"}}],
                    "lpnone", df=df)[mode][0]
        drawn = [d for d in _data_with(got, "x_lp", "y_lp")]
        assert drawn and all(len(d["x_lp"]) == 0 for d in drawn)

    @pytest.mark.parametrize("mode", _MODES)
    def test_n_above_the_rows_is_capped_at_them(self, tmp_path, mode):
        # twoway lpoly mpg weight, bwidth(400) n(100): "(n() set to 74)",
        # 74 plotted points.
        got = _both(tmp_path, [{"type": "lpoly", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"bwidth": "400", "n": "100"}}],
                    "lpn100")[mode][0]
        assert len(_one(got, "x_lp", "y_lp")["x_lp"]) == 74


class TestLpolyAtEveryDegree(helpers_of(_src.TestLpolyAtEveryDegree)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_degree_three_as_drawn(self, tmp_path, mode):
        got = _both(tmp_path, [{"type": "lpoly", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"bwidth": "400",
                                            "degree": "3"}}],
                    "lpd3")[mode][0]
        d = _one(got, "x_lp", "y_lp")
        np.testing.assert_allclose(d["y_lp"], _LPOLY_TRUTH[3], rtol=1e-11)


class TestLpolyciBand(helpers_of(_src.TestLpolyciBand)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_line_and_band_are_statas(self, tmp_path, mode):
        """Flipped (P0.9): asserted the lower edge more than 0.1 off
        Stata's (dash's bootstrap gave 25.70 where Stata's is 26.24)."""
        got = _both(tmp_path, [{"type": "lpolyci", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"bwidth": "400"}}],
                    "lpcib")[mode][0]
        d = _one(got, "x_lp", "y_lp", "y_lower", "y_upper")
        x0, fit, lo, hi = self._TW_FIRST
        assert d["x_lp"][0] == x0
        assert d["y_lp"][0] == pytest.approx(fit, rel=1e-12)
        assert d["y_lower"][0] == pytest.approx(lo, rel=1e-6)
        assert d["y_upper"][0] == pytest.approx(hi, rel=1e-6)


class TestLowessEdges(helpers_of(_src.TestLowessEdges)):
    @pytest.mark.parametrize("mode", _MODES)
    def test_bwidth_one_is_drawn_as_point_eight(self, tmp_path, mode):
        """lowess.ado:75-78 resets a bandwidth outside (0, 1) to .8:
        ``twoway lowess mpg weight, bwidth(1)`` and ``bwidth(1.5)`` plot the
        default's serset (measured).  dash draws the default for both, in
        silence, as twoway does (WP-31 C10a; Flipped: it noted bwidth(1) and
        dash.ado refused 1.5)."""
        one, w = _both(tmp_path, [{"type": "lowess", "yvar": "mpg",
                                   "xvar": "weight",
                                   "options": {"bwidth": "1"}}],
                       "lw1")[mode]
        dflt, _ = _both(tmp_path, [{"type": "lowess", "yvar": "mpg",
                                    "xvar": "weight", "options": {}}],
                        "lw8")[mode]
        a, b = _one(one, "x_lw", "y_lw"), _one(dflt, "x_lw", "y_lw")
        np.testing.assert_array_equal(a["y_lw"], b["y_lw"])
        assert not any("bwidth" in m for m in w), w
        big, w = _both(tmp_path, [{"type": "lowess", "yvar": "mpg",
                                   "xvar": "weight",
                                   "options": {"bwidth": "1.5"}}],
                       "lw15")[mode]
        np.testing.assert_array_equal(_one(big, "x_lw", "y_lw")["y_lw"],
                                      b["y_lw"])
        assert not any("bwidth" in m for m in w), w

    @pytest.mark.parametrize("mode", _MODES)
    def test_logit_clamps_only_past_one_in_ten_thousand(self, tmp_path,
                                                        mode):
        """lowess.ado ADJ_LOGIT: a smooth below .0001 becomes 1/N, one above
        1 - .0001 becomes 1 - 1/N; anything between is kept.  Measured:
        ``twoway lowess y x, mean noweight bwidth(.05) logit`` on twenty
        rows (a one-point window, so the smooth is y) plots
        ln(.005/.995) = -5.29330482472449 for y = .005, although .005 is
        below 1/N = .05, and ln(.05/.95) only for y = .00005."""
        y = np.full(20, 0.3)
        y[2], y[6], y[10], y[14] = 0.005, 0.00005, 0.99995, 0.995
        df = pd.DataFrame({"x": np.arange(1.0, 21.0), "y": y})
        got = _both(tmp_path, [{"type": "lowess", "yvar": "y", "xvar": "x",
                                "options": {"mean": "mean",
                                            "noweight": "noweight",
                                            "bwidth": ".05",
                                            "logit": "logit"}}],
                    "lwlogit", df=df)[mode][0]
        d = _one(got, "x_lw", "y_lw")
        want = np.full(20, -0.847297860387204)
        want[2], want[6] = -5.29330482472449, -2.94443897916644
        want[10], want[14] = 2.94443897916644, 5.29330482472449
        np.testing.assert_allclose(d["y_lw"], want, rtol=1e-12)


class TestInertWeights(helpers_of(_src.TestInertWeights)):
    @pytest.mark.parametrize("layer,keys", [
        ("mband", ("x_mb", "y_mb")), ("mspline", ("x_sp", "y_sp"))])
    @pytest.mark.parametrize("wvar", ["zw", "mw"])
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_curve_is_the_unweighted_curve(self, tmp_path, mode, layer,
                                               keys, wvar):
        df = self._df()

        def curve(opts, tag):
            rs = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                   "xvar": "weight", "options": opts}],
                       tag, df=df)[mode][0]
            return _one(rs, *keys)
        weighted = curve({"weight": "aweight", "wexp": wvar},
                         f"{layer}{wvar}")
        plain = curve({}, f"{layer}plain")
        for k in keys:
            np.testing.assert_array_equal(weighted[k], plain[k])
        # The band edges run 1760 to 4840 only if the two zero- or
        # missing-weight cars are still in: with them out, 1800 to 4720.
        assert len(plain[keys[0]]) > 2

    @pytest.mark.parametrize("mode", _MODES)
    def test_a_zero_weight_drops_its_row_on_lfit(self, tmp_path, mode):
        df = self._df()
        got = _both(tmp_path, [{"type": "lfit", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"weight": "aweight",
                                            "wexp": "zw"}}],
                    "lfitzw", df=df)[mode][0]
        d = _one(got, "x", "y")
        assert (d["x"][0], d["x"][-1]) == (1800.0, 4720.0)


class TestBaseOnTheBarPlots(helpers_of(_src.TestBaseOnTheBarPlots)):
    @pytest.mark.parametrize("base", ["10", ""])
    @pytest.mark.parametrize("layer,key", [("bar", "bottom"),
                                           ("spike", "y0"),
                                           ("area", "mpg_base")])
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_base_is_drawn_and_defaults_to_zero(self, tmp_path, mode,
                                                    layer, key, base):
        opts = {"base": base} if base else {}
        got = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                "xvar": "weight", "options": opts}],
                    layer + "base" + base)[mode][0]
        vals = self._bases(got, layer, key)
        # Flipped: the default was 0.0 -- twoway draws a default base as 0
        # clamped into the axis's scale (P1.17b): 10 on `<layer> mpg
        # weight' (fixture default_base_truth.json auto.<layer>).
        want = float(base) if base else _DEFAULT_BASE[layer]["drawn_base"]
        assert vals and all(v == want for v in vals), (layer, vals)


class TestAPweightIsTheAweightFitWithARobustBand(helpers_of(_src.TestAPweightIsTheAweightFitWithARobustBand)):
    @pytest.mark.parametrize("layer", ["lfitci", "qfitci", "fpfitci"])
    @pytest.mark.parametrize("mode", _MODES)
    def test_the_band_is_twoways(self, tmp_path, mode, layer):
        xk, yk = ("x_fp", "y_fp") if layer == "fpfitci" else ("x_fit",
                                                               "y_fit")
        got = _both(tmp_path, [{"type": layer, "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"weight": "pweight",
                                            "wexp": "price"}}],
                    layer + "pw")[mode][0]
        d = _one(got, xk, yk, "y_lower", "y_upper")
        for (x0, fit, lo, hi), i in zip(self._TRUTH[layer], (0, -1)):
            assert d[xk][i] == pytest.approx(x0)
            assert d[yk][i] == pytest.approx(fit, rel=1e-6)
            assert d["y_lower"][i] == pytest.approx(lo, rel=1e-6)
            assert d["y_upper"][i] == pytest.approx(hi, rel=1e-6)


class TestHistogramEdges(helpers_of(_src.TestHistogramEdges)):
    @pytest.mark.parametrize("opts,edges", [
        # twoway histogram weight if weight == 3200: one bar, 3200 to 3201
        # (serset: centre 3200.5, density 1).
        ({}, (3200.0, 3201.0)),
        # twoway histogram cst, width(3) on a constant 5: 5 to 8, height
        # 1/3; discrete: 4.5 to 5.5.
        ({"width": "3"}, (3200.0, 3203.0)),
        ({"discrete": "discrete"}, (3199.5, 3200.5)),
    ])
    @pytest.mark.parametrize("mode", _MODES)
    def test_a_constant_variable_is_one_bar(self, tmp_path, mode, opts,
                                            edges):
        df = pd.DataFrame({"v": np.full(10, 3200.0)})
        got = _both(tmp_path, [{"type": "histogram", "var": "v",
                                "options": opts}],
                    "hcst" + "".join(opts), df=df)[mode][0]
        d = _one(got, "left", "right", "top")
        assert len(d["left"]) == 1
        assert (d["left"][0], d["right"][0]) == edges
        assert d["top"][0] * (edges[1] - edges[0]) == pytest.approx(1.0)

    @pytest.mark.parametrize("start", ["0", "-3.3"])
    @pytest.mark.parametrize("mode", _MODES)
    def test_start_does_not_move_discrete_bars(self, tmp_path, mode, start):
        # twoway histogram rep78, discrete [start(0) | start(-3.3)]: the
        # same five bars centred on 1..5, densities .0290 .1159 .4348
        # .2609 .1594.
        got = _both(tmp_path, [{"type": "histogram", "var": "rep78",
                                "options": {"discrete": "discrete",
                                            "start": start}}],
                    "hdst" + start.replace(".", "p").replace("-", "m"))
        d = _one(got[mode][0], "left", "right", "top")
        np.testing.assert_allclose((d["left"] + d["right"]) / 2,
                                   [1, 2, 3, 4, 5])
        np.testing.assert_allclose(
            d["top"], [.028985507786274, .115942031145096, .434782594442368,
                       .260869562625885, .159420296549797], rtol=1e-6)


class TestTheSessionLevel(helpers_of(_src.TestTheSessionLevel)):
    # Parametrized over both formats: written in test_help_claims_6.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_c_level_is_the_default_level = _src.TestTheSessionLevel.test_c_level_is_the_default_level
