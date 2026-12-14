"""
test_filters.py
Unit tests for FilterBuilder — dropdown, slider, range filter widgets
and their CustomJS callbacks.

Tests: P2-48 through P2-55

Run with:  pytest test/test_filters.py -v
"""
import sys
import os
import html
import json
import re
import tempfile
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from dash_render import FilterBuilder, DashRenderer, _FILTER_JS

from bokeh.models import ColumnDataSource, Select, Slider, RangeSlider


# ================================================================
# Fixtures
# ================================================================

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402


@pytest.fixture
def auto_df():
    """Synthetic dataset with known values."""
    return pd.DataFrame({
        "mpg":     [18.0, 21.0, 24.0, 30.0, 16.0, 28.0],
        "weight":  [3000.0, 2500.0, 2200.0, 1900.0, 3500.0, 2100.0],
        "foreign": [0.0,    0.0,    1.0,    1.0,    0.0,    1.0],
    })


@pytest.fixture
def value_labels():
    return {"foreign": {"0": "Domestic", "1": "Foreign"}}


@pytest.fixture
def cds(auto_df):
    return ColumnDataSource(auto_df)


@pytest.fixture
def figures(cds):
    """Mock figures dict with one figure per graph name."""
    from bokeh.plotting import figure
    figs = {}
    for name in ["s1", "s2", "k1"]:
        f = figure()
        f.scatter("mpg", "weight", source=cds)
        figs[name] = f
    return figs


# ================================================================
# The saved page's document
# ================================================================
# The page inlines all of BokehJS, so its text holds every model and class
# name whatever the dashboard draws; what the page shows is the Bokeh
# document it embeds, which these read.

def _saved_page(spec, data_json):
    """Render *spec* over *data_json*; ``(renderer, the saved page)``."""
    paths = [tempfile.mkstemp(s)[1] for s in (".json", ".json", ".html")]
    try:
        with open(paths[0], "w") as f:
            json.dump(spec, f)
        with open(paths[1], "w") as f:
            json.dump(data_json, f)
        r = DashRenderer(*paths)
        page = r.render()
    finally:
        for p in paths:
            try:
                os.unlink(p)
            except OSError:
                pass
    return r, page


def _document_models(page):
    """Every model in the document the saved page embeds, by id.

    Bokeh writes the document as JSON inside ``<script
    type="application/json">`` with the markup characters escaped, and
    writes each model in full once -- ``{"type": "object", "name": ...,
    "id": ..., "attributes": {...}}`` -- and as ``{"id": ...}`` wherever
    else it is referred to.
    """
    blocks = re.findall(r'<script type="application/json"[^>]*>(.*?)</script>',
                        page, re.DOTALL)
    assert len(blocks) == 1, "the page carries %d documents" % len(blocks)
    models = {}

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "object" and "id" in node:
                models[node["id"]] = node
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(json.loads(html.unescape(blocks[0])))
    return models


def _named(models, name):
    return [m for m in models.values() if m.get("name") == name]


def _args(script):
    """A CustomJS model's args; Bokeh writes a dict as a map."""
    a = script["attributes"]["args"]
    assert a.get("type") == "map", a
    return dict(a["entries"])


def _ids(refs):
    return [r["id"] for r in refs]


def _drawn_sources(models):
    """``{figure title: [the source each of its glyph renderers draws]}``."""
    out = {}
    for fig in _named(models, "Figure"):
        title = models[fig["attributes"]["title"]["id"]]["attributes"]["text"]
        out[title] = [models[r["id"]]["attributes"]["data_source"]["id"]
                      for r in fig["attributes"].get("renderers", [])
                      if models[r["id"]].get("name") == "GlyphRenderer"]
    return out


def _three_graph_page(auto_df, filter_raw):
    """Graphs s1, s2 and k1, unlinked (each draws its own source), and the
    ``filter()`` string dash.ado writes; the saved page's models."""
    graphs = [{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                          "options": {}}],
               "graph_options": {"name": n, "title": n},
               "if_expr": "", "in_expr": ""} for n in ("s1", "s2", "k1")]
    spec = {"graphs": graphs, "kpis": [], "build_options": {
        "layout": "auto", "link": "", "theme": "", "title": "",
        "subtitle": "", "registry": "s1 s2 k1", "filter": filter_raw}}
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from conftest import make_data_json
    _r, page = _saved_page(spec, make_data_json(auto_df))
    models = _document_models(page)
    drawn = _drawn_sources(models)
    # One glyph per graph, each from a source of its own, so a source names
    # its graph.
    assert sorted(drawn) == ["k1", "s1", "s2"], drawn
    assert all(len(v) == 1 for v in drawn.values()), drawn
    assert len({v[0] for v in drawn.values()}) == 3, drawn
    return models, {k: v[0] for k, v in drawn.items()}


# ================================================================
# P2-48 — dropdown widget options match sorted unique values
# ================================================================
class TestBuildDropdown:
    def test_options_match_sorted_unique_values(self, auto_df, cds, figures):
        """P2-48: dropdown options list matches sorted unique values.

        It looked for "0.0", "0" or 0.0 among the values, and for "1.0",
        "1" or 1.0, so a list in any order, with repeats or with values of
        its own, passed -- and foreign's data order is already sorted, so no
        ordering could fail it.  Measured 24sep2026: it passed with the
        options in the order the data first shows them, and with every
        repeat kept.  It now pins the whole list, "All" first, for foreign
        and for mpg, whose data order (18 21 24 30 16 28) is not its sorted
        order.
        """
        widget, _ = FilterBuilder.build_dropdown(
            "foreign", cds, auto_df, {},
            exclude_names=[], all_figure_names=["s1", "s2"]
        )
        assert isinstance(widget, Select)
        assert [tuple(o) for o in widget.options] == [
            ("__all__", "All"), (0.0, "0"), (1.0, "1")]
        widget, _ = FilterBuilder.build_dropdown(
            "mpg", cds, auto_df, {},
            exclude_names=[], all_figure_names=["s1", "s2"]
        )
        assert [tuple(o) for o in widget.options] == [("__all__", "All")] + [
            (float(v), v) for v in ("16", "18", "21", "24", "28", "30")]

    # ----------------------------------------------------------------
    # P2-49 — dropdown uses valueLabels for display text
    # ----------------------------------------------------------------
    def test_options_use_value_labels(self, auto_df, cds, figures, value_labels):
        """P2-49: dropdown uses valueLabels for option display text.

        It passed when either label appeared anywhere among the options, so
        a label on the wrong code passed: measured 24sep2026 with the labels
        reversed, 0 reading Foreign and 1 Domestic.  Each code is now pinned
        to its own label.
        """
        widget, _ = FilterBuilder.build_dropdown(
            "foreign", cds, auto_df, value_labels,
            exclude_names=[], all_figure_names=["s1", "s2"]
        )
        assert [tuple(o) for o in widget.options] == [
            ("__all__", "All"), (0.0, "Domestic"), (1.0, "Foreign")], (
            f"Value labels not on their codes: {widget.options}"
        )

    # ----------------------------------------------------------------
    # P2-50 — "All" option always present as first entry
    # ----------------------------------------------------------------
    def test_all_option_present_first(self, auto_df, cds, figures):
        """P2-50: 'All' option is the first entry in the dropdown.

        It accepted a first label that merely held "all", or an empty one:
        measured 24sep2026, it passed with the first option's label empty.
        The first option is now pinned, and the dropdown must open on it, so
        the page opens with nothing filtered out.
        """
        widget, _ = FilterBuilder.build_dropdown(
            "foreign", cds, auto_df, {},
            exclude_names=[], all_figure_names=["s1", "s2"]
        )
        assert tuple(widget.options[0]) == ("__all__", "All"), (
            f"First option {widget.options[0]!r} should be 'All'"
        )
        assert widget.value == "__all__", widget.value

    # ----------------------------------------------------------------
    # P2-51 — dropdown CustomJS references correct CDSView for each non-excluded figure
    # ----------------------------------------------------------------
    def test_callback_references_non_excluded_figures(self, auto_df):
        """P2-51: dropdown CustomJS is created for non-excluded figures.

        This built the dropdown alone and asserted that the callback and the
        widget were not None.  The builder ignores exclude_names -- render()
        wires every callback's targets -- so it passed whatever render() did
        with a graph's source (measured 24sep2026: it passed with render()
        leaving every graph out of the callback).  It now reads the saved
        page's one filter callback: it lists the sources s1 and s2 draw
        from, each once, in the order they were registered, and with no
        exclude() it lists k1's too.
        """
        models, src = _three_graph_page(
            auto_df, "foreign, type(dropdown) exclude(k1)")
        [script] = [m for m in _named(models, "CustomJS")
                    if m["attributes"]["code"] == _FILTER_JS]
        assert _ids(_args(script)["all_graph_sources"]) == [src["s1"],
                                                            src["s2"]]
        models, src = _three_graph_page(auto_df, "foreign, type(dropdown)")
        [script] = [m for m in _named(models, "CustomJS")
                    if m["attributes"]["code"] == _FILTER_JS]
        assert _ids(_args(script)["all_graph_sources"]) == [
            src["s1"], src["s2"], src["k1"]]

    # ----------------------------------------------------------------
    # P2-52 — excluded graphs do NOT appear in dropdown CustomJS callback
    # ----------------------------------------------------------------
    def test_excluded_graph_not_in_callback(self, auto_df):
        """P2-52: excluded names are absent from filter callback targets.

        This asserted that "k1" was not a key of the dropdown callback's
        args, whose keys are the filter script's fixed parameter names
        (source, orig_source, ...), so no exclude() could ever put it there;
        and it asserted nothing at all when the callback was None.  Measured
        24sep2026: it passed with render() ignoring exclude() altogether.

        It now reads the saved page's filter callback.  The script writes
        every source in all_graph_sources, and then its `source' unless that
        is listed there or in excluded_sources; k1's source must be none of
        those it writes and must be listed as protected.  s1's and s2's are
        listed as written, so the reader sees the sources it looks for.
        test_filter_exclude.py runs the script itself and shows k1 keeping
        its rows.
        """
        models, src = _three_graph_page(
            auto_df, "foreign, type(dropdown) exclude(k1)")
        [script] = [m for m in _named(models, "CustomJS")
                    if m["attributes"]["code"] == _FILTER_JS]
        args = _args(script)
        listed = _ids(args["all_graph_sources"])
        protected = _ids(args["excluded_sources"])
        written = set(listed)
        if args["source"]["id"] not in listed + protected:
            written.add(args["source"]["id"])
        assert listed == [src["s1"], src["s2"]], (listed, src)
        assert src["k1"] not in written, (written, src)
        assert protected == [src["k1"]], (protected, src)


# ================================================================
# P2-53 — slider widget min/max match data range
# ================================================================
class TestBuildSlider:
    def test_slider_range_matches_data(self, auto_df, cds):
        """P2-53: slider min/max match data range of the variable."""
        widget, _ = FilterBuilder.build_slider(
            "mpg", cds, auto_df,
            exclude_names=[], all_figure_names=["s1", "s2"]
        )
        assert isinstance(widget, Slider)
        expected_min = float(auto_df["mpg"].min())
        expected_max = float(auto_df["mpg"].max())
        assert abs(widget.start - expected_min) < 0.01
        assert abs(widget.end   - expected_max) < 0.01

    def test_slider_initial_value_at_min(self, auto_df, cds):
        """Slider initial value should be at or near the minimum.

        At the minimum a one-sided slider (rows with mpg >= the handle)
        keeps every row, so the page opens with nothing filtered out; any
        higher and rows are hidden before anyone touches it.  This accepted
        anything in the lowest tenth of the span: measured 24sep2026, it
        passed with the handle a twentieth of the way up, at 16.7, which
        hides the car at 16 mpg.  The handle is now pinned to the minimum.
        """
        widget, _ = FilterBuilder.build_slider(
            "mpg", cds, auto_df,
            exclude_names=[], all_figure_names=["s1"]
        )
        assert (widget.start, widget.value) == (16.0, 16.0), (
            widget.start, widget.value)
        assert float(auto_df["mpg"].min()) == 16.0


# ================================================================
# P2-54 — range slider min/max match data range
# ================================================================
class TestBuildRange:
    def test_range_slider_range_matches_data(self, auto_df, cds):
        """P2-54: range slider min/max match data range."""
        widget, _ = FilterBuilder.build_range(
            "weight", cds, auto_df,
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, RangeSlider)
        expected_min = float(auto_df["weight"].min())
        expected_max = float(auto_df["weight"].max())
        assert abs(widget.start - expected_min) < 0.01
        assert abs(widget.end   - expected_max) < 0.01


# ================================================================
# P2-55 — filter CustomJS contains no un-escaped user string interpolation
# ================================================================
class TestFilterSecurity:
    def test_no_raw_user_interpolation_in_js(self, auto_df, cds):
        """P2-55: CustomJS does not directly interpolate user-controlled values.

        This caught ``(ValueError, KeyError)`` around its assertion and
        passed, so a builder that raised on the name counted as a pass that
        nobody looked at.  Measured 24sep2026: the builder refuses nothing --
        a filter() name is refused before it gets here, by
        ``_dash_parse_filter_raw`` (test_filter_label.py) -- and needs to
        refuse nothing, because every filter's callback is the one fixed
        script.  The name reaches the widget title, which Bokeh renders as
        text, and never the code.

        The builder is half the path: render() wires every callback before
        the page is written, and a name spliced into the script there passed
        every assertion on the builder's callback (measured 24sep2026).  So
        the name also goes through render(), as the data column a filter is
        over -- render() takes any column the data holds -- and every script
        in the saved page's document is the fixed one; the name is in the
        document, as the dropdown's title.
        """
        malicious_varname = "foreign; DROP TABLE users;"
        widget, callback = FilterBuilder.build_dropdown(
            malicious_varname, cds, auto_df, {},
            exclude_names=[], all_figure_names=["s1"]
        )
        _w, benign = FilterBuilder.build_dropdown(
            "foreign", cds, auto_df, {},
            exclude_names=[], all_figure_names=["s1"]
        )
        assert callback.code == _FILTER_JS == benign.code, (
            "the callback's code depends on the variable name")
        assert "DROP TABLE" not in callback.code
        assert widget.title == malicious_varname, widget.title
        # No column has that name, so there is nothing to choose but "All".
        assert [v for v, _label in widget.options] == ["__all__"]

        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from conftest import make_data_json, make_spec
        spec = make_spec([{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}])
        spec["build_options"]["filters"] = [
            {"varname": malicious_varname, "type": "dropdown",
             "exclude": [], "label": ""}]
        df = auto_df.rename(columns={"foreign": malicious_varname})
        _r, page = _saved_page(spec, make_data_json(df))
        models = _document_models(page)
        # WP-30 P1.3a: the page also carries the axes' one zoom callback,
        # fixed code too ("only _FILTER_JS" was wrong once it did).
        import dash_render as _dr
        assert sorted({m["attributes"]["code"]
                       for m in _named(models, "CustomJS")}) == sorted(
            {_FILTER_JS, _dr._DASH_AXIS_FINISH_JS + _dr._DASH_AXIS_ZOOM_JS,
             # BUGS.md 12dec2026 (a y axis's upright tick labels centred
             # on their ticks): one more fixed script.
             _dr._DASH_AXIS_LABEL_MID_JS,
             # WP-30 P1.28b: the Save as SVG action, fixed code too.
             # Flipped (WP-31 H2x): the grid-alone SVG code was wrong for
             # the top-level grid, whose Save as SVG and Save dashboard
             # write the whole dashboard, and the print hook is one more
             # fixed script; the page's models reach them only as ids.
             _dr._DASH_COMPOSITE_JS + _dr._DASH_SVG_SAVE_JS,
             _dr._DASH_COMPOSITE_JS + _dr._DASH_COMPOSITE_SAVE_JS,
             # Flipped (WP-32 D-53e): the print hook draws each tab with
             # the composite code, so the composite code comes first.
             _dr._DASH_COMPOSITE_JS + _dr._DASH_PRINT_HOOK_JS,
             # Flipped (WP-31 H2f): the set above was every script until
             # the filter row gained Reset filters, fixed code too.
             _dr._DASH_FILTER_RESET_JS,
             # Flipped (WP-31 H1): and the window error hooks, fixed code
             # too (the page's error line is an arg, never text in it).
             _dr._dash_error_hooks(_dr.Div())[0].code,
             # Flipped (WP-41 41-05, DECISIONS D66): and the width scale,
             # fixed code too (its args are models, our own property names
             # and numbers; no user text).
             _dr._DASH_WIDTH_SCALE_JS})
        assert [m["attributes"]["title"]
                for m in _named(models, "Select")] == [malicious_varname]

    def test_filter_values_are_text_and_never_code(self, auto_df, cds):
        """P2-55, restated by WP-20: a filter value holding markup reaches
        the dropdown as the text it is, and never reaches the callback code.

        This used to assert the option label was html-escaped.  BokehJS
        builds each option as ``option({value}, label)'', a DOM text node
        (bokeh 3.8.0 and 3.9.0), so the escaping only put the entities on
        screen -- a value label ``Men's'' read ``Men&#x27;s''.  The label is
        now raw; test_label_sinks.py pins that text rendering.

        The code was checked with ``"<script>" not in callback.code'', which
        a value spliced into it in any escaped form -- ``&lt;script&gt;``,
        ``\\u003cscript\\u003e`` -- passes: measured 24sep2026 with the
        options html-escaped into the builder's script.  The script is now
        the fixed one, byte for byte, in the builder and in the saved page's
        document, and the value is in the document as the option it is.
        """
        # Create a dataset with a potentially dangerous category value
        danger_df = pd.DataFrame({
            "cat": ["<script>alert(1)</script>", "normal"],
            "y":   [1.0, 2.0],
        })
        danger_cds = ColumnDataSource(danger_df)
        widget, callback = FilterBuilder.build_dropdown(
            "cat", danger_cds, danger_df, {},
            exclude_names=[], all_figure_names=["s1"]
        )
        labels = [opt[1] if isinstance(opt, (list, tuple)) else str(opt)
                  for opt in widget.options]
        assert "<script>alert(1)</script>" in labels, labels
        assert not any("&lt;" in l for l in labels), "escaped twice"
        # The callback is the fixed filter script; the value is data in its
        # args, never spliced into its code.
        assert callback.code == _FILTER_JS

        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from conftest import make_data_json, make_spec
        spec = make_spec([{"type": "scatter", "yvar": "y", "xvar": "y",
                           "options": {}}])
        spec["build_options"]["filters"] = [
            {"varname": "cat", "type": "dropdown", "exclude": [], "label": ""}]
        data = make_data_json(danger_df)
        for key in ("variableTypeIsString", "variableIsString"):
            data["StataJSON"][key]["cat"] = True
        _r, page = _saved_page(spec, data)
        models = _document_models(page)
        # WP-30 P1.3a: the page also carries the axes' one zoom callback,
        # fixed code too ("only _FILTER_JS" was wrong once it did).
        import dash_render as _dr
        assert sorted({m["attributes"]["code"]
                       for m in _named(models, "CustomJS")}) == sorted(
            {_FILTER_JS, _dr._DASH_AXIS_FINISH_JS + _dr._DASH_AXIS_ZOOM_JS,
             # BUGS.md 12dec2026 (a y axis's upright tick labels centred
             # on their ticks): one more fixed script.
             _dr._DASH_AXIS_LABEL_MID_JS,
             # WP-30 P1.28b: the Save as SVG action, fixed code too.
             # Flipped (WP-31 H2x): the grid-alone SVG code was wrong for
             # the top-level grid, whose Save as SVG and Save dashboard
             # write the whole dashboard, and the print hook is one more
             # fixed script; the page's models reach them only as ids.
             _dr._DASH_COMPOSITE_JS + _dr._DASH_SVG_SAVE_JS,
             _dr._DASH_COMPOSITE_JS + _dr._DASH_COMPOSITE_SAVE_JS,
             # Flipped (WP-32 D-53e): the print hook draws each tab with
             # the composite code, so the composite code comes first.
             _dr._DASH_COMPOSITE_JS + _dr._DASH_PRINT_HOOK_JS,
             # Flipped (WP-31 H2f): the set above was every script until
             # the filter row gained Reset filters, fixed code too.
             _dr._DASH_FILTER_RESET_JS,
             # Flipped (WP-31 H1): and the window error hooks, fixed code
             # too (the page's error line is an arg, never text in it).
             _dr._dash_error_hooks(_dr.Div())[0].code,
             # Flipped (WP-41 41-05, DECISIONS D66): and the width scale,
             # fixed code too (its args are models, our own property names
             # and numbers; no user text).
             _dr._DASH_WIDTH_SCALE_JS})
        assert [m["attributes"]["options"]
                for m in _named(models, "Select")] == [[
                    ["__all__", "All"],
                    ["<script>alert(1)</script>", "<script>alert(1)</script>"],
                    ["normal", "normal"]]]


# ================================================================
# Regression tests — empty / all-NaN data in slider and range
# ================================================================
class TestSliderEdgeCases:
    """Regression tests: build_slider and build_range must not crash on
    empty or all-NaN data."""

    def test_slider_empty_data_returns_disabled_widget(self):
        """Regression: build_slider with all-NaN values returns a disabled Slider."""
        nan_cds = ColumnDataSource({"weight": [float("nan")] * 5})
        widget, callback = FilterBuilder.build_slider(
            "weight", nan_cds, pd.DataFrame({"weight": [float("nan")] * 5}),
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, Slider)
        assert widget.disabled is True

    def test_slider_all_none_data_returns_disabled_widget(self):
        """Regression: build_slider with all-None values returns a disabled Slider."""
        none_cds = ColumnDataSource({"weight": [None, None, None]})
        widget, callback = FilterBuilder.build_slider(
            "weight", none_cds, pd.DataFrame({"weight": [None, None, None]}),
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, Slider)
        assert widget.disabled is True

    def test_range_slider_empty_data_returns_disabled_widget(self):
        """Regression: build_range with all-NaN values returns a disabled RangeSlider."""
        nan_cds = ColumnDataSource({"price": [float("nan")] * 4})
        widget, callback = FilterBuilder.build_range(
            "price", nan_cds, pd.DataFrame({"price": [float("nan")] * 4}),
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, RangeSlider)
        assert widget.disabled is True

    def test_slider_constant_data_does_not_crash(self):
        """Regression: build_slider with all-identical values must not crash.

        ``end > start'' held for a widget that opens with every row hidden:
        measured 24sep2026, it passed with the handle at the end, 3001,
        which keeps no row of weight 3000.  The widget is pinned as built:
        the value, then one unit, stepping by 1, the handle on the value.
        """
        const_cds = ColumnDataSource({"weight": [3000.0, 3000.0, 3000.0]})
        widget, callback = FilterBuilder.build_slider(
            "weight", const_cds, pd.DataFrame({"weight": [3000.0] * 3}),
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, Slider)
        # end must be strictly greater than start for Bokeh
        assert (widget.start, widget.end, widget.value, widget.step) == (
            3000.0, 3001.0, 3000.0, 1), widget

    def test_range_slider_constant_data_does_not_crash(self):
        """Regression: build_range with all-identical values must not crash.

        Pinned as built, as the slider above is: ``end > start'' passed a
        range that opens on (15001, 15001), keeping no row (measured
        24sep2026).
        """
        const_cds = ColumnDataSource({"price": [15000.0] * 5})
        widget, callback = FilterBuilder.build_range(
            "price", const_cds, pd.DataFrame({"price": [15000.0] * 5}),
            exclude_names=[], all_figure_names=["s1"]
        )
        assert isinstance(widget, RangeSlider)
        # end must be strictly greater than start for Bokeh
        assert (widget.start, widget.end, tuple(widget.value),
                widget.step) == (15000.0, 15001.0, (15000.0, 15001.0), 1), (
            widget)


# ================================================================
# Regression tests: Bug 3 & 4 — filter raw-string parsing
# ================================================================

class TestParseFilterRaw:
    """Regression tests for DashRenderer._parse_filter_raw().

    Bug 3: render() read build["filters"] (plural) but dash.ado writes
           build["filter"] (singular, raw string).  The renderer now falls
           back to parsing the raw "filter" string.

    Bug 4: full_dashboard.do passes two separate filter() options to
           dash build.  Stata's syntax can only accept one; the Mata
           pre-processor _dash_extract_filters() joins them with " || "
           before syntax runs.  The Python parser handles "||"-separated
           specs to produce two filter widgets.
    """

    def test_empty_string_returns_empty_list(self):
        result = DashRenderer._parse_filter_raw("")
        assert result == []

    def test_none_like_returns_empty_list(self):
        result = DashRenderer._parse_filter_raw('"')
        assert result == []

    def test_single_dropdown_filter(self):
        """Basic single-filter: 'foreign, type(dropdown)'."""
        result = DashRenderer._parse_filter_raw("foreign, type(dropdown)")
        assert len(result) == 1
        assert result[0]["varname"] == "foreign"
        assert result[0]["type"] == "dropdown"
        assert result[0]["exclude"] == []

    def test_single_range_filter_with_excludes(self):
        """Single range filter with exclude list."""
        result = DashRenderer._parse_filter_raw(
            "weight, type(range) exclude(h1 d1 k1 k2)"
        )
        assert len(result) == 1
        r = result[0]
        assert r["varname"] == "weight"
        assert r["type"] == "range"
        assert sorted(r["exclude"]) == ["d1", "h1", "k1", "k2"]

    def test_two_filters_joined_with_pipe(self):
        """Bug 4 regression: two filter specs joined with '||' produce two entries.

        This is what dash.ado now emits when the user writes two separate
        filter() options:
            filter(foreign, type(dropdown)) filter(weight, type(range) exclude(...))
        The Mata pre-processor joins their contents with ' || '.
        """
        raw = "foreign, type(dropdown) || weight, type(range) exclude(h1 d1 k1 k2)"
        result = DashRenderer._parse_filter_raw(raw)
        assert len(result) == 2, f"Expected 2 filter specs, got {len(result)}: {result}"
        assert result[0]["varname"] == "foreign"
        assert result[0]["type"] == "dropdown"
        assert result[1]["varname"] == "weight"
        assert result[1]["type"] == "range"
        assert sorted(result[1]["exclude"]) == ["d1", "h1", "k1", "k2"]

    def test_semicolon_separator_for_legacy_compat(self):
        """Legacy: ';' separator (server mode) also produces two entries."""
        raw = "foreign, type(dropdown); weight, type(range)"
        result = DashRenderer._parse_filter_raw(raw)
        assert len(result) == 2
        assert result[0]["varname"] == "foreign"
        assert result[1]["varname"] == "weight"

    def test_injection_in_varname_rejected(self):
        """Security: filter spec with injection characters is skipped."""
        # Semicolon and backtick are blocked
        assert DashRenderer._parse_filter_raw("`rm -rf`, type(dropdown)") == []
        # Double-underscore (Python dunder) is blocked
        assert DashRenderer._parse_filter_raw("__import__('os'), type(dropdown)") == []

    def test_invalid_varname_characters_rejected(self):
        """Security: variable names must match [A-Za-z_][A-Za-z0-9_]*."""
        result = DashRenderer._parse_filter_raw("123bad, type(dropdown)")
        assert result == []

    def test_filter_raw_used_in_render_when_filters_key_absent(self):
        """Bug 3 regression: render() must produce filter widgets when the spec
        only has build_options['filter'] (raw string) and no 'filters' list.

        Before the fix, render() read build.get('filters', []) → got [] →
        no filter widgets were ever created from Stata-generated specs.
        """
        import json, os, tempfile
        graph = {
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}, "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }
        spec = {
            "graphs": [graph],
            "kpis": [],
            "build_options": {
                "layout": "auto",
                "link": "g1",  # linked so foreign is in shared source
                "filter": "foreign, type(dropdown)",   # raw string, no "filters" key
                "theme": "default",
                "title": "",
                "subtitle": "",
                "registry": "g1",
            },
        }
        vals = [{"mpg": float(i*2), "weight": float(i*300), "foreign": float(i % 2)}
                for i in range(1, 11)]
        data_json = {"StataJSON": {
            "variableNames": ["mpg", "weight", "foreign"],
            "variableLabels": {"mpg": "mpg", "weight": "weight", "foreign": "foreign"},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {"mpg": False, "weight": False, "foreign": False},
            "values": vals,
        }}
        sp_fd, sp = tempfile.mkstemp(suffix=".json")
        dp_fd, dp = tempfile.mkstemp(suffix=".json")
        op_fd, op = tempfile.mkstemp(suffix=".html")
        try:
            with os.fdopen(sp_fd, "w") as f: json.dump(spec, f)
            with os.fdopen(dp_fd, "w") as f: json.dump(data_json, f)
            os.close(op_fd)
            r = DashRenderer(sp, dp, op)
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass

        html_str = r.render()
        # Must contain a Select widget (dropdown) because filter was parsed
        assert len(r.filter_widgets) >= 1, (
            "render() must create filter widgets from build_options['filter'] "
            "raw string; previously got 0 because it only looked at 'filters' (plural)"
        )
        # The widget itself, and the one the saved page's document holds:
        # "select" is a word the page's embedded BokehJS carries on every
        # page, so the page-text half made this pass whatever widget was
        # built (measured 24sep2026).
        assert isinstance(r.filter_widgets[0], Select), \
            "Expected a dropdown (Select) widget for foreign filter"
        import html as _html
        import re as _re
        block = _re.search(r'<script type="application/json"[^>]*>(.*?)</script>',
                           html_str, _re.DOTALL)
        assert block, "the saved page carries no Bokeh document"
        doc_text = _html.unescape(block.group(1))
        assert doc_text.count('"name":"Select"') == 1, \
            "the saved page's document holds no Select widget"


    def test_filter_widget_created_for_non_linked_graph(self):
        """Bug 7 regression: filter widgets must be created for NON-linked graphs.

        Previously, render() only included filter variables in the shared
        ColumnDataSource when link() was specified.  For unlinked graphs, the
        CDS only contained plot variables (yvar/xvar), so
        ``fvar not in fsource.data`` was True and the widget was silently skipped.
        """
        import json, os, tempfile
        graph = {
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}, "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }
        spec = {
            "graphs": [graph],
            "kpis": [],
            "build_options": {
                "layout": "auto",
                "link": "",           # NO link — non-linked graph
                "filter": "foreign, type(dropdown)",
                "theme": "default",
                "title": "",
                "subtitle": "",
                "registry": "g1",
            },
        }
        vals = [{"mpg": float(i * 2), "weight": float(i * 300), "foreign": float(i % 2)}
                for i in range(1, 11)]
        data_json = {"StataJSON": {
            "variableNames": ["mpg", "weight", "foreign"],
            "variableLabels": {"mpg": "mpg", "weight": "weight", "foreign": "foreign"},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {"mpg": False, "weight": False, "foreign": False},
            "values": vals,
        }}
        sp_fd, sp = tempfile.mkstemp(suffix=".json")
        dp_fd, dp = tempfile.mkstemp(suffix=".json")
        op_fd, op = tempfile.mkstemp(suffix=".html")
        try:
            with os.fdopen(sp_fd, "w") as f: json.dump(spec, f)
            with os.fdopen(dp_fd, "w") as f: json.dump(data_json, f)
            os.close(op_fd)
            r = DashRenderer(sp, dp, op)
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass

        render_models(r)
        # One dropdown over foreign, whose callback writes the graph's own
        # source.  ``>= 1'' passed however many widgets were built (measured
        # 24sep2026: it passed with every filter built twice).
        assert [(type(w).__name__, w.title, [tuple(o) for o in w.options])
                for w in r.filter_widgets] == [
            ("Select", "foreign", [("__all__", "All"), (0.0, "0"),
                                   (1.0, "1")])], (
            "render() must create filter widgets for non-linked graphs; "
            "filter variable 'foreign' must be included in the CDS data "
            "even when link() is not specified (Bug 7)"
        )
        [cb] = r.filter_callbacks
        assert [s is r.sources["g1"] for s in cb.args["all_graph_sources"]] \
            == [True], "the filter does not write the unlinked graph's source"


class TestFilterVarMissingFromData:
    """Bug 10 regression: filter variable absent from data JSON.

    dash.ado's _dash_build collects all_vars from graph plots and KPI vars
    before the jsonio call.  If the filter variable (e.g. 'foreign') is not
    used in any plot or KPI, it is never added to all_vars, so jsonio never
    serializes it.  The data JSON therefore lacks 'foreign', causing
    render() to silently skip the filter widget.

    The fix adds filter variable names to all_vars in _dash_build so they
    are always included in the jsonio serialization.  On the Python side,
    render() already handles missing filter vars gracefully (skip widget),
    so the Python renderer is correct — the bug is in dash.ado.

    This test verifies that render() DOES create filter widgets when the
    filter variable is present in the data JSON (the expected post-fix
    state after _dash_build is corrected).  A companion assertion checks
    that the filter widget count is 0 when the variable is absent from the
    data (the pre-fix broken state), documenting the failure mode.
    """

    def _build_renderer_with_data(self, include_foreign: bool):
        """Build a DashRenderer with or without 'foreign' in the data JSON.

        The spec uses a linked dashboard (s1 linked) with a foreign dropdown
        filter — foreign is NOT a plot variable (not in yvar/xvar), so it
        would only be present in data if _dash_build explicitly serializes it.
        """
        import json, os, tempfile

        graph = {
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}, "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "s1"},
            "if_expr": "", "in_expr": "",
        }
        spec = {
            "graphs": [graph],
            "kpis": [],
            "build_options": {
                "layout": "auto",
                "link": "s1",
                "filter": "foreign, type(dropdown)",
                "theme": "default",
                "title": "",
                "subtitle": "",
                "registry": "s1",
            },
        }

        # Build data: mpg and weight are plot vars; foreign is filter-only
        cols = {"mpg": [float(i * 2) for i in range(1, 11)],
                "weight": [float(i * 300) for i in range(1, 11)]}
        if include_foreign:
            cols["foreign"] = [float(i % 2) for i in range(1, 11)]

        var_names = list(cols.keys())
        vals = [{v: cols[v][i] for v in var_names} for i in range(10)]
        data_json = {"StataJSON": {
            "variableNames": var_names,
            "variableLabels": {v: v for v in var_names},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {v: False for v in var_names},
            "values": vals,
        }}

        sp_fd, sp = tempfile.mkstemp(suffix=".json")
        dp_fd, dp = tempfile.mkstemp(suffix=".json")
        op_fd, op = tempfile.mkstemp(suffix=".html")
        try:
            with os.fdopen(sp_fd, "w") as f: json.dump(spec, f)
            with os.fdopen(dp_fd, "w") as f: json.dump(data_json, f)
            os.close(op_fd)
            r = DashRenderer(sp, dp, op)
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass
        return r

    def test_filter_widget_created_when_var_in_data(self):
        """Filter widget IS created when filter variable appears in data JSON.

        This is the expected post-fix state: _dash_build includes 'foreign'
        in all_vars so jsonio serializes it, the data JSON has 'foreign',
        and render() creates the dropdown filter widget.
        """
        r = self._build_renderer_with_data(include_foreign=True)
        render_models(r)
        # Exactly the one dropdown over foreign, and its one callback writing
        # the linked graph's source: ``>= 1'' passed with every filter built
        # twice (measured 24sep2026).
        assert [(type(w).__name__, [tuple(o) for o in w.options])
                for w in r.filter_widgets] == [
            ("Select", [("__all__", "All"), (0.0, "0"), (1.0, "1")])], (
            "Filter widget must be created when filter variable 'foreign' "
            "is present in the data JSON.  Got 0 widgets — the filter "
            "variable must be included in the jsonio serialization."
        )
        [cb] = r.filter_callbacks
        assert [s is r.sources["s1"] for s in cb.args["all_graph_sources"]] \
            == [True], "the filter does not write the graph's source"

    def test_filter_widget_absent_when_var_missing_from_data(self):
        """Filter widget is silently skipped when filter var missing from data.

        This test documents the symptom of Bug 10: when _dash_build fails to
        add the filter variable to all_vars, it is absent from the data JSON,
        and render() skips the widget.  After the _dash_build fix, this test
        is no longer reachable in production (because _dash_build ensures the
        variable is serialized), but it documents the pre-fix failure mode.
        """
        r = self._build_renderer_with_data(include_foreign=False)
        render_models(r)
        # When 'foreign' is absent from data, Python correctly skips it
        assert len(r.filter_widgets) == 0, (
            "Filter widget must NOT be created when filter variable 'foreign' "
            "is absent from the data JSON (Python side handles gracefully by "
            "skipping; the root fix is in dash.ado _dash_build)"
        )


# ================================================================
# Regression: filter CustomJS callback must NOT pass BooleanFilter
# class as an arg (broke Bokeh 3.x JS deserialization with error
# "reference BooleanFilter isn't known").
# ================================================================
class TestFilterCallbackNoBooleanFilterClass:
    """Regression tests for Bug: BooleanFilter class passed as CustomJS arg.

    Root cause: FilterBuilder passed the Python BooleanFilter CLASS (not an
    instance) as a CustomJS arg.  Bokeh 3.x serializes it with
    {"id": "BooleanFilter"} — a model reference with no matching instance —
    causing the JS deserializer to throw "reference BooleanFilter isn't known".

    Fix: use IndexFilter instances (proper model objects) and update their
    .indices array in-place from JS instead of constructing new BooleanFilter
    objects each time.
    """

    def _make_cds(self):
        return ColumnDataSource(pd.DataFrame({
            "foreign": [0.0, 0.0, 1.0, 1.0, 0.0, 1.0],
            "mpg":     [18.0, 21.0, 24.0, 30.0, 16.0, 28.0],
        }))

    def test_dropdown_callback_no_boolean_filter_class_arg(self):
        """Dropdown callback args must NOT contain BooleanFilter class (BF-01)."""
        from bokeh.models import BooleanFilter
        cds = self._make_cds()
        _, cb = FilterBuilder.build_dropdown("foreign", cds, None, {})
        arg_vals = list(cb.args.values())
        for v in arg_vals:
            assert not (isinstance(v, type) and v is BooleanFilter), (
                "BooleanFilter CLASS must not be passed as a CustomJS arg "
                "(causes Bokeh 3.x 'reference BooleanFilter isn't known')"
            )

    def test_slider_callback_no_boolean_filter_class_arg(self):
        """Slider callback args must NOT contain BooleanFilter class (BF-02)."""
        from bokeh.models import BooleanFilter
        cds = self._make_cds()
        _, cb = FilterBuilder.build_slider("mpg", cds, None)
        arg_vals = list(cb.args.values())
        for v in arg_vals:
            assert not (isinstance(v, type) and v is BooleanFilter), (
                "BooleanFilter CLASS must not be passed as a CustomJS arg"
            )

    def test_range_callback_no_boolean_filter_class_arg(self):
        """Range callback args must NOT contain BooleanFilter class (BF-03)."""
        from bokeh.models import BooleanFilter
        cds = self._make_cds()
        _, cb = FilterBuilder.build_range("mpg", cds, None)
        arg_vals = list(cb.args.values())
        for v in arg_vals:
            assert not (isinstance(v, type) and v is BooleanFilter), (
                "BooleanFilter CLASS must not be passed as a CustomJS arg"
            )

    def test_dropdown_callback_uses_orig_data_arg(self):
        """Dropdown callback must include 'orig_source' key in args (BF-04).

        The new source.data replacement approach stores original data as a
        JSON string in orig_source to avoid Bokeh 3.x Map serialisation.
        """
        cds = self._make_cds()
        _, cb = FilterBuilder.build_dropdown("foreign", cds, None, {})
        assert "orig_source" in cb.args, (
            "Dropdown callback must have 'orig_source' key in args"
        )

    def test_dropdown_js_replaces_source_data(self):
        """Dropdown JS code must replace source.data (not update IndexFilter) (BF-05).

        The new approach replaces source.data with filtered rows, which is the
        canonical way to trigger Bokeh 3.x re-renders in standalone mode.
        """
        cds = self._make_cds()
        _, cb = FilterBuilder.build_dropdown("foreign", cds, None, {})
        code = cb.code
        assert "source.data = new_data" in code, (
            "JS code must replace source.data with filtered data"
        )
        assert "source.change.emit()" in code, (
            "JS code must call source.change.emit() after replacing data"
        )
        # Strip comments: the callback explains in prose WHY it rebuilds a
        # CDSView's BooleanFilter after shortening a source, and that
        # explanation must not be what makes this test pass or fail. The
        # requirement is that the JS does not CONSTRUCT one.
        code_only = "\n".join(
            l.split("//", 1)[0] for l in code.splitlines()
        )
        assert "new BooleanFilter" not in code_only, (
            "JS code must NOT reference BooleanFilter constructor"
        )

    def test_full_render_with_filter_no_index_filter_in_callbacks(self):
        """End-to-end: render succeeds and filter callbacks use orig_data, not IndexFilter (BF-06).

        The new source.data replacement approach stores original data in
        orig_data on each callback.  No IndexFilter instances should appear in
        filter callback args (they are no longer needed for Bokeh 3.x renders).

        The snapshot check ran with ONE filter, so "every callback holds the
        same snapshot" was true of its one callback by construction:
        measured 24sep2026, it passed with render() giving each callback a
        copy of its own.  Three filters now, one of each type so that every
        builder's callback is wired, and the saved page's document is read
        too: its three filter scripts name one snapshot between them, which
        holds every row.  (test_filter_payload_size.py measures what a copy
        per filter costs.)
        """
        from bokeh.models import IndexFilter
        n = 6
        var_names = ["mpg", "weight", "foreign"]
        vals = [{"mpg": 18.0 + i, "weight": 3000.0 - i * 100, "foreign": float(i % 2)}
                for i in range(n)]
        spec = {
            "graphs": [{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}, "if_expr": "", "in_expr": ""}],
                "graph_options": {"name": "s1"},
                "if_expr": "", "in_expr": ""
            }],
            "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "theme": "default",
                "title": "", "subtitle": "", "registry": "s1",
                # Three filter() options, joined as dash.ado joins them.
                "filter": "foreign, type(dropdown) || weight, type(range) "
                          "|| mpg, type(slider)",
            }
        }
        data_json = {"StataJSON": {
            "variableNames": var_names,
            "variableLabels": {v: v for v in var_names},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {v: False for v in var_names},
            "values": vals,
        }}
        r, page = _saved_page(spec, data_json)

        assert [type(w).__name__ for w in r.filter_widgets] == [
            "Select", "RangeSlider", "Slider"]
        assert len(r.filter_callbacks) == 3

        # Every callback must have orig_source populated. It is a shared
        # ColumnDataSource, not a JSON string: a string is written into the
        # document once per callback, so k filters meant k copies of the
        # dataset. See test_filter_payload_size.py.
        from bokeh.models import ColumnDataSource as _CDS
        _seen = set()
        for cb in r.filter_callbacks:
            assert hasattr(cb, "args"), "Filter callback must have args"
            assert "orig_source" in cb.args, (
                "Filter callback must have 'orig_source' key after render wiring"
            )
            assert isinstance(cb.args["orig_source"], _CDS), (
                "orig_source must be a ColumnDataSource, so Bokeh writes the "
                "data into the document once and refers to it by id"
            )
            orig = cb.args["orig_source"].data
            assert isinstance(orig, dict) and len(orig) > 0, (
                "orig_source must carry a non-empty snapshot"
            )
            _seen.add(id(cb.args["orig_source"]))
            # No IndexFilter instances should be in callback args
            for arg_val in cb.args.values():
                assert not isinstance(arg_val, IndexFilter), (
                    "Filter callback args must NOT contain IndexFilter instances "
                    "(new approach uses source.data replacement)"
                )
                if isinstance(arg_val, list):
                    for item in arg_val:
                        assert not isinstance(item, IndexFilter), (
                            "Filter callback args list must NOT contain IndexFilter instances"
                        )

        assert len(_seen) == 1, (
            "each callback holds its own snapshot, so the dataset is written "
            "into the document once per filter"
        )

        models = _document_models(page)
        scripts = [m for m in _named(models, "CustomJS")
                   if m["attributes"]["code"] == _FILTER_JS]
        # Flipped (ARCH-4's close): the three widgets share the page's one
        # filter callback, where each held a copy of the script.
        assert len(scripts) == 1, len(scripts)
        snapshots = {_args(s)["orig_source"]["id"] for s in scripts}
        assert len(snapshots) == 1, (
            "the page's filter script reads %d snapshots" % len(snapshots))
        data = dict(models[snapshots.pop()]["attributes"]["data"]["entries"])
        assert data["__dash_row__"] == list(range(n)), data
        assert data["mpg"] == [18.0 + i for i in range(n)], data
        # The reader finds models by name -- the script above -- and
        # finds no IndexFilter anywhere in the document.
        assert _named(models, "IndexFilter") == []


class TestFilterWiringPrimarySourceOnly:
    """Regression tests for Bug: filter IndexFilter wired to computed-glyph renderers.

    Root cause: the filter wiring loop attached IndexFilter CDSViews to ALL
    renderers in a figure, including lfit, histogram, and other computed-glyph
    renderers that use their own separate ColumnDataSources.  Applying fsource
    row-indices to a 200-point lfit source caused incorrect clipping (the fit
    line would be cut short after N_data rows instead of 200).

    Fix: only attach IndexFilter to renderers whose data_source IS the shared
    fsource; skip renderers that use separate computed sources.
    """

    def _make_scatter_lfit_spec(self):
        """Spec with one graph containing scatter + lfit layers."""
        var_names = ["mpg", "weight", "foreign"]
        vals = [{"mpg": 18.0 + i, "weight": 3000.0 - i * 50,
                 "foreign": float(i % 2)} for i in range(10)]
        spec = {
            "graphs": [{
                "plots": [
                    {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                     "options": {}, "if_expr": "", "in_expr": ""},
                    {"type": "lfit", "yvar": "mpg", "xvar": "weight",
                     "options": {}, "if_expr": "", "in_expr": ""},
                ],
                "graph_options": {"name": "s1"},
                "if_expr": "", "in_expr": ""
            }],
            "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "theme": "default",
                "title": "", "subtitle": "", "registry": "s1",
                "filter": "foreign, type(dropdown)",
            }
        }
        data_json = {"StataJSON": {
            "variableNames": var_names,
            "variableLabels": {v: v for v in var_names},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {v: False for v in var_names},
            "values": vals,
        }}
        return spec, data_json

    def test_orig_data_populated_in_callbacks_bf07(self):
        """BF-07: After render, filter callbacks must have orig_data populated with source data.

        The new source.data replacement approach stores the full original data
        in orig_data on each callback.  No IndexFilter instances should be
        wired to computed-glyph renderers (lfit, histogram, etc.) because
        the new approach does not use CDSView/IndexFilter at all.
        """
        import tempfile, json, os
        from bokeh.models import IndexFilter
        spec, data_json = self._make_scatter_lfit_spec()
        sp, dp, op = [tempfile.mkstemp(s)[1] for s in (".json", ".json", ".html")]
        try:
            with open(sp, "w") as f: json.dump(spec, f)
            with open(dp, "w") as f: json.dump(data_json, f)
            r = DashRenderer(sp, dp, op)
            render_models(r)
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass

        fsource = r.sources.get("s1")
        assert fsource is not None, "Expected source 's1' to exist"

        # Every filter callback must have orig_source populated from fsource.
        # ``> 0'' callbacks passed however many were built, and the snapshot
        # was checked by its column NAMES only (``len(orig)'' counts
        # columns): measured 24sep2026, this passed with every filter built
        # twice, and with a snapshot holding the first five rows of ten.  One
        # callback now, and a snapshot holding the source's data, every row.
        assert len(r.filter_callbacks) == 1, len(r.filter_callbacks)
        assert sorted(fsource.data) == [
            "__dash_row__", "foreign", "mpg", "weight"], list(fsource.data)
        for cb in r.filter_callbacks:
            assert hasattr(cb, "args"), "Callback must have args"
            assert "orig_source" in cb.args, (
                "Callback must have 'orig_source' key populated by render wiring"
            )
            # A shared ColumnDataSource, not a JSON string -- see
            # test_filter_payload_size.py.
            orig = cb.args["orig_source"].data
            assert isinstance(orig, dict) and len(orig) > 0, (
                "orig_source must carry a non-empty snapshot"
            )
            # orig_data must hold the source's columns, with its data
            for col in fsource.data:
                assert col in orig, (
                    f"orig_source must contain column '{col}' from fsource"
                )
                assert [float(v) for v in orig[col]] == [
                    float(v) for v in fsource.data[col]], (
                    f"orig_source's '{col}' is not the source's data"
                )

        # No IndexFilter instances should appear in callback args
        # (the new approach does not wire IndexFilter to any renderers)
        for cb in r.filter_callbacks:
            for arg_val in cb.args.values():
                assert not isinstance(arg_val, IndexFilter), (
                    "Filter callback args must NOT contain IndexFilter instances "
                    "(new source.data replacement approach does not use IndexFilter)"
                )
                if isinstance(arg_val, list):
                    for item in arg_val:
                        assert not isinstance(item, IndexFilter), (
                            "Filter callback args list must NOT contain IndexFilter instances"
                        )

    def test_dropdown_float_values_normalized_bf08(self):
        """BF-08: dropdown option values must normalize '0.0' → '0' for JS match."""
        cds = ColumnDataSource(pd.DataFrame({
            "foreign": [0.0, 0.0, 1.0, 1.0, 0.0, 1.0],
            "mpg":     [18.0, 21.0, 24.0, 30.0, 16.0, 28.0],
        }))
        widget, _ = FilterBuilder.build_dropdown("foreign", cds, None, {})
        option_values = [
            o[0] if isinstance(o, (list, tuple)) else str(o)
            for o in widget.options
        ]
        # GAPS2 X1: a numeric column's options are the numbers themselves,
        # compared as numbers in both twins (no text normalisation).
        assert option_values == ["__all__", 0.0, 1.0], option_values

    def test_dropdown_float_with_labels_normalized_bf09(self):
        """BF-09: dropdown with value labels uses normalized key for label lookup."""
        cds = ColumnDataSource(pd.DataFrame({
            "foreign": [0.0, 0.0, 1.0, 1.0],
        }))
        vlabels = {"0": "Domestic", "1": "Foreign"}
        widget, _ = FilterBuilder.build_dropdown("foreign", cds, None, vlabels)
        option_labels = [
            o[1] if isinstance(o, (list, tuple)) else str(o)
            for o in widget.options
        ]
        combined = " ".join(option_labels)
        assert "Domestic" in combined, (
            "Value label 'Domestic' must appear when key '0' is in vlabels"
        )
        assert "Foreign" in combined, (
            "Value label 'Foreign' must appear when key '1' is in vlabels"
        )


class TestValueLabelPipelineRegression:
    """Regression tests: value labels must appear in dropdown options produced
    by the full render() pipeline, not just in build_dropdown() directly.

    Bug: render() built vlabels via self.value_labels.get(labelset, {}) where
    labelset = value_label_names["foreign"] = "origin".  When valueLabels was
    keyed by variable name ("foreign") rather than label-set name ("origin"),
    the lookup returned {} and options showed raw numeric codes instead of
    human-readable labels.
    """

    def _make_render(self, value_labels_key: str) -> "DashRenderer":
        """Return a rendered DashRenderer with foreign dropdown filter.

        Args:
            value_labels_key: the key used in valueLabels dict —
                              "origin"  = standard Stata format (label set name)
                              "foreign" = variable-name-keyed format (demo scripts)
        """
        import tempfile
        graph = {
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                        "options": {}}],
            "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }
        spec = {
            "graphs": [graph],
            "kpis": [],
            "build_options": {
                "layout": "auto",
                "link": "g1",
                "filters": [{"varname": "foreign", "type": "dropdown",
                              "label": "Car Origin", "exclude": []}],
                "theme": "default",
                "title": "", "subtitle": "", "registry": "",
            },
        }
        vals = [{"mpg": float(i * 2), "weight": float(i * 300),
                 "foreign": float(i % 2)}
                for i in range(1, 11)]
        data_json = {"StataJSON": {
            "variableNames": ["mpg", "weight", "foreign"],
            "variableLabels": {"mpg": "mpg", "weight": "weight",
                               "foreign": "Car type"},
            "valueLabels":    {value_labels_key: {"0": "Domestic", "1": "Foreign"}},
            "valueLabelNames": {"foreign": "origin"},
            "variableTypeIsString": {"mpg": False, "weight": False,
                                     "foreign": False},
            "values": vals,
        }}
        sp_fd, sp = tempfile.mkstemp(suffix=".json")
        dp_fd, dp = tempfile.mkstemp(suffix=".json")
        op_fd, op = tempfile.mkstemp(suffix=".html")
        try:
            with os.fdopen(sp_fd, "w") as f: json.dump(spec, f)
            with os.fdopen(dp_fd, "w") as f: json.dump(data_json, f)
            os.close(op_fd)
            r = DashRenderer(sp, dp, op)
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass
        render_models(r)
        return r

    def _option_labels(self, r: "DashRenderer") -> list:
        assert r.filter_widgets, "No filter widgets built"
        widget = r.filter_widgets[0]
        return [
            o[1] if isinstance(o, (list, tuple)) else str(o)
            for o in widget.options
        ]

    def test_value_labels_shown_when_keyed_by_labelset_name(self):
        """BF-10a: value labels appear when valueLabels keyed by label-set name
        (standard Stata format: {"origin": {"0": "Domestic", ...}})."""
        r = self._make_render("origin")
        labels = self._option_labels(r)
        combined = " ".join(labels)
        assert "Domestic" in combined, (
            f"Expected 'Domestic' in dropdown labels (keyed by labelset). Got: {labels}"
        )
        assert "Foreign" in combined, (
            f"Expected 'Foreign' in dropdown labels (keyed by labelset). Got: {labels}"
        )

    def test_value_labels_shown_when_keyed_by_varname(self):
        """BF-10b: value labels appear when valueLabels keyed by variable name
        ({"foreign": {"0": "Domestic", ...}}) — regression for demo scripts."""
        r = self._make_render("foreign")
        labels = self._option_labels(r)
        combined = " ".join(labels)
        assert "Domestic" in combined, (
            f"Expected 'Domestic' in dropdown labels (keyed by varname). Got: {labels}"
        )
        assert "Foreign" in combined, (
            f"Expected 'Foreign' in dropdown labels (keyed by varname). Got: {labels}"
        )

    def test_no_raw_numeric_values_in_labels(self):
        """BF-10c: raw numeric codes ('0', '1') must not appear as displayed
        labels when value labels are defined for the variable.

        The loop below ran over whatever categories the dropdown listed, so
        a dropdown listing none passed it: measured 24sep2026 with no
        category built.  The labels it walks are now pinned first.
        """
        for key in ("origin", "foreign"):
            r = self._make_render(key)
            labels = self._option_labels(r)
            assert labels == ["All", "Domestic", "Foreign"], (key, labels)
            # Exclude the hidden value portion — only check display labels
            non_all = [l for l in labels if l != "All"]
            assert len(non_all) == 2, non_all
            for lbl in non_all:
                assert lbl not in ("0", "1", "0.0", "1.0"), (
                    f"Raw numeric code '{lbl}' must not appear as a display label "
                    f"when value labels are defined (key='{key}'). All labels: {labels}"
                )


# ================================================================
# Regression tests: BUG-1, BUG-2 — filter widget label forwarding
# ================================================================

class TestFilterWidgetLabels:
    """BUG-1/BUG-2 regression: filter widget titles must use the human-readable
    label from the filter spec, not the raw variable name."""

    def _make_source(self, data_dict):
        from bokeh.models import ColumnDataSource
        return ColumnDataSource(data_dict)

    def test_build_range_uses_label_not_varname(self):
        """BUG-1: build_range title must come from label= parameter."""
        src = self._make_source({"weight": [2000.0, 2500.0, 3000.0, 3500.0]})
        widget, _ = FilterBuilder.build_range(
            "weight", src, label="Vehicle Weight"
        )
        assert "Vehicle Weight" in widget.title, (
            f"RangeSlider title should contain label text 'Vehicle Weight', got: {widget.title!r}"
        )
        assert widget.title != "weight", (
            "RangeSlider title must not be the raw variable name when label is provided"
        )

    def test_build_range_falls_back_to_varname_when_no_label(self):
        """BUG-1b: build_range without label= falls back to safe variable name."""
        src = self._make_source({"weight": [2000.0, 2500.0, 3000.0]})
        widget, _ = FilterBuilder.build_range("weight", src)
        assert "weight" in widget.title

    def test_build_slider_uses_label_not_varname(self):
        """BUG-2a: build_slider title must come from label= parameter."""
        src = self._make_source({"mpg": [15.0, 20.0, 25.0, 30.0]})
        widget, _ = FilterBuilder.build_slider("mpg", src, label="Miles per Gallon")
        assert "Miles per Gallon" in widget.title, (
            f"Slider title should contain label 'Miles per Gallon', got: {widget.title!r}"
        )

    def test_build_dropdown_uses_label_not_varname(self):
        """BUG-2b: build_dropdown title must come from label= parameter."""
        src = self._make_source({"foreign": [0.0, 1.0, 0.0, 1.0]})
        widget, _ = FilterBuilder.build_dropdown(
            "foreign", src, label="Car Origin"
        )
        assert "Car Origin" in widget.title, (
            f"Select title should contain label 'Car Origin', got: {widget.title!r}"
        )

    def test_render_passes_label_to_filter_widgets(self):
        """BUG-2 integration: render() must forward fc['label'] to filter builders."""
        import json, tempfile, os
        vals = [{"mpg": float(20+i), "weight": float(2000+i*100)} for i in range(10)]
        data = {"StataJSON": {
            "variableNames": ["mpg", "weight"],
            "variableLabels": {"mpg": "mpg", "weight": "weight"},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {"mpg": False, "weight": False},
            "values": vals,
        }}
        spec = {
            "graphs": [{"plots": [{"type": "scatter", "yvar": "mpg",
                                    "xvar": "weight", "options": {}}],
                         "graph_options": {"name": "g1"}, "if_expr": "", "in_expr": ""}],
            "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "theme": "default",
                "title": "", "subtitle": "", "registry": "g1",
                "filters": [{"varname": "weight", "type": "slider",
                              "label": "Vehicle Weight"}],
            },
        }
        sp, dp, op = [tempfile.mkstemp(s)[1] for s in (".json", ".json", ".html")]
        try:
            with open(sp, "w") as f: json.dump(spec, f)
            with open(dp, "w") as f: json.dump(data, f)
            dr = DashRenderer(sp, dp, op)
            render_models(dr)
            titles = [w.title for w in dr.filter_widgets]
            assert any("Vehicle Weight" in t for t in titles), (
                f"Expected a widget with title containing 'Vehicle Weight'. Got: {titles}"
            )
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass

    # ==================================================================
    # Regression tests — Stata variable-label fallback for filter titles
    # (added after the user reported `filter(rep78, type(dropdown))`
    # showing "rep78" instead of the variable label "Repair record 1978".)
    # ==================================================================

    def _build_renderer_with_filter(self, var_label, explicit_label=""):
        """Helper: build a DashRenderer with one dropdown filter on rep78.

        var_label      — variableLabels["rep78"] in the data JSON
        explicit_label — if non-empty, becomes the filter's label() option
        """
        import json, tempfile, os
        vals = [{"mpg": float(20 + i),
                 "weight": float(2000 + i * 100),
                 "rep78":  float((i % 5) + 1)} for i in range(10)]
        data = {"StataJSON": {
            "variableNames": ["mpg", "weight", "rep78"],
            "variableLabels": {"mpg": "Mileage (mpg)",
                                "weight": "Weight (lbs.)",
                                "rep78": var_label},
            "valueLabels": {}, "valueLabelNames": {},
            "variableTypeIsString": {"mpg": False, "weight": False, "rep78": False},
            "values": vals,
        }}
        fc = {"varname": "rep78", "type": "dropdown"}
        if explicit_label:
            fc["label"] = explicit_label
        spec = {
            "graphs": [{"plots": [{"type": "scatter", "yvar": "mpg",
                                    "xvar": "weight", "options": {}}],
                         "graph_options": {"name": "g1"}, "if_expr": "", "in_expr": ""}],
            "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "theme": "default",
                "title": "", "subtitle": "", "registry": "g1",
                "filters": [fc],
            },
        }
        sp, dp, op = [tempfile.mkstemp(s)[1] for s in (".json", ".json", ".html")]
        try:
            with open(sp, "w") as f: json.dump(spec, f)
            with open(dp, "w") as f: json.dump(data, f)
            dr = DashRenderer(sp, dp, op)
            render_models(dr)
            return [w.title for w in dr.filter_widgets]
        finally:
            for p in (sp, dp, op):
                try: os.unlink(p)
                except OSError: pass

    def test_filter_falls_back_to_variable_label(self):
        """REGRESSION: filter dropdown uses the Stata variable label as title."""
        titles = self._build_renderer_with_filter(var_label="Repair record 1978")
        assert any("Repair record 1978" in t for t in titles), (
            f"Expected widget title to use Stata variable label; got {titles}"
        )
        assert not any(t == "rep78" for t in titles), (
            "Filter widget title must not be the bare variable name when a "
            "variable label exists"
        )

    def test_filter_falls_back_to_varname_when_no_label(self):
        """REGRESSION: missing variable label → falls back to variable name."""
        titles = self._build_renderer_with_filter(var_label="")
        assert any("rep78" in t for t in titles), (
            f"Expected widget title to fall back to variable name; got {titles}"
        )

    def test_explicit_filter_label_overrides_variable_label(self):
        """REGRESSION: explicit label() option wins over Stata variable label."""
        titles = self._build_renderer_with_filter(
            var_label="Repair record 1978",
            explicit_label="Repairs",
        )
        assert any("Repairs" in t for t in titles), (
            f"Explicit label should override variable label; got {titles}"
        )
        assert not any("Repair record 1978" in t for t in titles), (
            "Variable label should not appear when explicit label is provided"
        )


# ================================================================
# TEST-2: Filter edge-case tests
# FC-01 through FC-04
# ================================================================

class TestFilterEdgeCases:
    """FC-01 through FC-04: filter builders must handle unusual data gracefully."""

    def _src(self, data_dict):
        return ColumnDataSource(data_dict)

    def test_fc01_dropdown_all_nan_column(self):
        """FC-01: build_dropdown with all-NaN column creates widget with only 'All'."""
        src = self._src({"foreign": [float("nan"), float("nan"), float("nan")]})
        widget, _ = FilterBuilder.build_dropdown("foreign", src)
        options = widget.options
        # Should have "All" (possibly the only entry)
        labels = [o[1] if isinstance(o, (list, tuple)) else o for o in options]
        assert "All" in labels, f"Expected 'All' option, got: {labels}"

    def test_fc02_slider_all_identical_values(self):
        """FC-02: build_slider with all-identical values creates widget without crash.

        ``end > start'' passed a widget whose handle hid every row (measured
        24sep2026, the handle at the end); it is pinned as built.
        """
        src = self._src({"weight": [2500.0, 2500.0, 2500.0, 2500.0]})
        widget, _ = FilterBuilder.build_slider("weight", src)
        # Must not crash; slider end must be > start (expanded by 1.0)
        assert (widget.start, widget.end, widget.value, widget.step) == (
            2500.0, 2501.0, 2500.0, 1), (
            f"Slider {widget.start}..{widget.end} at {widget.value} for "
            f"constant data"
        )

    def test_fc03_range_single_unique_value(self):
        """FC-03: build_range with one unique value must not collapse to zero range.

        ``end > start'' passed a range that opened on (5001, 5001), keeping
        no row (measured 24sep2026); it is pinned as built.
        """
        src = self._src({"price": [5000.0, 5000.0, 5000.0]})
        widget, _ = FilterBuilder.build_range("price", src)
        start, end = widget.start, widget.end
        assert (start, end, tuple(widget.value), widget.step) == (
            5000.0, 5001.0, (5000.0, 5001.0), 1), (
            f"RangeSlider {start}..{end} at {widget.value} for single-value "
            f"data"
        )

    def test_fc04_dropdown_many_unique_categories(self):
        """FC-04: build_dropdown with >100 unique string values creates widget without error."""
        categories = [f"cat_{i}" for i in range(150)]
        src = self._src({"category": categories})
        try:
            widget, _ = FilterBuilder.build_dropdown("category", src)
        except Exception as e:
            pytest.fail(f"build_dropdown with 150 categories raised {type(e).__name__}: {e}")
        assert widget is not None
        # Should have 151 options (All + 150 categories)
        assert len(widget.options) == 151, (
            f"Expected 151 options (All + 150 categories), got {len(widget.options)}"
        )

    def test_fc01_slider_all_nan_column_disabled(self):
        """FC-01b: build_slider with all-NaN column creates disabled widget."""
        src = self._src({"weight": [float("nan"), float("nan")]})
        widget, _ = FilterBuilder.build_slider("weight", src)
        assert widget.disabled is True, "Slider with all-NaN data must be disabled"

    def test_fc01_range_all_nan_column_disabled(self):
        """FC-01c: build_range with all-NaN column creates disabled widget."""
        src = self._src({"weight": [float("nan"), float("nan")]})
        widget, _ = FilterBuilder.build_range("weight", src)
        assert widget.disabled is True, "RangeSlider with all-NaN data must be disabled"


# ================================================================
# Filters must reach the source the FIGURE actually renders from
# ================================================================
# Historical (fixed 24sep2026 by WP-27): found while verifying S08's date
# filter in a browser, and not date-specific: dragging a range filter on a
# `dash build` dashboard of LINE plots changed nothing on screen, while the
# same dashboard built from `scatter` filtered correctly.
#
# Measured in the browser on a real sp500 build (19sep2026):
#
#   line:    4 ColumnDataSources -- p1050 (index, volume, close) n=248 and
#            p1101 (index, volume, high) n=248, which the figures render, plus
#            p1009/p1012 n=5, which the callback filtered
#   scatter: 2 ColumnDataSources -- p1009/p1012 n=5, filtered, and rendered
#
# map_line sorted by x and built a NEW ColumnDataSource for the sorted data.
# self.sources -- what render() passed to the callback as all_graph_sources
# -- still held the original, so the callback updated a source no glyph was
# bound to, and every plot type that derives its own source had the same
# problem.  The tests below were written before the fix (project rule 8);
# since WP-27 the derived copies carry their row identity and the script
# writes them as derived_sources, so the tests are plain assertions.


class _TheLineFilterIsInert(AssertionError):
    """The recorded defect and nothing else: only the one check that
    failed before WP-27 (when the test below was a strict xfail) raises it."""


class TestFilterReachesTheRenderedSource:

    def _sources_behind_glyphs(self, fig):
        return {id(r.data_source) for r in drawn_renderers(fig)
                if hasattr(r, "data_source")}

    def _build(self, ptype):
        import tempfile
        _HERE = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, _HERE)
        from conftest import make_data_json, make_spec
        df = pd.DataFrame({
            "y": np.linspace(10, 50, 40),
            "x": np.linspace(100, 500, 40)[::-1],   # unsorted, so map_line sorts
        })
        spec = make_spec(
            [{"type": ptype, "yvar": "y", "xvar": "x", "options": {}}],
            link="g1",
        )
        spec["build_options"]["filters"] = [
            {"varname": "x", "type": "range", "exclude": [], "label": ""}]
        sp = tempfile.mkstemp(".json")[1]
        dp = tempfile.mkstemp(".json")[1]
        op = tempfile.mkstemp(".html")[1]
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(df), f)
        dr = DashRenderer(sp, dp, op)
        render_models(dr)
        for path in (sp, dp, op):
            try:
                os.unlink(path)
            except OSError:
                pass
        return dr

    def test_scatter_filter_updates_the_rendered_source(self):
        """The control: a scatter renders from the shared source."""
        dr = self._build("scatter")
        cb = dr.filter_callbacks[0]
        targets = {id(s) for s in cb.args["all_graph_sources"]}
        rendered = set()
        for fig in dr.figures.values():
            rendered |= self._sources_behind_glyphs(fig)
        assert targets & rendered, (
            "even a scatter's filter does not reach the rendered source"
        )

    @pytest.mark.parametrize("ptype", ["line", "tsline", "connected", "area",
                                       "bar", "spike", "dropline"])
    def test_line_filter_updates_the_rendered_source(self, ptype):
        """Measured 24sep2026: the line drew from a source of three columns
        (index, x, y) that neither the callback's all_graph_sources nor its
        agg_sources held, so a filter move left it as it was (a strict xfail
        until WP-27).  Every layer that draws from a copy its mapper builds
        -- a line in its join order, an area, a bar, a spike, a dropline -- now
        carries its row identity and is written by the script as one of its
        derived_sources; test_saved_filter_layers.py runs the script."""
        dr = self._build(ptype)
        assert len(dr.filter_callbacks) == 1, len(dr.filter_callbacks)
        cb = dr.filter_callbacks[0]
        assert cb.code == _FILTER_JS
        # What the script writes: every listed graph source, every
        # aggregate source it recomputes, and every copy a mapper built.
        targets = {id(s) for s in cb.args["all_graph_sources"]}
        targets |= {id(s) for s in cb.args["agg_sources"]}
        targets |= {id(s) for s in cb.args["derived_sources"]}
        [fig] = dr.figures.values()
        if ptype in ("line", "tsline", "connected"):
            lines = [r for r in drawn_renderers(fig)
                     if type(getattr(r, "glyph", None)).__name__ == "Line"]
            assert len(lines) == 1, "the graph draws %d lines" % len(lines)
        rendered = self._sources_behind_glyphs(fig)
        assert rendered, "the graph draws nothing"
        # Flipped (WP-34 PIC-1): the outline is the area's whole polygon,
        # one ring rebuilt from the fill's source (A-6) by the script hung
        # on the fill source's data change, and the key swatch draws no
        # row: neither is the filter's to write.
        import dash_render as _dr
        for r in drawn_renderers(fig):
            if getattr(r, "_dash_key_glyph", False):
                rendered.discard(id(r.data_source))
            ring = getattr(r, "_dash_area_ring", None)
            if ring:
                assert id(r.data_source) in targets
                assert any(c.code == _dr._DASH_AREA_RING_JS for c in
                           r.data_source.js_property_callbacks.get(
                               "change:data", []))
                rendered.discard(id(ring["ring"]))
        # Every source a glyph draws from, not merely one of them: a
        # connected plot's markers drew from the graph's source and its
        # line from a copy nothing wrote.
        if not rendered <= targets:
            raise _TheLineFilterIsInert(
                "the filter callback leaves %d of the %d sources the glyphs "
                "render from as they were" % (len(rendered - targets),
                                              len(rendered)))


class TestTheFilterReadsTheWholeDataset:
    """A widget describes the rows its targets select, not the first graph.

    The saved renderer built every widget, and the snapshot its JavaScript
    filters and recomputes KPIs from, out of the first graph's source.
    Under by() that source is one facet; under a graph-level `if' it is
    the qualified rows.  Measured with by(foreign) on ten rows: the range
    slider's bounds came from five, the dropdown offered one category, and
    the snapshot held five rows, so a KPI recomputed after a move was a
    statistic of half the data.  The served app read the whole frame for
    all three, which is how the parity guard found it.

    WP-29 P0.11: a widget now spans the observations the graphs, link
    group and cards it filters select -- every panel of a by() graph, so
    the by() cases below still read every row; under a graph-level `if'
    only the rows the graph draws (Stata: ``summarize price if price >
    4500``, 4749 to 11385).
    """

    _DF = pd.DataFrame({
        "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
        "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
                   2010.0, 3600.0, 2650.0],
        "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
        "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
                  10372.0, 4082.0, 11385.0],
    })

    def _render(self, filter_raw, graph_options=None, if_expr=""):
        import tempfile
        _HERE = os.path.dirname(os.path.abspath(__file__))
        sys.path.insert(0, _HERE)
        from conftest import make_data_json
        go = {"name": "g1"}
        go.update(graph_options or {})
        spec = {"graphs": [{"name": "g1", "graph_options": go,
                            "options": dict(go), "if_expr": if_expr,
                            "in_expr": "",
                            "plots": [{"type": "scatter", "yvar": "mpg",
                                       "xvar": "weight", "options": {}}]}],
                "kpis": [], "build_options": {
                    "layout": "auto", "link": "", "filter": filter_raw,
                    "theme": "", "scheme": "", "session_scheme": "",
                    "title": "", "subtitle": "", "registry": "g1",
                    "tabs": "", "filter_position": "top", "level": "95",
                    "formats": {}}}
        sp = tempfile.mkstemp(".json")[1]
        dp = tempfile.mkstemp(".json")[1]
        op = tempfile.mkstemp(".html")[1]
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(
                self._DF, {"origin": {"0": "Domestic", "1": "Foreign"}},
                {"foreign": "origin"}), f)
        r = DashRenderer(sp, dp, op)
        render_models(r)
        return r

    def test_a_range_under_by_spans_every_row(self):
        r = self._render("price, type(range)", {"by": "foreign"})
        w = r.filter_widgets[0]
        assert (w.start, w.end) == (3799.0, 11385.0), (w.start, w.end)

    def test_a_dropdown_under_by_offers_every_category(self):
        r = self._render("foreign, type(dropdown)", {"by": "foreign"})
        labels = [lab for _, lab in r.filter_widgets[0].options]
        assert labels == ["All", "Domestic", "Foreign"], labels

    def test_a_range_under_a_graph_if_spans_the_rows_the_graph_draws(self):
        # Flipped (WP-29 P0.11): 3799 was the price of a row the graph's
        # `if' excludes; Stata's `summarize price if price > 4500' gives
        # 4749 to 11385.
        r = self._render("price, type(range)", if_expr="price > 4500")
        w = r.filter_widgets[0]
        assert (w.start, w.end) == (4749.0, 11385.0), (w.start, w.end)

    def test_the_snapshot_holds_every_row_under_by(self):
        r = self._render("foreign, type(dropdown)", {"by": "foreign"})
        orig = r.filter_callbacks[0].args["orig_source"].data
        assert len(orig["__dash_row__"]) == 10
        assert sorted(orig["__dash_row__"]) == list(range(10))
        assert "price" in orig and "mpg" in orig


# ================================================================
# ARCH-4's close: one filter callback a page
# ================================================================
# Every filter widget held a callback of its own, each carrying the whole
# filter script, and since GAPS2 E2 every one of them was handed the same
# lists: a saved page carried the script once a filter (four filters, four
# copies).  The widgets now share one callback.

def _filter_page(auto_df, filter_raw, names=("s1", "s2")):
    """A saved page of scatter graphs *names* and the ``filter()`` string
    dash.ado writes: ``(renderer, the document's models)``."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from conftest import make_data_json
    graphs = [{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                          "options": {}}],
               "graph_options": {"name": n, "title": n},
               "if_expr": "", "in_expr": ""} for n in names]
    spec = {"graphs": graphs, "kpis": [], "build_options": {
        "layout": "auto", "link": "", "theme": "", "title": "",
        "subtitle": "", "registry": " ".join(names), "filter": filter_raw}}
    r, page = _saved_page(spec, make_data_json(auto_df))
    return r, _document_models(page)


def _filter_scripts(models):
    return [m["id"] for m in _named(models, "CustomJS")
            if m["attributes"].get("code") == _FILTER_JS]


def _events(widget):
    """``{event: [callback ids]}`` of a widget model in the document."""
    cbs = widget["attributes"].get("js_property_callbacks") or {}
    return {ev: _ids(refs) for ev, refs in cbs.get("entries", [])}


class TestOneFilterCallbackAPage:

    def test_the_callback_holds_the_script_and_its_placeholders(self, cds):
        import dash_render as dr
        cb = dr._dash_filter_callback(cds)
        assert cb.code == _FILTER_JS
        assert cb.args["source"] is cds
        assert isinstance(cb.args["orig_source"], ColumnDataSource)
        for k in ("filter_specs_json", "kpi_config_json", "agg_configs_json",
                  "axis_plans_json"):
            assert cb.args[k] == "[]", k
        for k in ("all_widgets", "kpi_divs", "agg_sources",
                  "all_graph_sources", "all_graph_sources_orig",
                  "excluded_sources", "derived_sources",
                  "derived_sources_orig", "axis_models"):
            assert cb.args[k] == [], k
        assert dr._dash_filter_callback(cds) is not cb

    @pytest.mark.parametrize("build,var,event", [
        ("build_dropdown", "foreign", "change:value"),
        ("build_multi", "foreign", "change:value"),
        ("build_slider", "mpg", "change:value_throttled"),
        ("build_range", "weight", "change:value_throttled"),
    ])
    def test_a_builder_hangs_the_callback_it_is_given(self, cds, build, var,
                                                      event):
        import dash_render as dr
        shared = dr._dash_filter_callback(cds)
        w, cb = getattr(FilterBuilder, build)(var, cds, callback=shared)
        assert cb is shared
        assert w.js_property_callbacks == {event: [shared]}
        # without one, the builder makes its own, as it always has
        w2, cb2 = getattr(FilterBuilder, build)(var, cds)
        assert cb2 is not shared and cb2.code == _FILTER_JS
        assert w2.js_property_callbacks == {event: [cb2]}

    def test_a_page_carries_the_script_once(self, auto_df):
        r, models = _filter_page(
            auto_df, "foreign, type(dropdown); foreign, type(multi); "
                     "mpg, type(slider); weight, type(range)")
        (sid,) = _filter_scripts(models)
        events = {m["name"]: _events(m) for m in models.values()
                  if m.get("name") in ("Select", "MultiChoice", "Slider",
                                       "RangeSlider")}
        assert events == {"Select": {"change:value": [sid]},
                          "MultiChoice": {"change:value": [sid]},
                          "Slider": {"change:value_throttled": [sid]},
                          "RangeSlider": {"change:value_throttled": [sid]}}
        # the build's list keeps one entry a widget, the one callback
        assert len(r.filter_callbacks) == len(r.filter_widgets) == 4
        assert all(cb is r.filter_callbacks[0] for cb in r.filter_callbacks)

    @pytest.mark.parametrize("filter_raw", [
        "weight, type(range) exclude(s1); foreign, type(dropdown)",
        "foreign, type(dropdown); weight, type(range) exclude(s1)",
    ])
    def test_a_greyed_out_widget_hangs_no_callback(self, auto_df, filter_raw):
        # The range reaches no observation (its one graph excluded): it is
        # drawn greyed out, with no callback, before or after the dropdown.
        r, models = _filter_page(auto_df, filter_raw, names=("s1",))
        (sid,) = _filter_scripts(models)
        (rs,) = _named(models, "RangeSlider")
        (sel,) = _named(models, "Select")
        assert rs["attributes"].get("disabled") is True
        assert _events(rs) == {}
        assert _events(sel) == {"change:value": [sid]}
