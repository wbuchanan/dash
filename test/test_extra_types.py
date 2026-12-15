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
_DENS_OPTS = {"vlist": "mpg", "over": "foreign", "olevels": "0\t1",
              "olabels": "Domestic\tForeign", "otype": "num",
              "omiss": "0", "kernel": "epanechnikov", "bw": "0",
              "n": "50", "common": "0"}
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


def _stata_pctile(vals, p):
    """summarize, detail's percentile of *vals* (no weights)."""
    x = np.sort(np.asarray(vals, dtype=float))
    at = len(x) * p / 100.0
    if at == int(at):
        return (x[int(at) - 1] + x[int(at)]) / 2.0
    return x[int(np.ceil(at)) - 1]


def _epan(vals, grid, h):
    """kdensity's default kernel density of *vals* at *grid*."""
    z = (np.asarray(grid)[:, None] - np.asarray(vals)[None, :]) / h
    k = np.where(np.abs(z) < 5 ** 0.5, 0.75 * (1 - z * z / 5) / 5 ** 0.5, 0)
    return k.sum(axis=1) / (len(vals) * h)


def _dens_spec(**over):
    spec = {"vars": ["mpg"], "over": "foreign", "levels": ["0", "1"],
            "labels": ["Domestic", "Foreign"], "otype": "num", "miss": 0,
            "kernel": "epanechnikov", "bw": 0, "n": 60, "common": 0}
    spec.update(over)
    return spec


#: Stata's own bandwidths (kdensity mpg if foreign, nograph; the same
#: with [fweight=rep78]; kdensity mpg [fweight=turn], kernel(gaussian):
#: r(bwidth), measured 15dec2026).
_BW_FOREIGN = 2.516773101034162963
_BW_FOREIGN_FW = 2.413084699775083219
_BW_ALL_FW_TURN = .9458811656104974


class TestDensityTypes:
    """dash_x_ridgeline and dash_x_violin against Stata's bandwidths and
    a density and quartiles reckoned here."""

    def test_a_ridge_is_kdensitys_curve_on_its_row(self):
        frame = _frame(_AUTO, ["mpg", "foreign", "rep78", "turn"])
        got = dr._dash_cmd_data("ridgeline", frame,
                                _dens_spec(overlap=1.5))
        assert got[_P + "label"] == ["Domestic", "Foreign"]
        # The first group at the top.
        assert got[_P + "pos"] == [2, 1]
        assert got[_P + "n"] == [52, 22]
        assert got[_P + "bw"][1] == pytest.approx(_BW_FOREIGN, rel=1e-14)
        mpg = _AUTO.loc[_AUTO["foreign"] == 1, "mpg"].to_numpy(float)
        xs, ys = (np.asarray(got[_P + c][1]) for c in ("xs", "ys"))
        grid = xs[:-2]
        h = got[_P + "bw"][1]
        # From the kernel's reach below the least value to its reach
        # above the greatest, closed along the row.
        assert grid[0] == pytest.approx(mpg.min() - 5 ** 0.5 * h)
        assert grid[-1] == pytest.approx(mpg.max() + 5 ** 0.5 * h)
        assert len(grid) == 60 and list(ys[-2:]) == [1, 1]
        d = _epan(mpg, grid, h)
        dom = _AUTO.loc[_AUTO["foreign"] == 0, "mpg"].to_numpy(float)
        g0 = np.asarray(got[_P + "xs"][0])[:-2]
        top = max(d.max(), _epan(dom, g0, got[_P + "bw"][0]).max())
        # One scale: the tallest ridge of all is overlap rows high.
        assert ys[:-2] == pytest.approx(1 + d / top * 1.5)
        assert max(max(got[_P + "y1"]) - 2, got[_P + "y1"][1] - 1) \
            == pytest.approx(1.5)
        assert got[_P + "med"][1] == _stata_pctile(mpg, 50)
        assert sorted(got[_P + "members"][1]) == [
            100 + i for i in np.flatnonzero(_AUTO["foreign"] == 1)]
        # A frequency weight, and one bandwidth for all groups (common).
        wtd = dr._dash_cmd_data("ridgeline", frame, _dens_spec(
            wvar="rep78", wkind="fweight"))
        assert wtd[_P + "bw"][1] == pytest.approx(_BW_FOREIGN_FW, rel=1e-14)
        one = dr._dash_cmd_data("ridgeline", frame, _dens_spec(
            wvar="turn", wkind="fweight", kernel="gaussian", common=1))
        assert one[_P + "bw"] == pytest.approx([_BW_ALL_FW_TURN] * 2,
                                               rel=1e-14)
        # A typed bandwidth, the rows with no level as a last group, and
        # each of several variables a ridge on a scale of its own.
        typed = dr._dash_cmd_data("ridgeline", frame, _dens_spec(
            over="rep78", levels=list("12345"), labels=list("abcde"),
            miss=1, bw=2))
        assert typed[_P + "bw"] == [2] * 6
        assert typed[_P + "label"][-1] == "." and typed[_P + "n"][-1] == 5
        two = dr._dash_cmd_data("ridgeline", frame, {
            "vars": ["mpg", "turn"], "labels": ["Mileage", "Turn"],
            "kernel": "epanechnikov", "n": 40, "overlap": 1})
        assert two[_P + "label"] == ["Mileage", "Turn"]
        assert [b - a for a, b in zip(two[_P + "y0"], two[_P + "y1"])] \
            == pytest.approx([1, 1])

    @pytest.mark.parametrize("how", ["area", "count", "width"])
    def test_a_violin_is_the_curve_mirrored_about_its_place(self, how):
        frame = _frame(_AUTO, ["mpg", "foreign", "trunk"])
        got = dr._dash_cmd_data("violin", frame, _dens_spec(scale=how))
        assert got[_P + "c"] == [1, 2]
        mpg = [_AUTO.loc[_AUTO["foreign"] == k, "mpg"].to_numpy(float)
               for k in (0, 1)]
        tall = []
        for k in (0, 1):
            xs, ys = (np.asarray(got[_P + c][k]) for c in ("xs", "ys"))
            n = len(xs) // 2
            # Up one side and down the other, the same width each side.
            assert list(ys[:n]) == list(ys[n:][::-1])
            assert (k + 1) - xs[:n] == pytest.approx(xs[n:][::-1] - (k + 1))
            d = _epan(mpg[k], ys[:n], got[_P + "bw"][k])
            tall.append(d.max() * (len(mpg[k]) if how == "count" else 1))
            assert (xs[n:][::-1] - (k + 1)) / (xs[n:] - (k + 1)).max() \
                == pytest.approx(d / d.max())
            # The box inside: summarize's quartiles, the adjacent values.
            q1, q3 = _stata_pctile(mpg[k], 25), _stata_pctile(mpg[k], 75)
            assert (got[_P + "q1"][k], got[_P + "med"][k],
                    got[_P + "q3"][k]) == (q1, _stata_pctile(mpg[k], 50), q3)
            inside = mpg[k][(mpg[k] >= q1 - 1.5 * (q3 - q1))
                            & (mpg[k] <= q3 + 1.5 * (q3 - q1))]
            assert (got[_P + "lo"][k], got[_P + "hi"][k]) == (
                inside.min(), inside.max())
        wide = [max(np.asarray(got[_P + "xs"][k])) - (k + 1) for k in (0, 1)]
        if how == "width":
            assert wide == pytest.approx([0.4, 0.4])
        else:
            assert max(wide) == pytest.approx(0.4)
            assert wide[0] / wide[1] == pytest.approx(tall[0] / tall[1])

    def test_halves_a_turned_graph_and_variables_side_by_side(self):
        frame = _frame(_AUTO, ["mpg", "foreign", "trunk"])
        right = dr._dash_cmd_data("violin", frame, _dens_spec(side="right"))
        assert min(right[_P + "xs"][0]) == 1
        left = dr._dash_cmd_data("violin", frame, _dens_spec(side="left"))
        assert max(left[_P + "xs"][1]) == 2
        # Turned: the value along x, the first group at the top.
        turned = dr._dash_cmd_data("violin", frame,
                                   _dens_spec(horizontal=1))
        up = dr._dash_cmd_data("violin", frame, _dens_spec())
        assert turned[_P + "c"] == [2, 1]
        assert turned[_P + "xs"][0] == up[_P + "ys"][0]
        assert turned[_P + "x0"] == up[_P + "y0"]
        # Two variables in each level, each in its own colour and on its
        # own scale; without over() a variable has a place of its own.
        both = dr._dash_cmd_data("violin", frame, _dens_spec(
            vars=["mpg", "trunk"],
            paint={"fill": ["#111111", "#222222"],
                   "line": ["#333333", "#444444"]}))
        assert both[_P + "c"] == pytest.approx([0.8, 1.2, 1.8, 2.2])
        assert both[_P + "series"] == [0, 1, 0, 1]
        assert both[_P + "fill"] == ["#111111", "#222222"] * 2
        assert both[_P + "line"] == ["#333333", "#444444"] * 2
        for vi in (0, 1):
            assert max(max(both[_P + "xs"][li * 2 + vi])
                       - both[_P + "c"][li * 2 + vi] for li in (0, 1)) \
                == pytest.approx(0.4 / 2 * 0.92)
        alone = dr._dash_cmd_data("violin", frame, {
            "vars": ["mpg", "trunk"], "labels": ["Mileage", "Trunk"],
            "kernel": "epanechnikov", "n": 30})
        assert alone[_P + "c"] == [1, 2]
        assert alone[_P + "label"] == ["Mileage", "Trunk"]
        assert len(set(alone[_P + "fill"])) == 1


def _quad(xs, ys, x, y, w=None, ddof_n=None):
    """(z - m)' S^-1 (z - m) at each vertex, m and S of the rows x, y
    (weights w; S divided as correlate divides it for ddof_n rows)."""
    w = np.ones(len(x)) if w is None else np.asarray(w, float)
    n = len(x) if ddof_n is None else ddof_n
    m = np.array([np.average(x, weights=w), np.average(y, weights=w)])
    d = np.vstack([x - m[0], y - m[1]])
    cov = (d * w) @ d.T / w.sum() * n / (n - 1)
    z = np.vstack([np.asarray(xs) - m[0], np.asarray(ys) - m[1]])
    return np.einsum("ij,ij->j", z, np.linalg.solve(cov, z)), m


def _group_spec(**over):
    spec = {"over": "foreign", "levels": ["0", "1"],
            "labels": ["Domestic", "Foreign"], "otype": "num", "miss": 0}
    spec.update(over)
    return spec


class TestEllipseAndStrip:
    """dash_x_ellipse against numpy's covariance, dash_x_strip against
    the places and statistics reckoned here."""

    def test_an_ellipse_is_the_quadratic_forms_level_set(self):
        frame = _frame(_AUTO, ["mpg", "weight", "foreign", "rep78"])
        got = dr._dash_cmd_data("ellipse", frame, _group_spec(
            var="mpg", x="weight", level=90, n=64,
            paint={"fill": ["#111111", "#222222"],
                   "line": ["#333333", "#444444"]}))
        assert got[_P + "label"] == ["Domestic", "Foreign"]
        assert got[_P + "n"] == [52, 22] and got[_P + "level"] == [90, 90]
        assert got[_P + "fill"] == ["#111111", "#222222"]
        assert got[_P + "line"] == ["#333333", "#444444"]
        for k in (0, 1):
            rows = _AUTO[_AUTO["foreign"] == k]
            x, y = rows["weight"].to_numpy(float), rows["mpg"].to_numpy(float)
            xs, ys = got[_P + "xs"][k], got[_P + "ys"][k]
            assert len(xs) == len(ys) == 64
            q, m = _quad(xs, ys, x, y)
            # The chi-squared quantile with 2 degrees of freedom.
            assert q == pytest.approx(np.full(64, -2 * np.log(0.1)))
            assert (got[_P + "mx"][k], got[_P + "my"][k]) == \
                pytest.approx(tuple(m))
            assert got[_P + "rho"][k] == pytest.approx(
                np.corrcoef(x, y)[0, 1])
            assert (got[_P + "sdx"][k], got[_P + "sdy"][k]) == pytest.approx(
                (x.std(ddof=1), y.std(ddof=1)))
            # The box the axes cover is the vertices'.
            assert (got[_P + "x0"][k], got[_P + "x1"][k], got[_P + "y0"][k],
                    got[_P + "y1"][k]) == (min(xs), max(xs), min(ys), max(ys))
            assert sorted(got[_P + "members"][k]) == [
                100 + i for i in rows.index]
        # The means' ellipse: Hotelling's, whose F quantile with 2 and
        # n - 2 degrees of freedom has the closed form checked here
        # against that distribution's own cdf.
        mean = dr._dash_cmd_data("ellipse", frame, {
            "var": "mpg", "x": "weight", "level": 95, "mean": 1})
        n = len(_AUTO)
        x, y = _AUTO["weight"].to_numpy(float), _AUTO["mpg"].to_numpy(float)
        q, _m = _quad(mean[_P + "xs"][0], mean[_P + "ys"][0], x, y)
        f = q[0] * n * (n - 2) / (2 * (n - 1))
        assert 1 - (1 + 2 * f / (n - 2)) ** (-(n - 2) / 2) == \
            pytest.approx(0.95)
        assert q == pytest.approx(np.full(len(q), q[0]))
        assert len(q) == 100 and mean[_P + "label"] == [""]

    def test_an_ellipses_weights_groups_and_points(self):
        sub = _AUTO[_AUTO["rep78"].notna()]
        frame = _frame(sub, ["mpg", "weight", "foreign", "rep78"])
        x, y, w = (sub[c].to_numpy(float) for c in ("weight", "mpg", "rep78"))
        # An fweight is the row that many times; an aweight is scaled to
        # the rows (correlate's covariance).
        for kind, n in (("fweight", w.sum()), ("aweight", len(sub))):
            got = dr._dash_cmd_data("ellipse", frame, {
                "var": "mpg", "x": "weight", "level": 95, "wvar": "rep78",
                "wkind": kind})
            q, m = _quad(got[_P + "xs"][0], got[_P + "ys"][0], x, y, w, n)
            assert q == pytest.approx(np.full(100, -2 * np.log(0.05)))
            assert got[_P + "n"] == [n]
        # The rows with no level are a last group "." under miss; a group
        # of one row has no ellipse.
        frame = _frame(_AUTO, ["mpg", "weight", "rep78"])
        got = dr._dash_cmd_data("ellipse", frame, {
            "var": "mpg", "x": "weight", "level": 95, "over": "rep78",
            "levels": list("12345"), "labels": list("abcde"),
            "otype": "num", "miss": 1,
            "rows": [100 + i for i in range(74) if i != 0]})
        assert got[_P + "label"] == list("abcde") + ["."]
        assert got[_P + "n"] == [2, 8, 29, 18, 11, 5]
        one = dr._dash_cmd_data("ellipse", frame, {
            "var": "mpg", "x": "weight", "level": 95, "rows": [100]})
        assert one[_P + "xs"] == [[]] and one[_P + "n"] == [1]
        assert one[_P + "x0"] == one[_P + "x1"] == [float(_AUTO["weight"][0])]
        # The points' columns: each row's group, and its x where drawn.
        pts = dr._dash_cmd_data("ellipse", frame, {
            "var": "mpg", "x": "weight", "over": "rep78",
            "levels": list("12345"), "otype": "num", "miss": 0, "points": 1})
        rep = _AUTO["rep78"].to_numpy(float)
        assert pts[_P + "g"] == [0 if np.isnan(v) else int(v) - 1
                                 for v in rep]
        px = np.asarray(pts[_P + "px"], dtype=float)
        assert np.array_equal(np.isnan(px), np.isnan(rep))
        assert np.array_equal(px[~np.isnan(rep)],
                              _AUTO["weight"].to_numpy(float)[~np.isnan(rep)])

    @pytest.mark.parametrize("hz", [0, 1])
    def test_a_strips_places_piles_and_marks(self, hz):
        frame = _frame(_AUTO, ["mpg", "trunk", "foreign", "rep78"])
        spec = _group_spec(vars=["mpg", "trunk"], horizontal=hz)
        pts = dr._dash_cmd_data("strip", frame, dict(spec, points=1))
        foreign = _AUTO["foreign"].to_numpy(int)
        # A level's place (the first at the top when turned), the
        # variables side by side in it.
        place = np.where(foreign == 1, 1, 2) if hz else foreign + 1
        side = -0.2 if not hz else 0.2
        assert pts[_P + "p0"] == pytest.approx(place + side)
        assert pts[_P + "p1"] == pytest.approx(place - side)
        assert pts[_P + "half"] == [pytest.approx(0.4 / 2 * 0.92)]
        # stack: the rows of one value in one group side by side about
        # the place, one step apart; a value alone stays on it.
        piled = dr._dash_cmd_data("strip", frame, dict(
            spec, points=1, stack=1))
        step = piled[_P + "step"][0]
        off = np.asarray(piled[_P + "p0"]) - np.asarray(pts[_P + "p0"])
        tied = _AUTO.groupby(["foreign", "mpg"]).cumcount().to_numpy()
        size = _AUTO.groupby(["foreign", "mpg"])["mpg"].transform(
            "size").to_numpy()
        assert off == pytest.approx((tied - (size - 1) / 2) * step)
        assert 0 < step <= 0.05 and size.max() * step <= 2 * 0.4 / 2
        # A row with no level, or no number, is not drawn.
        gone = dr._dash_cmd_data("strip", frame, {
            "vars": ["rep78"], "points": 1})
        assert np.array_equal(np.isnan(np.asarray(gone[_P + "p0"], float)),
                              _AUTO["rep78"].isna().to_numpy())
        # The marks: each group's mean and median across its place.
        marks = dr._dash_cmd_data("strip", frame, spec)
        assert marks[_P + "label"] == ["Domestic", "Domestic", "Foreign",
                                      "Foreign"]
        assert marks[_P + "series"] == [0, 1, 0, 1]
        for i, (k, v) in enumerate(((0, "mpg"), (0, "trunk"), (1, "mpg"),
                                    (1, "trunk"))):
            vals = _AUTO.loc[_AUTO["foreign"] == k, v].to_numpy(float)
            assert marks[_P + "mean"][i] == pytest.approx(vals.mean())
            assert marks[_P + "med"][i] == _stata_pctile(vals, 50)
            assert marks[_P + "n"][i] == len(vals)
            c = marks[_P + "c"][i]
            assert (marks[_P + "a0"][i], marks[_P + "a1"][i]) == \
                pytest.approx((c - 0.4 / 2 * 0.92 * 0.9,
                               c + 0.4 / 2 * 0.92 * 0.9))
            lo, hi = ("y0", "y1") if not hz else ("x0", "x1")
            assert (marks[_P + lo][i], marks[_P + hi][i]) == (vals.min(),
                                                              vals.max())
        assert marks[_P + "c"] == pytest.approx(
            [2.2, 1.8, 1.2, 0.8] if hz else [0.8, 1.2, 1.8, 2.2])


class TestStacks:
    """dash_x_stack against pandas' sums and the stacks, shares and
    baselines reckoned here."""

    _SUB = _AUTO[_AUTO["rep78"].notna()]

    def _sums(self, shift=0.0):
        t = (self._SUB.assign(v=self._SUB["price"] - shift)
             .pivot_table(index="rep78", columns="foreign", values="v",
                          aggfunc="sum", fill_value=0.0))
        return t.index.to_numpy(float), t[0].to_numpy(float), \
            t[1].to_numpy(float)

    def _frame(self, shift=0.0):
        f = _frame(self._SUB, ["price", "rep78", "foreign", "mpg"])
        f["price"] = f["price"] - shift
        return f

    def test_the_sums_stacked_from_zero(self):
        x, a, b = self._sums()
        spec = _group_spec(vars=["price"], x="rep78",
                           paint={"fill": ["#111111", "#222222"]})
        got = dr._dash_cmd_data("stackarea", self._frame(), spec)
        assert got[_P + "label"] == ["Domestic", "Foreign"]
        assert got[_P + "fill"] == ["#111111", "#222222"]
        assert got[_P + "total"] == [a.sum(), b.sum()]
        assert got[_P + "n"] == [48, 21]
        # An area's outline: its upper edge, then its lower edge back.
        assert got[_P + "xs"][0] == list(x) + list(x[::-1])
        assert got[_P + "ys"][0] == list(a) + [0.0] * 5
        assert got[_P + "ys"][1] == list(a + b) + list(a[::-1])
        assert (got[_P + "y0"], got[_P + "y1"]) == (
            [0.0, a.min()], [a.max(), (a + b).max()])
        assert sorted(got[_P + "members"][1]) == [
            100 + i for i in np.flatnonzero(self._SUB["foreign"] == 1)]
        # One row an x: each series' upper edge, value and share.
        flat = dr._dash_cmd_data("stackarea", self._frame(),
                                 dict(spec, flat=1))
        assert flat[_P + "x"] == list(x)
        assert (flat[_P + "v0"], flat[_P + "t1"]) == (list(a), list(a + b))
        assert flat[_P + "s1"] == pytest.approx(100 * b / (a + b))
        # percent: the shares stacked; reverse: the other order.
        pct = dr._dash_cmd_data("stackarea", self._frame(),
                                dict(spec, percent=1, reverse=1, flat=1))
        assert pct[_P + "t0"] == pytest.approx(100 * b / (a + b))
        assert pct[_P + "t1"] == pytest.approx([100.0] * 5)
        # A value below zero is stacked down from zero, apart from those
        # above it.
        x, a, b = self._sums(6000.0)
        neg = dr._dash_cmd_data("stackarea", self._frame(6000.0),
                                dict(spec, flat=1))
        up = np.zeros(5)
        down = np.zeros(5)
        for k, v in enumerate((a, b)):
            top = np.where(v >= 0, up + v, down)
            up, down = up + np.maximum(v, 0), down + np.minimum(v, 0)
            assert neg[_P + "t%d" % k] == pytest.approx(top)
        # The build's x are kept: a filter's rows leave an x with no row
        # at zero.  Several variables are a series each.
        kept = dr._dash_cmd_data("stackarea", self._frame(), dict(
            spec, flat=1, grid=list(x), rows=[
                100 + i for i in np.flatnonzero(
                    self._SUB["rep78"].to_numpy() >= 3)]))
        assert kept[_P + "x"] == list(x)
        assert kept[_P + "v0"][:2] == [0.0, 0.0] and kept[_P + "v0"][2] > 0
        two = dr._dash_cmd_data("stackarea", self._frame(), {
            "vars": ["price", "mpg"], "x": "rep78",
            "labels": ["Price", "Mileage"]})
        assert two[_P + "label"] == ["Price", "Mileage"]
        assert two[_P + "total"] == [float(self._SUB["price"].sum()),
                                     float(self._SUB["mpg"].sum())]

    def test_the_two_baselines(self):
        x, a, b = self._sums()
        c = self._SUB.groupby("rep78")["mpg"].sum().to_numpy(float)
        spec = {"vars": ["price", "mpg"], "x": "rep78", "over": None,
                "labels": ["p", "m"], "flat": 1}
        spec.pop("over")
        p = a + b
        sil = dr._dash_cmd_data("streamgraph", self._frame(),
                                dict(spec, baseline="silhouette"))
        # Centred: the foot at minus half the total.
        assert sil[_P + "t0"] == pytest.approx(-(p + c) / 2 + p)
        assert sil[_P + "t1"] == pytest.approx((p + c) / 2)
        wig = dr._dash_cmd_data("streamgraph", self._frame(),
                                dict(spec, baseline="wiggle"))
        # Byron and Wattenberg's: -(1 / (k + 1)) sum (k - i + 1) f_i.
        foot = -(2 * p + 1 * c) / 3
        assert wig[_P + "t0"] == pytest.approx(foot + p)
        assert wig[_P + "t1"] == pytest.approx(foot + p + c)
        # A value below zero counts as zero.
        low = dr._dash_cmd_data("streamgraph", self._frame(1e6),
                                dict(spec, baseline="silhouette"))
        assert low[_P + "v0"] == [0.0] * 5
        assert low[_P + "t1"] == pytest.approx(c / 2)

    def test_a_smooth_series_passes_through_its_values(self):
        x, a, b = self._sums()
        spec = _group_spec(vars=["price"], x="rep78", baseline="silhouette",
                           smooth=1, flat=1)
        got = dr._dash_cmd_data("streamgraph", self._frame(), spec)
        xs = np.asarray(got[_P + "x"])
        v = np.asarray(got[_P + "v0"])
        # Eight places an interval, the values at the x themselves, and
        # between two neighbours never outside them.
        assert len(xs) == 8 * 4 + 1 and list(xs[::8]) == list(x)
        assert v[::8] == pytest.approx(a)
        for j in range(4):
            part = v[8 * j:8 * j + 9]
            assert part.min() >= min(a[j], a[j + 1]) - 1e-6
            assert part.max() <= max(a[j], a[j + 1]) + 1e-6
        # The series' total is its rows', not the curve's.
        tot = dr._dash_cmd_data("streamgraph", self._frame(),
                                dict(spec, flat=0))
        assert tot[_P + "total"] == [a.sum(), b.sum()]
        assert len(tot[_P + "xs"][0]) == 2 * 33


class TestRadialBars:
    """dash_x_radialbar against pandas' statistics and the circle
    reckoned here."""

    _SUB = _AUTO[_AUTO["rep78"].notna()]
    _SPEC = {"y": "price", "over": "rep78",
             "levels": ["1", "2", "3", "4", "5"],
             "labels": ["one", "two", "three", "four", "five"],
             "otype": "num", "miss": 0, "stat": "mean", "inner": 30,
             "angle0": 90, "scale": "linear"}

    def _data(self, **over):
        frame = _frame(self._SUB, ["price", "rep78", "foreign", "mpg"])
        return dr._dash_cmd_data("radialbar", frame, dict(self._SPEC, **over))

    def test_a_bar_a_level_round_the_circle(self):
        want = self._SUB.groupby("rep78")["price"].mean()
        got = self._data(paint={"fill": ["#123456"]})
        assert got[_P + "label"] == ["one", "two", "three", "four", "five"]
        assert got[_P + "value"] == pytest.approx(want.to_numpy())
        assert got[_P + "n"] == [2, 8, 30, 18, 11]
        assert got[_P + "fill"] == ["#123456"] * 5
        assert sorted(got[_P + "members"][0]) == [
            100 + i for i in np.flatnonzero(self._SUB["rep78"] == 1)]
        # Five bars and the empty slot of the marks: six slots; a bar
        # fills four fifths of its own, clockwise from twelve o'clock.
        unit = 2 * np.pi / 6
        mid = np.pi / 2 - (np.arange(5) + 1.5) * unit
        assert got[_P + "a0"] == pytest.approx(mid - 0.4 * unit)
        assert got[_P + "a1"] == pytest.approx(mid + 0.4 * unit)
        # The scale: round marks over zero and the values, the bars from
        # the ring of zero out, between 30% of .62 and .62.
        rings = self._data(flat="rings")
        assert rings[_P + "rt"] == ["0", "2000", "4000", "6000", "8000"]
        r0 = 0.62 * 0.3
        assert rings[_P + "rr"] == pytest.approx(
            r0 + (0.62 - r0) * np.arange(5) / 4)
        assert got[_P + "r0"] == pytest.approx([r0] * 5)
        assert got[_P + "r1"] == pytest.approx(
            r0 + (0.62 - r0) * want.to_numpy() / 8000)
        # A label stands outside its bar and reads left to right.
        assert got[_P + "lx"] == pytest.approx(0.645 * np.cos(mid))
        assert got[_P + "lal"] == ["left" if np.cos(m) >= 0 else "right"
                                   for m in mid]
        assert got[_P + "la"] == pytest.approx(
            [m if np.cos(m) >= 0 else m + np.pi for m in mid])

    def test_the_statistics_the_order_and_the_scales(self):
        med = self._SUB.groupby("rep78")["mpg"].median()
        got = self._data(y="mpg", stat="median", sort=1)
        order = np.argsort(med.to_numpy(), kind="stable")
        assert got[_P + "value"] == list(med.to_numpy()[order])
        assert [s[1] for s in got[_P + "slot"]] == list(order)
        back = self._data(y="mpg", stat="median", sort=1, descending=1)
        assert back[_P + "value"] == got[_P + "value"][::-1]
        n = self._data(stat="count")
        assert n[_P + "value"] == [2, 8, 30, 18, 11]
        # sqrt: the root of the value over the root of the last mark;
        # log: the whole powers of ten round the values.
        root = self._data(stat="count", scale="sqrt", inner=0)
        marks = self._data(stat="count", scale="sqrt", inner=0, flat="rings")
        top = float(marks[_P + "rt"][-1])
        assert root[_P + "r1"] == pytest.approx(
            0.62 * np.sqrt([2, 8, 30, 18, 11]) / np.sqrt(top))
        log = self._data(stat="count", scale="log", inner=0)
        assert self._data(stat="count", scale="log", inner=0,
                          flat="rings")[_P + "rt"] == ["1", "10", "100"]
        assert log[_P + "r1"] == pytest.approx(
            0.62 * np.log10([2, 8, 30, 18, 11]) / 2)
        # A value below zero runs inward from the ring of zero.
        frame = _frame(self._SUB, ["price", "rep78"])
        frame["price"] = frame["price"] - 6000
        neg = dr._dash_cmd_data("radialbar", frame, dict(self._SPEC, inner=0))
        v = (self._SUB.groupby("rep78")["price"].mean() - 6000).to_numpy()
        ring = dr._dash_cmd_data("radialbar", frame,
                                 dict(self._SPEC, inner=0, flat="rings"))
        lo, hi = float(ring[_P + "rt"][0]), float(ring[_P + "rt"][-1])
        zero = 0.62 * (0 - lo) / (hi - lo)
        at = 0.62 * (v - lo) / (hi - lo)
        assert neg[_P + "r0"] == pytest.approx(np.minimum(zero, at))
        assert neg[_P + "r1"] == pytest.approx(np.maximum(zero, at))

    def test_groups_bands_and_kept_slots(self):
        grp = {"over": "foreign", "levels": ["0", "1"],
               "labels": ["Domestic", "Foreign"], "otype": "num", "miss": 0}
        want = self._SUB.groupby(["foreign", "rep78"])["price"].mean()
        got = self._data(group=grp, paint={"fill": ["#111111", "#222222"]})
        assert got[_P + "value"] == pytest.approx(want.to_numpy())
        assert got[_P + "group"] == ["Domestic"] * 5 + ["Foreign"] * 3
        assert got[_P + "fill"] == ["#111111"] * 5 + ["#222222"] * 3
        assert got[_P + "slot"] == [[0, 0], [0, 1], [0, 2], [0, 3], [0, 4],
                                    [1, 2], [1, 3], [1, 4]]
        # Eight bars, the marks' slot and half a slot at each of the two
        # places where the group changes.
        unit = 2 * np.pi / (8 + 1 + 1)
        assert got[_P + "a1"][0] - got[_P + "a0"][0] == pytest.approx(
            0.8 * unit)
        assert got[_P + "a0"][4] - got[_P + "a1"][5] == pytest.approx(
            0.7 * unit)
        bands = self._data(group=grp, flat="bands",
                           paint={"fill": ["#111111", "#222222"]})
        assert bands[_P + "bl"] == ["Domestic", "Foreign"]
        assert bands[_P + "bfill"] == ["#111111", "#222222"]
        assert bands[_P + "b1"][0] == pytest.approx(
            got[_P + "a1"][0] + 0.05 * unit)
        assert bands[_P + "b0"][1] == pytest.approx(
            got[_P + "a0"][7] - 0.05 * unit)
        # The build's bars are kept when the rows move: one with no row
        # has no value and no radius.
        rows = [100 + i for i in np.flatnonzero(self._SUB["foreign"] == 1)]
        kept = self._data(group=grp, slots=got[_P + "slot"], rows=rows)
        assert kept[_P + "label"] == got[_P + "label"]
        assert kept[_P + "n"] == [0, 0, 0, 0, 0, 3, 9, 9]
        assert all(v != v for v in kept[_P + "r1"][:5])
        assert kept[_P + "value"][5:] == pytest.approx(want.to_numpy()[5:])
        assert kept[_P + "a0"] == pytest.approx(got[_P + "a0"])


class TestTreemapAndWaterfall:
    """dash_x_treemap and dash_x_waterfall against pandas' sums and the
    layout's own rules."""

    _SUB = _AUTO[_AUTO["rep78"].notna()]
    _SPEC = {"y": "price", "over": "rep78",
             "levels": ["1", "2", "3", "4", "5"],
             "labels": ["one", "two", "three", "four", "five"],
             "otype": "num", "miss": 0, "stat": "sum"}
    _GRP = {"over": "foreign", "levels": ["0", "1"],
            "labels": ["Domestic", "Foreign"], "otype": "num", "miss": 0}

    def _data(self, key, shift=0.0, **over):
        frame = _frame(self._SUB, ["price", "rep78", "foreign"])
        frame["price"] = frame["price"] - shift
        return dr._dash_cmd_data(key, frame, dict(self._SPEC, **over))

    @staticmethod
    def _boxes(got):
        return np.array([got[_P + c] for c in ("x0", "x1", "y0", "y1")],
                        float).T

    def test_rectangles_in_proportion_that_fill_the_region(self):
        sums = self._SUB.groupby("rep78")["price"].sum().to_numpy(float)
        got = self._data("treemap", shape=1.5, show="name",
                         paint={"fill": ["#0072B2", "#F0E442"]})
        b = self._boxes(got)
        area = (b[:, 1] - b[:, 0]) * (b[:, 3] - b[:, 2])
        assert got[_P + "value"] == list(sums)
        assert area == pytest.approx(1.5 * sums / sums.sum())
        assert (b[:, 0].min(), b[:, 1].max(), b[:, 2].min(),
                b[:, 3].max()) == pytest.approx((0, 1.5, 0, 1))
        # No two rectangles overlap.
        for i in range(5):
            for j in range(i + 1, 5):
                wide = min(b[i, 1], b[j, 1]) - max(b[i, 0], b[j, 0])
                high = min(b[i, 3], b[j, 3]) - max(b[i, 2], b[j, 2])
                assert wide <= 1e-9 or high <= 1e-9
        # The largest is first: at the left edge, reaching the top.
        big = int(np.argmax(sums))
        assert (b[big, 0], b[big, 3]) == pytest.approx((0, 1))
        assert got[_P + "share"] == [
            "%.1f%%" % (100 * v / sums.sum()) for v in sums]
        assert got[_P + "n"] == [2, 8, 30, 18, 11]
        # A text has a rectangle with room for it, else none; it is
        # black on a light fill and white on a dark one.
        assert got[_P + "lt"][2] == "three"
        small = self._data("treemap", shape=1.5, show="name", px=[60, 40])
        assert small[_P + "lt"][0] == ""
        assert got[_P + "ink"] == ["#ffffff", "#000000", "#ffffff",
                                   "#000000", "#ffffff"]
        assert self._data("treemap", show="percent")[_P + "lt"][2] == \
            got[_P + "share"][2]
        assert set(self._data("treemap", show="none")[_P + "lt"]) == {""}
        # A value that is not above zero has no rectangle; no variable
        # counts the rows.
        mean = self._SUB.groupby("rep78")["price"].mean() - 6000
        part = self._data("treemap", shift=6000.0, stat="mean")
        assert part[_P + "label"] == [
            self._SPEC["labels"][i] for i in np.flatnonzero(mean > 0)]
        assert self._data("treemap", y="")[_P + "value"] == [2, 8, 30, 18,
                                                             11]

    def test_levels_nested_in_their_groups(self):
        sums = self._SUB.groupby(["foreign", "rep78"])["price"].sum()
        got = self._data("treemap", shape=1.5, pad=2, group=self._GRP,
                         paint={"fill": ["#111111", "#eeeeee"]})
        b = self._boxes(got)
        assert got[_P + "value"] == list(sums.to_numpy(float))
        assert got[_P + "group"] == ["Domestic"] * 5 + ["Foreign"] * 3
        assert got[_P + "fill"] == ["#111111"] * 5 + ["#eeeeee"] * 3
        # A group's rectangle is its share of the region; its levels
        # fill it less the room round it (2% of the height a side).
        tot = sums.groupby("foreign").sum().to_numpy(float)
        for lo, hi, share in ((0, 5, tot[0]), (5, 8, tot[1])):
            x0, x1 = b[lo:hi, 0].min() - .02, b[lo:hi, 1].max() + .02
            y0, y1 = b[lo:hi, 2].min() - .02, b[lo:hi, 3].max() + .02
            assert (x1 - x0) * (y1 - y0) == pytest.approx(
                1.5 * share / tot.sum())
            area = (b[lo:hi, 1] - b[lo:hi, 0]) * (b[lo:hi, 3] - b[lo:hi, 2])
            assert area / area.sum() == pytest.approx(
                sums.to_numpy(float)[lo:hi] / share)

    def test_a_waterfalls_running_total(self):
        v = (self._SUB.groupby("rep78")["price"].mean() - 6000).to_numpy()
        run = np.cumsum(v)
        got = self._data("waterfall", shift=6000.0, stat="mean",
                         order=[0, 1, 2, 3, 4], blabel="bar")
        before = np.concatenate([[0], run[:-1]])
        assert got[_P + "label"] == self._SPEC["labels"] + ["Total"]
        assert got[_P + "kind"] == [
            "fall" if x < 0 else "rise" for x in v] + ["total"]
        assert got[_P + "change"] == pytest.approx(list(v) + [run[-1]])
        assert got[_P + "lo"] == pytest.approx(
            list(np.minimum(before, run)) + [min(0, run[-1])])
        assert got[_P + "hi"] == pytest.approx(
            list(np.maximum(before, run)) + [max(0, run[-1])])
        assert got[_P + "fill"] == [
            "#E69F00" if x < 0 else "#0072B2" for x in v] + ["#999999"]
        assert got[_P + "pos"] == [1, 2, 3, 4, 5, 6]
        assert got[_P + "p0"][0] == pytest.approx(0.65)
        # A connector runs from a bar to the next at the running total.
        assert got[_P + "ky"][:5] == pytest.approx(run)
        assert (got[_P + "k0"][0], got[_P + "k1"][0]) == pytest.approx(
            (1.35, 1.65))
        assert got[_P + "ky"][5] != got[_P + "ky"][5]
        assert got[_P + "n"] == [2, 8, 30, 18, 11, 69]
        assert len(got[_P + "members"][5]) == 69
        assert got[_P + "bt"][5] == got[_P + "rtext"][5]
        assert got[_P + "by"] == got[_P + "hi"]
        # A label stands past its bar's end: the axis holds it (be), so
        # one on a bar that ends at the axis' last tick is not cut off.
        span = max(got[_P + "hi"]) - min(got[_P + "lo"])
        assert [e - y for e, y in zip(got[_P + "be"], got[_P + "by"])] \
            == pytest.approx([0.07 * span] * 6)
        bare = self._data("waterfall", order=[0, 1, 2, 3, 4])
        assert bare[_P + "be"] == bare[_P + "by"]
        lying = self._data("waterfall", order=[0, 1, 2, 3, 4],
                           blabel="bar", horizontal=1)
        span = max(lying[_P + "hi"]) - min(lying[_P + "lo"])
        assert [e - y for e, y in zip(lying[_P + "be"], lying[_P + "by"])] \
            == pytest.approx([(0.02 + 0.018 * len(t)) * span
                              for t in lying[_P + "bt"]])

    def test_subtotals_order_and_what_a_filter_keeps(self):
        v = self._SUB.groupby("rep78")["price"].sum().to_numpy(float)
        # With no order given: the levels', or by change under sort.
        got = self._data("waterfall", sort=1, descending=1, nototal=1)
        order = list(np.argsort(-v, kind="stable"))
        assert got[_P + "change"] == list(v[order])
        assert got[_P + "kind"] == ["rise"] * 5
        sub = self._data("waterfall", order=[0, 1, 2, 3, 4], subtotals=[1],
                         total_text="All", noconnect=1, paint={
                             "rise": "#111111", "total": "#222222"})
        assert sub[_P + "label"] == ["one", "two", "Subtotal", "three",
                                     "four", "five", "All"]
        assert sub[_P + "kind"][2] == "subtotal"
        assert (sub[_P + "lo"][2], sub[_P + "hi"][2]) == (0, v[:2].sum())
        assert sub[_P + "n"][2] == 10
        assert sub[_P + "fill"] == ["#111111", "#111111", "#222222",
                                    "#111111", "#111111", "#111111",
                                    "#222222"]
        assert all(k != k for k in sub[_P + "ky"])
        # The build's steps are kept: one with no row changes nothing.
        rows = [100 + i for i in np.flatnonzero(self._SUB["foreign"] == 1)]
        kept = self._data("waterfall", order=[0, 1, 2, 3, 4], rows=rows)
        f = self._SUB[self._SUB["foreign"] == 1].groupby("rep78")[
            "price"].sum().to_numpy(float)
        assert kept[_P + "change"] == [0, 0] + list(f) + [f.sum()]
        assert kept[_P + "n"] == [0, 0, 3, 9, 9, 21]
        # horizontal: the first bar at the highest place.
        lying = self._data("waterfall", order=[0, 1, 2, 3, 4], horizontal=1)
        assert lying[_P + "pos"] == [6, 5, 4, 3, 2, 1]
        assert (lying[_P + "p0"][0], lying[_P + "p1"][0]) == pytest.approx(
            (5.65, 6.35))
        assert (lying[_P + "k0"][0], lying[_P + "k1"][0]) == pytest.approx(
            (5.65, 5.35))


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

    def test_ridges_on_their_rows(self, tmp_path):
        r, fig, said = _render({"type": "ridgeline", "yvar": "mpg",
                                "xvar": "mpg", "vars": "mpg price foreign",
                                "options": dict(
                                    _DENS_OPTS, overlap="2",
                                    colors="navy")}, tmp_path)
        (p,) = _of(fig, "Patches")
        data = p.data_source.data
        assert list(data[_P + "label"]) == ["Domestic", "Foreign"]
        assert p._dash_agg_config["key"] == "ridgeline"
        assert p._dash_agg_config["spec"]["overlap"] == 2.0
        assert p._dash_agg_config["cols"] == ["mpg", "foreign", _RID]
        # color(navy): the fill and the outline (Stata's navy).
        assert p.glyph.fill_color == p.glyph.line_color == "#1a476f"
        assert fig.y_range.start <= 1 and fig.y_range.end >= 4
        assert fig.x_range.start <= min(data[_P + "x0"])
        assert [t for t, _c in p._dash_shape_hover] == [
            "foreign", "rows", "bandwidth", "median"]

    def test_violins_their_boxes_and_a_key_a_variable(self, tmp_path):
        opts = dict(_DENS_OPTS, vlist="mpg price",
                    vlabels="Mileage\tPrice")
        r, fig, said = _render({"type": "violin", "yvar": "mpg",
                                "xvar": "mpg", "vars": "mpg price foreign",
                                "options": opts}, tmp_path)
        (p,) = _of(fig, "Patches")
        segs, (dot,) = _of(fig, "Segment"), [
            x for x in _of(fig, "Scatter") if x.data_source is p.data_source]
        data = p.data_source.data
        # Two variables in two levels: four violins, the variables'
        # colours the first two safe ones (blue, orange: D139), and a
        # legend key a variable.
        assert len(data[_P + "c"]) == 4
        assert list(data[_P + "fill"]) == ["#0072B2", "#E69F00"] * 2
        assert p.glyph.fill_color == _P + "fill"
        assert [t for t, _sw in p._dash_shape_keys] == ["mpg", "price"]
        assert [sw.glyph.fill_color for _t, sw in p._dash_shape_keys] == [
            "#0072B2", "#E69F00"]
        # The box: the adjacent values thin, the quartiles thick, at the
        # violin's place; the median a dot.
        assert sorted(s_.glyph.line_width for s_ in segs) == [1.0, 4.0]
        thick = max(segs, key=lambda s_: s_.glyph.line_width).glyph
        assert (thick.x0, thick.x1, thick.y0, thick.y1) == (
            _P + "c", _P + "c", _P + "q1", _P + "q3")
        assert (dot.glyph.x, dot.glyph.y) == (_P + "c", _P + "med")
        assert p._dash_agg_config["spec"]["paint"]["fill"][:2] == [
            "#0072B2", "#E69F00"]

        # Turned, with neither box nor median, one variable: no key.
        r, fig, said = _render({"type": "violin", "yvar": "mpg",
                                "xvar": "mpg", "vars": "mpg price foreign",
                                "options": dict(
                                    _DENS_OPTS, horizontal="1", nobox="1",
                                    nomedian="1", fcolors="gs10",
                                    lcolors="black", fintensity="40",
                                    lwidth="thick")}, tmp_path)
        (p,) = _of(fig, "Patches")
        assert not _of(fig, "Segment")
        assert not [x for x in _of(fig, "Scatter")
                    if x.data_source is p.data_source]
        assert not p._dash_shape_keys
        assert p._dash_agg_config["spec"]["horizontal"] == 1
        assert p.glyph.fill_alpha == 0.4
        assert set(p.data_source.data[_P + "line"]) == {"#000000"}
        assert p.glyph.line_width > 1

    def test_an_ellipse_over_its_points(self, tmp_path):
        opts = {"over": "foreign", "olevels": "0\t1",
                "olabels": "Domestic\tForeign", "otype": "num", "omiss": "0",
                "level": "90", "mean": "0", "n": "40", "msymbol": "Oh"}
        plot = {"type": "ellipse", "yvar": "mpg", "xvar": "weight",
                "vars": "mpg weight foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (p,) = _of(fig, "Patches")
        (pts,) = [x for x in _of(fig, "Scatter") if "mpg" in x.data_source.data]
        assert p._dash_agg_config["key"] == "ellipse"
        assert p._dash_agg_config["spec"]["level"] == 90.0
        assert len(p.data_source.data[_P + "xs"][0]) == 40
        # A faint fill and a firm outline, each group's own safe colour.
        assert list(p.data_source.data[_P + "fill"]) == ["#0072B2",
                                                         "#E69F00"]
        assert p.glyph.fill_alpha == 0.2 and p.glyph.line_width == 1.5
        assert [t for t, _sw in p._dash_shape_keys] == ["Domestic",
                                                        "Foreign"]
        # The points are the layer's rows, each in its group's colour:
        # columns of the layer's own on the rows' source.
        data = pts.data_source.data
        assert pts.glyph.y == "mpg" and pts.glyph.x == _P + "ex"
        assert list(data[_P + "ex"]) == list(data["weight"])
        assert list(data[_P + "eg"]) == list(data["foreign"])
        assert pts.glyph.fill_color.transform.args["colors"] == [
            "#0072B2", "#E69F00"]
        assert pts.glyph.fill_color.field == _P + "eg"
        assert pts.glyph.fill_alpha == 0          # msymbol(Oh): hollow
        assert [t for t, _c in p._dash_shape_hover] == [
            "foreign", "rows", "level", "mean of weight", "mean of mpg"]
        # Neither points nor fill, one group: no key.
        r, fig, said = _render(dict(plot, options={
            "level": "95", "noscatter": "1", "nofill": "1",
            "lwidth": "thick", "colors": "navy"}), tmp_path)
        (p,) = _of(fig, "Patches")
        assert not [x for x in _of(fig, "Scatter")
                    if "mpg" in x.data_source.data]
        assert p.glyph.fill_alpha == 0 and p.glyph.line_width > 1.5
        assert list(p.data_source.data[_P + "line"]) == ["#1a476f"]
        assert not p._dash_shape_keys

    def test_a_strips_points_on_the_rows(self, tmp_path):
        opts = {"vlist": "mpg price", "vlabels": "Mileage\tPrice",
                "over": "foreign", "olevels": "0\t1",
                "olabels": "Domestic\tForeign", "otype": "num", "omiss": "0",
                "jitter": "50", "jitterseed": "7", "mean": "1",
                "median": "1", "msymbol": "D"}
        plot = {"type": "strip", "yvar": "mpg", "xvar": "mpg",
                "vars": "mpg price foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        pts = [x for x in _of(fig, "Scatter") if "mpg" in x.data_source.data]
        assert [(x.glyph.x, x.glyph.y) for x in pts] == [
            (_P + "sp", "mpg"), (_P + "sp_2", "price")]
        assert [x.glyph.fill_color.upper() for x in pts] == ["#0072B2",
                                                             "#E69F00"]
        # msymbol(D): dash's own diamond, as twoway scatter's.
        assert {x.glyph.marker for x in pts} == {"@dash_diamond"}
        assert pts[0].data_source is pts[1].data_source
        data = pts[0].data_source.data
        # jitter(50): within half the room of a group about its place,
        # and the same points for the same seed.
        centre = np.asarray(data["foreign"], float) + 1 - 0.2
        off = np.asarray(data[_P + "sp"]) - centre
        assert np.abs(off).max() <= 0.4 / 2 * 0.92 * 0.5
        assert np.unique(np.round(off, 9)).size == len(off) > 5
        again = _render(plot, tmp_path)[1]
        assert list([x for x in _of(again, "Scatter")
                     if "mpg" in x.data_source.data][0]
                    .data_source.data[_P + "sp"]) == list(data[_P + "sp"])
        assert [t for t, _sw in pts[0]._dash_shape_keys] == ["mpg", "price"]
        # The marks: the mean a full line, the median a dashed one,
        # counted again by the page under a filter.
        mean, med = _of(fig, "Segment")
        assert (mean.glyph.y0, med.glyph.y0) == (_P + "mean", _P + "med")
        assert (mean.glyph.x0, mean.glyph.x1) == (_P + "a0", _P + "a1")
        assert (mean.glyph.line_dash, med.glyph.line_dash) == ("solid",
                                                               "dashed")
        assert mean._dash_agg_config["key"] == "strip"
        assert mean.glyph.line_alpha == 1.0

        # Turned and stacked, no marks: the place along y, no randomness,
        # and a line that is not seen holds the groups' room for the axes.
        r, fig, said = _render(dict(plot, options=dict(
            opts, vlist="mpg", horizontal="1", stack="1", jitter="50",
            mean="0", median="0")), tmp_path)
        (p,) = [x for x in _of(fig, "Scatter") if "mpg" in x.data_source.data]
        assert (p.glyph.x, p.glyph.y) == ("mpg", _P + "sp")
        data = p.data_source.data
        alone = pd.Series(list(data["mpg"])).groupby(
            [list(data["foreign"]), list(data["mpg"])]).transform(
                "size").to_numpy() == 1
        assert np.allclose(np.asarray(data[_P + "sp"])[alone],
                           (2 - np.asarray(data["foreign"], float))[alone])
        (hold,) = _of(fig, "Segment")
        assert hold.glyph.line_alpha == 0.0
        assert not hasattr(hold, "_dash_agg_config")
        assert hold._dash_rows_hull["y"] == [_P + "y0", _P + "y1"]
        assert not p._dash_shape_keys

    def test_stacked_areas_and_their_edges(self, tmp_path):
        from bokeh.models import HoverTool
        opts = {"vlist": "mpg price", "vlabels": "Mileage\tPrice",
                "percent": "0", "reverse": "0"}
        plot = {"type": "stackarea", "yvar": "mpg", "xvar": "weight",
                "vars": "mpg price weight", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (p,) = _of(fig, "Patches")
        data = p.data_source.data
        assert list(data[_P + "label"]) == ["Mileage", "Price"]
        assert list(data[_P + "fill"]) == ["#0072B2", "#E69F00"]
        assert [t for t, _sw in p._dash_shape_keys] == ["Mileage", "Price"]
        cfg = p._dash_agg_config
        assert cfg["key"] == "stackarea" and cfg["spec"]["baseline"] == ""
        # The build's x are the grid every later count is made on.
        assert cfg["spec"]["grid"] == sorted(set(_DF["weight"]))
        # Over each area's upper edge a line that is not seen answers
        # the pointer at its x: the series, the x, its value and share.
        edges = _of(fig, "Line")
        assert [e.glyph.y for e in edges] == [_P + "t0", _P + "t1"]
        assert {e.glyph.line_alpha for e in edges} == {0.0}
        assert edges[0].data_source is edges[1].data_source
        assert edges[0]._dash_agg_config["spec"]["flat"] == 1
        assert not hasattr(edges[1], "_dash_agg_config")
        tools = [t for t in fig.tools if isinstance(t, HoverTool)]
        assert [(t.mode, t.renderers, [row[0] for row in t.tooltips],
                 t.tooltips[0][1]) for t in tools] == [
            ("vline", [edges[0]], ["series", "weight", "value", "share"],
             "Mileage"),
            ("vline", [edges[1]], ["series", "weight", "value", "share"],
             "Price")]
        assert tools[0].tooltips[2][1] == "@{%sv0}" % _P

        # dash streamgraph: centred unless a baseline is typed; percent
        # is stackarea's alone.
        r, fig, said = _render(dict(plot, type="streamgraph", options=dict(
            opts, smooth="1", percent="1")), tmp_path)
        (p,) = _of(fig, "Patches")
        spec = p._dash_agg_config["spec"]
        assert p._dash_agg_config["key"] == "streamgraph"
        assert (spec["baseline"], spec["smooth"], spec["percent"]) == (
            "silhouette", 1, 0)
        r, fig, said = _render(dict(plot, type="streamgraph", options=dict(
            opts, baseline="wiggle")), tmp_path)
        assert _of(fig, "Patches")[0]._dash_agg_config["spec"][
            "baseline"] == "wiggle"

    def test_a_donut_is_a_pie_with_a_hole(self, tmp_path):
        opts = {"gb_stats": [["sum", "price", ""]],
                "gb_over": [["foreign", {}]], "gb_flags": {}, "gb_look": {},
                "gb_opts": {"plabel": [[0, "percent", [], []]]},
                "gb_labels": {"price": "Price"},
                "gb_formats": {"price": "%8.0gc"},
                "gb_types": {"price": "int"},
                "hole": "40", "total": "1", "total_text": ""}
        plot = {"type": "donut", "yvar": "price", "xvar": "",
                "vars": "price foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (ring,) = _of(fig, "AnnularWedge")
        d = ring.data_source.data
        sums = _DF.groupby("foreign")["price"].sum().to_numpy()
        assert list(d[_P + "value"]) == list(sums)
        assert list(d[_P + "rin"]) == pytest.approx([0.4, 0.4])
        assert ring.glyph.inner_radius == _P + "rin"
        assert ring.glyph.outer_radius == _P + "rad"
        # A slice's label stands in the middle of the ring.
        far = np.hypot(np.asarray(d[_P + "lx0"], float),
                       np.asarray(d[_P + "ly0"], float))
        assert far == pytest.approx([0.7, 0.7])
        # The hole's text: the slices' total, on the first slice's row.
        # (in the variable's format, as a slice's value is written).
        assert list(d[_P + "tt"]) == [format(int(sums.sum()), ","), ""]
        assert (d[_P + "tx"][0], d[_P + "ty"][0]) == (0, 0)
        texts = [t for t in _of(fig, "Text")
                 if t.glyph.text == _P + "tt"]
        assert len(texts) == 1 and texts[0].data_source is ring.data_source
        cfg = ring._dash_agg_config["spec"]["pie"]
        assert (cfg["hole"], cfg["total"]) == (0.4, {"text": ""})
        # The slices' colours are those every viewer tells apart, not
        # the scheme's; the legend and the frame are the pie's.
        fills = ring.glyph.fill_color.transform.args["colors"]
        assert [c.upper() for c in fills[:2]] == ["#0072B2", "#E69F00"]
        assert dr._dash_layer_series(plot) == [("", "")]
        assert dr._dash_shape_row("donut") is dr._dash_shape_row("gpie")
        assert dr._dash_shape_row("scatter") is None

        # total(text) writes the text; hole(0) is the pie itself.
        r, fig, said = _render(dict(plot, options=dict(
            opts, total_text="All", hole="0")), tmp_path)
        (pie,) = _of(fig, "Wedge")
        assert list(pie.data_source.data[_P + "tt"]) == ["All", ""]
        assert not _of(fig, "AnnularWedge")

    def test_radial_bars_their_rings_and_bands(self, tmp_path):
        opts = {"stat": "mean", "over": "foreign", "olevels": "0\t1",
                "olabels": "Domestic\tForeign", "otype": "num",
                "omiss": "0", "inner": "30", "angle0": "90",
                "scale": "linear", "sort": "0", "descending": "0"}
        plot = {"type": "radialbar", "yvar": "price", "xvar": "",
                "vars": "price foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (bars,) = _of(fig, "AnnularWedge")
        d = bars.data_source.data
        means = _DF.groupby("foreign")["price"].mean().to_numpy()
        assert list(d[_P + "value"]) == pytest.approx(means)
        assert list(d[_P + "label"]) == ["Domestic", "Foreign"]
        assert set(d[_P + "fill"]) == {"#0072B2"}
        cfg = bars._dash_agg_config
        assert cfg["key"] == "radialbar"
        # The build's bars are the slots every later count keeps.
        assert cfg["spec"]["slots"] == [[0, 0], [0, 1]]
        assert [t for t, _c in bars._dash_shape_hover] == [
            "foreign", "mean of price", "rows"]
        # The rings follow the values: a source and a count of their own.
        (ring,) = _of(fig, "Arc")
        assert ring._dash_agg_config["spec"]["flat"] == "rings"
        assert ring.glyph.radius == _P + "rr"
        texts = {t.glyph.text: t for t in _of(fig, "Text")}
        assert texts[_P + "rt"].data_source is ring.data_source
        assert texts[_P + "label"].data_source is bars.data_source
        assert texts[_P + "label"].glyph.angle == _P + "la"
        # No axis is drawn round a circle.
        assert not any(ax.visible for ax in fig.xaxis + fig.yaxis)

        # group(): a band a group outside the bars, a colour and a key a
        # group.
        r, fig, said = _render(dict(plot, options=dict(
            opts, over="mpg", olevels="\t".join(
                str(int(v)) for v in sorted(_DF["mpg"])),
            olabels="\t".join(str(int(v)) for v in sorted(_DF["mpg"])),
            group="foreign", glevels="0\t1", glabels="Domestic\tForeign",
            gtype="num", gmiss="0"),
            vars="price mpg foreign"), tmp_path)
        bars, band = _of(fig, "AnnularWedge")
        assert len(bars.data_source.data[_P + "value"]) == 10
        assert list(band.data_source.data[_P + "bl"]) == [
            "Domestic", "Foreign"]
        assert [c.upper() for c in band.data_source.data[_P + "bfill"]] == [
            "#0072B2", "#E69F00"]
        assert [t for t, _sw in bars._dash_shape_keys] == [
            "Domestic", "Foreign"]

    def test_a_treemaps_rectangles_and_texts(self, tmp_path):
        opts = {"stat": "sum", "over": "foreign", "olevels": "0\t1",
                "olabels": "Domestic\tForeign", "otype": "num",
                "omiss": "0", "show": "value", "pad": "1", "shape": "1.45"}
        plot = {"type": "treemap", "yvar": "price", "xvar": "",
                "vars": "price foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (q,) = _of(fig, "Quad")
        d = q.data_source.data
        sums = _DF.groupby("foreign")["price"].sum().to_numpy()
        assert list(d[_P + "value"]) == list(sums)
        assert [c.upper() for c in d[_P + "fill"]] == ["#0072B2", "#E69F00"]
        assert q.glyph.fill_color == _P + "fill"
        cfg = q._dash_agg_config
        assert cfg["key"] == "treemap" and cfg["spec"]["show"] == "value"
        assert cfg["spec"]["px"] == [345.0 * 1.45, 345.0]
        assert [t for t, _c in q._dash_shape_hover] == [
            "foreign", "sum of price", "share", "rows"]
        (text,) = _of(fig, "Text")
        assert text.data_source is q.data_source
        assert (text.glyph.text, text.glyph.text_color) == (
            _P + "lt", _P + "ink")
        assert list(d[_P + "lt"]) == list(d[_P + "text"])
        assert not any(ax.visible for ax in fig.xaxis + fig.yaxis)
        assert q._dash_rows_hull["x"] == [_P + "x0", _P + "x1"]
        # group: a colour and a key a group; no variable: a count.
        r, fig, said = _render(dict(plot, yvar="", vars="mpg foreign",
                                    options=dict(
            opts, stat="count", over="mpg", olevels="\t".join(
                str(int(v)) for v in sorted(_DF["mpg"])),
            olabels="\t".join(str(int(v)) for v in sorted(_DF["mpg"])),
            group="foreign", glevels="0\t1", glabels="Domestic\tForeign",
            gtype="num", gmiss="0")), tmp_path)
        (q,) = [x for x in _of(fig, "Quad")
                if hasattr(x, "_dash_agg_config")]
        assert list(q.data_source.data[_P + "value"]) == [1] * 10
        assert [t for t, _sw in q._dash_shape_keys] == ["Domestic",
                                                        "Foreign"]
        assert [t for t, _c in q._dash_shape_hover][:3] == [
            "foreign", "mpg", "count"]

    def test_a_waterfalls_bars_and_connectors(self, tmp_path):
        opts = {"stat": "sum", "over": "foreign", "olevels": "0\t1",
                "olabels": "Domestic\tForeign", "otype": "num",
                "omiss": "0", "order": "1 0", "subtotals": "1",
                "nototal": "0", "noconnect": "0", "horizontal": "0",
                "total_text": "All", "blabel": "bar",
                "fallcolor": "navy"}
        plot = {"type": "waterfall", "yvar": "price", "xvar": "",
                "vars": "price foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (q,) = _of(fig, "Quad")
        d = q.data_source.data
        sums = _DF.groupby("foreign")["price"].sum().to_numpy()
        assert list(d[_P + "label"]) == ["Foreign", "Subtotal", "Domestic",
                                         "All"]
        assert list(d[_P + "run"]) == [sums[1], sums[1], sums.sum(),
                                       sums.sum()]
        assert (q.glyph.left, q.glyph.top) == (_P + "p0", _P + "hi")
        cfg = q._dash_agg_config["spec"]
        assert (cfg["order"], cfg["subtotals"]) == ([1, 0], [1])
        # Rise and fall are told apart by every viewer unless typed.
        assert cfg["paint"]["rise"].upper() == "#0072B2"
        assert cfg["paint"]["fall"].upper() != "#E69F00"
        assert cfg["paint"]["total"].upper() == "#999999"
        (joins,) = _of(fig, "Segment")
        assert (joins.glyph.x0, joins.glyph.y0) == (_P + "k0", _P + "ky")
        (text,) = _of(fig, "Text")
        assert (text.glyph.x, text.glyph.y, text.glyph.text) == (
            _P + "pos", _P + "by", _P + "bt")
        assert [t for t, _c in q._dash_shape_hover] == [
            "foreign", "sum of price", "running total", "rows"]
        assert q._dash_rows_hull["y"] == [_P + "lo", _P + "hi", _P + "be"]
        # horizontal: the bars lie; no blabel(): no text.
        r, fig, said = _render(dict(plot, options=dict(
            opts, horizontal="1", blabel="")), tmp_path)
        (q,) = _of(fig, "Quad")
        assert (q.glyph.left, q.glyph.top) == (_P + "lo", _P + "p1")
        assert not _of(fig, "Text")
        assert _of(fig, "Segment")[0].glyph.x0 == _P + "ky"

    def test_candles_their_places_and_colours(self, tmp_path):
        opts = {"open": "weight", "high": "price", "low": "mpg",
                "close": "price", "time": "mpg", "ohlc": "0", "nogaps": "0",
                "barwidth": ".6"}
        plot = {"type": "candlestick", "yvar": "price", "xvar": "mpg",
                "vars": "mpg weight price", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        (q,) = _of(fig, "Quad")
        d = q.data_source.data
        mpg = _DF["mpg"].to_numpy()
        # The least step between two periods is 1: a body is 0.6 wide.
        assert (q.glyph.left, q.glyph.right, q.glyph.top, q.glyph.bottom) \
            == (_P + "cl", _P + "cr", "weight", "price")
        assert list(d[_P + "cl"]) == pytest.approx(list(mpg - 0.3))
        assert list(d[_P + "cr"]) == pytest.approx(list(mpg + 0.3))
        # Every period closes above its opening: the colour-blind-safe
        # blue, never a green.
        assert {c.upper() for c in d[_P + "cc"]} == {"#0072B2"}
        (wick,) = _of(fig, "Segment")
        assert (wick.glyph.x0, wick.glyph.y0, wick.glyph.y1) == (
            _P + "cx", "mpg", "price")
        assert wick.data_source is q.data_source
        assert len(q._dash_shape_hover) == 5
        assert q._dash_rows_hull["y"] == ["mpg", "price"]
        # ohlc, nogaps: ticks for a body, the periods at 1, 2, ... in
        # the order of time; a close below the opening is downcolor().
        r, fig, said = _render(dict(plot, xvar="", options=dict(
            opts, open="price", close="weight", ohlc="1", nogaps="1",
            barwidth=".8", downcolor="navy")), tmp_path)
        assert not _of(fig, "Quad")
        wick, first, shut = _of(fig, "Segment")
        d = first.data_source.data
        rank = np.argsort(np.argsort(mpg)) + 1.0
        assert list(d[_P + "cx"]) == list(rank)
        assert list(d[_P + "cl"]) == pytest.approx(list(rank - 0.4))
        assert (first.glyph.x0, first.glyph.x1, first.glyph.y0) == (
            _P + "cl", _P + "cx", "price")
        assert (shut.glyph.x0, shut.glyph.x1, shut.glyph.y0) == (
            _P + "cx", _P + "cr", "weight")
        navy = dr.OptionTranslator.parse_color_alpha(
            "navy", option="downcolor")[0]
        assert set(d[_P + "cc"]) == {navy}

    def test_parallel_lines_scales_and_corners(self, tmp_path):
        opts = {"vlist": "price mpg weight", "standardize": "range",
                "reverse": "mpg", "alpha": ".5", "over": "foreign",
                "olevels": "0\t1", "olabels": "Domestic\tForeign",
                "otype": "num", "omiss": "0"}
        plot = {"type": "parallel", "yvar": "price", "xvar": "",
                "vars": "price mpg weight foreign", "options": opts}
        r, fig, said = _render(plot, tmp_path)
        lines = [s for s in _of(fig, "Segment")
                 if s.glyph.y0 == _P + "pv0" or s.glyph.y0 == _P + "pv1"]
        assert [(s.glyph.x0, s.glyph.x1, s.glyph.y0, s.glyph.y1)
                for s in lines] == [
            (1.0, 2.0, _P + "pv0", _P + "pv1"),
            (2.0, 3.0, _P + "pv1", _P + "pv2")]
        d = lines[0].data_source.data

        def unit(name):
            v = _DF[name].to_numpy()
            return (v - v.min()) / (v.max() - v.min())
        assert list(d[_P + "pv0"]) == pytest.approx(list(unit("price")))
        assert list(d[_P + "pv1"]) == pytest.approx(list(1 - unit("mpg")))
        assert [c.upper() for c in d[_P + "pcl"]] == [
            "#E69F00" if f else "#0072B2" for f in _DF["foreign"]]
        assert list(d[_P + "pgl"]) == [
            "Foreign" if f else "Domestic" for f in _DF["foreign"]]
        assert lines[0].glyph.line_alpha == 0.5
        assert [t for t, _c in lines[1]._dash_shape_hover] == [
            "foreign", "price", "mpg", "weight"]
        # A corner a row and variable, not painted, on the rows' source:
        # a box over one selects the row.
        marks = [s for s in _of(fig, "Scatter")
                 if s.data_source is lines[0].data_source
                 and str(s.glyph.y).startswith(_P + "pv")]
        assert [(m.glyph.x, m.glyph.y) for m in marks] == [
            (1.0, _P + "pv0"), (2.0, _P + "pv1"), (3.0, _P + "pv2")]
        assert all(m.glyph.fill_alpha == 0 and m.glyph.line_alpha == 0
                   and m.nonselection_glyph.fill_alpha == 0 for m in marks)
        # Each axis writes its variable's values; mpg's is upside down.
        words = _of(fig, "Text")[0].data_source.data
        assert list(words[_P + "tt"]) == [
            "3799", "7592", "11385", "14", "22", "30", "1800", "2940",
            "4080"]
        assert list(words[_P + "ty"]) == [0, .5, 1, 1, .5, 0, 0, .5, 1]
        assert not any(ax.visible for ax in fig.yaxis)
        assert [t for t, _sw in lines[0]._dash_shape_keys] == [
            "Domestic", "Foreign"]
        # The scales Stata hands on are used: by()'s panels share them.
        r, fig, said = _render(dict(plot, options=dict(
            opts, reverse="", pmin="0 0 0", pmax="20000 50 5000")),
            tmp_path)
        d = [s for s in _of(fig, "Segment")
             if s.glyph.y0 == _P + "pv0"][0].data_source.data
        assert list(d[_P + "pv0"]) == pytest.approx(
            list(_DF["price"] / 20000))
        # z: standard deviations from the mean, the y axis shown.
        r, fig, said = _render(dict(plot, options=dict(
            opts, standardize="z")), tmp_path)
        d = [s for s in _of(fig, "Segment")
             if s.glyph.y0 == _P + "pv0"][0].data_source.data
        for j, (name, sign) in enumerate((("price", 1), ("mpg", -1))):
            v = _DF[name]
            assert list(d[_P + "pv%d" % j]) == pytest.approx(
                list(sign * (v - v.mean()) / v.std()))
        assert not _of(fig, "Text") and all(ax.visible for ax in fig.yaxis)
        r, fig, said = _render(dict(plot, options=dict(
            opts, standardize="none", reverse="", over="")), tmp_path)
        seg = [s for s in _of(fig, "Segment")
               if s.glyph.y0 == _P + "pv0"][0]
        assert list(seg.data_source.data[_P + "pv2"]) == list(_DF["weight"])
        assert seg._dash_shape_keys == []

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

    def test_the_density_types_spec(self):
        m = dr.GlyphMapper()
        spec, vars_, cols = dr._dash_extra_density_spec(m, dict(
            _DENS_OPTS, vlist="mpg price", bw="2.5", n="64", common="1",
            omiss="1", weight="fw", wexp="weight"), "mpg")
        assert vars_ == ["mpg", "price"]
        assert cols == ["mpg", "price", "foreign", "weight"]
        assert spec == {
            "vars": ["mpg", "price"], "kernel": "epanechnikov", "n": 64,
            "common": 1, "bw": 2.5, "over": "foreign",
            "levels": ["0", "1"], "labels": ["Domestic", "Foreign"],
            "otype": "num", "miss": 1, "wvar": "weight",
            "wkind": "fweight"}
        # Without over() a variable is a group, named by its label.
        spec, vars_, cols = dr._dash_extra_density_spec(
            m, {"vlist": "mpg price", "vlabels": "Mileage\tPrice"}, "mpg")
        assert spec["labels"] == ["Mileage", "Price"] and "over" not in spec
        assert dr._dash_extra_list({"a": "x y\tz"}, "a") == ["x y", "z"]
        # The groups alone, as dash strip and dash ellipse read them.
        spec, vars_, cols = dr._dash_extra_group_spec(
            dict(_DENS_OPTS, vlist="mpg price"), "mpg")
        assert (vars_, cols) == (["mpg", "price"],
                                 ["mpg", "price", "foreign", ""])
        assert spec == {"vars": ["mpg", "price"], "over": "foreign",
                        "levels": ["0", "1"],
                        "labels": ["Domestic", "Foreign"], "otype": "num",
                        "miss": 0}

    def test_a_column_of_the_layers_own(self):
        from bokeh.models import ColumnDataSource
        src = ColumnDataSource({"mpg": [1.0, 2.0], _P + "sp": [0.0, 0.0]})
        assert dr._dash_extra_column(src, "eg", [3, None]) == _P + "eg"
        # Past any name the source holds.
        assert dr._dash_extra_column(src, "sp", [5, 6]) == _P + "sp_2"
        assert dr._dash_extra_column(src, "sp", [7, 8]) == _P + "sp_3"
        assert list(src.data[_P + "sp"]) == [0.0, 0.0]
        assert list(src.data[_P + "sp_2"]) == [5.0, 6.0]
        assert src.data[_P + "eg"][0] == 3.0 and np.isnan(src.data[_P + "eg"][1])
        assert dr._dash_extra_rgb("#0072B2") == "0 114 178"
        assert dr._dash_extra_list({}, "a") == []

    def test_the_look_of_series(self):
        # None typed: the safe colours in order, the outline the caller's.
        look = dr._dash_extra_look({}, 3)
        assert look == {"fill": ["#0072B2", "#E69F00", "#56B4E9"],
                        "line": None, "alpha": 0.75, "width": 1.0}
        # No red and no green among the defaults (D139).
        for c in dr._DASH_EXTRA_SAFE:
            r_, g_, b_ = (int(c[i:i + 2], 16) for i in (1, 3, 5))
            assert not (r_ > 1.5 * max(g_, b_) or g_ > 1.3 * max(r_, b_)), c
        look = dr._dash_extra_look({"colors": 'navy "255 0 0"',
                                    "fintensity": "30"}, 3)
        assert look["fill"] == look["line"] == ["#1a476f", "#ff0000",
                                                "#1a476f"]
        assert look["alpha"] == 0.3
        look = dr._dash_extra_look({"colors": "navy", "fcolors": "white",
                                    "lwidth": "thick"})
        assert (look["fill"], look["line"]) == (["#ffffff"], ["#1a476f"])
        assert look["width"] > 1.0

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
