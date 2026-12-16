"""dash map (WP-60 60-05): the projection, the polygons, the classes'
colours, and the layer the renderer builds from the filed tables."""

import math
import os
import sys
import warnings

import numpy as np
import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import _DF, _write, make_spec  # noqa: E402

_P = dr._DASH_RP + "_"
_RID = dr._ROW_ID_COLUMN
_HALF = 20037508.342789244


def _ring(x0, y0, x1, y1, clockwise=False):
    xs, ys = [x0, x1, x1, x0, x0], [y0, y0, y1, y1, y0]
    if clockwise:
        xs, ys = xs[::-1], ys[::-1]
    return np.array(xs, float), np.array(ys, float)


class TestTheProjection:
    def test_degrees_as_the_web_maps_metres(self):
        x, y = dr._dash_map_mercator([0, 180, -90], [0, 0, 0])
        assert list(x) == pytest.approx([0.0, _HALF, -_HALF / 2])
        assert list(y) == pytest.approx([0.0, 0.0, 0.0], abs=1e-6)
        # The projection is square at 85.0511 degrees, and drawn no
        # further.
        x, y = dr._dash_map_mercator([0, 0, 0], [85.0511, 89.0, -89.0])
        assert y[0] == pytest.approx(_HALF, rel=1e-5)
        assert y[1] == y[0] and y[2] == pytest.approx(-y[0])
        # y = R ln tan(pi/4 + lat/2).
        _x, y = dr._dash_map_mercator([10.0], [52.0])
        assert y[0] == pytest.approx(
            _HALF / math.pi * math.log(math.tan(math.radians(45 + 26))))

    def test_rings_their_turn_and_what_lies_inside(self):
        assert dr._dash_map_signed_area(*_ring(0, 0, 4, 2)) == pytest.approx(8.0)
        assert dr._dash_map_signed_area(
            *_ring(0, 0, 4, 2, clockwise=True)) == pytest.approx(-8.0)
        sq = _ring(0, 0, 4, 4)
        assert dr._dash_map_inside(1, 1, *sq)
        assert not dr._dash_map_inside(5, 1, *sq)
        assert not dr._dash_map_inside(-1, 3, *sq)

    def test_an_areas_parts_and_holes(self):
        outer, hole = _ring(0, 0, 4, 4), _ring(1, 1, 3, 3, clockwise=True)
        island = _ring(6, 0, 7, 1)
        lost = _ring(10, 10, 11, 11, clockwise=True)
        got = dr._dash_map_polygons([outer, hole, island, lost])
        # The ring turning the other way inside the square is its hole;
        # the island a part of its own; a ring turning the other way that
        # no part holds is drawn as a part.
        assert [len(p) for p in got] == [2, 1, 1]
        assert got[0][1] is hole and got[2][0] is lost
        assert dr._dash_map_polygons([]) == []
        # The turn that counts is the largest ring's, whichever it is.
        got = dr._dash_map_polygons([
            _ring(0, 0, 4, 4, clockwise=True), _ring(1, 1, 3, 3)])
        assert [len(p) for p in got] == [2]


class TestTheColours:
    def test_a_ramp_of_one_hue_from_light_to_dark(self):
        got = dr._dash_map_ramp(4)
        lum = [sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in got]
        assert len(set(got)) == 4 and lum == sorted(lum, reverse=True)
        assert got[0] == "#c6dbef" and got[-1] == "#08306b"
        assert dr._dash_map_class_colours("", 4) == got

    def test_a_named_palette_and_a_list_of_colours(self):
        got = dr._dash_map_class_colours("YlOrBr", 5)
        lum = [sum(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in got]
        assert len(got) == 5 and lum == sorted(lum, reverse=True)
        # Stata's colours, gone round again when the classes outnumber
        # them.
        got = dr._dash_map_class_colours("navy gold", 3)
        assert got[0] == got[2] != got[1]


def _render(options, tmp_path, build_options=None):
    plot = {"type": "map", "yvar": "", "xvar": "", "vars": "",
            "options": options}
    _, sp, dp = _write(tmp_path, make_spec([plot], build_options=build_options))
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    fig = list(r.figures.values())[0]
    return fig, [str(w.message) for w in said]


def _of(fig, kind):
    return [x for x in fig.renderers
            if type(getattr(x, "glyph", None)).__name__ == kind
            and _P + "hx0" in x.data_source.data
            and "dash_map_nodata" not in (x.tags or [])]


_OBS = [int(v) for v in _DF["weight"]]
# Three areas two degrees square from 4E 50N; the first has a hole.
_AREAS = {
    "obs": _OBS[:3], "id": [1, 2, 3], "label": ["North", "Mid", "South"],
    "label_title": "Region", "value_title": "Rate", "value": [3.0, 8.0, None],
    "text": ["3", "8", "."], "class": [0, 1, None],
    "rx": [[[4, 6, 6, 4, 4], [4.5, 4.5, 5.5, 5.5, 4.5]],
           [[6, 8, 8, 6, 6]], [[8, 10, 10, 8, 8]]],
    "ry": [[[50, 50, 52, 52, 50], [50.5, 51.5, 51.5, 50.5, 50.5]],
           [[50, 50, 52, 52, 50]], [[50, 50, 52, 52, 50]]]}
_POINTS = {"obs": _OBS[:2], "lon": [5.0, 9.0], "lat": [51.0, 51.0],
           "size_title": "People", "size": [10, 40],
           "color_title": "Kind", "color_kind": "cat",
           "color_levels": ["town", "city"], "color": ["city", "town"],
           "label_title": "Name", "label": ["Ax", "By"]}
_MAP = {"areas": _AREAS, "classes": {"labels": ["[3,5]", "(5,8]"]},
        "points": _POINTS}


class TestTheLayer:
    def test_areas_their_classes_and_points(self, tmp_path):
        fig, said = _render({"method": "quantile", "wexp": "weight",
                             "shape": "1.5", "xtab": {"map": _MAP}}, tmp_path)
        (areas,) = _of(fig, "MultiPolygons")
        (points,) = _of(fig, "Scatter")
        ad, pd_ = areas.data_source.data, points.data_source.data
        # An area's parts are polygons, the ring that turns the other
        # way a hole of the first; the corners are the projection's.
        assert [len(a) for a in ad["xs"]] == [1, 1, 1]
        assert [len(p) for p in ad["xs"][0]] == [2]
        x, y = dr._dash_map_mercator([4, 6], [50, 52])
        assert ad["xs"][0][0][0][:2] == pytest.approx(list(x))
        assert ad["ys"][0][0][0][1:3] == pytest.approx(list(y))
        # A colour a class from light to dark; no class, grey and hatched.
        ramp = dr._dash_map_ramp(2)
        assert list(ad[_P + "fill"]) == ramp + [dr._DASH_MAP_NODATA]
        # The hatching is a layer of its own, of the area with no value
        # alone: the page makes a pattern for every area of a glyph that
        # names one (BUGS.md "A map of many areas takes seconds to
        # open").  A map whose areas all hold a value has none.
        assert _P + "hatch" not in ad and areas.glyph.hatch_pattern is None
        (hatch,) = [x for x in fig.renderers
                    if "dash_map_nodata" in (x.tags or [])]
        assert hatch.glyph.hatch_pattern == "/"
        assert list(hatch.data_source.data["xs"]) == [ad["xs"][2]]
        whole = dict(_MAP, areas=dict(_AREAS, value=[3.0, 8.0, 8.0],
                                      text=["3", "8", "8"],
                                      **{"class": [0, 1, 1]}))
        wfig, _ = _render({"method": "quantile", "wexp": "weight",
                           "shape": "1.5", "xtab": {"map": whole}},
                          tmp_path)
        assert not [x for x in wfig.renderers
                    if "dash_map_nodata" in (x.tags or [])]
        assert list(ad[_P + "class"]) == ["[3,5]", "(5,8]", "No data"]
        # The key reads from the highest class down, then no data, then
        # the points' levels under their variable's name.
        assert [t for t, _s in areas._dash_shape_keys] == [
            "(5,8]", "[3,5]", "No data", "Kind: town", "Kind: city"]
        assert [t for t, _c in areas._dash_shape_hover] == [
            "Region", "Rate", "class"]
        # The points: the projection's places, sizes by the root of the
        # value from 5 to 24, a colour a level that is not the areas'.
        px, py = dr._dash_map_mercator([5.0, 9.0], [51.0, 51.0])
        assert list(pd_["x"]) == pytest.approx(list(px))
        assert list(pd_["y"]) == pytest.approx(list(py))
        assert list(pd_[_P + "px"]) == [5.0, 24.0]
        safe = dr._DASH_EXTRA_SAFE
        assert list(pd_[_P + "fill"]) == [safe[2], safe[1]]
        assert [t for t, _c in points._dash_shape_hover] == [
            "Name", "People", "Kind", "latitude", "longitude"]
        assert not any(ax.visible for ax in fig.xaxis + fig.yaxis)
        # The page fits the whole map, a margin round it, at one scale.
        box = fig._dash_fit_frame.args["box"]
        ax, ay = dr._dash_map_mercator([4, 10], [50, 52])
        assert (box[0] + box[1]) / 2 == pytest.approx((ax[0] + ax[1]) / 2)
        assert box[1] - box[0] == pytest.approx(1.06 * (ax[1] - ax[0]))
        assert box[3] - box[2] == pytest.approx(1.06 * (ay[1] - ay[0]))

    def test_areas_and_points_follow_their_rows(self, tmp_path):
        fig, said = _render({"method": "quantile", "wexp": "weight",
                             "xtab": {"map": _MAP}}, tmp_path)
        (areas,) = _of(fig, "MultiPolygons")
        (points,) = _of(fig, "Scatter")
        assert [list(m) for m in areas.data_source.data[_P + "members"]] == [
            [0], [1], [2]]
        for part in (areas, points):
            cfg = part._dash_agg_config
            assert (cfg["type"], cfg["key"]) == ("cmd", "map")
        # What a filter that keeps rows 1 and 2 leaves, as the page
        # reckons it: two areas and one point, where they were.
        got = dr._dash_net_part([1, 2], areas._dash_agg_config["spec"])
        assert got[_P + "label"] == ["Mid", "South"]
        assert got["xs"] == list(areas.data_source.data["xs"])[1:]
        got = dr._dash_net_part([1, 2], points._dash_agg_config["spec"])
        assert got[_P + "plabel"] == ["By"]
        assert areas._dash_bin_raw is not None

    def test_a_value_in_place_of_classes_and_points_alone(self, tmp_path):
        tab = {"areas": {k: v for k, v in _AREAS.items() if k != "class"}}
        fig, said = _render({"method": "continuous", "wexp": "weight",
                             "xtab": {"map": tab}}, tmp_path)
        (areas,) = _of(fig, "MultiPolygons")
        assert areas.glyph.fill_color.field == _P + "value"
        assert not getattr(areas, "_dash_shape_keys", None)
        fig, said = _render({"wexp": "weight", "map_mcolor": "navy",
                             "xtab": {"map": {"points": {
                                 "obs": _OBS[:2], "lon": [5.0, 9.0],
                                 "lat": [51.0, 51.0]}}}}, tmp_path)
        assert not _of(fig, "MultiPolygons")
        (points,) = _of(fig, "Scatter")
        d = points.data_source.data
        assert len(set(d[_P + "fill"])) == 1 and list(d[_P + "px"]) == [8.0, 8.0]
        assert [t for t, _c in points._dash_shape_hover] == [
            "latitude", "longitude"]

    def test_a_background_of_tiles_and_a_scale_bar(self, tmp_path):
        # (The build contacts no service: the reader's browser asks for
        # the tiles when the page opens.)
        fig, said = _render({"wexp": "weight", "tiles": "esri  Gray",
                             "scalebar": "1",
                             "xtab": {"map": {"areas": _AREAS}}}, tmp_path)
        (tiles,) = [x for x in fig.renderers
                    if type(x).__name__ == "TileRenderer"]
        url, credit, deepest = dr._DASH_MAP_TILES["esri gray"]
        ts = tiles.tile_source
        assert (ts.url, ts.attribution, ts.max_zoom) == (url, credit, deepest)
        assert tiles.level == "underlay"
        # Every listed service has an address of a tile and a credit.
        for name, (u, c, z) in dr._DASH_MAP_TILES.items():
            assert u.startswith("https://") and "{z}" in u and c and z, name
        # The areas let the background through.
        (areas,) = _of(fig, "MultiPolygons")
        assert areas.glyph.fill_alpha == dr._DASH_MAP_OVER_TILES
        # The bar measures metres on the ground: the projection's width
        # less its stretch at the map's middle latitude.
        bar = fig._dash_map_scalebar
        box = fig._dash_fit_frame.args["box"]
        _x, ym = dr._dash_map_mercator([0.0], [0.0])
        lat = 2 * math.atan(math.exp((box[2] + box[3]) / 2 / (_HALF / math.pi))) \
            - math.pi / 2
        assert 50.9 < math.degrees(lat) < 51.1
        assert bar.range.start == 0
        assert bar.range.end == pytest.approx((box[1] - box[0]) * math.cos(lat))
        assert bar.unit == "m" and bar in fig.center
        # Neither without its option; a service not listed draws none.
        dr._dash_reset_notes()
        fig, said = _render({"wexp": "weight", "tiles": "nosuch",
                             "xtab": {"map": {"areas": _AREAS}}}, tmp_path)
        assert not [x for x in fig.renderers
                    if type(x).__name__ == "TileRenderer"]
        assert getattr(fig, "_dash_map_scalebar", None) is None
        (areas,) = _of(fig, "MultiPolygons")
        assert areas.glyph.fill_alpha == 1.0
        assert [m for m in said if "tiles(nosuch)" in m], said

    def test_tables_not_found_and_many_corners(self, tmp_path):
        with pytest.raises(Exception, match="map's tables"):
            _render({"wexp": "weight"}, tmp_path)
        dr._dash_reset_notes()
        fig, said = _render(
            {"wexp": "weight", "xtab": {"map": {"areas": _AREAS}}}, tmp_path,
            build_options={"limits": {"map_vertices": 10}})
        assert len(_of(fig, "MultiPolygons")) == 1
        assert [m for m in said if "20 vertices" in m and "(over 10)" in m], said
