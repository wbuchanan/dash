"""The command forms' layers (dash_render_cmd.py, WP-54 TR-54.5, TR-54.6):
a command's columns are Stata's own plotted values, and its layers are
drawn by twoway's mappers on those columns.

Stata's values: test/fixtures/cmd_plotted_truth.json, the sersets its
commands drew from (scripts/extract_cmd_truth.do).
"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
import cmd_forms_helpers as cf  # noqa: E402
import server_layer_defects_helpers as sld  # noqa: E402
from server_layer_defects_helpers import _DF, make_spec, standalone  # noqa: E402

_AUTO = pd.read_csv(os.path.join(_HERE, "fixtures", "data", "auto.csv"))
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

