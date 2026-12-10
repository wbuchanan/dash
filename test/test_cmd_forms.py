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


class TestTheLayers:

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
