"""The range(), n(), bwidth() and level() values twoway accepts (WP-31 C10a).

GAPS3 C10 (the part a rules-table edit closes, C10a): dash refused values
twoway draws -- ``lfit ..., range(. 4000)``, ``kdensity mpg,
range(weight)``, ``kdensity mpg, bwidth(0)``, ``lowess ..., bwidth(5)``,
``n(1)`` -- and bounded ``level()`` strictly inside 0-100 on lfitci, qfitci
and fpfitci, where twoway takes any number.  What twoway does is measured
in test/fixtures/value_bounds_truth.json
(scripts/extract_value_bounds_truth.do, twoway only):

* lfit, qfit, lfitci and qfitci read ``range()`` as two numbers, ``.``
  standing for the data's own bound; a variable name there is r(121)
  "range() invalid -- invalid numlist";
* kdensity and function read two numbers or one variable name (its min
  and max); a ``.`` there is r(127);
* lowess resets every ``bwidth()`` outside (0, 1) to .8 in silence;
* kdensity ``bwidth(0)`` is the default rule; lpoly and lpolyci refuse it;
* ``n(1)`` is accepted;
* lfitci, qfitci and fpfitci draw any ``level()`` (no band at 100 or
  above); lpolyci alone bounds it, 10 to 99.99.
"""
import inspect
import json
import os
import re
import sys
import tempfile
import warnings

import numpy as np
import pandas as pd
import pytest

import ado_reads

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import test_mode_parity as tp  # noqa: E402
from test_server_layer_defects import plot_for  # noqa: E402

_FIX = os.path.join(_HERE, "fixtures", "value_bounds_truth.json")
_ADO = os.path.join(_HERE, "..", "dash.ado")
_AUTO = os.path.join(_HERE, "fixtures", "data", "auto.csv")


@pytest.fixture(scope="module")
def truth():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)


def _fixture():
    with open(_FIX, encoding="utf-8") as fh:
        return json.load(fh)


def _plot_tokens():
    """The tokens of _dash_option_rules' `local plot'."""
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    start = src.index("program define _dash_option_rules")
    body = src[start:src.index("\nend\n", start)]
    m = re.search(r"local plot ///\n(.*?)\n    //", body, re.S)
    return m.group(1).replace("///", " ").split()


def _validate_value_src():
    with open(_ADO, encoding="utf-8") as fh:
        src = fh.read()
    # With its stages (_dash_vv_*; ARCH-2) put back in place.
    return ado_reads.inlined(src, "_dash_validate_value")


def _lines(models):
    """(x, y) of every Line glyph renderer among *models*."""
    from bokeh.models import GlyphRenderer, Line
    out = []
    for m in models:
        if isinstance(m, GlyphRenderer) and isinstance(m.glyph, Line):
            d = m.data_source.data
            out.append((np.asarray(d[m.glyph.x], dtype=float),
                        np.asarray(d[m.glyph.y], dtype=float)))
    return out


def _render(mode, plots):
    spec = tp._spec(plots)
    if mode == "saved":
        r, w = tp._standalone(spec)
        models = list(r._last_layout_root.references())
    else:
        doc, w = tp._served(spec)
        models = [m for root in doc.roots for m in root.references()]
    return models, w


class TestTheFixture:
    def test_meta_is_stamped(self, truth):
        assert sorted(truth["_meta"]) == ["born_date", "dash_commit",
                                          "extracted", "source",
                                          "stata_version"]
        assert truth["_meta"]["source"] == \
            "scripts/extract_value_bounds_truth.do"

    def test_twoways_readings(self, truth):
        # The readings the rules below are written from.
        assert truth["lowess_bwidth"]["5"]["reset"] == 1
        assert truth["lowess_bwidth"][".3"]["reset"] == 0
        assert truth["level"]["5"]["rc"] == 0
        assert truth["level"]["lpolyci_5"]["rc"] == 198
        assert truth["level"]["lpolyci_5"]["message"] == \
            "level() must be between 10 and 99.99 inclusive"
        assert truth["range"]["var_lfit"]["rc"] == 121
        assert truth["range"]["var_kdensity"]["rc"] == 0
        assert truth["range"]["dot_hi"]["rc"] == 0
        assert truth["n"]["one"]["rc"] == 0
        assert truth["bwidth"]["kdensity_0"]["rc"] == 0
        assert truth["bwidth"]["lpoly_0"]["rc"] == 198


class TestTheTokens:
    def test_level_is_typed(self):
        t = _plot_tokens()
        assert "level=num,0,100,x" not in t
        assert "level=num@lfitci|qfitci|fpfitci" in t
        assert "level=num,10,99.99@lpolyci" in t

    def test_range_is_the_range_kind(self):
        t = _plot_tokens()
        assert "range=numlist,2,2" not in t
        assert "range=range,2,2,m@lfit|qfit|lfitci|qfitci" in t
        assert "range=range,2,2" in t

    def test_n_allows_one(self):
        t = _plot_tokens()
        assert "n=int,1,10000" in t and "n=int,2,10000" not in t

    def test_bwidth_allows_zero_on_kdensity(self):
        t = _plot_tokens()
        assert "bwidth=num@lowess" in t
        assert "bwidth=num,0@kdensity" in t
        assert "bwidth=pos" in t and "bwidth=pos,1@lowess" not in t


class TestRangeBounds:
    def test_each_form(self):
        # range() as the grid reads it (the page's dash_fit_grid), its ends
        # the grid's first and last points
        x = np.array([np.nan, 2.0, 5.0, 9.0, np.nan])

        def f(o):
            g = dr._fit_grid(x, dict(o, n="2"), "lfit")
            return (float(g[0]), float(g[-1]))
        assert f({"range": "1 10"}) == (1.0, 10.0)
        assert f({"range": "10 1"}) == (1.0, 10.0)
        assert f({"range": ". 10"}) == (2.0, 10.0)
        assert f({"range": "1 ."}) == (1.0, 9.0)
        assert f({"range": ". ."}) == (2.0, 9.0)
        assert f({}) == (2.0, 9.0)

    def test_what_the_page_reads(self):
        x = np.array([2.0, 9.0])
        assert dr._dash_range_arg({"range": ". 10"}, x) == [None, 10.0]
        assert dr._dash_range_arg({"range": "10 1"}, x) == [10.0, 1.0]
        assert dr._dash_range_arg({}, x) is None


class TestFitGrid:
    def test_one_point(self):
        x = np.array([3.0, 1.0, 7.0])
        g = dr._fit_grid(x, {"n": "1"}, "lfit")
        assert g.tolist() == [1.0]

    def test_dot_bound(self):
        x = np.array([1760.0, 3000.0, 4840.0])
        g = dr._fit_grid(x, {"range": ". 4000", "n": "3"}, "lfit")
        assert g.tolist() == [1760.0, 2880.0, 4000.0]
        g = dr._fit_grid(x, {"range": "1000 .", "n": "3"}, "lfit")
        assert g.tolist() == [1000.0, 2920.0, 4840.0]


def _reset_values():
    return sorted(v for v, r in _fixture()["lowess_bwidth"].items()
                  if r["reset"] == 1)


class TestLowessReset:
    @pytest.mark.parametrize("v", _reset_values())
    def test_reset_values(self, v, truth):
        auto = pd.read_csv(_AUTO)
        x = auto["weight"].to_numpy(float)
        y = auto["mpg"].to_numpy(float)
        _xs, got = dr.GlyphMapper._stata_lowess(x, y, bw=float(v))
        _xs, at8 = dr.GlyphMapper._stata_lowess(x, y, bw=0.8)
        _xs, at3 = dr.GlyphMapper._stata_lowess(x, y, bw=0.3)
        assert np.array_equal(got, at8)
        assert not np.allclose(got, at3)
        # twoway's own curve: its serset's y sum.
        assert abs(got.sum() - truth["lowess_bwidth"][v]["serset"][0]["sum"]) < 1e-6

    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_silent(self, mode):
        base, w0 = _render(mode, [plot_for("lowess", {"bwidth": ".8"})])
        got, w = _render(mode, [plot_for("lowess", {"bwidth": "5"})])
        assert w == w0
        (bx, by), = _lines(base)
        (gx, gy), = _lines(got)
        assert np.array_equal(by, gy)


class TestKdensityZero:
    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_zero_is_the_rule(self, mode):
        base, w0 = _render(mode, [plot_for("kdensity")])
        got, w = _render(mode, [plot_for("kdensity", {"bwidth": "0"})])
        assert w == w0
        (bx, by), = _lines(base)
        (gx, gy), = _lines(got)
        assert np.array_equal(bx, gx) and np.array_equal(by, gy)
        if mode == "saved":
            cfg = [getattr(m, "_dash_agg_config", None) for m in got]
            cfg = [c for c in cfg if c and c.get("type") == "kdensity"]
            assert cfg and cfg[0]["bw_fixed"] is None

    def test_n_one(self):
        got, _w = _render("saved", [plot_for("kdensity", {"n": "1"})])
        (gx, gy), = _lines(got)
        assert gx.tolist() == [14.0]


class TestRangeVar:
    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_both_modes(self, mode):
        base, w0 = _render(mode, [plot_for("kdensity", {"range": "1800 4080"})])
        got, w = _render(mode, [plot_for("kdensity", {"range": "1800 4080",
                                                      "range_var": "weight"})])
        assert w == w0
        (bx, by), = _lines(base)
        (gx, gy), = _lines(got)
        assert np.array_equal(bx, gx) and np.array_equal(by, gy)


class TestRangeVarEmpty:
    """WP-31 C10d: kdensity's range() naming a string or all-missing
    variable is drawn by twoway as an empty curve, rc 0, silently
    (estimator_edges_truth.json kd.range_string, kd.range_missing: every
    serset x and density missing); dash.ado hands the name with no
    numbers, and both renderers draw the curve empty."""

    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_empty_curve(self, mode):
        got, w = _render(mode, [plot_for("kdensity", {"range_var": "make"})])
        assert [list(x) for x, _y in _lines(got)] == [[]]
        assert not [m for m in w if "range" in m]

    def test_fixture_is_empty(self):
        with open(os.path.join(os.path.dirname(__file__), "fixtures",
                               "estimator_edges_truth.json")) as fh:
            t = json.load(fh)
        for k in ("kd.range_string", "kd.range_missing"):
            assert t[k]["rc"] == 0 and t[k]["text"] == []
            cols = [c for n, c in t[k]["serset"].items() if n != "mpg"]
            assert len(cols) == 2 and all(v is None for c in cols for v in c)

    def test_no_note(self):
        with open(os.path.join(os.path.dirname(__file__), "..",
                               "dash.ado")) as fh:
            ado = fh.read()
        assert "no observations, the data's own range used" not in ado


class TestLevel:
    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_any_level_draws_as_twoway(self, mode):
        # twoway lfitci level(150) and level(100) draw the fit with no band;
        # level(5) a narrow band; none is refused or noted.
        base, w0 = _render(mode, [plot_for("lfitci")])
        for lv in ("5", "100", "150", "-1"):
            _got, w = _render(mode, [plot_for("lfitci", {"level": lv})])
            assert w == w0, lv

    def test_band_missing_at_100_and_above(self):
        opts = {"level": "150"}
        assert dr._resolve_level(opts, 95.0, "lfitci") == 150.0
        assert np.isnan(dr._dash_ci_t(150.0, 10))
        assert np.isnan(dr._dash_ci_t(100.0, 10))
        assert dr._dash_ci_t(0.0, 10) == 0.0
        assert dr._dash_ci_t(-1.0, 10) < 0.0
        assert abs(dr._dash_ci_t(95.0, 10) - 2.2281388519649) < 1e-9

    def test_the_band_t_is_one_rule_with_the_fit_branches_old_form(self):
        """ARCH-4 task 5a: the page's dash_ci_t, which _dash_ci_t and the
        lfitci, qfitci and fpfitci branches call, gives what the branches'
        inline form gave, bit for bit: (df >= 1) ? dash_t_ppf(0.5 +
        level/200, df) : NaN -- dash_t_ppf(0.5, df) is exactly 0, as
        dash_ci_t's level(0) is."""
        levels = [-250.0, -200.0, -100.0, -1.0, -1e-13, 0.0, 1e-13, 5.0,
                  50.0, 90.0, 95.0, 99.0, 99.99, 100.0, 150.0, 200.0,
                  float("nan"), float("inf"), float("-inf")]
        dfs = [-1.0, 0.0, 0.5, 0.999, 1.0, 1.5, 2.0, 3.0, 10.0, 17.0,
               1e3, 1e9, float("nan"), float("inf")]
        bad = []
        for lv in levels:
            for df in dfs:
                inline = (dr._dash_js("dash_t_ppf", 0.5 + lv / 200.0, df)
                          if df >= 1 else float("nan"))
                got = dr._dash_js("dash_ci_t", lv, df)
                wrap = dr._dash_ci_t(lv, df)
                for v in (got, wrap):
                    if not ((np.isnan(v) and np.isnan(inline))
                            or (np.float64(v).tobytes()
                                == np.float64(inline).tobytes())):
                        bad.append((lv, df, v, inline))
        assert not bad, bad[:5]
        assert "dash_ci_t(ac.level, fit.df)" in dr._FILTER_JS
        assert "dash_t_ppf(0.5 + ac.level / 200" not in dr._FILTER_JS

    def test_lpolyci_keeps_twoways_bound(self):
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            assert dr._resolve_level({"level": "5"}, 95.0, "lpolyci") == 95.0


class TestMessages:
    def test_dash_own_sentences_removed(self):
        src = _validate_value_src()
        assert "fraction of the sample" not in src
        # n's 10000 is dash's own limit and keeps its sentence, for a value
        # above it only.
        assert "dash evaluates up to 10000 points." in src

    def test_range_kind_has_a_branch(self):
        # The first branch of the stage _dash_vv_lists, where it reads "if".
        assert 'if "`kind\'" == "range" {' in _validate_value_src()
