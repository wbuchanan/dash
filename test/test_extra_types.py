"""The graph types Stata does not have (dash_render_extra.py, WP-59): the
rows each type's page function counts, checked against a count made
another way, and the layer its mapper draws from them.

There is no Stata picture of these types: the truth of a count is numpy's
or Bokeh's own arithmetic over the same rows.
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import _DF, _write, make_spec  # noqa: E402

_AUTO = pd.read_csv(os.path.join(_HERE, "fixtures", "data",
                                 "auto_factors.csv"))
_P = dr._DASH_RP + "_"
_RID = dr._ROW_ID_COLUMN


def _frame(df, cols):
    out = {c: df[c].to_numpy(float) for c in cols}
    out[_RID] = list(range(100, 100 + len(df)))
    return out


def _hex_spec(**over):
    spec = {"var": "mpg", "x": "weight", "size": 1.2, "asp": 0.012,
            "orientation": "pointytop", "mincount": 1}
    spec.update(over)
    return spec


def _render(plot, tmp_path, graph_options=None):
    spec = make_spec([plot], graph_options=graph_options)
    _, sp, dp = _write(tmp_path, spec)
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    fig = list(r.figures.values())[0]
    return r, fig, [str(w.message) for w in said]


def _of(fig, kind):
    return [x for x in fig.renderers if type(x.glyph).__name__ == kind]


_HEX_OPTS = {"size": "1.5", "asp": "0.011", "orientation": "pointytop",
             "mincount": "1"}
_HEAT_OPTS = {"stat": "count", "xmode": "levels", "xlevels": "0 1",
              "xmiss": "0", "ymode": "bins", "ylo": "14", "yw": "4",
              "yn": "4"}


class TestHexbinCount:
    """dash_x_hexbin against Bokeh's own cartesian_to_axial."""

    @pytest.mark.parametrize("flat", [False, True])
    def test_the_hexagons_are_bokehs(self, flat):
        from bokeh.util.hex import axial_to_cartesian, cartesian_to_axial
        orient = "flattop" if flat else "pointytop"
        x, y = _AUTO["weight"].to_numpy(float), _AUTO["mpg"].to_numpy(float)
        spec = _hex_spec(orientation=orient,
                         size=150.0 if flat else 1.2)
        got = dr._dash_cmd_data("hexbin", _frame(_AUTO, ["mpg", "weight"]),
                                spec)
        q, r = cartesian_to_axial(x, y, spec["size"], orient,
                                  aspect_scale=spec["asp"])
        want = pd.DataFrame({"q": q, "r": r}).value_counts()
        cells = {(int(a), int(b)): n for a, b, n in zip(
            got[_P + "q"], got[_P + "r"], got[_P + "n"])}
        assert cells == {(int(a), int(b)): int(n)
                         for (a, b), n in want.items()}
        assert got[_P + "value"] == got[_P + "n"]
        assert sum(got[_P + "n"]) == len(_AUTO)
        # A hexagon's centre is Bokeh's, and its rows are named.
        cx, cy = axial_to_cartesian(np.asarray(got[_P + "q"]),
                                    np.asarray(got[_P + "r"]), spec["size"],
                                    orient, aspect_scale=spec["asp"])
        assert np.allclose(got[_P + "x"], cx) and np.allclose(got[_P + "y"],
                                                              cy)
        assert sorted(i for m in got[_P + "members"] for i in m) == \
            list(range(100, 100 + len(_AUTO)))
        # The box the axes cover holds every corner.
        assert all(a < c < b for a, c, b in zip(
            got[_P + "x0"], got[_P + "x"], got[_P + "x1"]))

    def test_a_statistic_a_weight_a_minimum_and_a_subset(self):
        frame = _frame(_AUTO, ["mpg", "weight", "price", "rep78"])
        plain = dr._dash_cmd_data("hexbin", frame, _hex_spec())
        mean = dr._dash_cmd_data(
            "hexbin", frame, _hex_spec(zvar="price", stat="mean"))
        for q, r, v, members in zip(mean[_P + "q"], mean[_P + "r"],
                                    mean[_P + "value"],
                                    mean[_P + "members"]):
            rows = [i - 100 for i in members]
            assert v == pytest.approx(_AUTO["price"].iloc[rows].mean())
        # A frequency weight counts a row its weight's times and leaves
        # out a row with none.
        wtd = dr._dash_cmd_data(
            "hexbin", frame, _hex_spec(wvar="rep78", wkind="fweight"))
        assert sum(wtd[_P + "count"]) == _AUTO["rep78"].sum()
        assert sum(wtd[_P + "n"]) == int(_AUTO["rep78"].notna().sum())
        two = dr._dash_cmd_data("hexbin", frame, _hex_spec(mincount=2))
        assert sorted(two[_P + "n"]) == sorted(
            n for n in plain[_P + "n"] if n >= 2)
        rows = list(range(100, 130))
        part = dr._dash_cmd_data("hexbin", frame, _hex_spec(rows=rows))
        assert sum(part[_P + "n"]) == 30
        assert {i for m in part[_P + "members"] for i in m} == set(rows)


class TestHeatmapCount:
    """dash_x_heatmap against pandas."""

    def test_cells_of_values_and_of_bins(self):
        frame = _frame(_AUTO, ["rep78", "mpg", "price"])
        levels = sorted(_AUTO["rep78"].dropna().unique())
        lo, n = float(_AUTO["mpg"].min()), 5
        w = (float(_AUTO["mpg"].max()) - lo) / n
        spec = {"var": "rep78", "x": "mpg",
                "yax": {"levels": levels, "labels": list("abcde"),
                        "miss": 0},
                "xax": {"lo": lo, "w": w, "n": n}}
        got = dr._dash_cmd_data("heatmap", frame, spec)
        df = _AUTO.dropna(subset=["rep78"]).copy()
        df["b"] = np.minimum(np.floor((df["mpg"] - lo) / w + 1e-9), n - 1)
        want = df.groupby(["rep78", "b"]).size()
        cells = {(y, round((x - lo) / w - 0.5)): c for y, x, c in zip(
            got[_P + "y"], got[_P + "x"], got[_P + "n"])}
        assert cells == {(levels.index(a) + 1, int(b)): int(c)
                         for (a, b), c in want.items()}
        assert got[_P + "text"] == [str(int(v)) for v in got[_P + "value"]]
        assert set(got[_P + "yl"]) <= set("abcde")
        assert set(got[_P + "w"]) == {w} and set(got[_P + "h"]) == {1}
        # The darker half of the cells takes white text.
        top = max(got[_P + "value"])
        assert got[_P + "tc"][got[_P + "value"].index(top)] == "#ffffff"
        # Under by() the scale is every panel's (spec.dom): this panel's
        # darkest cell is pale on it, and its number is black.
        wide = dr._dash_cmd_data("heatmap", frame,
                                 dict(spec, dom=[0, 10 * top]))
        assert set(wide[_P + "tc"]) == {"#000000"}
        # missing: the rows with no repair record are a last cell ".".
        spec["yax"]["miss"] = 1
        kept = dr._dash_cmd_data("heatmap", frame, spec)
        assert sum(kept[_P + "n"]) == len(_AUTO)
        assert max(kept[_P + "y"]) == len(levels) + 1
        assert "." in kept[_P + "yl"]

    def test_a_statistic_of_a_third_variable(self):
        frame = _frame(_AUTO, ["rep78", "foreign", "price"])
        spec = {"var": "rep78", "x": "foreign", "zvar": "price",
                "stat": "median",
                "yax": {"levels": [1, 2, 3, 4, 5], "miss": 0},
                "xax": {"levels": [0, 1], "miss": 0}}
        got = dr._dash_cmd_data("heatmap", frame, spec)
        want = _AUTO.groupby(["rep78", "foreign"])["price"].median()
        cells = {(y, x - 1): v for y, x, v in zip(
            got[_P + "y"], got[_P + "x"], got[_P + "value"])}
        assert cells == pytest.approx(
            {(int(a), int(b)): float(v) for (a, b), v in want.items()})


class TestTheLayers:

    def test_hexagons_a_key_and_the_axes(self, tmp_path):
        r, fig, said = _render({"type": "hexbin", "yvar": "mpg",
                                "xvar": "weight", "options": _HEX_OPTS},
                               tmp_path)
        (h,) = _of(fig, "HexTile")
        data = h.data_source.data
        assert sum(data[_P + "n"]) == len(_DF)
        assert h.glyph.size == 1.5 and h.glyph.aspect_scale == 0.011
        # Coloured by the count, on one hue from light to dark (D139).
        assert h.glyph.fill_color.field.endswith(_P + "value")
        cell = fig._dash_key_cell
        assert cell._dash_key_title.text == "count"
        assert cell._dash_key_spec["kind"] == "rect"
        cols = [c.lower() for c in cell._dash_key_spec["colours"]]
        assert cols and all(int(c[5:7], 16) >= int(c[1:3], 16)
                            for c in cols), cols
        # The axes cover the hexagons' boxes; a recount and a click are
        # wired (_dash_extra_wire).
        hull = h._dash_rows_hull
        assert hull["x"] == [_P + "x0", _P + "x1"]
        assert fig.x_range.start <= min(data[_P + "x0"])
        assert fig.x_range.end >= max(data[_P + "x1"])
        assert h._dash_agg_config["key"] == "hexbin"
        assert h._dash_agg_config["cols"] == ["mpg", "weight", _RID]
        assert [t for t, _c in h._dash_shape_hover][0] == "count"
        assert any(type(t).__name__ == "TapTool" for t in fig.tools)
        assert not [s for s in said if "may be slow" in s]

    def test_a_scale_does_not_resize_a_hexagon(self, tmp_path):
        r, fig, said = _render({"type": "hexbin", "yvar": "mpg",
                                "xvar": "weight", "options": _HEX_OPTS},
                               tmp_path, graph_options={"scale": "2"})
        (h,) = _of(fig, "HexTile")
        assert h.glyph.size == 1.5

    def test_cells_their_numbers_and_a_named_statistic(self, tmp_path):
        opts = dict(_HEAT_OPTS, stat="mean", zvar="price", values="1")
        r, fig, said = _render({"type": "heatmap", "yvar": "mpg",
                                "xvar": "foreign", "zvar": "price",
                                "options": opts}, tmp_path)
        (c,) = _of(fig, "Rect")
        (t,) = _of(fig, "Text")
        data = c.data_source.data
        assert t.data_source is c.data_source
        assert t.glyph.text == _P + "text" and \
            t.glyph.text_color == _P + "tc"
        df = _DF.copy()
        df["b"] = np.minimum(np.floor((df["mpg"] - 14) / 4 + 1e-9), 3)
        want = df.groupby(["foreign", "b"])["price"].mean()
        got = {(x - 1, round((y - 14) / 4 - 0.5)): v for x, y, v in zip(
            data[_P + "x"], data[_P + "y"], data[_P + "value"])}
        assert got == pytest.approx(
            {(float(a), int(b)): float(v) for (a, b), v in want.items()})
        assert fig._dash_key_cell._dash_key_title.text == "mean of price"
        assert c._dash_rows_hull["y"] == [_P + "y0", _P + "y1"]
        assert c._dash_agg_config["spec"]["xax"]["levels"] == [0.0, 1.0]

    def test_a_cap_is_said_once(self, tmp_path):
        spec = make_spec(
            [{"type": "heatmap", "yvar": "mpg", "xvar": "foreign",
              "options": _HEAT_OPTS}],
            build_options={"limits": {"bar_shapes": 2}})
        _, sp, dp = _write(tmp_path, spec)
        with warnings.catch_warnings(record=True) as said:
            warnings.simplefilter("always")
            render_models(dr.DashRenderer(sp, dp))
        assert len([w for w in said if "cells may be slow"
                    in str(w.message)]) == 1


class TestTheHelpers:

    def test_an_axis_of_values_takes_its_value_labels(self):
        m = dr.GlyphMapper()
        m.value_labels = {"origin": {"0": "Domestic", "1": "Foreign"}}
        m.value_label_names = {"foreign": "origin"}
        ax = dr._dash_extra_axis(m, {"xmode": "levels", "xlevels": "0 1 2",
                                     "xmiss": "1"}, "x", "foreign")
        assert ax == {"levels": [0.0, 1.0, 2.0],
                      "labels": ["Domestic", "Foreign", "2"], "miss": 1}
        assert dr._dash_extra_axis(
            m, {"ymode": "bins", "ylo": "1.5", "yw": "0.25", "yn": "8"},
            "y", "mpg") == {"lo": 1.5, "w": 0.25, "n": 8}

    def test_a_weight_is_written_in_full(self):
        spec = {}
        assert dr._dash_extra_weight({"weight": "fw", "wexp": "rep78"},
                                     spec) == "rep78"
        assert spec == {"wvar": "rep78", "wkind": "fweight"}
        assert dr._dash_extra_weight({}, spec) == ""

    def test_the_panels_of_by_share_one_scale(self):
        m = dr.GlyphMapper()
        from bokeh.models import ColumnDataSource
        one = ColumnDataSource(_frame(_AUTO[_AUTO["foreign"] == 1],
                                      ["mpg", "weight", "foreign"]))
        spec = dict(_hex_spec(size=3.0), prefix=dr._DASH_RP, row_id=_RID)
        names = ["mpg", "weight", _RID]
        assert dr._dash_extra_by_values(
            m, "hexbin", one, spec, names, {}, _P + "value") is None
        m._dash_by_whole = _frame(_AUTO, ["mpg", "weight", "foreign"])
        got = dr._dash_extra_by_values(
            m, "hexbin", one, spec, names, {"byvars": "foreign"},
            _P + "value")
        want = []
        for lvl in (0, 1):
            part = _AUTO[_AUTO["foreign"] == lvl]
            want += dr._dash_cmd_data(
                "hexbin", _frame(part, ["mpg", "weight"]),
                _hex_spec(size=3.0))[_P + "value"]
        assert sorted(got) == sorted(want)
        # by(, total): the panel of every row is counted too.
        both = dr._dash_extra_by_values(
            m, "hexbin", one, spec, names,
            {"byvars": "foreign", "bytotal": "1"}, _P + "value")
        whole = dr._dash_cmd_data(
            "hexbin", _frame(_AUTO, ["mpg", "weight"]),
            _hex_spec(size=3.0))[_P + "value"]
        assert sorted(both) == sorted(want + whole)
