"""The tools for exploring a graph (WP-60 60-07): overview, crosshair,
polygon select and click actions, on the built models."""

import os
import sys
import warnings

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(_HERE))
sys.path.insert(0, _HERE)

import dash_render as dr  # noqa: E402
from conftest import render_models  # noqa: E402
from server_layer_defects_helpers import _write, make_spec  # noqa: E402
from test_map import _AREAS  # noqa: E402

_SCATTER = {"type": "scatter", "yvar": "price", "xvar": "mpg", "options": {}}
_LINE = {"type": "line", "yvar": "price", "xvar": "mpg", "options": {}}


def _render(tmp_path, graph_options, plots=(_SCATTER,), build_options=None,
            second=None):
    spec = make_spec(list(plots), graph_options=graph_options,
                     build_options=build_options)
    if second is not None:
        spec["graphs"].append({"name": "g2", "graph_options": dict(
            second, name="g2"), "options": dict(second), "plots": [_LINE]})
        spec["build_options"]["registry"] = "g1 g2"
    _, sp, dp = _write(tmp_path, spec)
    dr._dash_reset_notes()
    with warnings.catch_warnings(record=True) as said:
        warnings.simplefilter("always")
        r = render_models(dr.DashRenderer(sp, dp))
    return r, [str(w.message) for w in said]


def _tools(fig, kind):
    return [t for t in fig.toolbar.tools if type(t).__name__ == kind]


class TestCrosshair:
    def test_a_graphs_own_lines_and_their_direction(self, tmp_path):
        # x: a line up the graph through the pointer, which marks a value
        # of x; y: a line across; bare, both.
        for typed, want in (({"crosshair": "crosshair"}, "both"),
                            ({"crosshair2": "x"}, "height"),
                            ({"crosshair2": "y"}, "width"),
                            ({"crosshair2": "both"}, "both")):
            r, _said = _render(tmp_path, typed)
            (tool,) = _tools(r.figures["g1"], "CrosshairTool")
            assert tool.dimensions == want, typed
        r, _said = _render(tmp_path, {})
        assert not _tools(r.figures["g1"], "CrosshairTool")

    def test_one_pair_of_lines_for_the_page(self, tmp_path):
        # Under every layout: a layout(bs: ...) page once had none.
        for layout in ("auto", "bs: g1=6 g2=6"):
            spec = make_spec([_SCATTER], graph_options={"crosshair2": "x"},
                             build_options={"crosshair": "linked",
                                            "layout": layout})
            spec["graphs"].append({"name": "g2", "plots": [_LINE],
                                   "graph_options": {"name": "g2"},
                                   "options": {}})
            spec["build_options"]["registry"] = "g1 g2"
            _, sp, dp = _write(tmp_path, spec)
            r = dr.DashRenderer(sp, dp)
            assert "dash_crosshair_line" in r.render(), layout
            a, = _tools(r.figures["g1"], "CrosshairTool")
            b, = _tools(r.figures["g2"], "CrosshairTool")
            # The graph that asked for one direction keeps it; the other
            # gets both; the two lines are the same two models on each.
            assert (a.dimensions, b.dimensions) == ("height", "both")
            assert [id(s) for s in a.overlay] == [id(s) for s in b.overlay]
            assert [s.dimension for s in a.overlay] == ["width", "height"]


class TestPolygonSelect:
    def test_it_reaches_markers_and_a_line_gets_a_note(self, tmp_path):
        r, said = _render(tmp_path, {"polyselect": "polyselect"})
        fig = r.figures["g1"]
        (tool,) = _tools(fig, "PolySelectTool")
        assert [type(x.glyph).__name__ for x in tool.renderers] == ["Scatter"]
        assert not [m for m in said if "polyselect" in m]
        r, said = _render(tmp_path, {"polyselect": "polyselect"},
                          plots=(_LINE,))
        assert not _tools(r.figures["g1"], "PolySelectTool")
        assert [m for m in said if "polyselect selects markers and areas" in m]


class TestClick:
    def test_highlight_none_and_an_address(self, tmp_path):
        # A twoway graph has no click of its own; highlight gives it one
        # that selects, as a box does.
        r, _said = _render(tmp_path, {})
        assert not _tools(r.figures["g1"], "TapTool")
        r, _said = _render(tmp_path, {"click": "highlight"})
        (tap,) = _tools(r.figures["g1"], "TapTool")
        assert tap.callback is None
        assert [type(x.glyph).__name__ for x in tap.renderers] == ["Scatter"]
        r, _said = _render(tmp_path, {"click": "filter"})
        assert len(_tools(r.figures["g1"], "TapTool")) == 1
        # open(var): the row's address, a web address alone, in a new tab.
        r, said = _render(tmp_path, {"click": "open( weight )"})
        (tap,) = _tools(r.figures["g1"], "TapTool")
        assert tap.callback.args["col"] == "weight"
        assert tap.callback.args["rows"] is not None
        assert "https?:" in tap.callback.code and "noopener" in tap.callback.code
        assert not [m for m in said if "click(open" in m]
        assert "weight" in r.figures["g1"].renderers[0].data_source.data
        r, said = _render(tmp_path, {"click": "open(nosuch)"})
        assert [m for m in said if "click(open(nosuch))" in m]

    def test_none_takes_a_shapes_click_away(self, tmp_path):
        # A map's areas select their rows at a click; none takes it away.
        area = {"type": "map", "yvar": "", "xvar": "", "vars": "",
                "options": {"wexp": "weight", "xtab": {"map": {
                    "areas": _AREAS}}}}
        r, _said = _render(tmp_path, {}, plots=(area,))
        assert len(_tools(r.figures["g1"], "TapTool")) == 1
        r, _said = _render(tmp_path, {"click": "none"}, plots=(area,))
        assert not _tools(r.figures["g1"], "TapTool")
        # A map keeps one scale across and up, so it draws no overview.
        r, said = _render(tmp_path, {"overview": "overview"}, plots=(area,))
        assert [m for m in said if "overview is not drawn on a map" in m]
        assert getattr(r.figures["g1"], "_dash_overview", None) is None

    def test_the_variable_an_address_is_read_from(self):
        assert dr._dash_tool_click_var({"click": "open(url)"}) == ["url"]
        assert dr._dash_tool_click_var({"click": " open( url ) "}) == ["url"]
        for other in ({}, {"click": "filter"}, {"click": "none"}, None):
            assert dr._dash_tool_click_var(other) == []


class TestOverview:
    def test_a_strip_of_the_graphs_layers_moves_its_view(self, tmp_path):
        r, said = _render(tmp_path, {"overview": "overview"})
        fig = r.figures["g1"]
        strip = fig._dash_overview_strip
        (tool,) = _tools(strip, "RangeTool")
        # The box is the graph's own x range; the strip's ranges are its
        # own, the whole of the graph as built.
        assert tool.x_range is fig.x_range and tool.y_range is None
        assert strip.x_range is not fig.x_range
        assert (strip.x_range.start, strip.x_range.end) == (
            fig.x_range.start, fig.x_range.end)
        # The graph's layers from their own sources: a filter moves both.
        mine = [x for x in fig.renderers if getattr(x, "glyph", None)
                is not None and not dr._dash_is_swatch(x)]
        assert [x.data_source for x in strip.renderers] == [
            x.data_source for x in mine]
        assert not any(ax.visible for ax in strip.xaxis + strip.yaxis)
        # A fifth of the graph's height by default; height() in percent.
        assert strip.height == max(40, round(fig.height * 0.20))
        assert dr._dash_tool_overview_strip(fig) == (strip, "x")
        r, said = _render(tmp_path, {"overview2": "y, height(30)"})
        fig = r.figures["g1"]
        strip = fig._dash_overview_strip
        (tool,) = _tools(strip, "RangeTool")
        assert tool.y_range is fig.y_range and tool.x_range is None
        assert strip.width == max(40, round(fig.height * 0.30))

    def test_what_it_takes_and_where_it_is_not_drawn(self, tmp_path):
        assert dr._dash_tool_words("y, height(30)") == ("y", {"height": "30"})
        assert dr._dash_tool_words("") == ("", {})
        r, _said = _render(tmp_path, {})
        fig = r.figures["g1"]
        assert getattr(fig, "_dash_overview", None) is None
        assert dr._dash_tool_overview_strip(fig) is None
        # height() is kept within 5 to 50.
        assert dr._dash_tool_overview(fig, "x, height(90)")["pct"] == 50.0
        assert dr._dash_tool_overview(fig, ", height(1)") == {
            "along": "x", "pct": 5.0}
        # Not with by(): each panel has a view of its own.
        r, said = _render(tmp_path, {"overview": "overview", "by": "foreign"})
        assert [m for m in said if "overview is not drawn with by()" in m]
        assert not any(getattr(f, "_dash_overview", None)
                       for f in r.figures.values())


class TestPlay:
    def test_what_play_takes(self):
        assert dr._dash_tool_play_spec("") == {"interval": 500, "loop": False}
        assert dr._dash_tool_play_spec("interval(100) loop") == {
            "interval": 100, "loop": True}
        assert dr._dash_tool_play_spec("LOOP") == {"interval": 500,
                                                   "loop": True}
        # interval() is kept within 50 to 10000 milliseconds.
        assert dr._dash_tool_play_spec("interval(5)")["interval"] == 50
        assert dr._dash_tool_play_spec("interval(99999)")["interval"] == 10000
        rows = dr._dash_parse_filter_raw(
            "rep78, type(slider) play(interval(100) loop) || "
            "mpg, type(slider) play || weight, type(slider) || "
            "foreign, type(dropdown) play", warn=False)
        assert [r.get("play") for r in rows] == [
            {"interval": 100, "loop": True},
            {"interval": 500, "loop": False}, None, None]

    def test_a_button_beside_its_slider_steps_it(self, tmp_path):
        r, _said = _render(tmp_path, {}, build_options={
            "filter": "mpg, type(slider) play(interval(250) loop) || "
                      "weight, type(slider)"})
        sliders = [w for w in r.filter_widgets
                   if type(w).__name__ == "Slider"]
        assert len(sliders) == 2
        btn = sliders[0]._dash_play
        assert getattr(sliders[1], "_dash_play", None) is None
        assert (type(btn).__name__, btn.label, btn.active, btn.name) == (
            "Toggle", "Play", False, "dash_play")
        (cb,) = btn.js_property_callbacks["change:active"]
        assert cb.args["slider"] is sliders[0]
        assert (cb.args["interval"], cb.args["loop"]) == (250, True)
        # A step sets the value the filter listens to as well: the
        # slider filters on release.
        assert "slider.value_throttled = v" in cb.code
        assert "change:value_throttled" in sliders[0].js_property_callbacks
        # A direct call takes the default interval.
        b2 = dr._dash_tool_play(sliders[1], {})
        (cb2,) = b2.js_property_callbacks["change:active"]
        assert (cb2.args["interval"], cb2.args["loop"]) == (500, False)
