"""The command forms' layers (dash_render_cmd.py, WP-54 TR-54.5, TR-54.6):
a command's columns are Stata's own plotted values, and its layers are
drawn by twoway's mappers on those columns.

Stata's values: test/fixtures/cmd_plotted_truth.json, the sersets its
commands drew from (scripts/extract_cmd_truth.do).
"""
import os
import re
import sys

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
from common_helpers import json_once  # noqa: E402
import server_layer_defects_helpers as sld  # noqa: E402
from server_layer_defects_helpers import _DF, make_spec, standalone  # noqa: E402

_AUTO = pd.read_csv(os.path.join(_HERE, "fixtures", "data", "auto.csv"))
#: auto's mpg, rep78, headroom, trunk, weight, foreign (0/1), price, turn
#: and gear_ratio, in the data's order: the variables Stata's truth for
#: qqplot, spikeplot, grmeanby and dotplot was drawn from (fwv =
#: ceil(trunk/5), as the extract makes it).
_FACT = pd.read_csv(os.path.join(_HERE, "fixtures", "data",
                                 "auto_factors.csv"))
_FACT["fwv"] = np.ceil(_FACT["trunk"] / 5)
_P = dr._DASH_RP + "_"
_RID = dr._ROW_ID_COLUMN


def _columns(key, values, rows=None):
    n = len(values)
    return dr._dash_cmd_data(
        key, {"v": values, _RID: list(range(100, 100 + n))},
        {"var": "v", "rows": rows})


class TestQuantile:

    @pytest.mark.parametrize("case,values", [
        ("qu_plain", lambda: _AUTO["mpg"].to_numpy(float)),
        # price is not in the test data: Stata's own quantiles of it, in
        # order, are the values (the arithmetic is the same).
        ("qu_price", lambda: cf.plotted("qu_price")[0]["__000000"]),
    ])
    def test_the_columns_are_statas_plotted_values(self, case, values):
        points, line = cf.plotted(case)
        got = _columns("c_quantile", values())
        q, f = (points[k] for k in sorted(points))
        ref = line[sorted(line)[0]]
        assert np.array_equal(np.asarray(got[_P + "q"]), q)
        assert np.array_equal(np.asarray(got[_P + "f"]), f)
        assert np.array_equal(np.asarray(got[_P + "ref"]), ref)

    def test_a_subset_and_a_missing_value(self):
        """The rows asked for are counted, a missing value is not, and
        each point names the one row behind it."""
        v = [22.0, 17.0, float("nan"), 30.0, 21.0, 19.0]
        got = _columns("c_quantile", v, rows=[100, 102, 103, 105])
        assert got[_P + "q"] == [19.0, 22.0, 30.0]
        assert got[_P + "members"] == [[105], [100], [103]]
        assert np.allclose(got[_P + "f"], [1 / 6, 0.5, 5 / 6])
        # The line runs through the first and the last value.
        assert got[_P + "ref"][-1] == 30.0
        empty = _columns("c_quantile", v, rows=[])
        assert empty[_P + "q"] == [] and empty[_P + "ref"] == []

    def test_an_unknown_command_is_refused(self):
        with pytest.raises(Exception, match="no command form"):
            _columns("c_nosuch", [1.0, 2.0])


def _curve(serset):
    """A serset of two variables as (x, y): x is the one that only rises."""
    a, b = (serset[k] for k in sorted(serset)[:2])
    return (a, b) if np.all(np.diff(a) >= 0) and not np.all(
        np.diff(b) >= 0) else (b, a)


def _cmd(key, spec, frame=None):
    frame = dict(frame or {"mpg": _AUTO["mpg"].to_numpy(float)})
    n = len(next(iter(frame.values())))
    frame[_RID] = list(range(n))
    return dr._dash_cmd_data(key, frame, dict({"var": "mpg", "rows": None},
                                              **spec))



def _fact(*cols):
    frame = {c: _FACT[c].to_numpy(float) for c in cols}
    frame[_RID] = list(range(len(_FACT)))
    return frame


def _pairs(*cols):
    """The drawn points (x, y, ...), in an order of their own: Stata's
    serset rows a point has no value in are left out."""
    cols = [np.asarray([np.nan if v is None else v for v in c], float)
            for c in cols]
    ok = np.all([np.isfinite(c) for c in cols], axis=0)
    return sorted(zip(*[c[ok].tolist() for c in cols]))


class TestQuantileSpikeMeans:
    """qqplot, symplot, spikeplot and grmeanby (54-09): the page
    function's columns are the numbers Stata plotted
    (cmd_plotted_truth.json), float for float."""

    @pytest.mark.parametrize("case,yv,xv", [
        ("qq_plain", "mpg", "trunk"), ("qq_swapped", "trunk", "mpg"),
        # rep78 has five values fewer: mpg is read at its 69 positions
        ("qq_missing", "rep78", "mpg"),
    ])
    def test_qqplot(self, case, yv, xv):
        got = dr._dash_cmd_data("c_qqplot", _fact(yv, xv),
                                {"var": yv, "xvar": xv, "rows": None})
        points, line = cf.plotted(case)
        assert _pairs(got[_P + "x"], got[_P + "y"]) == \
            _pairs(points["__000001"], points["__000000"])
        # the line y = x runs over the points' x
        ends = line[sorted(line)[0]]
        assert got[_P + "ref"] == got[_P + "x"]
        assert (min(got[_P + "x"]), max(got[_P + "x"])) == \
            (ends.min(), ends.max())

    @pytest.mark.parametrize("case,source", [
        ("sy_plain", "qn_plain"), ("sy_price", "qn_price"),
        ("sy_ties", "qn_ties")])
    def test_symplot(self, case, source):
        values = [float(v) for v in TestProbabilityPlots._values(source)]
        got = _columns("c_symplot", values)
        points, line = cf.plotted(case)
        assert np.array_equal(got[_P + "y"], points["__000000"])
        assert np.array_equal(got[_P + "x"], points["__000001"])
        ends = line[sorted(line)[0]]
        assert (min(got[_P + "ref"]), max(got[_P + "ref"])) == tuple(ends)

    @pytest.mark.parametrize("case,spec,by", [
        ("sp_plain", {}, False), ("sp_fraction", {"kind": "fraction"}, False),
        ("sp_root", {"kind": "root"}, False),
        ("sp_round", {"round": "5"}, False),
        ("sp_round_root", {"round": "5", "kind": "root"}, False),
        ("sp_aw", {"wvar": "weight"}, False),
        ("sp_iw", {"wvar": "weight"}, False),
        ("sp_fw", {"wvar": "fwv"}, False),
        # by(foreign): each group's rows are counted alone
        ("sp_by", {}, True), ("sp_fraction_by", {"kind": "fraction"}, True),
    ])
    def test_spikeplot(self, case, spec, by):
        cols = ["mpg"] + ([spec["wvar"]] if "wvar" in spec else [])
        sersets = cf.plotted(case)
        for i, drawn in enumerate(sersets):
            rows = ([r for r in range(len(_FACT))
                     if _FACT["foreign"][r] == i] if by else None)
            got = dr._dash_cmd_data(
                "c_spikeplot", _fact(*cols),
                dict({"var": "mpg", "rows": rows}, **spec))
            h, v = (drawn[k] for k in sorted(drawn))
            assert _pairs(got[_P + "x"], got[_P + "y"]) == _pairs(v, h)
            assert sum(len(m) for m in got[_P + "members"]) == \
                (len(rows) if by else len(_FACT))

    @pytest.mark.parametrize("case,spec,labels", [
        ("g_plain", {"factors": "foreign rep78", "f1v": "0 1",
                     "f1l1": "Domestic", "f1l2": "Foreign"},
         ["1", "2", "3", "4", "5", "Domestic", "Foreign"]),
        ("g_three", {"factors": "foreign rep78 headroom"}, None),
        ("g_median", {"factors": "foreign rep78", "stat": "median"}, None),
        ("g_aw", {"factors": "foreign rep78", "wvar": "weight"}, None),
        ("g_fw", {"factors": "foreign rep78", "wvar": "fwv"}, None),
    ])
    def test_grmeanby(self, case, spec, labels):
        cols = ["mpg"] + spec["factors"].split() + (
            [spec["wvar"]] if "wvar" in spec else [])
        got = dr._dash_cmd_data("c_grmeanby", _fact(*cols), dict(
            {"var": "mpg", "rows": None, "part": "points"}, **spec))
        drawn = cf.plotted(case)[0]
        assert _pairs(got[_P + "x"], got[_P + "y"]) == \
            _pairs(drawn["__000001"], drawn["__000000"])
        if labels:
            assert got["mpg"] == labels
        # the line: one variable's means, a row of no value between two
        line = dr._dash_cmd_data("c_grmeanby", _fact(*cols), dict(
            {"var": "mpg", "rows": None, "part": "line"}, **spec))
        xs = line[_P + "x"]
        assert [x for x in xs if x is not None] == got[_P + "x"]
        assert xs.count(None) == len(spec["factors"].split()) - 1

    def test_grmeanby_of_a_text_variable(self):
        """A text variable's values are its labels, eight characters of
        each, in their order."""
        got = dr._dash_cmd_data(
            "c_grmeanby",
            {"v": [1.0, 3.0, 5.0, 7.0], _RID: [0, 1, 2, 3],
             "g": ["beta-long-name", "alpha", "beta-long-name", ""]},
            {"var": "v", "rows": None, "part": "points", "factors": "g"})
        assert got["v"] == ["alpha", "beta-lon"]
        assert got[_P + "y"] == [3.0, 3.0]
        assert got[_P + "members"] == [[1], [0, 2]]

    def test_the_layers(self, tmp_path):
        """Each command draws its layers from the function's columns."""
        cases = [
            (cf.pair_plots("c_qqplot", {"var": "mpg", "xvar": "weight",
                                        "also": "weight"}),
             ["Scatter", "Line"]),
            (cf.pair_plots("c_symplot", {"var": "mpg"}), ["Scatter", "Line"]),
            (cf.spike_plots(), ["Segment"]),
            # the points' labels are a layer of text over them
            (cf.grmeanby_plots(), ["Line", "Scatter", "Text"]),
        ]
        for plots, glyphs in cases:
            figs, _html, _said = standalone(tmp_path, make_spec(
                plots, graph_options={"legend": "off"}))
            (fig,) = figs
            rs = [r for r in fig.renderers
                  if _P + "x" in r.data_source.data]
            assert [type(r.glyph).__name__ for r in rs] == glyphs
            for r, plot in zip(rs, plots):
                cm = plot["options"]["cm"]
                want = dr._dash_cmd_data(
                    plot["type"],
                    {c: _DF[c] for c in _DF.columns}
                    | {_RID: range(len(_DF))},
                    dict(cm, rows=None))
                col = _P + cm["y"]
                got = [None if v is None or v != v else v
                       for v in r.data_source.data[col]]
                assert got == pytest.approx(want[col])


class TestProbabilityPlots:
    """qnorm, pnorm, qchi and pchi: the page function's columns are the
    numbers Stata plotted (cmd_plotted_truth.json), float for float."""

    #: case -> (key, the case whose serset holds the variable's values, df)
    CASES = [
        ("qn_plain", "c_qnorm", "qn_plain", ""),
        ("qn_price", "c_qnorm", "qn_price", ""),
        ("qn_ties", "c_qnorm", "qn_ties", ""),
        ("pn_plain", "c_pnorm", "qn_plain", ""),
        ("pn_price", "c_pnorm", "qn_price", ""),
        ("pn_ties", "c_pnorm", "qn_ties", ""),
        ("qc_plain", "c_qchi", "qn_plain", "1"),
        ("qc_df3", "c_qchi", "qn_plain", "3"),
        ("qc_price", "c_qchi", "qn_price", "1"),
        ("pc_plain", "c_pchi", "qn_plain", "1"),
        ("pc_df3", "c_pchi", "qn_plain", "3"),
        ("pc_ties", "c_pchi", "qn_ties", "1"),
    ]

    @staticmethod
    def _values(case):
        points = cf.plotted(case)[0]
        return points[[k for k in points if not k.startswith("__")][0]]

    @pytest.mark.parametrize("case,key,source,df", CASES)
    def test_the_columns_are_statas_plotted_values(self, case, key, source,
                                                   df):
        points, line = cf.plotted(case)
        values = [float(v) for v in self._values(source)]
        got = dr._dash_cmd_data(
            key, {"v": values, _RID: list(range(len(values)))},
            {"var": "v", "rows": None, "df": df})
        if key in ("c_qnorm", "c_qchi"):
            want_y, want_x = values, points["__000000"]
        else:
            want_y, want_x = points["__000000"], points["__000001"]
        assert np.array_equal(np.asarray(got[_P + "y"]), want_y)
        assert np.array_equal(np.asarray(got[_P + "x"]), want_x)
        # the line y = x over the points' x: Stata draws its two ends
        ends = line[sorted(line)[0]]
        assert got[_P + "ref"] == got[_P + "x"]
        assert (got[_P + "ref"][0], got[_P + "ref"][-1]) == tuple(ends)

    @pytest.mark.parametrize("key", ["c_qnorm", "c_pnorm", "c_qchi",
                                     "c_pchi"])
    def test_a_subset_and_a_missing_value(self, key):
        """The rows asked for are counted afresh (their own N, mean and
        sd), a missing value is not, each point names its one row."""
        v = [22.0, 17.0, float("nan"), 30.0, 21.0, 19.0]
        rows = [100, 102, 103, 105]
        got = _columns(key, v, rows=rows)
        alone = _columns(key, [22.0, 30.0, 19.0])
        assert got[_P + "members"] == [[105], [100], [103]]
        assert got[_P + "y"] == alone[_P + "y"]
        assert got[_P + "x"] == alone[_P + "x"]
        assert _columns(key, v, rows=[])[_P + "x"] == []

    def test_the_layers(self, tmp_path):
        """Each command draws its points and its line from the function's
        columns."""
        for kind in ("qnorm", "pnorm", "qchi", "pchi"):
            spec = make_spec(cf.prob_plots(kind, df="2"),
                             graph_options={"legend": "off"})
            figs, _html, _said = standalone(tmp_path, spec)
            want = dr._dash_cmd_data(
                "c_" + kind,
                {"mpg": _DF["mpg"].to_numpy(float), _RID: range(len(_DF))},
                {"var": "mpg", "rows": None, "df": "2"})
            (fig,) = figs
            rs = [r for r in fig.renderers
                  if _P + "x" in r.data_source.data]
            assert [type(r.glyph).__name__ for r in rs] == ["Scatter", "Line"]
            for r, col in zip(rs, ("y", "ref")):
                assert r.glyph.y == _P + col and r.glyph.x == _P + "x"
                assert list(r.data_source.data[_P + col]) == \
                    pytest.approx(want[_P + col])

class TestDotplot:
    """dotplot (54-10): the page function's columns are the numbers
    Stata plotted (cmd_plotted_truth.json), float for float, and its
    r(nx) (cmd_results_truth.json)."""

    _O = {"over": "foreign"}

    @pytest.mark.parametrize("case,spec", [
        ("d_over", _O), ("d_bounded", dict(_O, bounded="1")),
        ("d_center", dict(_O, centre="1")), ("d_exact", dict(_O, exact="1")),
        ("d_nx", dict(_O, nx="10")), ("d_ny", dict(_O, ny="10")),
        ("d_over5", {"over": "rep78"}), ("d_plain", {}),
        ("d_price", dict(_O, var="price")),
        ("d_price_ny", {"var": "price", "over": "rep78", "ny": "20",
                        "centre": "1"}),
        ("d_varlist", {"list": "mpg trunk"}),
        ("d_varlist3", {"list": "mpg trunk turn"}),
        ("d_mean", dict(_O, stat="mean")),
        ("d_median", dict(_O, stat="median")),
        # bar alone: the quartiles
        ("d_bar", dict(_O, bar="1")),
        ("d_mean_bar", dict(_O, stat="mean", bar="1")),
        ("d_median_bar", dict(_O, stat="median", bar="1")),
        ("d_varlist_mean_bar", {"list": "mpg trunk", "stat": "mean",
                                "bar": "1"}),
    ])
    def test_the_columns_are_statas_plotted_values(self, case, spec):
        spec = dict({"var": "mpg", "ny": "35", "rows": None}, **spec)
        cols = spec.get("list", spec["var"]).split() + \
            spec.get("over", "").split()
        got = dr._dash_cmd_data("c_dotplot", _fact(*cols), spec)
        drawn = cf.plotted(case)[0]
        # Stata's serset: the dots' y, the bars, the mean, x (and the
        # bars' text, which is no number)
        want = [drawn[k] for k in sorted(drawn)
                if np.isfinite(drawn[k]).any()]
        have = [got[_P + "y"]] + (
            [got[_P + "b1"], got[_P + "b2"]] if spec.get("bar") else []) + (
            [got[_P + "m"]] if spec.get("stat") else []) + [got[_P + "x"]]
        assert _pairs(*have) == _pairs(*want)
        truth = json_once(os.path.join(
            _HERE, "fixtures", "cmd_results_truth.json"))()
        assert got[_P + "nx"][0] == truth[case]["r_scalars"]["nx"]["value"]

    @pytest.mark.parametrize("case", [
        "count", "iqr", "kurt", "mad", "max", "mdev", "mean", "median",
        "min", "mode", "pc", "pctile", "rank", "sd", "skew", "std",
        "total", "max_bar", "sd_bar"])
    def test_average_takes_egen_s_functions(self, case):
        """average() names an egen function of one variable (an option
        Stata's help does not list): the row is that function's value in
        each column, float for float, and with bar the quartiles for any
        function but mean (dotplot_average_truth.json, BUGS.md
        10dec2026)."""
        truth = json_once(os.path.join(
            _HERE, "fixtures", "dotplot_average_truth.json"))()
        stat, _, bar = case.partition("_")
        spec = {"var": "mpg", "ny": "35", "rows": None, "over": "foreign",
                "stat": stat}
        if bar:
            spec["bar"] = "1"
        got = dr._dash_cmd_data("c_dotplot", _fact("mpg", "foreign"), spec)
        want = [[cf.hex_value(x) for x in col] for col in truth[case]]
        have = [got[_P + "y"]] + (
            [got[_P + "b1"], got[_P + "b2"]] if bar else []) + [
            got[_P + "m"], got[_P + "x"]]
        assert _pairs(*have) == _pairs(*want)

    def test_a_text_over_variable_and_a_subset(self):
        """A text variable's columns stand at the build's codes; the rows
        asked for are stacked afresh, a missing value is no dot, each dot
        names its one row."""
        frame = {"v": [3.0, 3.0, float("nan"), 3.0, 5.0, 3.0],
                 "g": ["b", "b", "a", "a", "a", None],
                 _RID: [10, 11, 12, 13, 14, 15]}
        spec = {"var": "v", "over": "g", "otext": "1", "o1": "a", "o2": "b",
                "ny": "35", "rows": None}
        got = dr._dash_cmd_data("c_dotplot", frame, spec)
        assert got[_P + "members"] == [[10], [11], [13], [14]]
        assert got[_P + "y"] == [3.0, 3.0, 3.0, 5.0]
        # two columns, the largest stack two: nx = int(2 (1 + 2^.3)) = 4
        assert got[_P + "x"] == [2.0, 2.25, 1.0, 1.0]
        one = dr._dash_cmd_data("c_dotplot", frame, dict(spec, rows=[10, 11]))
        # one column that is not centred counts
        assert one[_P + "x"] == [1.0, 2.0]
        assert dr._dash_cmd_data("c_dotplot", frame,
                                 dict(spec, rows=[]))[_P + "x"] == []

    def test_the_layers(self, tmp_path):
        """The dots, the bars' two rows of text and the mean's row are
        drawn from the function's columns."""
        plots = cf.dotplot_plots(over="foreign", stat="mean", bar="1")
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        (fig,) = figs
        rs = [r for r in fig.renderers if _P + "x" in r.data_source.data]
        assert [type(r.glyph).__name__ for r in rs] == [
            "Scatter", "Scatter", "Text", "Scatter", "Text", "Scatter"]
        want = dr._dash_cmd_data(
            "c_dotplot", {c: _DF[c] for c in ("mpg", "foreign")}
            | {_RID: range(len(_DF))},
            dict(plots[0]["options"]["cm"], rows=None))
        marks = [r for r in rs if type(r.glyph).__name__ == "Scatter"]
        for r, col in zip(marks, ("y", "b1", "b2", "m")):
            assert r.glyph.y == _P + col and r.glyph.x == _P + "x"
            assert list(r.data_source.data[_P + col]) == \
                pytest.approx(want[_P + col])
        texts = [r for r in rs if type(r.glyph).__name__ == "Text"]
        assert all(set(r.data_source.data["mpg"]) == {"-"} for r in texts)


class TestHistogramAndKdensity:
    """The layers twoway's own types do not draw, against the values
    Stata's histogram and kdensity commands plotted (the functions are
    evaluated in doubles, Stata's sersets hold floats)."""

    @pytest.mark.parametrize("case,serset,spec", [
        ("h_density_normal", 1, {"kind": "density", "width": "3.625"}),
        ("h_fraction_normal", 1, {"kind": "fraction", "width": "3.625"}),
        ("h_bin5_freq_normal", 1, {"kind": "frequency", "width": "5.8"}),
        ("h_discrete_freq_normal", 2, {"kind": "frequency", "width": "1",
                                       "lo": "11.5", "hi": "41.5"}),
    ])
    def test_the_histograms_normal_curve(self, case, serset, spec):
        x, y = _curve(cf.plotted(case)[serset])
        got = _cmd("c_histogram", dict(
            {"part": "normal", "lo": "12", "hi": "41"}, **spec))
        assert np.allclose(got[_P + "gx"], x, rtol=1e-6)
        assert np.allclose(got[_P + "normal"], y, rtol=1e-5)

    @pytest.mark.parametrize("case,kind", [
        ("h_fraction_addlabels", "fraction"),
        ("h_density_addlabels", "density")])
    def test_the_histograms_labels_are_the_bars_heights(self, case, kind):
        """A label for each bar of some rows, at its middle; the rows
        kept after a move are counted over the same bars, and a bar of
        none has no label."""
        bars = cf.plotted(case)[0]
        h, _lo, mid = (bars[k] for k in sorted(bars))
        spec = {"part": "labels", "kind": kind, "start": "12",
                "width": "3.625", "bin": "8", "discrete": "0"}
        got = _cmd("c_histogram", spec)
        keep = h > 0
        assert np.allclose(got[_P + "h"], h[keep], rtol=1e-6)
        assert np.allclose(got[_P + "bx"], mid[keep], rtol=1e-6)
        assert got["mpg"] == got[_P + "h"]
        mpg = _AUTO["mpg"].to_numpy(float)
        few = _cmd("c_histogram", dict(
            spec, kind="frequency", rows=[int(i) for i in np.flatnonzero(
                mpg < 19.25)]))
        assert few[_P + "bx"] == [13.8125, 17.4375]
        assert few[_P + "h"] == [float((mpg < 15.625).sum()), float(
            ((mpg >= 15.625) & (mpg < 19.25)).sum())]

    def test_a_frequency_weight_counts_each_row_its_times(self):
        v = np.array([1.0, 2.0, 4.0])
        w = np.array([2.0, 1.0, 1.0])
        spec = {"var": "v", "part": "normal", "kind": "density",
                "width": "1", "lo": "1", "hi": "4"}
        got = _cmd("c_histogram", dict(spec, wvar="w"),
                   {"v": v, "w": w})
        same = _cmd("c_histogram", spec, {"v": np.array([1.0, 1, 2, 4])})
        assert got[_P + "normal"] == same[_P + "normal"]

    def test_kdensitys_normal_and_students_curves(self):
        _kd, normal, student = cf.plotted("k_normal_student")
        nx, ny = _curve(normal)
        _sx, sy = _curve(student)
        got = _cmd("c_kdensity", {"part": "curves", "df": "5", "wtype": "",
                                  "lo": repr(float(nx[0])),
                                  "hi": repr(float(nx[-1]))})
        assert np.allclose(got[_P + "gx"], nx, rtol=1e-6)
        assert np.allclose(got[_P + "normal"], ny, rtol=1e-5)
        assert np.allclose(got[_P + "student"], sy, rtol=1e-5)

    def test_kdensity_at_a_variables_values(self):
        """at(): the density at each value of the variable, in order, by
        the command's kernel and the bandwidth its rule gives."""
        x, d = _curve(cf.plotted("k_at")[0])
        got = _cmd("c_kdensity", {"part": "at", "at": "mpg",
                                  "kernel": "epanechnikov", "wtype": ""})
        assert np.allclose(got[_P + "x"], x)
        assert np.allclose(got[_P + "d"], d, rtol=1e-5)


def _lpoly(spec):
    return _cmd("c_lpoly", dict({"xvar": "weight", "degree": "0",
                                 "kernel": "epanechnikov", "n": "50",
                                 "level": "95", "wtype": ""}, **spec),
                {"mpg": _AUTO["mpg"].to_numpy(float),
                 "weight": _AUTO["weight"].to_numpy(float)})


def _floats(values):
    return np.array([np.nan if v is None else v for v in values], float)


class TestLpoly:
    """The lpoly command's smooth and band (dash_c_lpoly), against the
    values Stata's lpoly plotted: the smooth on its grid or at a
    variable's values, missing where Stata's is, and the band at the
    level, the pilot bandwidth and the variance asked for."""

    @pytest.mark.parametrize("case,spec", [
        ("lp_noscatter", {}),
        ("lp_n20", {"n": "20"}),
        ("lp_degree1", {"degree": "1"}),
        ("lp_degree3", {"degree": "3"}),
        ("lp_kernel_gaussian", {"kernel": "gaussian"}),
        ("lp_kernel_triangle", {"kernel": "triangle"}),
        ("lp_bw", {"bw": "300"}),
        ("lp_aw", {"wtype": "aw", "wvar": "weight"}),
        ("lp_gen_at", {"at": "weight"}),
    ])
    def test_the_smooth(self, case, spec):
        gx, sm = _curve(cf.plotted(case)[-1])
        got = _lpoly(dict(spec, part="at"))
        assert np.allclose(got[_P + "gx"], gx, rtol=1e-6)
        assert np.allclose(_floats(got[_P + "s"]), sm, rtol=1e-5,
                           equal_nan=True)

    @pytest.mark.parametrize("case,spec", [
        ("lp_ci", {}),
        ("lp_level", {"level": "90"}),
        ("lp_pwidth", {"pw": "400"}),
        ("lp_var", {"varv": "4"}),
    ])
    def test_the_band(self, case, spec):
        band = cf.plotted(case)[0]
        cols = sorted(band.values(), key=lambda c: np.nanmean(c))
        lo, hi, gx = cols[0], cols[1], cols[2]
        got = _lpoly(dict(spec, part="ci"))
        # Where one row alone is in reach the standard error is zero:
        # Stata holds rounding there (a band 4e-5 wide, or none), so the
        # bounds are compared where Stata drew them, to 1e-4.  The
        # function's rows are an area's: a run of rows ends on a row of
        # no height, and a missing row parts two runs.
        mine = {c: _floats(got[_P + c]) for c in ("gx", "lo", "hi")}
        drawn = np.isfinite(lo)
        assert drawn.sum() >= 44
        for i in np.flatnonzero(drawn):
            at = np.flatnonzero(np.isclose(mine["gx"], gx[i], rtol=1e-9))
            k = at[np.argmax(mine["hi"][at] - mine["lo"][at])]
            assert mine["lo"][k] == pytest.approx(lo[i], rel=1e-5, abs=1e-4)
            assert mine["hi"][k] == pytest.approx(hi[i], rel=1e-5, abs=1e-4)
        gaps = np.flatnonzero(np.isnan(mine["lo"]))
        assert np.isfinite(mine["gx"]).all()
        assert (len(gaps) > 0) == bool(np.isnan(lo[1:-1]).any())
        for k in gaps:
            assert mine["lo"][k - 1] == mine["hi"][k - 1]
            assert mine["lo"][k + 1] == mine["hi"][k + 1]


class TestTheLayers:

    def test_a_histogram_commands_layers(self, tmp_path):
        """dash histogram mpg, frequency normal kdensity addlabels:
        twoway's own bars and kdensity curve keep their types -- the
        curve's recount scaling its area by the rows kept -- and the
        command adds its normal curve and one label a bar, which are not
        rows to list or select."""
        figs, _html, said = standalone(tmp_path, make_spec(
            cf.histogram_plots(), graph_options={"table": "on"}))
        fig = figs[0]
        cfgs = [r._dash_agg_config for r in fig.renderers
                if getattr(r, "_dash_agg_config", None)]
        kinds = [(c["type"], c.get("key")) for c in cfgs]
        assert ("histogram", None) in kinds and ("kdensity", None) in kinds
        assert kinds.count(("cmd", "c_histogram")) == 2
        kd = next(c for c in cfgs if c["type"] == "kdensity")
        assert kd["area_n"] == 3.625
        parts = {c["spec"]["part"]: c for c in cfgs if c["type"] == "cmd"}
        assert set(parts) == {"normal", "labels"}
        lab = next(r for r in fig.renderers
                   if getattr(r, "_dash_agg_config", None) is parts["labels"])
        mpg = _DF["mpg"].dropna().to_numpy(float)
        want = _cmd("c_histogram", parts["labels"]["spec"], {"mpg": mpg})
        assert list(lab.data_source.data[_P + "h"]) == want[_P + "h"]
        assert not getattr(lab, "_dash_shape_table", None)
        [txt] = [r.glyph for r in fig.renderers
                 if type(r.glyph).__name__ == "Text"
                 and r.data_source is lab.data_source]
        assert txt.y_offset < 0 and txt.text_baseline == "bottom"
        assert not [s for s in said if "no glyph mapper" in s], said


    def test_an_lpoly_commands_layers(self, tmp_path):
        """dash lpoly mpg weight [aw=price], ci: the band is an area
        between the command's two bounds, the smooth a line on its
        grid, both counted with the weight the member names (a variable
        no plot is written on), round twoway's own points."""
        figs, _html, said = standalone(tmp_path, make_spec(cf.lpoly_plots()))
        fig = figs[0]
        mine = [r for r in fig.renderers
                if (getattr(r, "_dash_agg_config", None) or {}).get(
                    "key") == "c_lpoly"]
        keep = _DF[["mpg", "weight", "price"]].dropna()
        frame = {c: keep[c].to_numpy(float) for c in keep}
        drawn = set()
        for r in mine:
            part = r._dash_agg_config["spec"]["part"]
            want = _cmd("c_lpoly", r._dash_agg_config["spec"], frame)
            kind = type(r.glyph).__name__
            cols = [c for c in ("gx", "lo", "hi", "s")
                    if _P + c in r.data_source.data
                    and (part, c) != ("at", "lo") and (part, c) != ("at", "hi")]
            assert np.isfinite(_floats(want[_P + cols[-1]])).all()
            for c in cols:
                assert np.allclose(_floats(r.data_source.data[_P + c]),
                                   _floats(want[_P + c]))
            drawn.add((part, kind))
        assert ("ci", "VArea") in drawn and ("at", "Line") in drawn
        assert not [s for s in said if "no glyph mapper" in s], said

    def test_points_and_line_on_the_commands_columns(self, tmp_path):
        """dash quantile mpg: a scatter of Q on F and a line of the
        reference on F, on a source of the command's own that both
        layers' recount configs name; the points answer with the
        command's names and list its columns; the graph has no legend."""
        spec = make_spec(cf.quantile_plots(options={"msymbol": "D"}),
                         graph_options={"legend": "off", "table": "on"})
        figs, _html, said = standalone(tmp_path, spec)
        fig = figs[0]
        layers = [r for r in fig.renderers
                  if getattr(r, "_dash_agg_config", None)]
        kinds = [type(r.glyph).__name__ for r in layers]
        assert kinds == ["Scatter", "Line"], kinds
        pts, line = layers
        n = int(_DF["mpg"].notna().sum())
        assert len(pts.data_source.data[_P + "q"]) == n
        assert (pts.glyph.x, pts.glyph.y) == (_P + "f", _P + "q")
        assert (line.glyph.x, line.glyph.y) == (_P + "f", _P + "ref")
        assert "diamond" in str(pts.glyph.marker)
        want = dr._dash_cmd_data(
            "c_quantile", {"mpg": _DF["mpg"], _RID: range(len(_DF))},
            {"var": "mpg", "rows": None})
        for r in layers:
            assert list(r.data_source.data[_P + "ref"]) == want[_P + "ref"]
            cfg = r._dash_agg_config
            assert (cfg["type"], cfg["key"]) == ("cmd", "c_quantile")
            assert cfg["cols"] == ["mpg", _RID]
            assert r._dash_agg_source is r.data_source
        assert pts._dash_shape_hover == [
            ("Quantiles of mpg", "@{%sq}" % _P),
            ("Fraction of the data", "@{%sf}" % _P)]
        assert line._dash_shape_hover[0] == ("Reference", "@{%sref}" % _P)
        assert pts._dash_shape_table["titles"] == [
            "Quantiles of mpg", "Fraction of the data"]
        assert pts._dash_shape_table["rows"] == list(range(n))
        assert not [s for s in said if "no glyph mapper" in s], said
        assert not any(lg.visible for lg in fig.legend)

    def test_a_plot_of_its_own_rows_counts_them_alone(self, tmp_path):
        """A command typed with if: each layer's plot carries the
        qualifier, and the columns are counted over its rows."""
        plots = cf.quantile_plots()
        for p in plots:
            p["if_expr"] = "foreign == 1"
        figs, _html, _said = standalone(tmp_path, make_spec(plots))
        pts = [r for r in figs[0].renderers
               if getattr(r, "_dash_agg_config", None)][0]
        kept = sorted(_DF.loc[_DF["foreign"] == 1, "mpg"])
        assert list(pts.data_source.data[_P + "q"]) == kept
        assert len(pts._dash_agg_rows) == len(kept)

    def test_the_axes_follow_the_commands_columns_alone(self, tmp_path,
                                                        monkeypatch):
        """kdensity, at(u) with u missing on some rows: the plot is
        written on mpg and u, which it does not draw, so neither scales
        an axis (the y axis ran to mpg's values: BUGS.md, 10dec2026)."""
        df = _DF.copy()
        df["u"] = [9.0, 12, 15, 18, 21, 24, 27, 30, np.nan, np.nan]
        monkeypatch.setattr(sld, "_DF", df)
        cm = {"layer": 1, "base": "line", "var": "mpg", "part": "at",
              "at": "u", "kernel": "epanechnikov", "wtype": "",
              "also": "u ", "y": "d", "x": "x", "yname": "K", "xname": "M"}
        figs, _html, _said = standalone(tmp_path, make_spec([
            {"type": "c_kdensity", "yvar": "mpg", "xvar": "u",
             "options": {"cm": cm}}]))
        top = max(figs[0].renderers[0].data_source.data[_P + "d"])
        assert figs[0].y_range.end < 2 * top



class TestStoredPoints:
    """A command whose points Stata computed from a fitted model (WP-55
    sections 55-02, 55-03): each layer draws the stored points with
    twoway's mapper for its type, never recounts them, and is marked for
    the page's cue."""

    @pytest.mark.parametrize("case,key,kinds", [
        ("rvf", "c_rvfplot", ["Scatter"]),
        ("rvp", "c_rvpplot", ["Scatter"]),
        ("lvr", "c_lvr2plot", ["Scatter"]),
        ("avp", "c_avplot", ["Scatter", "Line"]),
        ("cpr_lowess", "c_cprplot", ["Scatter", "Line", "Line"]),
        ("acpr_mspline", "c_acprplot", ["Scatter", "Line", "Line"]),
        ("npgraph", "c_npgraph", ["Scatter", "Line"]),
        ("fracplot", "c_fracplot", ["VArea", "Scatter", "Line"]),
        ("fpplot", "c_fp_plot", ["VArea", "Line"]),
        ("rocplot_confband", "c_rocplot",
         ["VArea", "Scatter", "Line", "Line"]),
    ])
    def test_the_layers_are_statas_points_and_are_marked(
            self, case, key, kinds, tmp_path):
        layers = cf.model_points(case)
        spec = make_spec(
            cf.points_plots(key, layers, names=("Residuals", "Fitted")),
            build_options={"filter": "foreign"},
            graph_options={"legend": "off", "table": "on"})
        figs, html, said = standalone(tmp_path, spec)
        rends = [r for r in figs[0].renderers
                 if getattr(r, "_dash_points_frozen", False)]
        # A band is its area and its two edges.
        assert [type(r.glyph).__name__ for r in rends] == [
            k for kind in kinds
            for k in ((kind, "Line", "Line") if kind == "VArea" else (kind,))]
        rends = [r for i, r in enumerate(rends) if not any(
            type(q.glyph).__name__ == "VArea" for q in rends[max(i - 2, 0):i])]
        for r, (_base, want) in zip(rends, layers):
            for col, axis in ((r.glyph.x, "x"),
                              (getattr(r.glyph, "y", None), "y"),
                              (getattr(r.glyph, "y1", None), "y"),
                              (getattr(r.glyph, "y2", None), "y2")):
                if col is None:
                    continue
                got = _floats(r.data_source.data[col])
                full = np.asarray(want[axis])
                if len(got) != len(full):
                    # A band draws the rows that hold all its values.
                    full = full[np.all(np.isfinite(np.asarray(
                        [want[k] for k in sorted(want)])), axis=0)]
                assert np.array_equal(got, full, equal_nan=True)
            assert getattr(r, "_dash_agg_config", None) is None
            assert [t for t, _f in r._dash_shape_hover] == [
                "Residuals"] + ["Upper"] * ("y2" in want) + ["Fitted"]
            assert r._dash_frozen["kind"] == "model"
        for r in rends:
            if type(r.glyph).__name__ == "Scatter":
                assert r._dash_shape_table["titles"] == ["Residuals",
                                                         "Fitted"]
                assert len(r._dash_shape_table["rows"]) == len(
                    r.data_source.data[r.glyph.x])
        assert "it does not change when the page is filtered" in html
        assert "it does not change" in dr._DASH_MODEL_STATUS_HTML
        assert not [s for s in said if "no glyph mapper" in s], said

    def test_points_on_a_date_axis_stand_at_their_dates(self, tmp_path,
                                                        monkeypatch):
        """BUGS.md 11dec2026 (xtline): a plot whose own x axis is a date
        is written on a date variable of the data, and its stored x
        values are placed as dates; a graph Stata computed from the
        data, not from a fitted model, says so when it is filtered."""
        df = _DF.copy()
        df["day"] = 15341.0 + np.arange(len(df))
        monkeypatch.setattr(sld, "_DF", df)
        days = [15341.0, 15400.0, 15706.0]
        plots = [{"type": "c_xtline", "yvar": "mpg", "xvar": "day",
                  "options": {"cm": {
                      "layer": 1, "base": "line", "yname": "Calories",
                      "xname": "Date",
                      "points": {"x": days, "y": [1.0, 2.0, 3.0]}}}}]
        figs, html, said = standalone(tmp_path, make_spec(
            plots, build_options={"filter": "foreign",
                                  "formats": {"day": "%td"}}))
        line = [r for r in figs[0].renderers
                if getattr(r, "_dash_points_frozen", False)][0]
        assert type(figs[0].xaxis[0]).__name__ == "DatetimeAxis"
        assert np.array_equal(
            _floats(line.data_source.data[line.glyph.x]),
            np.asarray(days) * 86400000.0 - 315619200000.0)
        assert np.array_equal(_floats(line.data_source.data[line.glyph.y]),
                              [1.0, 2.0, 3.0])
        assert "computed by Stata when the page was built" in html
        assert "was drawn from a fitted model" not in html
        assert not [s for s in said if "no glyph mapper" in s], said

    @pytest.mark.parametrize("key", [
        "c_power", "c_ciwidth", "c_gsdesign", "c_gsbounds",
        # WP-57b (Q-57b.1, 13dec2026): every one is drawn from a fitted
        # model's results, kept and marked.
        "c_tebalance_density", "c_tebalance_box", "c_teffects_overlap",
        "c_teoverlap", "c_lateoverlap", "c_latebal_density",
        "c_estat_trendplots", "c_estat_grangerplot", "c_estat_atetplot",
        "c_estat_aggregation", "c_estat_effectsplot", "c_categraph",
        "c_irtgraph", "c_bayesgraph", "c_bmagraph",
        # WP-58: a map is computed from the data and the shape file.
        "c_grmap", "c_meta_forestplot"])
    def test_a_graph_stata_computed_is_kept_and_marked(self, key, tmp_path):
        """Under a filter a graph of Stata's own command the page does
        not count again is kept as drawn with the status line and the
        mark every kept graph has (D123).  The power, precision and
        group-sequential graphs (D134, Q-57.3, 12dec2026) have no fitted
        model behind them, so their line is the one of a graph Stata
        computed when the page was built; the treatment-effect,
        item-response, Bayesian and model-averaging graphs (WP-57b) say
        they were drawn from a fitted model."""
        plots = [{"type": key, "yvar": "mpg", "xvar": "weight",
                  "options": {"cm": {
                      "layer": 1, "base": "connected", "yname": "Power",
                      "xname": "N",
                      "points": {"x": [20.0, 30.0, 40.0],
                                 "y": [0.5, 0.7, 0.8]}}}}]
        figs, html, said = standalone(tmp_path, make_spec(
            plots, build_options={"filter": "foreign"}))
        rends = [r for r in figs[0].renderers
                 if getattr(r, "_dash_points_frozen", False)]
        assert rends and all(r._dash_frozen["kind"] == "model"
                             for r in rends)
        data = key in dr._DASH_CMD_DATA_KEYS
        assert data == (key in ("c_power", "c_ciwidth", "c_gsdesign",
                                "c_gsbounds", "c_grmap",
                                "c_meta_forestplot"))
        assert ("computed by Stata when the page was built" in html) == data
        assert ("was drawn from a fitted model" in html) == (not data)
        assert not [s for s in said if "no glyph mapper" in s], said

    def test_a_picture_is_silent_but_for_its_rows_band(self, tmp_path):
        """A picture read from Stata's own (meta forestplot, WP-58): a
        layer marked quiet -- a shape, a text -- answers for nothing
        under the pointer, and the layer that holds each row's values
        (hover: names and a column of texts each) answers with them."""
        from bokeh.models import HoverTool

        def lay(k, base, pts, **more):
            return {"type": "c_meta_forestplot", "yvar": "mpg",
                    "xvar": "weight", "options": {"cm": dict(
                        {"layer": k, "base": base, "yname": "y",
                         "xname": "x", "points": pts}, **more)}}
        plots = [
            lay(1, "area", {"x": [0, 10, 10, 0, 0], "y": [0, 0, 5, 5, 0]},
                quiet=1),
            lay(2, "scatter", {"x": [1.0], "y": [1.0], "labels": ["A"],
                               "labvpos": [3]}, quiet=1),
            lay(3, "pcspike", {"x": [0.0, 0.0], "y": [1.0, 2.0],
                               "y2": [1.0, 2.0], "x2": [10.0, 10.0]},
                hover={"names": ["Study", "Values"],
                       "cols": [["A", "B"], ["0.20 [0.00, 0.40]", "0.50"]]})]
        figs, _html, said = standalone(tmp_path, make_spec(plots))
        [tool] = figs[0].select(HoverTool)
        assert [t for t, _f in tool.tooltips] == ["Study", "Values"]
        [band] = tool.renderers
        cols = [f[2:-1] for _t, f in tool.tooltips]
        assert list(band.data_source.data[cols[0]]) == ["A", "B"]
        assert list(band.data_source.data[cols[1]]) == [
            "0.20 [0.00, 0.40]", "0.50"]
        assert not [s for s in said if "no glyph mapper" in s], said

    @pytest.mark.parametrize("key,base", [
        ("c_cluster_dendrogram", "pcspike"), ("c_biplot", "pcarrow")])
    def test_a_paired_coordinate_layer_draws_both_ends(self, key, base,
                                                       tmp_path):
        """A plot of paired coordinates Stata drew (the dendrogram's
        pcspike, biplot's pcarrow: WP-57 57-02, A-82) is stored with its
        second x and drawn from (y, x) to (y2, x2), kept and marked as
        every stored layer is."""
        pts = {"y": [0.0, 2.0, 2.0], "x": [1.0, 1.0, 3.0],
               "y2": [2.0, 2.0, 0.0], "x2": [1.0, 3.0, 3.0]}
        figs, _html, said = standalone(tmp_path, make_spec(
            cf.points_plots(key, [(base, pts)], names=("Height", "Leaf")),
            build_options={"filter": "foreign"}))
        seg = [r for r in figs[0].renderers
               if getattr(r, "_dash_points_frozen", False)
               and type(r.glyph).__name__ == "Segment"]
        assert len(seg) == 1
        g, data = seg[0].glyph, seg[0].data_source.data
        for col, k in ((g.x0, "x"), (g.y0, "y"), (g.x1, "x2"), (g.y1, "y2")):
            assert np.array_equal(_floats(data[col]), pts[k])
        assert seg[0]._dash_frozen["kind"] == "model"
        assert not [s for s in said if "no glyph mapper" in s
                    or "cannot be read" in s], said

    def test_a_layer_s_marker_labels_are_statas(self, tmp_path):
        """The labels Stata's graph holds for a plot's points (a scatteri's
        texts: estat aroots, dlabel; varstable, modlabel) are drawn at the
        points, at the clock position the graph gives them (BUGS.md "The
        labels of dlabel and modlabel are not drawn", 11dec2026)."""
        # (sts graph, atrisk: an unseen connected plot's labels.)
        for key, base in (("c_estat_aroots", "scatter"),
                          ("c_sts_graph", "connected")):
            plots = cf.points_plots(key, [
                (base, {"x": [-0.227, 0.622], "y": [0.0, 0.0]})])
            cm = plots[0]["options"]["cm"]
            cm["points"]["labels"] = ["0.773", "0.378"]
            cm["labpos"] = 6
            if base == "connected":
                # Stata's own option names a variable of its working data.
                plots[0]["options"].update(mlabel="__000006", msymbol="none")
            figs, _html, _said = standalone(tmp_path, make_spec(
                plots, graph_options={"legend": "off"}))
            texts = [r for r in figs[0].renderers
                     if type(r.glyph).__name__ == "Text"]
            assert len(texts) == 1, base
            col = texts[0].glyph.text
            col = col if isinstance(col, str) else col.field
            assert list(texts[0].data_source.data[col]) == ["0.773", "0.378"]
            assert texts[0].glyph.text_baseline == "top"

    def test_a_layer_s_markers_are_sized_by_statas_weights(self, tmp_path):
        """A scatter Stata drew with weights (meta labbeplot, estat
        bubbleplot: ``scatter y x [aw=w], msize("scheme labbe")``; WP-57
        57-05, TR-57.5.2) is stored with them and its markers are sized
        as ``dash scatter y x [aw=w]`` sizes them: by the square root of
        each weight's share of the largest."""
        w = [1.0, 4.0, 16.0]
        sizes = {}
        for name, weights in (("with", w), ("without", None)):
            plots = cf.points_plots("c_meta_labbeplot", [
                ("scatter", {"x": [1.0, 2.0, 3.0], "y": [1.0, 2.0, 3.0]})])
            if weights is not None:
                plots[0]["options"]["cm"]["points"]["w"] = weights
            plots[0]["options"].update(msymbol="Oh",
                                       msize='"scheme labbe"')
            figs, _html, said = standalone(tmp_path, make_spec(plots))
            # (Stata's scheme size: msize(vsmall)'s, measured.)
            assert not [t for t in said if "symbolsize" in t], said
            sc = [r for r in figs[0].renderers
                  if getattr(r, "_dash_points_frozen", False)
                  and type(r.glyph).__name__ == "Scatter"]
            assert len(sc) == 1, name
            size = sc[0].glyph.size
            sizes[name] = size if isinstance(size, (int, float)) else list(
                _floats(sc[0].data_source.data[size.field]))
            assert not [t for t in said if "cannot be read" in t], said
        assert isinstance(sizes["without"], (int, float))
        small = dr.SchemeParser("stcolor")._markersize_px("vsmall")
        assert sizes["without"] == pytest.approx(small, rel=0.35)
        assert dr._dash_cmd_scheme_size(None, "scheme bubble") == "vsmall"
        assert dr._dash_cmd_scheme_size(None, "scheme p") == "scheme p"
        assert dr._dash_cmd_scheme_size(None, "large") == "large"
        got = sizes["with"]
        assert got[2] > got[1] > got[0] > 0
        assert got[1] / got[2] == pytest.approx(0.5, rel=0.01)
        assert got[0] / got[2] == pytest.approx(0.25, rel=0.01)
        # A weight series of another length is not Stata's: left out.
        plots = cf.points_plots("c_meta_labbeplot", [
            ("scatter", {"x": [1.0, 2.0], "y": [1.0, 2.0], "w": [1.0]})])
        figs, _html, _said = standalone(tmp_path, make_spec(plots))
        sc = [r for r in figs[0].renderers
              if type(r.glyph).__name__ == "Scatter"]
        assert isinstance(sc[0].glyph.size, (int, float))

    @pytest.mark.parametrize("base", ["scatter", "pcarrow"])
    def test_a_layer_s_labels_stand_at_statas_clock_places(self, base,
                                                           tmp_path):
        """biplot (WP-57 57-03; BUGS.md 12dec2026): Stata gives each
        label a clock position of its own (mlabvposition() on a variable
        of its working data), stored with the points, and writes an
        arrow's label at its head (headlabel)."""
        pts = {"x": [0.0, 0.0], "y": [0.0, 0.0]}
        if base == "pcarrow":
            pts.update(y2=[5.0, -4.0], x2=[-9.0, 3.0])
        plots = cf.points_plots("c_biplot", [(base, pts)])
        plots[0]["options"]["cm"]["points"].update(
            labels=["price", "weight"], labvpos=[9, 6])
        # (Stata's own options name variables of its working data.)
        plots[0]["options"].update(mlabel="mpg", mlabvposition="mpg",
                                   headlabel="headlabel")
        figs, _html, said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        assert not [s for s in said if "mlabvposition" in s], said
        text = next(r for r in figs[0].renderers
                    if type(r.glyph).__name__ == "Text")
        data = text.data_source.data
        col = text.glyph.text if isinstance(text.glyph.text, str) \
            else text.glyph.text.field
        assert list(data[col]) == ["price", "weight"]
        # Nine o'clock is left of the point, six below it.
        xo, yo = (data[getattr(text.glyph, a).field]
                  for a in ("x_offset", "y_offset"))
        assert xo[0] < 0 and xo[1] == 0 and yo[1] > 0 and yo[0] == 0
        if base == "pcarrow":
            xf = text.glyph.x if isinstance(text.glyph.x, str) \
                else text.glyph.x.field
            assert list(_floats(data[xf])) == [-9.0, 3.0]

    def test_a_stored_arrow_plot_is_keyed_with_an_arrow(self, tmp_path):
        """BUGS.md "An arrow plot's legend key is a plain line" (12dec2026,
        pair biplot-negcol): a stored pcarrow layer is keyed as twoway
        keys pcarrow, a line with its head, painted by the key's script;
        the key was the layer's plain segment, for the legend asked the
        command's name and not the layer's type."""
        seg = {"x": [0.0, 0.0], "y": [0.0, 0.0],
               "y2": [5.0, -4.0], "x2": [-9.0, 3.0]}
        plots = cf.points_plots("c_biplot", [("pcarrow", seg),
                                             ("pcarrow", dict(seg))])
        figs, _html, _said = standalone(tmp_path, make_spec(plots))
        legend = figs[0].legend[0] if figs[0].legend else next(
            m for m in figs[0].references()
            if type(m).__name__ == "Legend")
        assert len(legend.items) == 2
        for it in legend.items:
            assert any("dash_key_proxy" in (r.tags or [])
                       and type(r.glyph).__name__ == "Scatter"
                       for r in it.renderers), it.renderers

    def test_a_stored_matrix_is_drawn_as_dash_matrix_draws(self, tmp_path):
        """loadingplot and scoreplot of three components (WP-57
        TR-57.2.6; BUGS.md 12dec2026): Stata draws a graph matrix, whose
        stored series are drawn as dash matrix draws variables, each
        under its label, the labels Stata holds at the points."""
        plots = cf.points_plots("c_loadingplot", [
            ("scatter", {"x": [0.3, -0.4, 0.5], "y": [0.9, 0.0, -0.1]})])
        cm = plots[0]["options"]["cm"]
        cm["points"]["labels"] = ["price", "mpg", "weight"]
        cm["mx"] = {"cols": [[0.3, -0.4, 0.5], [0.9, 0.0, -0.1],
                             [0.1, 0.8, 0.2]],
                    "names": ["Component 1", "Component 2", "Component 3"]}
        cm["gm"] = {"half": 0}
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, graph_options={"title": "Component loadings"}))
        gm = figs[0]._dash_gm
        assert len(gm["vars"]) == 3 and not gm["half"]
        texts = [list(r.data_source.data[
            r.glyph.text if isinstance(r.glyph.text, str)
            else r.glyph.text.field]) for r in figs[0].renderers
            if type(r.glyph).__name__ == "Text"]
        shown = {str(t) for col in texts for t in col}
        assert {"price", "mpg", "weight"} <= shown
        # Six cells of markers, and the diagonal's three labels.
        assert sum(type(r.glyph).__name__ == "Scatter"
                   for r in figs[0].renderers) == 6
        assert "Component" in _html

    def test_sts_graph_s_band_colour_and_scale_are_statas(self, tmp_path):
        """sts graph (section 56-04): a band in Stata's ``scheme p2*.15``
        is the scheme's second colour at that intensity, and the x scale
        covers every stored row, one with no estimate included (hazard:
        the times before the first estimate)."""
        plots = cf.points_plots("c_sts_graph", [
            ("rarea", {"x": [0.0, 10.0, 20.0], "y": [0.9, 0.7, 0.5],
                       "y2": [1.0, 0.9, 0.8]}),
            ("line", {"x": [0.0, 10.0, 20.0, 40.0],
                      "y": [1.0, 0.8, 0.6, float("nan")]})])
        plots[0]["options"]["color"] = '"scheme p2*.15"'
        figs, _html, said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        area = next(r for r in figs[0].renderers
                    if type(r.glyph).__name__ == "VArea")
        # ... as the same colour typed by its number draws.
        plots[0]["options"]["color"] = dr.SchemeParser.fallback(
            ).default_color(1, "spike") + "*.15"
        typed, _h, _s = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        want = next(r for r in typed[0].renderers
                    if type(r.glyph).__name__ == "VArea").glyph.fill_color
        assert area.glyph.fill_color == want != "#000000"
        assert not [x for x in said if "named style" in x], said
        hull = next(r._dash_rows_hull for r in figs[0].renderers
                    if getattr(r, "_dash_rows_hull", None))
        assert max(hull["source"].data[hull["x"][0]]) == 40.0

    #: The options Stata's sts graph, by() risktable gives its extra x
    #: axes (two rows of the three, the header on axis 10), as stored.
    RISK = [
        'xlabel(0 "20" 10 "8" 20 "2" , axis(11))',
        'xlabel(0 "14" 10 "10" 20 "4" , axis(12))',
        'xtitle("", axis(11))',
        'xscale(style(scheme sts_risktable) axis(11))',
        'xlabel(0 "20" 10 "(11)" 20 "2" , labcolor(red) axis(11) )',
        'xlabel(-2 `"Number at risk"\', custom norescale '
        'labjustification(right) labstyle(sts_risktitle) axis(10))',
        'xlabel(-2 `"drug = Placebo"\', add custom norescale '
        'labjustification(right) labstyle(sts_risktitle) '
        'labcolor(blue) labsize(small) axis(11))',
        'xlabel(15 `"Other"\', add custom norescale '
        'labjustification(right) labstyle(sts_risktitle) axis(12))',
    ]

    def _left(self):
        """RISK with every title left-justified."""
        return [t.replace("labjustification(right)",
                          "labjustification(left)") for t in self.RISK]

    def test_the_risk_tables_rows_are_statas_axes(self):
        """sts graph, risktable (section 56-05): a row is the numbers
        Stata labels an extra x axis with, the later rule standing, its
        colour and size, and its title with the place of its right end."""
        rows = dr._dash_cmd_risk_rows(self.RISK)
        assert [r["axis"] for r in rows] == [10, 11, 12]
        assert rows[0]["title"] == "Number at risk" and not rows[0]["labels"]
        assert rows[1]["labels"] == [(0.0, "20"), (10.0, "(11)"), (20.0, "2")]
        assert (rows[1]["color"], rows[1]["title"], rows[1]["at"],
                rows[1]["tcolor"], rows[1]["tsize"]) == (
            "red", "drug = Placebo", -2.0, "blue", "small")
        assert rows[2]["labels"][1] == (10.0, "10") and rows[2]["at"] == 15.0
        # Each title's justification, and whether Stata placed the
        # titles itself (BUGS.md 11dec2026).
        assert [(r["tjust"], r["auto"]) for r in rows] == [
            ("right", False)] * 3
        left = dr._dash_cmd_risk_rows(self._left() + ["dash_autoalign"])
        assert [(r["tjust"], r["auto"]) for r in left] == [
            ("left", True)] * 3
        assert dr._dash_cmd_risk_rows(None) == []
        assert dr._dash_cmd_risk_rows(["xlabel(1 2", 7, "xlabel(, axis(x))"]) == []

    def test_the_risk_table_is_drawn_under_the_x_axis(self, tmp_path):
        """... drawn as Stata builds it: under the x axis a line a row,
        its title a text and its numbers the labels of an axis with no
        line or ticks at their times (so they move with the axis), both
        on one line; a title left of the range keeps its place and has
        its room on the left, one inside the range is on the axis."""
        from bokeh.models import Axis, FixedTicker, Label
        plots = cf.points_plots("c_sts_graph", [
            ("line", {"x": [0.0, 10.0, 20.0], "y": [1.0, 0.8, 0.6]})])
        plain, _h, _s = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        plots[0]["options"]["cm"]["risk"] = self.RISK
        figs, _html, said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        fig = figs[0]
        assert not said, said
        below = list(fig.below)
        main = next(i for i, m in enumerate(below) if isinstance(m, Axis))
        titles = [m for m in below[main + 1:] if isinstance(m, Label)]
        axes = [m for m in below[main + 1:] if isinstance(m, Axis)]
        assert [m.text for m in titles] == [
            "Number at risk", "drug = Placebo", "Other"]
        # The titles come first, each a line; the header has no numbers.
        assert below[main + 1:main + 4] == titles and len(axes) == 2
        for ax, want in zip(axes, ({0: "20", 10: "(11)", 20: "2"},
                                   {0: "14", 10: "10", 20: "4"})):
            assert isinstance(ax.ticker, FixedTicker)
            assert list(ax.ticker.ticks) == [0.0, 10.0, 20.0]
            assert dict(ax.major_label_overrides) == want
            assert ax.axis_line_color is None is ax.major_tick_line_color
        assert axes[0].major_label_text_color == "#ff0000"
        assert titles[1].text_color == "#0000ff"
        # A row's numbers stand off up to its own title's line: the
        # first row's by one line more than the second's.
        lines = [-a.major_label_standoff for a in axes]
        assert lines[0] > lines[1] > 0
        px = dr.OptionTranslator.css_to_pt(
            axes[1].major_label_text_font_size) * 4.0 / 3.0
        assert lines[1] == pytest.approx(dr._DASH_RISK_LINE * px, abs=1)
        # Left of the range: a fixed place and room for the widest title.
        assert titles[0].x_units == "screen" and titles[0].x_offset < 0
        assert fig.min_border_left > (plain[0].min_border_left or 0) + 60
        # The room grows with the graph, as the titles' text does: it is
        # a side of the figure's size follow, a share of the short side.
        side = [s for s in fig._dash_gm_item["sides"]
                if s[0] == "min_border_left"][-1]
        assert side[2] > 60 and side[1] > 0
        # Inside the range: on the axis, at Stata's place.
        assert (titles[2].x_units, titles[2].x) == ("data", 15.0)
        # BUGS.md 11dec2026: a left-justified title with a place of its
        # own starts there and takes no room left of it; where Stata
        # placed the titles itself (rowtitle(, justification(left)) with
        # no at(), refused with nodraw and so not drawn at all) the row
        # titles start a block's width left of the place, the block as
        # wide as the widest of them, and the table's own title stays.
        def drawn(risk):
            plots[0]["options"]["cm"]["risk"] = risk
            f = standalone(tmp_path, make_spec(
                plots, graph_options={"legend": "off"}))[0][0]
            return f, [m for m in f.below if isinstance(m, Label)]
        assert [m.text_align for m in titles] == ["right"] * 3
        own, t_own = drawn(self._left())
        assert [m.text_align for m in t_own] == ["left"] * 3
        assert own.min_border_left < fig.min_border_left - 60
        auto, t_auto = drawn(self._left() + ["dash_autoalign"])
        assert [m.text_align for m in t_auto] == ["right", "left", "left"]
        wide = max(m._dash_risk_title[0] for m in t_auto[1:])
        assert t_auto[1].x_offset == pytest.approx(
            titles[1].x_offset - wide, abs=1.0)
        assert (t_auto[2].x_units, t_auto[2].x, t_auto[2].x_offset) == (
            "data", 15.0, pytest.approx(-wide))
        assert auto.min_border_left == pytest.approx(
            fig.min_border_left, abs=1)

    def test_a_combined_graph_is_a_grid_of_its_panels(self, tmp_path):
        """avplots (section 55-04): the layers name their panels, and
        each panel is a figure of its own points, titles and note."""
        plots, want = [], []
        for p in (1, 2, 3):
            layers = cf.model_points("avps", graph=p)
            want.append(layers)
            for q in cf.points_plots("c_avplots", layers):
                cm = q["options"]["cm"]
                cm["layer"] = len(plots) + 1
                cm["panel"] = str(p)
                if cm["base"] == "scatter":
                    cm["g_xtitle"] = '"x of panel %d"' % p
                    cm["g_note"] = '"note of panel %d"' % p
                plots.append(q)
        plots[0]["options"]["cm"]["pg_words"] = ""
        figs, html, said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        assert len(figs) == 3
        for p, (f, layers) in enumerate(zip(figs, want), 1):
            rends = [r for r in f.renderers
                     if getattr(r, "_dash_points_frozen", False)]
            assert [type(r.glyph).__name__ for r in rends] == ["Scatter",
                                                               "Line"]
            for r, (_base, pts) in zip(rends, layers):
                assert np.array_equal(
                    _floats(r.data_source.data[r.glyph.y]),
                    np.asarray(pts["y"]), equal_nan=True)
            assert f.xaxis[0].axis_label == "x of panel %d" % p
            assert "note of panel %d" % p in html
        assert not [s for s in said if "no glyph mapper" in s], said

    def test_a_by_graph_is_a_grid_of_stata_s_panels(self, tmp_path):
        """marginsplot, bydimension() (section 55-08): the panels of
        Stata's by() graph, each its own points under its subtitle."""
        plots, want = [], []
        for p, sub in ((1, "Domestic"), (2, "Foreign")):
            layers = cf.model_points("mp_by", graph=p)
            want.append(layers)
            for q in cf.points_plots("c_marginsplot", layers):
                cm = q["options"]["cm"]
                cm["layer"] = len(plots) + 1
                cm["panel"] = str(p)
                cm["sub"] = sub
                plots.append(q)
        plots[0]["options"]["cm"].update(
            pg_by="1", pg_words='note("") legend(off)', pg_ycommon="1",
            pg_xcommon="1", pg_raw_title='"Margins"')
        figs, html, said = standalone(tmp_path, make_spec(plots))
        assert len(figs) == 2
        # BUGS.md 11dec2026: the title's row is by()'s own (its text
        # lifted 8.4 px), not graph combine's on top of it (11.2 px and
        # a longer reach), under which the panel headers covered the
        # title's foot at every size but the graph's own.
        assert "Margins" in html
        assert "calc(-8.40px * var(--dash-by-k, 1))" in html
        assert "calc(-11.20px" not in html
        # BUGS.md 11dec2026 (xtline): the row's y axis stands in a cell
        # of its own, as by()'s does, so the columns are one width.
        assert "dash_by_yaxis_0" in html
        for f, layers, sub in zip(figs, want, ("Domestic", "Foreign")):
            lines = [r for r in f.renderers
                     if getattr(r, "_dash_points_frozen", False)
                     and type(r.glyph).__name__ == "Line"]
            # (A level with no margin holds no point.)
            full = np.asarray(layers[1][1]["y"])
            assert np.array_equal(
                _floats(lines[-1].data_source.data[lines[-1].glyph.y]),
                full[np.isfinite(full)])
            assert sub in html
        assert not [s for s in said if "no glyph mapper" in s], said

    def test_a_layer_s_key_is_its_own_type_s(self, tmp_path):
        """BUGS.md 11dec2026: an interval and a line in one pstyle are
        two keys, as twoway keeps rcap and connected apart; the legend's
        order() finds the lines' keys."""
        plots = cf.points_plots("c_marginsplot", cf.model_points("mp"))
        for i, q in enumerate(plots):
            q["options"]["pstyle"] = "p%d" % (i % 5 + 1)
        texts = ["rep78=%d" % k for k in range(1, 6)]
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "order(%s)" % " ".join(
                '%d "%s"' % (k + 6, t) for k, t in enumerate(texts))}))
        assert [getattr(i.label, "value", i.label)
                for i in figs[0].legend[0].items] == texts

    def test_a_horizontal_layer_is_turned(self, tmp_path):
        """BUGS.md 11dec2026: marginsplot, horizontal: the interval is
        Stata's rcap with ``horizontal``, drawn along x at its level."""
        layers = cf.model_points("mp_horizontal")
        plots = cf.points_plots("c_marginsplot", layers)
        for q, (base, _pts) in zip(plots, layers):
            if base == "rcap":
                q["options"]["horizontal"] = "horizontal"
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        seg = [r for r in figs[0].renderers
               if type(r.glyph).__name__ == "Segment"][0]
        pts = layers[0][1]
        d, g = seg.data_source.data, seg.glyph
        assert np.array_equal(_floats(d[g.y0]), _floats(d[g.y1]))
        for col, axis in ((g.y0, "x"), (g.x0, "y"), (g.x1, "y2")):
            assert np.array_equal(_floats(d[col]), np.asarray(pts[axis]),
                                  equal_nan=True)

    def test_a_bar_with_no_value_still_spans_its_place(self, tmp_path):
        """BUGS.md 11dec2026: marginsplot, recast(bar): twoway's x scale
        runs half a bar past every row's x, a row with no margin
        included."""
        nan = float("nan")
        plots = cf.points_plots("c_marginsplot", [
            ("bar", {"x": [1.0, 2.0, 3.0, 4.0, 5.0],
                     "y": [nan, nan, 5759.0, 5718.0, 7670.0]})])
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, graph_options={"legend": "off"}))
        assert figs[0].x_range.start <= 0.5
        assert figs[0].x_range.end >= 5.5

    def test_a_point_an_observation_carries_its_row(self, tmp_path):
        """D118: a layer marked ``rows`` whose points are as many as the
        data's rows draws from a copy of the rows with their ids, less
        the rows whose point is missing: the page's filter keeps the
        points of the rows a move keeps."""
        n = len(_DF)
        y = [float(i) for i in range(n)]
        y[3] = float("nan")
        plots = cf.points_plots(
            "c_rvfplot", [("scatter", {"x": [float(2 * i) for i in range(n)],
                                       "y": y})])
        plots[0]["options"]["cm"]["rows"] = 1
        figs, _html, _said = standalone(tmp_path, make_spec(
            plots, build_options={"filter": "foreign"}))
        r = [r for r in figs[0].renderers
             if getattr(r, "_dash_points_frozen", False)][0]
        ids = list(r.data_source.data[_RID])
        assert ids == [i for i in range(n) if i != 3]
        assert list(r.data_source.data[r.glyph.y]) == [float(i) for i in ids]
        assert list(r.data_source.data[r.glyph.x]) == [2.0 * i for i in ids]


def _hanley():
    """The 109 ratings of Hanley and McNeil (1982), as the extract makes
    them (scripts/extract_model_truth.do, mx_data hanleyw): ten cells
    and their counts."""
    return {"disease": [float(i > 4) for i in range(10)],
            "rating": [float(i % 5 + 1) for i in range(10)],
            "pop": [33.0, 6, 6, 11, 2, 3, 2, 2, 11, 33]}


def _auto_roc():
    return {c: _FACT[c].to_numpy(float)
            for c in ("foreign", "mpg", "weight", "headroom")}


class TestRocCurve:
    """roctab's and roccomp's curves (WP-55 section 55-05, A-72): the
    page function's points are the points Stata plotted, and its area
    the area Stata wrote, to the four decimals it writes."""

    @pytest.mark.parametrize("case,plot,frame,spec,area", [
        ("roctab", 0, _hanley,
         {"var": "disease", "part": "rating", "wvar": "pop",
          "kind": "roc"}, 0.8932),
        ("roctab_lorenz", 0, _hanley,
         {"var": "disease", "part": "rating", "wvar": "pop",
          "kind": "lorenz"}, None),
        ("roccomp", 0, _auto_roc,
         {"var": "foreign", "part": "mpg", "need": "mpg weight",
          "kind": "roc"}, 0.7286),
        ("roccomp", 1, _auto_roc,
         {"var": "foreign", "part": "weight", "need": "mpg weight",
          "kind": "roc"}, 0.1246),
        ("roccomp_by", 0, _auto_roc,
         {"var": "foreign", "part": "mpg", "kind": "roc", "hi": 0}, 0.6031),
        ("roccomp_by", 1, _auto_roc,
         {"var": "foreign", "part": "mpg", "kind": "roc", "hi": 1}, 0.5536),
    ])
    def test_the_points_and_the_area_are_statas(self, case, plot, frame,
                                                spec, area):
        _base, want = cf.model_points(case)[plot]
        pts = sorted({(round(x, 6), round(y, 6))
                      for x, y in zip(want["x"], want["y"])
                      if x == x and y == y})
        cols = frame()
        n = len(cols["foreign" if "foreign" in cols else "disease"])
        spec = dict(spec)
        rows = None
        if "hi" in spec:
            hi = spec.pop("hi")
            rows = [i for i in range(n) if (cols["headroom"][i] > 3) == hi]
        got = dr._dash_cmd_data(spec.pop("key", "c_roctab"),
                                dict(cols, **{_RID: list(range(n))}),
                                dict(spec, rows=rows))
        mine = sorted({(round(x, 6), round(y, 6))
                       for x, y in zip(got[_P + "x"], got[_P + "y"])})
        assert mine == pts
        if area is None:
            assert all(a != a for a in got[_P + "area"])
        else:
            assert {round(a, 4) for a in got[_P + "area"]} == {area}


#: The cases of the counted fixture that keep layers as Stata's points:
#: ``(renderers counted, renderers kept)``.  The smoothed hazard (D131)
#: and adjustfor() have no page rule; lost's numbers are kept beside its
#: counted curve; Stata's ``pac ... if, yw`` reads every row whatever
#: ``if`` says, so its numbers are not the function's and stay Stata's.
_KEPT = {"adjust": (0, 3), "hazard_ci": (0, 6), "lost": (1, 2),
         "pac_yw_if": (3, 2)}


class TestCountedAgain:
    """sts graph, ac, pac and xcorr (WP-56 section 56-07, D124): a plot
    is drawn from the page function's numbers, and counted again under a
    filter, only where they are the numbers Stata plotted; every other
    plot keeps Stata's points and is marked."""

    @pytest.mark.parametrize("case", sorted(cf.counted_truth()["cases"]))
    def test_a_plot_is_counted_where_the_function_gives_statas_points(
            self, tmp_path, case):
        fig, _html = cf.counted_build(tmp_path, case)
        counted, kept = cf.counted_layers(fig)
        if case in _KEPT:
            assert (len(counted), len(kept)) == _KEPT[case]
        else:
            assert counted and not kept

    def test_same_points_reads_stairs_as_a_step_function(self):
        # Stata's rows hold a time twice and times with no step; the x
        # column is the last.
        got = [[1.0, 0.8, 0.5], [0.0, 2.0, 5.0]]
        want = [[1.0, 1.0, 0.8, 0.8, 0.5, 0.5],
                [0.0, 1.0, 2.0, 2.0, 5.0, 5.0]]
        assert dr._dash_cmd_same_points(got, want, step=True)
        assert not dr._dash_cmd_same_points(got, want)
        assert not dr._dash_cmd_same_points(
            got, [[1.0, 1.0, 0.8, 0.8, 0.4, 0.4], want[1]], step=True)

    def test_the_columns_a_mapper_adds_are_written_again(self):
        # A dropline's base is one value; a band's outline copies a limit.
        data = {"__dash_x": [1.0, 2.0], "__dash_y": [0.3, 0.1],
                "y0": [0.0, 0.0], "top": [0.3, 0.1], "odd": [5.0, 6.0]}
        assert dr._dash_cmd_derived(data, ["__dash_x", "__dash_y"]) == {
            "y0": ["value", 0.0], "top": ["col", "__dash_y"]}

    def test_same_points_allows_cusums_hair(self):
        # Stata draws a cusum point a random hair right of its x, and
        # rows of one x in a random order: x's order, then the order
        # given.
        want = [[0.5, 1.0, 0.25], [10.00004, 20.00001, 20.00006]]
        got = [[0.5, 1.0, 0.25], [10.0, 20.0, 20.0]]
        assert dr._dash_cmd_same_points(got, want, xjit=2e-5)
        assert not dr._dash_cmd_same_points(got, want)
        assert not dr._dash_cmd_same_points(
            [[0.5, 0.25, 1.0], got[1]], want, xjit=2e-5)


#: A control chart, serrbar or cusum, its twin (the same command on the
#: rows kept: with ``if``, or on those rows alone where the command
#: takes none) and the rows kept, as (variable, least value).
_QC_TWINS = [
    ("cchart", "cchart_k", "unit", 9),
    ("pchart", "pchart_k", "unit", 9),
    ("pchart_var", "pchart_var_k", "unit", 9),
    ("pchart_stab", "pchart_stab_k", "unit", 9),
    ("rchart", "rchart_if", "sample", 9),
    ("xchart", "xchart_if", "sample", 9),
    ("shewhart", "shewhart_if", "sample", 9),
    ("serrbar", "serrbar_if", "rep78", 3),
    ("cusum", "cusum_if", "mpg", 20),
]


class TestControlChartsCountedAgain:
    """cchart, pchart, rchart, xchart, shewhart, serrbar and cusum (WP-57
    section 57-08, D132): the page function over the rows a filter keeps
    gives what Stata's command draws from those rows.  (That each case's
    plots are counted at the build is TestCountedAgain's.)"""

    @staticmethod
    def _count(plot, data, rows):
        cm = plot["options"]["cm"]
        n = len(next(iter(data.values())))
        frame = {c: data[c] for c in cm["vars"].split()}
        spec = {k: v for k, v in cm.items()
                if k not in dr._DASH_CMD_OWN_KEYS}
        for role, vals in cm["ser"].items():
            frame["ser_" + role] = vals
            spec[role] = "ser_" + role
        frame[_RID] = list(range(n))
        return dr._dash_cmd_data(plot["type"], frame, dict(spec, rows=rows))

    @pytest.mark.parametrize("case,twin,var,low", _QC_TWINS)
    def test_the_kept_rows_give_statas_chart_of_them(self, case, twin,
                                                     var, low):
        truth = cf.counted_truth()
        one, two = truth["cases"][case], truth["cases"][twin]
        data = truth["data"][one["data"]]
        rows = [i for i, v in enumerate(data[var])
                if v is not None and v >= low]
        assert 0 < len(rows) < len(data[var])
        for plot, want in zip(one["plots"], two["plots"]):
            cm = plot["options"]["cm"]
            pts = dr._dash_cmd_points_of(want["options"]["cm"])
            got = self._count(plot, data, rows)
            names = [c for c in ("y", "y2", "x") if cm.get(c)]
            assert dr._dash_cmd_same_points(
                [got[_P + cm[c]] for c in names], [pts[c] for c in names],
                xjit=float(cm.get("xjit") or 0))
            # The whole chart's numbers are not the kept rows'.
            assert not dr._dash_cmd_same_points(
                [self._count(plot, data, None)[_P + cm[c]] for c in names],
                [pts[c] for c in names], xjit=float(cm.get("xjit") or 0))

    @pytest.mark.parametrize("case,panel,opts", [
        ("cchart_k", 0, "graph_options"), ("pchart_k", 0, "graph_options"),
        ("pchart_var", 0, "graph_options"), ("rchart_std", 0, "graph_options"),
        ("xchart_limits", 0, "graph_options"),
        ("shewhart_if", 0, "cm"), ("shewhart_if", 2, "cm"),
    ])
    def test_the_centre_and_the_count_outside_are_statas(self, case, panel,
                                                         opts):
        # Stata writes the centre as the second axis's tick and the
        # count in its note; the limits' labels beside it.
        truth = cf.counted_truth()
        one = truth["cases"][case]
        plot = one["plots"][panel]
        got = self._count(plot, truth["data"][one["data"]], None)
        o = one["graph_options"] if opts == "graph_options" \
            else {k[2:]: v for k, v in plot["options"]["cm"].items()
                  if k.startswith("g_")}
        centre = float(o["ytick2"].split(",")[0])
        assert set(got[_P + "mid"]) and all(
            abs(v - centre) <= 2e-6 * max(1.0, abs(centre))
            for v in got[_P + "mid"])
        said = int(re.search(r"([0-9]+) units? (is|are) out of control",
                             o["note"]).group(1))
        assert set(got[_P + "out"]) == {said}
        labels = [float(t) for t in o["ylabel2"].split(",")[0].split()]
        if len(labels) == 3:
            assert abs(got[_P + "lo"][0] - labels[0]) <= 2e-6 * max(
                1.0, abs(labels[0]))
            assert abs(got[_P + "hi"][0] - labels[2]) <= 2e-6 * max(
                1.0, abs(labels[2]))
        else:
            # Limits that vary by row: Stata labels the centre alone.
            assert len(labels) == 1 and len(set(got[_P + "hi"])) > 1

    def test_the_limits_axis_and_note_follow_the_chart(self, tmp_path):
        # One follow a chart's source, on the second y axis.
        fig, html = cf.counted_build(tmp_path, "cchart")
        assert len(fig._dash_cmd_qc_followed) == 1
        assert "out of control[.]" in html
        fig, html = cf.counted_build(tmp_path, "serrbar")
        assert not getattr(fig, "_dash_cmd_qc_followed", [])

