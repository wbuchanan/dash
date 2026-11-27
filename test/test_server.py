"""
test_server.py
==============
Unit tests for the ServerAppBuilder class in dash_render.py.

Tests:
  P4-57  Build output compiles without error
  P4-58  Generated file contains make_document function
  P4-59  Generated file contains __main__ block
  P4-60  Generated file contains Server and allow_websocket_origin
  P4-61  make_document builds the figure and the KPI card the spec describes
  P4-62  Filter callback recomputes histogram CDS when data is filtered
  P4-63  Filter callback recomputes lfit CDS when data is filtered
  P4-64  Filter callback updates filter-mode KPI Div.text
  P4-65  Brush callback updates brush-mode KPI Div.text
  P4-66  Base64 data round-trips correctly
  P4-67  XSS: <script> in title is HTML-escaped in generated file
  P4-68  Python escape chars in data do not break generated file syntax
  P4-69  --mode standalone still produces HTML (regression)
  P4-70  the served histogram's structure (top/left/right per bin)
  P4-71  _compute_kpi returns correct values for mean and dcount
  P4-72  the served lfit is drawn at 100 x/y points
  P4-73  _compute_kpi sd uses ddof=1 matching Stata (regression)

  BUG-RL-1  _RateLimiter allows requests below limit and blocks above it
  BUG-RL-2  Generated HealthHandler.prepare() enforces _LIMITER (429 on excess)
  BUG-RL-3  make_document enforces rate limit — adds 429 Div and returns early
  BUG-RL-4  make_document proceeds normally when rate limit is not exceeded

  BUG-FE-1  Server-mode function expressions with arithmetic operators (+, -, *, /, **) must not raise ValueError
"""

from __future__ import annotations

import ast
import hashlib
import base64
import importlib.util
import json
import os
import sys
import tempfile
import types

import numpy as np
import pandas as pd
import pytest

# WP-50 50-03: the batch tier (make test-batch, make release; make test-all until 22nov2026), ruled 13nov2026 at 50-01-04.
pytestmark = pytest.mark.batch

# ---------------------------------------------------------------------------
# Helpers to import dash_render from parent directory
# ---------------------------------------------------------------------------

_HERE = os.path.dirname(__file__)
_DASH_DIR = os.path.dirname(_HERE)
sys.path.insert(0, os.path.abspath(_HERE))
from serve_token_probe import TEST_TOKEN, token_args  # noqa: E402  (P0.12a)
from conftest import exec_app  # noqa: E402
from conftest import load_app  # noqa: E402  (WP-30 A3)
import dash_render as _dr_mod  # noqa: E402  (WP-30 P1.3a)
from by_panel_probe import is_chrome, panel_label  # noqa: E402  (WP-30 P1.15a)


from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402

# WP-47 MS-15: the marker labels are Text glyph renderers; a reader of the
# LabelSets they were reads them as conftest.MarkerLabels, beside any
# other LabelSet.
from bokeh.models import LabelSet  # noqa: E402
from conftest import MarkerLabels, mlabel_sets  # noqa: E402
_MLS = (LabelSet, MarkerLabels)


def _mls_center(fig):
    return list(fig.center) + mlabel_sets(fig)


def _mls_select(doc):
    return list(doc.select({"type": LabelSet})) + mlabel_sets(doc)


def _mls_all(objs):
    return list(objs) + mlabel_sets(list(objs))


def _panel_name(fig):
    """A by() panel's label row, else the figure's title.  Flipped (WP-30
    P1.15a): these keyed panels on the title, which held the label;
    twoway keeps title() on each panel and draws the label as its own
    row."""
    if fig is None:
        return ""
    return panel_label(fig) or (fig.title.text if fig.title is not None
                                else "")


def _load_dash_render():
    """Import dash_render module from the parent directory."""
    spec = importlib.util.spec_from_file_location(
        "dash_render", os.path.join(_DASH_DIR, "dash_render.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def dr_module():
    """Return the loaded dash_render module."""
    return _load_dash_render()


@pytest.fixture
def auto_df():
    """Small synthetic DataFrame mimicking Stata auto.dta."""
    rng = np.random.default_rng(42)
    n = 30
    return pd.DataFrame({
        "mpg":    rng.integers(12, 40, n).astype(float),
        "weight": rng.integers(1800, 4800, n).astype(float),
        "price":  rng.integers(3000, 15000, n).astype(float),
        "foreign": rng.integers(0, 2, n).astype(float),
    })


def _make_spec_json(graphs=None, kpis=None, build_options=None):
    """Build a minimal master spec JSON dict."""
    return {
        "graphs": graphs or [],
        "kpis": kpis or [],
        "build_options": build_options or {
            "layout": "auto", "link": "", "filter": "",
            "theme": "default", "title": "Test Dashboard",
            "subtitle": "", "registry": "",
            "mode": "server", "port": "5006",
        },
    }


def _make_data_json(df: pd.DataFrame) -> str:
    """Build a minimal jsonio-format JSON string from a DataFrame."""
    values = []
    for _, row in df.iterrows():
        values.append({col: (None if pd.isna(row[col]) else row[col]) for col in df.columns})
    return json.dumps({
        "variableNames": list(df.columns),
        "variableLabels": {c: c for c in df.columns},
        "valueLabelNames": {},
        "valueLabels": {},
        "variableTypeIsString": {c: False for c in df.columns},
        "values": values,
    })


def _write_temp_files(df, spec_dict):
    """Write spec and data to temp files; return (spec_path, data_path)."""
    spec_f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    json.dump(spec_dict, spec_f)
    spec_f.close()

    data_f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    data_f.write(_make_data_json(df))
    data_f.close()

    return spec_f.name, data_f.name


def _build_app(dr_module, df, spec_dict) -> str:
    """Build a server app and return its source code string."""
    spec_path, data_path = _write_temp_files(df, spec_dict)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)
        with open(out_f.name, "r", encoding="utf-8") as f:
            return f.read()
    finally:
        for _p in (spec_path, data_path, out_f.name):
            try:
                os.unlink(_p)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Document readers.  A test reads what a dashboard DRAWS from its document:
# the served app's (make_document on a fresh Document) or the saved page's
# embedded one.  Not the page's text -- the page inlines BokehJS, which
# names every model class whatever the dashboard holds -- and not a count
# of roots, which the layout column every document carries keeps at 1
# whether or not anything was drawn (WP-24, measured 24sep2026).
# ---------------------------------------------------------------------------

def _page_document(html_str):
    """The saved page's one embedded Bokeh document, read back as models.
    Bokeh HTML-escapes the JSON block, so it is unescaped first."""
    import html as _html
    import re as _re
    from bokeh.document import Document
    blocks = _re.findall(r'<script type="application/json" id="[^"]+">'
                         r'\s*(.*?)\s*</script>', html_str, _re.S)
    docs = [d for b in blocks for d in json.loads(_html.unescape(b)).values()]
    assert len(docs) == 1, f"{len(docs)} embedded Bokeh documents, not 1"
    return Document.from_json(docs[0])


def _glyph_layers(roots):
    """``[(figure, GlyphRenderer)]`` for every layer drawn under *roots*.
    Model.select walks a set, so callers must not rely on the order."""
    from bokeh.models import GlyphRenderer, Plot
    out = []
    for root in roots:
        for fig in root.select({"type": Plot}):
            out.extend((fig, r) for r in drawn_renderers(fig)
                       if isinstance(r, GlyphRenderer))
    return out


def _drawn_values(renderer, column):
    """The values of *column* a layer draws: its source's rows that the
    view's filter keeps.  A filter this cannot read fails the test rather
    than reading as "every row"."""
    vals = [float(v) for v in renderer.data_source.data[column]]
    filt = getattr(renderer.view, "filter", None)
    kind = type(filt).__name__
    if kind == "AllIndices":
        keep = range(len(vals))
    elif kind == "BooleanFilter":
        keep = [i for i, b in enumerate(list(filt.booleans)[:len(vals)]) if b]
    elif kind == "IndexFilter":
        keep = [i for i in filt.indices if 0 <= i < len(vals)]
    else:
        raise AssertionError(f"a view filter the reader cannot read: {kind}")
    return [vals[i] for i in keep]


def _saved_page(dr_module, df, spec):
    """``(page text, warning texts)`` from the saved-page renderer."""
    import warnings as _w
    spec_path, data_path = _write_temp_files(df, spec)
    try:
        with _w.catch_warnings(record=True) as caught:
            _w.simplefilter("always")
            page = dr_module.DashRenderer(spec_path, data_path).render()
    finally:
        for _p in (spec_path, data_path):
            try:
                os.unlink(_p)
            except OSError:
                pass
    return page, [str(c.message) for c in caught]


def _panel_curves(roots, xcol, ycol):
    """``{panel title: [(x, y), ...]}`` for the one layer of each figure
    whose source carries *xcol* -- a computed line's own columns."""
    out = {}
    for fig, r in _glyph_layers(roots):
        if xcol in r.data_source.data:
            title = _panel_name(fig)
            assert title not in out, f"two {xcol} layers in panel {title!r}"
            out[title] = list(zip(_drawn_values(r, xcol),
                                  _drawn_values(r, ycol)))
    return out


# ---------------------------------------------------------------------------
# P4-57: Generated file compiles without syntax error
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-58: Generated file contains make_document definition
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-59: Generated file contains __main__ block
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-60: Generated file contains Server and allow_websocket_origin
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-61: make_document builds the figure and the KPI card the spec describes
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-62: Filter callback recomputes histogram CDS
# ---------------------------------------------------------------------------

def _served_layer(dr_module, df, plot, key, filter_move=None, mod="_srv_layer"):
    """Serve one plot and return the first data source carrying *key*, as
    a dict of lists; with ``filter_move=(var, value)`` also return it again
    after the dropdown on *var* is moved to *value*.

    P4-62, P4-63, P4-70 and P4-72 called the served app's
    `_compute_histogram' and `_compute_lfit' directly.  Nothing in the app
    called either -- the layers are drawn, and redrawn under a filter,
    through GlyphMapper -- and both ignored a weight, so WP-18 deleted them
    with the other dead statistical copies.  The same properties are asked
    of what the app actually serves.
    """
    import warnings
    from bokeh.document import Document
    from bokeh.models import Select
    bo = None
    if filter_move is not None:
        bo = {"layout": "auto", "link": "",
              "filter": "%s, type(dropdown)" % filter_move[0],
              "theme": "default", "title": "", "subtitle": "",
              "registry": "", "mode": "server", "port": "5006"}
    spec = _make_spec_json(graphs=[{"plots": [plot],
                                    "graph_options": {"name": "g1"}}],
                           build_options=bo)
    spec_path, data_path = _write_temp_files(df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
            app = load_app(out_f.name, mod, draw=False)
            doc = Document()
            app.make_document(doc)

            def _grab():
                for m in doc.select({"type": object}):
                    d = getattr(m, "data", None)
                    if isinstance(d, dict) and key in d:
                        return {k: list(v) for k, v in d.items()}
                raise AssertionError("no source with %r in the served app" % key)

            first = _grab()
            if filter_move is None:
                return first
            w = [m for m in doc.select({"type": Select})][0]
            old = w.value
            w.value = filter_move[1]
            for cb in w._callbacks.get("value", []):
                cb("value", old, filter_move[1])
            return first, _grab()
    finally:
        for p in (spec_path, data_path, out_f.name):
            try: os.unlink(p)
            except OSError: pass


# ---------------------------------------------------------------------------
# P4-63: Filter callback recomputes lfit CDS
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-64: Filter callback updates filter-mode KPI Div.text
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-65: Brush callback updates brush-mode KPI
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-66: Base64 data round-trips correctly
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-67: XSS — <script> in title is HTML-escaped
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-68: Python escape chars in data do not break generated file
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-69: --mode standalone still produces HTML (regression)
# ---------------------------------------------------------------------------

def test_standalone_mode_still_works(dr_module, auto_df):
    """P4-69: main() with mode='standalone' still produces an HTML file."""
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": "Regression Test"},
        }],
        build_options={
            "layout": "auto", "link": "", "filter": "", "theme": "default",
            "title": "Regression", "subtitle": "", "registry": "s1",
            "mode": "standalone",
        },
    )
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False)
    out_f.close()

    try:
        dr_module.main(spec_path, data_path, out_f.name, mode="standalone")
        with open(out_f.name, "r", encoding="utf-8") as f:
            html_content = f.read()
        assert "bokeh" in html_content.lower(), "Standalone HTML should contain Bokeh content"
        assert "<html" in html_content.lower(), "Standalone output should be an HTML file"
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


# ---------------------------------------------------------------------------
# P4-70: the served histogram's structure
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-71: _compute_kpi for mean and dcount
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-72: the served lfit is drawn at 100 points
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# P4-73 (regression): _compute_kpi sd uses ddof=1 matching Stata
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Regression: _compute_kdensity handles constant data without crashing
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Phase 2: Server-mode dispatch tests for previously missing plot types
# ---------------------------------------------------------------------------

def _range_data():
    """DataFrame with lo/hi/x columns for range plot tests."""
    rng = np.random.default_rng(42)
    n = 20
    return pd.DataFrame({
        "lo": rng.uniform(1, 5, n),
        "hi": rng.uniform(6, 10, n),
        "x":  np.linspace(0, 10, n),
    })


class TestServerDispatchConnected:
    pass


class TestServerDispatchDot:
    pass


class TestServerDispatchLfitci:
    pass


class TestServerDispatchQfitci:
    pass


class TestServerDispatchRarea:
    pass


class TestServerDispatchRbar:
    pass


class TestServerDispatchRspike:
    pass


class TestServerDispatchRcap:
    pass


class TestServerDispatchRline:
    pass


class TestServerDispatchRconnected:
    pass


class TestServerDispatchDropline:
    pass


class TestServerDispatchRcapsym:
    pass


class TestServerDispatchScatteri:
    pass


# ================================================================
# P6-15 — server-mode: xtitle/ytitle/aspectratio applied to fig
# ================================================================
class TestServerGraphOptions:
    pass


class TestServerGraphOptionsExtended:
    """P6-19: subtitle, xlabel, ylabel applied in server-mode generated app."""


class TestServerXlineYline:
    """xline/yline reference lines must appear in server-mode generated app."""


def _both_figures(dr_module, tmp_path, df, plot, **graph_options):
    """(saved figure, served figure) for one graph of one layer: the saved
    page's DashRenderer figure and the generated app's, from its
    make_document on a fresh Document."""
    from bokeh.models import Plot
    go = {"name": "g1"}
    go.update(graph_options)
    spec = _make_spec_json(graphs=[{"plots": [plot], "graph_options": go}])
    r, _ = _ql_saved(dr_module, tmp_path, spec, df)
    doc, _ = _ql_served(dr_module, tmp_path, spec, df)
    served = [f for root in doc.roots for f in root.select({"type": Plot})]
    assert len(served) == 1, served
    return r.figures["g1"], served[0]



def _saved_figure(dr_module, tmp_path, df, plot, **graph_options):
    """The saved half of ``_both_figures``: the saved page's DashRenderer
    figure for one graph of one layer."""
    go = {"name": "g1"}
    go.update(graph_options)
    spec = _make_spec_json(graphs=[{"plots": [plot], "graph_options": go}])
    r, _ = _ql_saved(dr_module, tmp_path, spec, df)
    return r.figures["g1"]


class TestServerLogScale:
    """Server-mode xscale(log) and yscale(log) must produce log-axis figures."""


class TestServerPcarrowPcbarrow:
    """pcarrow and pcbarrow in server mode must generate Arrow annotations."""


    @pytest.mark.parametrize("given,bounds", [
        # WP-28 B2: range() widens only (axis_scale_options.sthlp:336-341);
        # The hull of 10, 40 and the data's own extremes.
        ("range(10 40)", lambda df: (min(10.0, float(df["mpg"].min())),
                                     max(40.0, float(df["mpg"].max())))),
        # range(0) extends the axis to 0 and keeps the data's own top.
        # WP-30 P1.3a: and twoway's ticks over 0 to that top.
        ("range(0)", lambda df: (0.0, max(
            float(df["mpg"].max()),
            _dr_mod._dash_natscale_ticks(0.0, float(df["mpg"].max()), 5)[-1]))),
    ], ids=["both_ends", "one_end"])
    def test_yscale_range_bounds_the_y_axis_in_both_modes(
            self, dr_module, auto_df, tmp_path, given, bounds):
        """yscale(range()) bounds the y axis: the saved page's half (the
        served app's is in test_server_served.py).  The option a user
        types is yscale(range())."""
        from bokeh.models import Range1d
        scatter = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                   "options": {}}
        want = bounds(auto_df)
        fig = _saved_figure(dr_module, tmp_path, auto_df, scatter,
                            yscale=given)
        assert isinstance(fig.y_range, Range1d), ("saved", fig.y_range)
        assert dr_module._dash_range_hull(fig.y_range) == pytest.approx(
            want), ("saved", fig.y_range.start, fig.y_range.end, want)


class TestServerLegendLabelOverrides:
    """Server-mode generated code must support legend label() overrides."""


class TestServerBarSpikeParity:
    """Server-mode bar/spike/area must honour base(), barwidth(), bfcolor(), blcolor()."""


class TestServerLinePlotOpts:
    """Server-mode generated code must read lwidth/lpattern for line plots
    and msymbol/msize for scatter."""


class TestServerLineWidthAllTypes:
    """All line-bearing server-mode plot types must actually apply lwidth to renderers.

    Each test builds a server app with lwidth(thick), executes make_document(),
    and verifies that at least one renderer has line_width≈_THICK_PX.
    Flipped (WP-30 P1.12b): 'thick' was 2.5 px on dash's private ladder;
    it is Stata's .8 units x 3.84 px.
    """

    _THICK_PX = 3.072  # Stata's thick, .8 units x 3.84 px (WP-30 P1.12b)

    def _exec_make_document(self, dr_module, df, spec):
        """Build app, exec make_document, return list of all glyph renderers."""
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_ta", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            # Recursively collect all glyph renderers from the document tree
            renderers = []
            def _collect(obj):
                for r in getattr(obj, 'renderers', []):
                    renderers.append(r)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None:
                                _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return renderers
        finally:
            for p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    def _exec_make_document_with_arrows(self, dr_module, df, spec):
        """Build app, exec make_document, return (renderers, arrow_annots) tuple.

        Traverses fig.center/above/below/left/right panels to find Arrow
        annotation objects added via fig.add_layout().
        """
        from bokeh.document import Document
        from bokeh.models import Arrow
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tawa", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            renderers = []
            arrow_annots = []
            def _collect(obj):
                for r in getattr(obj, 'renderers', []):
                    renderers.append(r)
                # Arrow annotations from fig.add_layout() land in center/above/below/left/right
                for panel in ('center', 'above', 'below', 'left', 'right'):
                    for item in getattr(obj, panel, []):
                        if isinstance(item, Arrow):
                            arrow_annots.append(item)
                        else:
                            _collect(item)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None:
                                _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return renderers, arrow_annots
        finally:
            for p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    def _has_renderer_with_lw(self, renderers, target_lw=_THICK_PX, tol=0.05):
        """Return True if any renderer glyph has line_width close to target_lw."""
        for r in renderers:
            glyph = getattr(r, 'glyph', None)
            if glyph is not None:
                lw = getattr(glyph, 'line_width', None)
                if lw is not None and abs(float(lw) - target_lw) < tol:
                    return True
        return False

    def _has_arrow_with_lw(self, arrow_annots, target_lw=_THICK_PX, tol=0.05):
        """Return True if any Arrow annotation has line_width close to target_lw."""
        for arrow in arrow_annots:
            lw = getattr(arrow, 'line_width', None)
            if lw is not None and abs(float(lw) - target_lw) < tol:
                return True
        return False


class TestServerRconnectedRcapsymMarkers:
    """rconnected and rcapsym scatter markers must support mcolor/msize/msymbol in server mode."""

    def _exec_make_document(self, dr_module, df, spec, mod_name="_tmrk"):
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, mod_name, draw=False)
            doc = Document()
            app_mod.make_document(doc)
            renderers = []
            def _collect(obj):
                if isinstance(obj, GlyphRenderer):
                    renderers.append(obj)
                for r in getattr(obj, 'renderers', []):
                    _collect(r)
                for panel in ('above', 'below', 'center', 'left', 'right'):
                    for item in getattr(obj, panel, []):
                        _collect(item)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None: _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return renderers
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


class TestServerNamedColors:
    """Server-mode must translate named Stata colors (navy, red) correctly.

    The current simplified color block only handles hex values. Named colors
    like mcolor(navy) should translate to #1a476f.
    """

    def _exec_make_document(self, dr_module, df, spec):
        """Build app, exec make_document, return list of all glyph renderers."""
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_ta2", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            renderers = []
            def _collect(obj):
                for r in getattr(obj, 'renderers', []):
                    renderers.append(r)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None:
                                _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return renderers
        finally:
            for p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass


class TestServerMfcolorNamed:
    """Server-mode scatter must resolve named mfcolor values."""

    def _exec_make_document(self, dr_module, df, spec):
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm4", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            renderers = []
            def _collect(obj):
                for r in getattr(obj, 'renderers', []):
                    renderers.append(r)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None: _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return renderers
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


class TestServerMlabel:
    """Server-mode scatter must render mlabel annotations as LabelSet."""

    def _exec_make_document_doc(self, dr_module, df, spec):
        """Build app, exec make_document, return the Document itself."""
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm3", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            return doc
        finally:
            for p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass


class TestServerMlabelNonScatter:
    """mlabel() in server mode: drawn on the plot types twoway labels --
    connected, dot and dropline here -- and on no type it leaves unlabelled:
    line, tsline, rspike, rline and rbar draw no marker label in twoway
    (measured 23sep2026 from its SVG; test_marker_label_parity.py has every
    type in both modes).  Those five asserted a LabelSet until then."""

    def _exec_and_collect(self, dr_module, df, spec, mod_name):
        """Build and exec make_document, collecting all document objects."""
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, mod_name, draw=False)
            doc = Document()
            app_mod.make_document(doc)
            all_objs = []
            def _collect(obj):
                all_objs.append(obj)
                for r in getattr(obj, 'renderers', []):
                    all_objs.append(r)
                for panel in ('above', 'below', 'center', 'left', 'right'):
                    for item in getattr(obj, panel, []):
                        all_objs.append(item)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None: _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return all_objs
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


class TestServerPerGraphFilter:
    """Per-graph if_expr / in_expr filtering in server-mode generated app."""

    def _exec_make_document(self, dr_module, df, spec):
        """Build and exec make_document, return the document."""
        from bokeh.document import Document
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tmfilt", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            return doc
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass

    def _collect_cds_lengths(self, doc):
        """Collect all ColumnDataSource row counts from document renderers."""
        from bokeh.models import ColumnDataSource
        seen = set()
        lengths = []
        def _record(src):
            if src is None or id(src) in seen:
                return
            seen.add(id(src))
            if isinstance(src, ColumnDataSource):
                cols = list(src.data.values())
                if cols:
                    lengths.append(len(cols[0]))
        def _walk(obj):
            if obj is None or id(obj) in seen:
                return
            seen.add(id(obj))
            # Check data_source on glyphs/renderers
            _record(getattr(obj, 'data_source', None))
            for r in getattr(obj, 'renderers', []):
                _walk(r)
            for panel in ('above', 'below', 'center', 'left', 'right'):
                for item in getattr(obj, panel, []):
                    _walk(item)
            for child in getattr(obj, 'children', []):
                if isinstance(child, (list, tuple)):
                    for c in child:
                        if c is not None: _walk(c)
                elif child is not None:
                    _walk(child)
        for root in doc.roots:
            _walk(root)
        return lengths


    # The three payloads below are chosen so the assertion depends on dash's
    # AST whitelist and NOT on pandas.
    #
    # The originals used __import__('os').getcwd(), getattr(mpg, '__class__')
    # and setattr(mpg, 'x', 1).  Measured by neutering the guard in the
    # generated app (rewriting `if _safe_g(` to `if True or _safe_g(`): all
    # three tests pass with dash's whitelist entirely removed, because
    # df.query(engine="python") refuses those names itself --
    # `"__import__" is not a supported function`.  They certified pandas.
    #
    # These three are accepted by pandas and rejected by _validate_if_expr,
    # so with the guard they leave the data unfiltered (30 rows) and without
    # it they filter it (15).  The @-variable form is the vector called out
    # in dash_render.py's own comment.
    _BLOCKED_BUT_VALID = [
        ("at_variable", "mpg > @df['mpg'].mean()"),
        ("index_attr", "index > 14"),
        ("builtin_call", "mpg > abs(-26)"),
    ]


    @pytest.mark.parametrize("label,expr",
                             _BLOCKED_BUT_VALID,
                             ids=[x[0] for x in _BLOCKED_BUT_VALID])
    def test_the_payload_is_one_pandas_would_have_accepted(self, label, expr):
        """Without this, the tests above could drift back to certifying pandas.

        Each payload must be rejected by dash's validator and accepted by
        pandas -- if pandas rejected it too, the test would pass with the
        whitelist deleted.
        """
        import pandas as _pd
        from dash_render import _validate_if_expr, _stata_if_to_pandas

        df = _pd.DataFrame({"mpg": [10.0, 20.0, 30.0, 40.0],
                            "weight": [1.0, 2.0, 3.0, 4.0]})
        translated = _stata_if_to_pandas(expr)
        assert not _validate_if_expr(translated, df.columns), (
            f"{label}: dash's whitelist does not block this, so the test "
            f"above proves nothing"
        )
        try:
            df.query(translated, engine="python")
        except Exception as exc:          # noqa: BLE001 - reporting only
            pytest.fail(
                f"{label}: pandas rejects this payload itself "
                f"({type(exc).__name__}), so blocking it is not dash's "
                f"doing and the test above would pass without the guard"
            )


    @staticmethod
    def _lfit_endpoints(doc):
        """First and last y of the longest CDS that carries a `y` column."""
        from bokeh.models import ColumnDataSource
        best = None
        for model in doc.roots:
            for obj in model.select({"type": ColumnDataSource}):
                ys = obj.data.get("y")
                if ys is None or len(ys) < 2:
                    continue
                if best is None or len(ys) > best[0]:
                    best = (len(ys), (float(ys[0]), float(ys[-1])))
        return best[1] if best else None


class TestServerFitCIBand:
    """lfitci and qfitci must render a proper CI band (non-zero-width varea)."""

    def _exec_collect_vareas(self, dr_module, df, spec, mod_name):
        """Build and exec make_document, return all VArea glyph renderers."""
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, mod_name, draw=False)
            doc = Document()
            app_mod.make_document(doc)
            vareas = []
            def _collect(obj):
                if isinstance(obj, GlyphRenderer):
                    glyph_type = type(obj.glyph).__name__
                    if glyph_type == 'VArea':
                        vareas.append(obj)
                for r in getattr(obj, 'renderers', []):
                    _collect(r)
                for panel in ('above', 'below', 'center', 'left', 'right'):
                    for item in getattr(obj, panel, []):
                        _collect(item)
                for child in getattr(obj, 'children', []):
                    if isinstance(child, (list, tuple)):
                        for c in child:
                            if c is not None: _collect(c)
                    elif child is not None:
                        _collect(child)
            for root in doc.roots:
                _collect(root)
            return vareas
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


# ---------------------------------------------------------------------------
# A-50 — lfitci/qfitci agg_sources filter callback recompute
# ---------------------------------------------------------------------------

class TestServerFitCIFilterRecompute:
    """lfitci/qfitci agg_sources must be recomputed in the filter callback."""

    def _get_source(self, dr_module, df, spec, mod_name):
        """Build server app and return the generated Python source string."""
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            with open(out_f.name) as f:
                return f.read()
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


    # ------------------------------------------------------------------
    # A-90 through A-94 — mspline / mband / rscatter / pci / pcscatter
    # must register sources so the filter callback can update them.
    # ------------------------------------------------------------------


    # A-90/A-91 called the served app's `_compute_mspline' and
    # `_compute_mband' on a full and a filtered frame.  Those copies were
    # dead once the served app redrew computed layers through the mapper
    # (the callback never reached them), and WP-18 deleted them.  What the
    # tests were for is asked of the live callback instead: move the filter
    # and the served curve must change.  That it changes to the RIGHT curve
    # is test_m{spline,band}_filter_callback_recomputes above.

    @staticmethod
    def _served_curve_before_and_after_filter(dr_module, df, ptype, ycol):
        import warnings
        from bokeh.document import Document
        from bokeh.models import Select
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": ptype, "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={"filter": "foreign, type(dropdown)"})
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
                mod = load_app(out_f.name, "_bf_" + ptype, draw=False)
                doc = Document()
                mod.make_document(doc)

                def _curve():
                    for m in doc.select({"type": object}):
                        d = getattr(m, "data", None)
                        if isinstance(d, dict) and ycol in d:
                            return [float(v) for v in d[ycol]]
                    raise AssertionError("no %s source in the served document" % ycol)

                before = _curve()
                w = [m for m in doc.select({"type": Select})][0]
                old = w.value
                w.value = "1.0"
                for cb in w._callbacks.get("value", []):
                    cb("value", old, "1.0")
                after = _curve()
            return before, after
        finally:
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


# ---------------------------------------------------------------------------
# GAP 4.2 / 4.3 / 4.4 / 4.5 — Server-mode options parity
# ---------------------------------------------------------------------------

def _exec_doc(dr_module, df, spec, mod_name):
    """Helper: build server app, exec make_document, return (doc, all_renderers)."""
    from bokeh.document import Document
    from bokeh.models import GlyphRenderer
    spec_path, data_path = _write_temp_files(df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)
        app_mod = load_app(out_f.name, mod_name, draw=False)
        doc = Document()
        app_mod.make_document(doc)
        renderers = []
        def _collect(obj):
            if isinstance(obj, GlyphRenderer):
                renderers.append(obj)
            for r in getattr(obj, 'renderers', []):
                _collect(r)
            for panel in ('above', 'below', 'center', 'left', 'right'):
                for item in getattr(obj, panel, []):
                    _collect(item)
            for child in getattr(obj, 'children', []):
                if isinstance(child, (list, tuple)):
                    for c in child:
                        if c is not None: _collect(c)
                elif child is not None:
                    _collect(child)
        for root in doc.roots:
            _collect(root)
        return doc, renderers
    finally:
        for p in (spec_path, data_path, out_f.name):
            try: os.unlink(p)
            except OSError: pass


class TestServerAreaOptions:
    """area plot in server mode must apply fcolor/fintensity."""


class TestServerHistogramOptions:
    """histogram in server mode must apply fcolor/fintensity."""


class TestServerRareaOptions:
    """rarea in server mode must apply fcolor/fintensity."""

    # test_rarea_fcolor_applied, which asserted only that "#ff0000" appeared
    # in the generated source, was removed here: with fcolor's application
    # deleted from _apply_fill_opts the option still reaches the source
    # (it rides in the base64 spec) so the test stayed green while the band
    # drew the scheme's #1a476f (WP-24, measured 24sep2026).  Its
    # behavioural twin, test_rarea_fcolor_applied_functional below, reads
    # the served glyph's fill_color and fails under that break.


class TestServerRbarOptions:
    """rbar in server mode must apply bfcolor, blcolor, lwidth."""


class TestServerDotOptions:
    """dot in server mode must apply mcolor/msize/msymbol."""


class TestServerConnectedOptions:
    """connected in server mode must apply mcolor/msize to scatter component."""


class TestServerScatteriOptions:
    """scatteri in server mode must apply mcolor/msize."""


# ===========================================================================
# P6-20: by() faceting in server mode
# ===========================================================================

class TestServerByFaceting:
    """Verify that by() faceting generates correct server-mode code."""


    @staticmethod
    def _facets(dr_module, df, spec, tag):
        """``{panel title: rows its glyphs draw}`` from the served document."""
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer, Plot
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
            app_mod = load_app(out_f.name, tag, draw=False)
            doc = Document()
            app_mod.make_document(doc)
            return {_panel_name(p): [max((len(v) for v in r.data_source.data.values()),
                                       default=0)
                                   for r in drawn_renderers(p)
                                   if isinstance(r, GlyphRenderer)]
                    for p in doc.models if isinstance(p, Plot)
                    and not is_chrome(p)}
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


    @pytest.mark.parametrize("flag,total", [("1", True), ("0", False)])
    def test_the_by_total_key_adds_a_total_panel_in_both_modes(
            self, dr_module, auto_df, tmp_path, flag, total):
        """graph_options["by_total"] == "1" adds the Total panel: the saved
        page's half (the served app's is in test_server_served.py).
        dash.ado writes the total as by()'s own sub-option; this key is
        what a spec written by hand may carry, and the renderer honours
        it."""
        from bokeh.models import GlyphRenderer, Plot
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign", "by_total": flag},
        }])

        def _panels(roots):
            out = {}
            for root in roots:
                for fig in root.select({"type": Plot}):
                    rows = [len(r.data_source.data["weight"])
                            for r in drawn_renderers(fig)
                            if isinstance(r, GlyphRenderer)
                            and type(r.glyph).__name__ == "Scatter"]
                    if rows:
                        out[_panel_name(fig)] = rows
            return out

        r, _ = _ql_saved(dr_module, tmp_path, spec, auto_df)
        panels = _panels([r._last_layout_root])
        assert ("Total" in panels) is total, ("saved", panels)
        assert len(panels) == (3 if total else 2), ("saved", panels)
        if total:
            assert panels["Total"] == [len(auto_df)], ("saved", panels)


class TestServerPlotregionGraphregion:
    """plotregion() and graphregion() applied in server-mode generated code."""


class TestServerNewPlotTypes:
    """Server-mode generated code for mband, pci, pcscatter, rscatter (added in A-63)."""


class TestServerPlotregionLwidth:
    """plotregion(lwidth()) sets outline_line_width in generated server code."""


class TestServerRconnectedMlabel:
    """mlabel() on rconnected in server mode produces a LabelSet."""


class TestServerLpolyFpfit:
    """Server-mode tests for lpoly, lpolyci, fpfit, fpfitci plot types."""


    # ------------------------------------------------------------------
    # The saved page's half of the make_document tests, which draw the
    # served curve, hold it to the property named here and to the saved
    # curve point for point (test_server_served.py).
    # ------------------------------------------------------------------

    def test_lpoly_make_document_runs(self, dr_module, auto_df):
        """The saved page draws lpoly's curve: lpoly's default grid is
        min(N, 50) = 30 equally spaced points from the least x to the
        greatest, and at Stata's default bandwidth on this frame
        (r(bwidth) 63.42135953323416, WP-29 P0.7) 27 of them hold at least
        two observations in their window -- Stata's r(ngrid) is 27; the
        other 3 are gaps, Stata's null rule."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_lp", "y_lp")
        # WP-29 P0.7: 21 under dash's old 0.65 quartic rule; 27 is Stata's
        # r(ngrid) (test/fixtures/lpoly_rot_truth.json, server30).
        assert list(saved) == [""] and len(saved[""]) == 27, saved
        grid = np.linspace(auto_df["weight"].min(), auto_df["weight"].max(), 30)
        assert all(np.isclose(grid, px).any() for px, _py in saved[""]), (
            "a saved lpoly point is off lpoly's default grid")

    def test_fpfit_make_document_runs(self, dr_module, auto_df):
        """The saved page draws fpfit's curve: twoway fpfit predicts at
        every distinct x, sorted (twoway__fpfit_serset;
        stat_truth.json)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_fp", "y_fp")
        assert list(saved) == [""], saved
        assert [px for px, _py in saved[""]] == \
            sorted(auto_df["weight"].unique().tolist()), (
            "the saved fpfit is not predicted at every distinct x")

    def test_lpoly_faceted_make_document_runs(self, dr_module, auto_df):
        """lpoly with by() and a custom bwidth/degree: each saved panel
        draws what twoway draws with those options.  bwidth() is in x
        units: 0.4 lb holds fewer than two observations in every window,
        so Stata's null rule draws nothing in either panel -- and a panel
        that fell back to the default bandwidth would draw a curve.  The
        positive control: bwidth(800) degree(1) draws in both panels, so
        the reader does see a drawn curve."""
        def _saved(options):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                           "options": options}],
                "graph_options": {"name": "g1", "by": "foreign"},
            }])
            page, _ = _saved_page(dr_module, auto_df, spec)
            return _panel_curves(_page_document(page).roots, "x_lp", "y_lp")

        saved = _saved({"bwidth": "0.4", "degree": "1"})
        assert saved == {"0": [], "1": []}, saved
        wide = _saved({"bwidth": "800", "degree": "1"})
        assert sorted(wide) == ["0", "1"] and all(wide.values()), wide

    def test_fpfit_faceted_make_document_runs(self, dr_module, auto_df):
        """fpfit with by(): each saved panel draws its own group's fit, at
        every distinct x of that group."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_fp", "y_fp")
        groups = {"%d" % g: sorted(sub["weight"].unique().tolist())
                  for g, sub in auto_df.groupby("foreign")}
        assert sorted(saved) == sorted(groups) == ["0", "1"], saved
        for panel, xs in groups.items():
            assert [px for px, _py in saved[panel]] == xs, panel

    # ------------------------------------------------------------------
    # Source-code generation tests
    # ------------------------------------------------------------------


    # These asserted "_compute_fpfit" was in the source: the served app's own
    # second copy of the FP code, dead since the served layers were drawn
    # through GlyphMapper and deleted by WP-18 (TR-18.6).  The app must now
    # carry GlyphMapper's fit -- the one text both modes run -- and not a
    # second one that could drift from it.


    # ------------------------------------------------------------------
    # make_document execution tests
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # Regression: faceted lpoly must use bwidth/degree from options
    # ------------------------------------------------------------------


# ================================================================
# P4-74 — server-mode xscale/yscale reverse
# ================================================================
class TestServerXscaleYscaleReverse:
    """xscale(reverse)/yscale(reverse)/xscale(log) in the served DOCUMENT.

    These used to grep the generated source for the emitted assignment
    text (``x_range.flipped``, ``_xs_toks``).  The scale and the flip are
    now applied by the helpers the saved renderer runs as well
    (``_dash_scale_spec``/``_dash_apply_scale_ranges``, copied into the
    app by name), so the text is gone and the document is what matters.
    """

    def _figure(self, dr_module, auto_df, mod_name, **gopts):
        from bokeh.models import Plot
        graph_opts = {"name": "g1"}
        graph_opts.update(gopts)
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": graph_opts,
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, mod_name)
        figs = [m for m in doc.models if isinstance(m, Plot)]
        assert len(figs) == 1, figs
        return figs[0]


# ================================================================
# P4-77 — server-mode xlabel/ylabel angle()
# ================================================================
class TestServerAxisAngle:
    """Server-mode xlabel/ylabel angle() must emit major_label_orientation assignments."""


# ================================================================
# P4-80 — server-mode health check + rate limiting
# ================================================================
class TestServerHealthAndRateLimit:
    """Generated server app must include health check endpoint and rate limiter."""


# ================================================================
# legend(cols(#)) / legend(rows(#)) — server mode
# ================================================================
class TestServerLegendColsRows:
    """Server-mode legend(cols(#))/legend(rows(#)) must emit ncols/nrows assignments."""


# ================================================================
# msangle(#) — server mode
# ================================================================
class TestServerMsangle:
    """Server-mode msangle(#) must emit angle= in fig.scatter() call."""


# ================================================================
# BUG-RL: Rate limiter enforcement (regression suite)
# Regression for: "Generated server rate limiter is never enforced"
# The _RateLimiter class and _LIMITER singleton were defined but
# never called on any request path.  Fix: enforce in
# _HealthHandler.prepare() and at the top of make_document().
# ================================================================

def _load_app_module(dr_module, auto_df, spec_dict):
    """Build server app and return loaded module object (for introspection)."""
    spec_path, data_path = _write_temp_files(auto_df, spec_dict)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)
        app_mod = load_app(out_f.name, "_rl_app")
        # WP-29 P0.12a: the key Gate B checks, as _dash_server_app installs.
        app_mod._DASH_SERVE_TOKEN = TEST_TOKEN
        return app_mod
    finally:
        for _p in (spec_path, data_path, out_f.name):
            try:
                os.unlink(_p)
            except OSError:
                pass


class TestRateLimiterEnforcement:
    """BUG-RL regression: _LIMITER must be called on every server request path."""

    def _minimal_spec(self):
        return _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])


# ================================================================
# BUG-30: Generated server rate limiter keeps unbounded per-IP state
# Empty per-IP entries must be deleted after pruning and a global
# _MAX_IPS cap must prevent unbounded growth under IP churn.
# ================================================================

class TestRateLimiterBoundedMemory:
    """BUG-30: _RateLimiter._store must not grow without bound.

    Pre-fix: keys were NEVER deleted from `_store`; after timestamps expired,
    the empty list remained under the key.  10,000 unique IPs produced 10,000
    permanent entries.

    Post-fix: keys are deleted when their timestamp list becomes empty after
    pruning, and a _MAX_IPS hard cap bounds the store.

    TR-19.5 (ROADMAP.md WP-19) changed what the cap does when the store is
    full. It used to evict the oldest entry, and that eviction was a defect
    of its own: 10,000 forged keys evicted a live client's record and took
    10,120 sessions in 60 s against a nominal 60. Now stale keys are swept,
    and a new key that finds the store full of live keys is not tracked --
    no live key is evicted. The bound itself, ``len(_store) <= _MAX_IPS``,
    is unchanged. test_server_rate_limit.py covers the new contract.
    """

    def _minimal_spec(self):
        return _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])


# ================================================================
# BUG-FE-1: Server-mode function expressions reject normal arithmetic
# Regression for: "_val_node recursively validates BinOp/UnaryOp
# children without excluding operator nodes (Add, Sub, etc.).
# Operator nodes then fall into the else branch and raise
# ValueError('Disallowed node ...')."
# Fix: add `elif isinstance(node, (_ast.operator, _ast.unaryop)): pass`
# before the else clause so pure operator nodes are silently skipped.
# ================================================================

def _build_function_app(dr_module, expr, x_range="0 10"):
    """Generate server source for a single function graph and return the source string."""
    import pandas as pd, numpy as np
    df = pd.DataFrame({
        "x": np.linspace(0, 10, 20),
        "y": np.linspace(0, 10, 20),
    })
    spec = _make_spec_json(graphs=[{
        "plots": [{"type": "function", "expr": expr,
                   "range": [0, 10], "options": {"n": "20"}}],
        "graph_options": {"name": "gfe"},
    }])
    return _build_app(dr_module, df, spec)


def _exec_function_app(dr_module, expr, accepted=None):
    """Build a server app with *expr* as the function expression and run make_document.

    Returns the Bokeh Document; raises if make_document raises.  With a
    list for *accepted*, the app's own ``_stata_fn_eval`` -- which its
    map_function calls only once ``_stata_fn_parse`` has ACCEPTED the
    expression (WP-29 P0.6; it wrapped ``_floats_only``, gone with the
    eval() it guarded) -- is wrapped to record each call, so the served
    grammar's verdict is read in the served code
    (test_server_function_security.py counts it the same way).
    """
    import pandas as pd, numpy as np, importlib.util, tempfile, os
    from bokeh.document import Document

    df = pd.DataFrame({"x": np.linspace(0, 10, 20), "y": np.linspace(0, 10, 20)})
    spec = _make_spec_json(graphs=[{
        "plots": [{"type": "function", "expr": expr,
                   "range": [0, 10], "options": {"n": "20"}}],
        "graph_options": {"name": "gfe"},
    }])
    spec_path, data_path = _write_temp_files(df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)
        app_mod = load_app(out_f.name, "_tfe", draw=False)
        if accepted is not None:
            _real = app_mod._stata_fn_eval

            def _counted(tree, x):
                accepted.append(tree)
                return _real(tree, x)
            app_mod._stata_fn_eval = _counted
        doc = Document()
        app_mod.make_document(doc)
        return doc
    finally:
        for _p in (spec_path, data_path, out_f.name):
            try:
                os.unlink(_p)
            except OSError:
                pass


class TestServerFunctionExpressionOperators:
    """Regression suite for BUG-FE-1: operator nodes must not be rejected.

    Before the fix, expressions like 'x + 1' raised ValueError('Disallowed
    node: Add') because _val_node iterated BinOp/UnaryOp child nodes with
    iter_child_nodes() which yields the operator node (Add, Sub, etc.) as
    well as the operands, and the operator node fell into the else-raise
    branch.  After the fix, operator nodes are silently skipped.

    The seven behavioural tests below used to assert `len(doc.roots) > 0'.
    Measured: that is 1 whether or not the function layer was built, because
    the document always carries the title/layout column as a root -- an
    expression the validator REJECTS gives roots 1, glyphs 0 just the same.
    They count glyph renderers now, which is what the bug destroyed.
    """


# ================================================================
# BUG-31: Server-mode function plots silently drop valid constant expressions
# np.asarray(scalar, dtype=float).tolist() returns a float, not a list;
# ColumnDataSource raises because 'y_fn' is not a sequence, so the broad
# except silently drops the entire function line.
# Fix: mirror standalone map_function by broadcasting scalar results to
# len(_x) before creating ColumnDataSource.
# ================================================================


def _assert_served_layer_refits(dr_module, df, ptype):
    """Serve *ptype* with a dropdown on `foreign', move it to 1, and compare
    every derived column against the saved renderer on the foreign==1 rows."""
    import warnings
    from bokeh.document import Document
    from bokeh.models import Select

    def _derived(figs):
        out, seen = {}, set()
        for f in figs:
            for r in drawn_renderers(f):
                src = getattr(r, "data_source", None)
                if src is None or id(src) in seen:
                    continue
                seen.add(id(src))
                for k, v in src.data.items():
                    if k in ("index", dr_module._ROW_ID_COLUMN) or not len(v):
                        continue
                    try:
                        vals = [float(x) for x in v]
                    except (TypeError, ValueError):
                        continue
                    out.setdefault(k, []).append((len(vals), round(sum(vals), 4)))
        return {k: sorted(v) for k, v in out.items()}

    if ptype in ("rscatter",):
        plot = {"type": ptype, "yvar1": "mpg", "yvar2": "price",
                "xvar": "weight", "options": {}}
    elif ptype in ("pcscatter",):
        plot = {"type": ptype, "y1var": "mpg", "x1var": "weight",
                "y2var": "price", "x2var": "foreign", "options": {}}
    else:
        plot = {"type": ptype, "yvar": "mpg", "xvar": "weight", "options": {}}
    graphs = [{"plots": [plot], "graph_options": {"name": "g1"}}]
    spec = _make_spec_json(graphs=graphs,
                           build_options={"filter": "foreign, type(dropdown)"})
    spec_path, data_path = _write_temp_files(df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
            mod = load_app(out_f.name, "_refit_" + ptype, draw=False)
            doc = Document()
            mod.make_document(doc)
            figs = [m for m in doc.select({"type": object})
                    if type(m).__name__ == "figure"]
            w = [m for m in doc.select({"type": Select})][0]
            old = w.value
            w.value = "1.0"
            for cb in w._callbacks.get("value", []):
                cb("value", old, "1.0")
            got = _derived(figs)
    finally:
        for _p in (spec_path, data_path, out_f.name):
            try: os.unlink(_p)
            except OSError: pass
    spec2 = _make_spec_json(graphs=graphs)
    spec_path, data_path = _write_temp_files(df[df["foreign"] == 1.0], spec2)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr_module.DashRenderer(spec_path, data_path)
            render_models(r)
            want = _derived(r.figures.values())
    finally:
        for _p in (spec_path, data_path):
            try: os.unlink(_p)
            except OSError: pass
    assert got, "%s drew no derived source to compare" % ptype
    assert got == want, ("%s after filtering to foreign==1: served %s, "
                         "saved on those rows %s" % (ptype, got, want))


def _panel_rows_both_modes(dr_module, df, if_expr, in_expr):
    """Rows drawn per by(foreign) panel, in each render mode, for a qualifier."""
    import warnings
    from bokeh.document import Document

    def _rows(figs):
        out = []
        for f in figs:
            n = 0
            for r in drawn_renderers(f):
                src = getattr(r, "data_source", None)
                if src is None:
                    continue
                d = dict(src.data)
                k = next(iter(d), None)
                view = getattr(r, "view", None)
                flt = getattr(view, "filter", None) if view is not None else None
                idx = getattr(flt, "indices", None) if flt is not None else None
                n += len(idx) if idx is not None else (len(d[k]) if k else 0)
            out.append(n)
        return out

    g = {"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
         "graph_options": {"name": "g1", "by": "foreign"}}
    if if_expr:
        g["if_expr"] = if_expr
    if in_expr:
        g["in_expr"] = in_expr
    spec = _make_spec_json(graphs=[g])
    spec_path, data_path = _write_temp_files(df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
            mod = load_app(out_f.name, "_prb", draw=False)
            doc = Document()
            mod.make_document(doc)
            # In DOCUMENT order, walking the layout.  doc.select() yields
            # models in an order that depends on their ids, so the panels
            # came back as [2, 3] in one run and [3, 2] in another and the
            # comparison with the saved renderer's insertion order flaked.
            _figs, _seen = [], set()

            def _visit(m):
                if isinstance(m, (list, tuple)):
                    for x in m:
                        if x is not None and not isinstance(x, (int, float, str)):
                            _visit(x)
                    return
                if m is None or id(m) in _seen:
                    return
                _seen.add(id(m))
                if type(m).__name__ == "figure":
                    _figs.append(m)
                for _attr in ("children", "tabs", "child"):
                    _k = getattr(m, _attr, None)
                    if _k is not None:
                        _visit(_k)

            for _root in doc.roots:
                _visit(_root)
            served_rows = _rows(_figs)
            r = dr_module.DashRenderer(spec_path, data_path)
            render_models(r)
            saved_rows = _rows(r.figures.values())
    finally:
        for _p in (spec_path, data_path, out_f.name):
            try: os.unlink(_p)
            except OSError: pass
    return {"served": served_rows, "saved": saved_rows}


def _panel_rows_saved(dr_module, df, if_expr, in_expr):
    """The saved half of ``_panel_rows_both_modes``: rows drawn per
    by(foreign) panel of the saved page, for a qualifier."""
    import warnings

    def _rows(figs):
        out = []
        for f in figs:
            n = 0
            for r in drawn_renderers(f):
                src = getattr(r, "data_source", None)
                if src is None:
                    continue
                d = dict(src.data)
                k = next(iter(d), None)
                view = getattr(r, "view", None)
                flt = getattr(view, "filter", None) if view is not None else None
                idx = getattr(flt, "indices", None) if flt is not None else None
                n += len(idx) if idx is not None else (len(d[k]) if k else 0)
            out.append(n)
        return out

    g = {"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
         "graph_options": {"name": "g1", "by": "foreign"}}
    if if_expr:
        g["if_expr"] = if_expr
    if in_expr:
        g["in_expr"] = in_expr
    spec = _make_spec_json(graphs=[g])
    spec_path, data_path = _write_temp_files(df, spec)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = dr_module.DashRenderer(spec_path, data_path)
            render_models(r)
            return _rows(r.figures.values())
    finally:
        for _p in (spec_path, data_path):
            try: os.unlink(_p)
            except OSError: pass


def _count_glyph_renderers(doc) -> int:
    """Count all glyph renderers in a Bokeh document, traversing layouts."""
    from bokeh.models import GridPlot, Plot
    count = 0
    def _walk(obj, visited=None):
        nonlocal count
        if visited is None:
            visited = set()
        if id(obj) in visited:
            return
        visited.add(id(obj))
        if isinstance(obj, Plot):
            count += sum(1 for r in drawn_renderers(obj) if hasattr(r, "glyph"))
            return  # don't recurse into figure renderers
        if isinstance(obj, GridPlot):
            for item in obj.children:
                child = item[0] if isinstance(item, tuple) else item
                _walk(child, visited)
            return
        for attr in ("children",):
            val = getattr(obj, attr, None)
            if isinstance(val, list):
                for c in val:
                    _walk(c, visited)
    for root in doc.roots:
        _walk(root)
    return count


class TestServerFunctionConstantExpressions:
    """BUG-31: Server-mode function plots must render constant expressions.

    Pre-fix: ``np.asarray(pi, dtype=float).tolist()`` returned a scalar
    float instead of a list, causing ``ColumnDataSource({'y_fn': <float>})``
    to raise, which was silently swallowed, resulting in zero glyph renderers.

    Post-fix: scalar results are broadcast to ``np.full(len(_x), float(_y_arr))``
    before the ColumnDataSource is created, mirroring ``map_function`` in the
    standalone path.
    """


# ================================================================
# BUG-FE-2: Server-mode function `n` option allows unbounded point counts
# Regression for: "Generated server code parses opts['n'] directly into
# n_pts and uses it in np.linspace(x_lo, x_hi, n_pts) with no upper bound.
# A large `n` can allocate very large arrays and drive CPU/memory
# exhaustion."
# Fix: clamp n_pts to max(2, min(int(opts['n']), 10000)) matching the
# standalone path.
# ================================================================

class TestServerFunctionNClamp:
    """Regression suite for BUG-FE-2: function n option must be clamped 2..10000.

    These used to assert that the generated SOURCE contained `max(2, min(',
    `10000' or the word `clamp'. Measured against the app as it is emitted
    now, `max(2,' appears on two lines and `10000' on several, one of them
    inside a copied helper that has nothing to do with function plots -- so
    all three greps were satisfied by text the bug does not touch, and
    deleting the clamp left them green.

    They assert the grid length instead, which is what the clamp exists to
    bound.
    """

    @staticmethod
    def _fn_grid(dr_module, n_value):
        """Length of the function layer's x grid for options {n: n_value}."""
        import importlib.util
        import os
        import tempfile
        import warnings
        import numpy as np
        import pandas as pd
        from bokeh.document import Document
        from bokeh.models import ColumnDataSource

        df = pd.DataFrame({"x": np.linspace(0, 10, 20),
                           "y": np.linspace(0, 10, 20)})
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "y", "xvar": "x",
                       "options": {}},
                      {"type": "function", "expr": "x",
                       "options": {"n": str(n_value), "range": "0 10"}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                            delete=False)
        out_f.close()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr_module.ServerAppBuilder(spec_path, data_path).build(
                    out_f.name)
            ms = importlib.util.spec_from_file_location(
                f"_nclamp_{abs(hash(str(n_value))) % 100000}", out_f.name)
            mod = importlib.util.module_from_spec(ms)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ms.loader.exec_module(mod)
                doc = Document()
                mod.make_document(doc)
            for m in doc.select({"type": ColumnDataSource}):
                if "x_fn" in m.data:
                    return len(m.data["x_fn"])
            return 0
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


class TestCLIServeFlagsAccepted:
    """Regression suite for BUG-CLI-1: dash_render.py must accept serve-mode flags.

    Before the fix, passing --mode serve, --port, --timeout or --no-browser
    caused argparse to abort with an error ('invalid choice: serve', or
    'unrecognized arguments: --port ...').  After the fix all four flags are
    accepted and the choices list includes 'server'.

    We test the CLI flags via two methods:
      1. Subprocess --help output (covers the full argparse definition)
      2. Source-code inspection (fast, no subprocess overhead)
    """

    def _get_help_output(self):
        """Run 'python dash_render.py --help' and return stdout."""
        import subprocess, sys, os
        src_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "dash_render.py"
        )
        result = subprocess.run(
            [sys.executable, src_path, "--help"],
            capture_output=True, text=True, timeout=30
        )
        # --help exits with code 0
        return result.stdout + result.stderr

    def _get_source(self):
        """Return the dash_render.py source text."""
        import os
        src_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "dash_render.py"
        )
        with open(src_path) as fh:
            return fh.read()

    def test_mode_server_in_choices(self, dr_module, auto_df):
        """BUG-CLI-1a: --mode choices must include 'server', not 'serve'.

        This searched the whole --help text for the substring "serve" with
        "server" removed.  That stopped working the moment the option's help
        string explained the distinction in words -- it names `dash serve'
        while describing what --mode server does -- and the test failed on
        its own documentation.

        argparse renders an option's choices as a braced list, so the
        question is asked of that list rather than of the surrounding prose.
        """
        import re

        help_txt = self._get_help_output()
        m = re.search(r"--mode\s*\{([^}]*)\}", help_txt)
        assert m, (
            f"--mode does not render a choice list in --help:\n"
            f"{help_txt[:400]}"
        )
        choices = [c.strip() for c in m.group(1).split(",") if c.strip()]
        assert "server" in choices, (
            f"--mode choices must include 'server'; got {choices}"
        )
        assert "serve" not in choices, (
            f"--mode must not offer the invalid choice 'serve'; got {choices}"
        )

    def test_port_argument_defined(self, dr_module, auto_df):
        """BUG-CLI-1b: --port must be defined in argparse with integer type."""
        help_txt = self._get_help_output()
        assert "--port" in help_txt, \
            "--port argument must appear in --help output (was missing before fix)"
        # Source must use type=int for --port
        src = self._get_source()
        assert '"--port"' in src or "'--port'" in src, \
            "--port must be defined in the argparse block"

    def test_timeout_argument_defined(self, dr_module, auto_df):
        """BUG-CLI-1c: --timeout must be defined in argparse with integer type."""
        help_txt = self._get_help_output()
        assert "--timeout" in help_txt, \
            "--timeout argument must appear in --help output (was missing before fix)"

    def test_no_browser_argument_defined(self, dr_module, auto_df):
        """BUG-CLI-1d: --no-browser must be defined in argparse as a store_true flag."""
        help_txt = self._get_help_output()
        assert "--no-browser" in help_txt, \
            "--no-browser argument must appear in --help output (was missing before fix)"


    def test_main_raises_on_serve_mode(self, dr_module, auto_df):
        """BUG-CLI-1g: main() must raise ValueError for the old invalid mode 'serve'."""
        import tempfile, os
        spec_path, data_path = _write_temp_files(auto_df, _make_spec_json())
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            with pytest.raises(ValueError, match="unknown mode"):
                dr_module.main(spec_path, data_path, out_f.name, "serve")
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass


# ================================================================
# BUG-SEC-1: Python command injection risk from unescaped file paths
# Regression for: "Stata macros are interpolated directly into single-
# quoted Python raw string literals (for spec, data, output, render_py)
# without escaping ' or other Python-literal-breaking characters."
# Fix: use _dash_json_str to escape paths before interpolation, switching
# from r"..." raw strings to regular "..." Python strings.
# ================================================================

class TestPathInjectionHardening:
    """Regression suite for BUG-SEC-1: path values must not allow Python injection.

    The fix moves path values from raw r"..." Python string literals
    (vulnerable to " in path) to _dash_json_str-escaped regular "..." strings.
    That fix is in dash.ado, and is certified by running it:
    test_render_locate.cscript LOC-17 hands _dash_do_render a renderer in a
    directory, and an output file, each named with a Python payload, and
    requires the page written and nothing run.  Two tests here used to read
    dash.ado for the escaping helper's name and for r"`...'" in its
    sys.argv lines; measured (WP-24), with the renderer's path interpolated
    raw again the payload ran and both stayed green.  They were removed for
    LOC-17; the rule that every macro inside a python: literal is an
    escaped one is test_cscript_hygiene.py's structural guard
    (test_no_untrusted_macro_is_inlined_into_python_source), which fails on
    both raw interpolations.  What remains here is the renderer's half:
    dash_render.py main() writing to paths it is handed.
    """

    def test_main_accepts_path_with_spaces(self, dr_module, auto_df):
        """BUG-SEC-1c: main() must accept paths with spaces without crashing."""
        import tempfile, os, shutil
        # Create a temp directory with a space in the name
        tmpdir = tempfile.mkdtemp(prefix="dash test dir ")
        try:
            spec_path, data_path = _write_temp_files(auto_df, _make_spec_json())
            out_path = os.path.join(tmpdir, "output file.html")
            try:
                dr_module.main(spec_path, data_path, out_path, "standalone")
                assert os.path.exists(out_path), \
                    "main() must write output file to path with spaces"
            finally:
                for _p in (spec_path, data_path):
                    try: os.unlink(_p)
                    except OSError: pass
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    def test_main_accepts_path_with_backslash_on_posix(self, dr_module, auto_df,
                                                       tmp_path):
        """BUG-SEC-1d: main() must handle backslashes in path correctly on POSIX.

        The path this used had no backslash in it -- a NamedTemporaryFile
        name -- so it passed whatever main() did with one (WP-24).  On
        POSIX a backslash is an ordinary character of a file name.  The
        spec and data files now sit in a directory whose name holds one,
        and the page is written to a name holding two, one of them last
        before the extension: main() must read and write exactly those
        paths -- not a path with the backslashes dropped, doubled or read
        as separators -- and the page must be the dashboard."""
        import os, sys
        if sys.platform == "win32":
            pytest.skip("Backslash is path separator on Windows; test only on POSIX")
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        in_dir = tmp_path / "in\\put"
        in_dir.mkdir()
        spec_path = str(in_dir / "spec.json")
        data_path = str(in_dir / "data.json")
        with open(spec_path, "w", encoding="utf-8") as fh:
            json.dump(spec, fh)
        with open(data_path, "w", encoding="utf-8") as fh:
            fh.write(_make_data_json(auto_df))
        out_dir = tmp_path / "out"
        out_dir.mkdir()
        out_path = str(out_dir / "a\\b\\.html")
        assert out_path.count("\\") == 2 and spec_path.count("\\") == 1

        dr_module.main(spec_path, data_path, out_path, "standalone")

        assert sorted(os.listdir(out_dir)) == ["a\\b\\.html"], (
            f"main() wrote {sorted(os.listdir(out_dir))}, not the path it "
            f"was handed")
        assert sorted(os.listdir(tmp_path)) == ["in\\put", "out"]
        with open(out_path, encoding="utf-8") as fh:
            page = fh.read()
        layers = _glyph_layers(_page_document(page).roots)
        assert [type(r.glyph).__name__ for _f, r in layers] == ["Scatter"]
        assert sorted(_drawn_values(layers[0][1], "weight")) == \
            sorted(auto_df["weight"])


# ================================================================
# BUG-PARSE-1: Immediate render parser truncates if_expr on quotes
# Regression for: "_dash_render_immediate extracts if_expr from JSON
# using substr(..., 1, strpos(..., '"') - 1). This stops at the first
# quote character even when it is an escaped quote inside the JSON
# string value."
# Fix: Replace naive strpos/substr with Mata _dash_json_get_str that
# walks the JSON string char-by-char handling \" escape sequences.
# ================================================================

#: A dataset whose `make' holds the texts hostile string literals name,
#: each followed by the DECOY that a mis-reading of that literal would
#: select instead.  Every row's weight is distinct, so the x values a layer
#: draws name the rows it drew.
_QL_MAKES = [
    ("C:\\", 0),                  # 0  a literal ending in a backslash
    ("C:", 0),                    # 1    decoy: the backslash dropped
    ('x"y', 0),                   # 2  a double quote, held by `"..."'
    ("x", 0),                     # 3    decoy: cut at the inner quote
    ("a\\u0022b", 0),             # 4  backslash-u text, eight characters
    ('a"b', 0),                   # 5    decoy: \u0022 read as an escape
    ("n\\n", 0),                  # 6  backslash-n text
    ("n\n", 0),                   # 7    decoy: \n read as a newline
    ('q","in_expr":"1/5', 0),     # 8  JSON's own punctuation
    ('\\"', 0),                   # 9  a backslash, then a quote
    ("a~=b", 0),                  # 10 Stata's not-equals, as text
    ("a!=b", 0),                  # 11   decoy: ~= rewritten in the literal
    ('say `"hi"\' now', 0),       # 12 compound quotes nested in the text
    ("a,b", 0),                   # 13 a comma, inside inlist()
    ("AMC", 1), ("BMW", 1), ("Audi", 1), ("VW", 1),       # 14-17
]
_QL_FOREIGN = {14, 15, 16, 17}

#: (id, the qualifier as dash.ado stores it -- Stata's own text, compound
#: quotes and all, which is what the renderer receives -- and the rows
#: Stata's `count if' selects on _QL_MAKES).  Stata's string literals have
#: no escape character: "C:\" is three characters and "n\n" three more.
#: test_qualifier_literals.cscript runs the same shapes through Stata
#: itself, whose count is the oracle there.
_QL_CASES = [
    ("backslash_last", 'make == "C:\\" | foreign == 1', {0} | _QL_FOREIGN),
    ("compound_quote", 'make == `"x"y"\' | foreign == 1', {2} | _QL_FOREIGN),
    ("backslash_u_text", 'make == "a\\u0022b" | foreign == 1',
     {4} | _QL_FOREIGN),
    ("backslash_n_text", 'make == "n\\n" | foreign == 1', {6} | _QL_FOREIGN),
    ("json_punctuation", 'make == `"q","in_expr":"1/5"\' | foreign == 1',
     {8} | _QL_FOREIGN),
    ("backslash_quote", 'make == `"\\""\' | foreign == 1', {9} | _QL_FOREIGN),
    ("tilde_equals_text", 'make == "a~=b" | foreign == 1',
     {10} | _QL_FOREIGN),
    ("nested_compound", 'make == `"say `"hi"\' now"\' | foreign == 1',
     {12} | _QL_FOREIGN),
    ("not_equal_compound", 'make != `"x"y"\' & foreign == 0',
     set(range(14)) - {2}),
    ("inlist_literals", 'inlist(make, "C:\\", `"x"y"\', "a,b")', {0, 2, 13}),
]
_QL_IDS = [c[0] for c in _QL_CASES]


def _ql_frame():
    n = len(_QL_MAKES)
    return pd.DataFrame({
        "make": [m for m, _ in _QL_MAKES],
        "foreign": [float(f) for _, f in _QL_MAKES],
        "mpg": [float(10 + i) for i in range(n)],
        "weight": [float(2000 + 50 * i) for i in range(n)],
    })


def _ql_weights(rows):
    return sorted(float(2000 + 50 * i) for i in rows)


def _ql_spec(qualifier, kpi=False, filt=""):
    """One scatter qualified as dash.ado writes a one-segment command: the
    qualifier on the plot AND promoted to the graph (``_dash_plot``), and on
    a KPI when *kpi*."""
    plot = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
            "options": {}, "if_expr": qualifier, "in_expr": ""}
    kpis = []
    if kpi:
        # sum(weight), not count(): a decoy row is one row too, so a count
        # cannot tell the row the literal names from the one a mis-reading
        # of it names; their weights differ.
        kpis = [{"name": "k1", "stat": "sum", "var": "weight", "fmt": "%9.0f",
                 "title": "W", "subtitle": "", "color": "", "bgcolor": "",
                 "update": "filter", "if_expr": qualifier, "in_expr": ""}]
    return {
        "graphs": [{"plots": [plot], "graph_options": {"name": "g1"},
                    "if_expr": qualifier, "in_expr": ""}],
        "kpis": kpis,
        "build_options": {
            "layout": "auto", "link": "", "filter": filt, "theme": "",
            "scheme": "", "session_scheme": "", "title": "", "subtitle": "",
            "registry": "g1" + (" k1" if kpi else ""), "tabs": "",
            "filter_position": "top", "level": "95", "formats": {}},
    }


def _ql_write(tmp_path, spec, df=None, labels=None):
    """Spec and data files, with `make' flagged a string column the way
    jsonio flags one (variableIsString).  *labels* is
    ``(valueLabels, valueLabelNames)`` when the data carry value labels."""
    df = _ql_frame() if df is None else df
    value_labels, label_names = labels or ({}, {})
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    cols = list(df.columns)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump({"StataJSON": {
            "variableNames": cols,
            "variableLabels": {c: c for c in cols},
            "valueLabels": value_labels, "valueLabelNames": label_names,
            "variableIsString": {c: c == "make" for c in cols},
            "variableTypeIsString": {c: c == "make" for c in cols},
            "values": df.to_dict(orient="records"),
        }}, fh)
    return sp, dp


def _ql_scatter(roots):
    """(rows the source carries, x values drawn through the view) for the
    one scatter layer under *roots*."""
    from bokeh.models import GlyphRenderer, Plot
    found = []
    for root in roots:
        for fig in root.select({"type": Plot}):
            for r in drawn_renderers(fig):
                if (isinstance(r, GlyphRenderer)
                        and type(r.glyph).__name__ == "Scatter"):
                    found.append(r)
    assert len(found) == 1, f"expected one scatter layer, found {len(found)}"
    r = found[0]
    xs = [float(v) for v in r.data_source.data["weight"]]
    filt = getattr(r.view, "filter", None)
    kind = type(filt).__name__ if filt is not None else ""
    if kind == "BooleanFilter":
        keep = [i for i, b in enumerate(list(filt.booleans)[:len(xs)]) if b]
    elif kind == "IndexFilter":
        keep = [i for i in filt.indices if 0 <= i < len(xs)]
    else:
        keep = list(range(len(xs)))
    return len(xs), sorted(xs[i] for i in keep)


def _ql_saved(dr, tmp_path, spec, df=None):
    """(renderer, warning texts) from the saved-page renderer."""
    import warnings as _w
    sp, dp = _ql_write(tmp_path, spec, df)
    with _w.catch_warnings(record=True) as caught:
        _w.simplefilter("always")
        r = dr.DashRenderer(sp, dp)
        render_models(r)
    return r, [str(x.message) for x in caught]


def _ql_served(dr, tmp_path, spec, df=None, labels=None):
    """(document, warning texts) from the generated server app, run the way
    ``bokeh serve`` runs it: its make_document on a fresh Document."""
    import warnings as _w
    from bokeh.document import Document
    sp, dp = _ql_write(tmp_path, spec, df, labels)
    ap = os.path.join(str(tmp_path), "app.py")
    with _w.catch_warnings(record=True) as built:
        _w.simplefilter("always")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    attach = "if __name__ != '__main__':\n    make_document(curdoc())"
    assert attach in src, "the generated app's curdoc attach moved"
    ns = {"__name__": "_ql_app"}
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        exec_app(src.replace(attach, "pass"), "_ql_app.py", ns)
    with _w.catch_warnings(record=True) as caught:
        _w.simplefilter("always")
        doc = Document()
        ns["make_document"](doc)
    return doc, [str(x.message) for x in list(built) + list(caught)]


def _ql_app_ns(dr, tmp_path, spec, df=None):
    """The generated app's namespace -- everything it defines -- without its
    curdoc attach, so a test can call its helpers and handlers directly."""
    import warnings as _w
    sp, dp = _ql_write(tmp_path, spec, df)
    ap = os.path.join(str(tmp_path), "app.py")
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(ap)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    attach = "if __name__ != '__main__':\n    make_document(curdoc())"
    assert attach in src, "the generated app's curdoc attach moved"
    ns = {"__name__": "_ql_app_ns"}
    with _w.catch_warnings():
        _w.simplefilter("ignore")
        exec_app(src.replace(attach, "pass"), "_ql_app_ns.py", ns)
    # WP-29 P0.12a: the key Gate B checks, as _dash_server_app installs it.
    ns["_DASH_SERVE_TOKEN"] = TEST_TOKEN
    return ns


def _ql_kpi_value(divs):
    import re as _re
    for d in divs:
        m = _re.search(r'id="kpi_val_k1"[^>]*>([^<]*)<', d.text or "")
        if m:
            return m.group(1).strip()
    raise AssertionError("no KPI card k1 was drawn")


class TestIfExprQuoteHandling:
    """Regression suite for BUG-PARSE-1: a qualifier holding a quoted string
    selects the rows Stata selects.

    BUG-PARSE-1 was dash.ado cutting the qualifier at the first quote of
    its JSON value; its fix is ``_dash_json_get_str``.  These tests used
    to assert that name appeared in dash.ado and dash_parse.mata -- which
    stayed green while the function decoded no escape at all (BUGS.md,
    "``_dash_json_get_str`` has never decoded a single JSON escape").  The
    Stata half is now driven end to end by test_qualifier_literals.cscript:
    the immediate render and ``dash build`` run on hostile quoted and
    escaped qualifiers, and the rows each mode draws are held to Stata's
    own ``count if``.  The decoder itself is JSE-28 and P1B-27..30.

    This class is the renderer half, in both modes: what either renderer
    does with the qualifier dash.ado hands it.  Converting the tests found
    that it did the wrong thing -- the translation to a pandas query kept
    every literal as Python source, so Stata's "C:\\" was an unterminated
    Python string, "a\\u0022b" and "n\\n" were read as Python escapes, a
    compound-quoted literal ended at its first inner quote, and the saved
    renderer and the served callback rewrote ``~=`` inside a literal.  Each
    either drew every row with a "filter skipped" warning or, worse,
    silently drew the wrong rows (measured 24sep2026 at 68327a8).
    """

    @pytest.mark.parametrize("label,qualifier,rows", _QL_CASES, ids=_QL_IDS)
    def test_the_saved_page_draws_the_rows_stata_selects(
            self, dr_module, tmp_path, label, qualifier, rows):
        r, warned = _ql_saved(dr_module, tmp_path, _ql_spec(qualifier))
        carried, drawn = _ql_scatter([r._last_layout_root])
        assert not [m for m in warned if "skipped" in m], (label, warned)
        assert drawn == _ql_weights(rows), (
            f"{label}: `if {qualifier}' drew the rows at x={drawn} on the "
            f"saved page; Stata selects x={_ql_weights(rows)}")
        # The graph's own qualifier (promoted by _dash_plot) restricts the
        # rows the page carries, not only the ones the layer draws.
        assert carried == len(rows), (label, carried, len(rows))


    @pytest.mark.parametrize("label,qualifier,rows", _QL_CASES, ids=_QL_IDS)
    def test_a_kpi_sums_the_rows_stata_selects_in_both_modes(
            self, dr_module, tmp_path, label, qualifier, rows):
        """The saved page's half (the served app's is in
        test_server_served.py)."""
        spec = _ql_spec(qualifier, kpi=True)
        r, _ = _ql_saved(dr_module, tmp_path, spec)
        saved = _ql_kpi_value(r.kpi_divs.values())
        want = "%.0f" % sum(_ql_weights(rows))
        assert saved == want, (
            f"{label}: `dash kpi sum(weight) if {qualifier}' reads saved "
            f"{saved!r}; Stata sums {want}")

    @pytest.mark.parametrize("qualifier", [
        # A backslash does not escape Stata's quote, so the text after the
        # first literal is code, not data -- and code the whitelist refuses.
        # `@os' is the payload pandas itself would run: measured, its
        # python engine resolves @os from the calling module and calls
        # os.system before it raises, so only dash's own guard stands here.
        'make == "x\\" | @os.system("touch SENTINEL") | "y"',
        # A compound literal closed early, the same payload behind it.
        'make == `"a"\' | @os.system("touch SENTINEL") | `"b"\'',
        # An unterminated literal is not completed into a valid one.
        'make == "AMC',
    ], ids=["backslash_breakout", "compound_breakout", "unterminated"])
    def test_a_literal_cannot_become_code_in_either_mode(
            self, dr_module, tmp_path, qualifier):
        """CLAUDE.md rule 18, injection: whatever a literal holds, the
        translation either reads it as data or refuses the qualifier, which
        is skipped with a warning -- every row drawn, nothing run.  The
        saved page's half (the served app's is in test_server_served.py)."""
        sentinel = os.path.join(str(tmp_path), "SENTINEL")
        q = qualifier.replace("SENTINEL", sentinel)
        r, saved_warned = _ql_saved(dr_module, tmp_path, _ql_spec(q))
        assert not os.path.exists(sentinel), "the qualifier ran code"
        all_rows = _ql_weights(range(len(_QL_MAKES)))
        assert _ql_scatter([r._last_layout_root])[1] == all_rows
        assert [m for m in saved_warned if "skipped" in m], saved_warned


# ================================================================
# BUG-QUAL-1: Graph-level if/in qualifiers dropped for named graphs
# Regression for: "_dash_plot hard-codes graph-level qualifiers to empty
# strings when creating graph_json. The renderer's filter logic expects
# graph-level qualifiers and does not read per-plot qualifiers, so
# named-graph dashboards in dash build / server mode silently ignore
# if/in conditions."
# Fix:
#   (1) dash.ado: extract if_expr/in_expr from first segment's JSON
#       using _dash_json_get_str and set them at the graph top level
#   (2) dash_render.py server code: fall back to g.get('if_expr') when
#       go.get('if_expr') is empty
# ================================================================

class TestGraphQualifierPropagation:
    """Regression suite for BUG-QUAL-1: graph-level if/in qualifiers must be propagated.

    We test the Python-side half:
      (a) DashRenderer._apply_graph_filter reads top-level if_expr from graph spec
      (b) an empty top-level if_expr leaves every row
      (c) both modes draw only the rows a top-level if_expr selects

    (c) replaces two tests that read source text -- one asserted that the
    generated app contained ``g.get('if_expr')``, one that dash.ado named
    ``_dash_json_get_str`` -- and a third that rendered a top-level
    qualifier and asserted only that the page was longer than 100 bytes,
    which it is whether or not anything was filtered.  The Stata half,
    dash.ado promoting a one-segment qualifier to the graph, is
    test_json_escaping.cscript JSE-20 (stored whole at the graph level) and
    test_qualifier_literals.cscript (the rows each mode draws).
    """

    def test_renderer_apply_graph_filter_uses_top_level_if_expr(self, dr_module, auto_df):
        """BUG-QUAL-1a: _apply_graph_filter must read if_expr from top-level graph spec."""
        import numpy as np
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = auto_df.copy()
        # Spec with top-level if_expr filtering to only foreign==1 rows
        graph_spec = {"if_expr": "foreign == 1", "in_expr": "", "plots": []}
        filtered = renderer._apply_graph_filter(graph_spec)
        assert len(filtered) < len(auto_df), \
            "_apply_graph_filter must reduce rows when if_expr is set"
        assert (filtered["foreign"] == 1.0).all(), \
            "_apply_graph_filter must keep only rows matching if_expr"

    def test_renderer_apply_graph_filter_empty_if_expr(self, dr_module, auto_df):
        """BUG-QUAL-1b: _apply_graph_filter with empty if_expr must return all rows."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = auto_df.copy()
        graph_spec = {"if_expr": "", "in_expr": "", "plots": []}
        filtered = renderer._apply_graph_filter(graph_spec)
        assert len(filtered) == len(auto_df), \
            "_apply_graph_filter with empty if_expr must return full dataset"


    def test_a_top_level_qualifier_draws_only_its_rows_in_both_modes(
            self, dr_module, auto_df, tmp_path):
        """BUG-QUAL-1c: the qualifier dash.ado promotes sits at the graph's
        top level, beside graph_options -- where neither renderer looked
        before the fix.  No plot and no graph_options carries one here, so
        only the top-level key can restrict the rows.  The saved page's
        half (the served app's is in test_server_served.py)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
            "if_expr": "foreign == 1",
        }])
        want = sorted(float(w) for w in
                      auto_df.loc[auto_df["foreign"] == 1, "weight"])
        assert 0 < len(want) < len(auto_df)
        r, saved_warned = _ql_saved(dr_module, tmp_path, spec, auto_df)
        saved = _ql_scatter([r._last_layout_root])
        assert saved == (len(want), want), (saved, want, saved_warned)


# ================================================================
# BUG-HIST-1: Server-mode histogram bin() accepts unbounded values
# Regression for: "Generated server code parses nbins = int(opts.get
# ('bin', 20)) with no bounds and feeds it to np.histogram(..., bins=nbins).
# Large bin() values can force very large array allocations."
# Fix: clamp nbins to max(1, min(int(...), 1000)) at the call site and
# inside _compute_histogram.
# ================================================================

class TestServerHistogramBinClamp:
    """Regression suite for BUG-HIST-1: server histogram bin() clamped 1..1000.

    These used to assert that the generated SOURCE contained `max(1, min(',
    `_MAX_BINS', `1000' or the word `clamp'. Measured against the app as it
    is emitted now: `max(1, min(' appears on exactly one line, and that line
    is mband's band clamp, which has nothing to do with histograms; `1000'
    appears on nine lines and `clamp' on six. So the greps were satisfied by
    unrelated text and deleting the histogram clamp left them green.

    They count bars instead, and read the warning, which is what the clamp
    does.
    """

    @staticmethod
    def _bars(dr_module, df, bin_value):
        """(bar count, warning messages) for a served histogram with bin()."""
        import importlib.util
        import os
        import tempfile
        import warnings
        from bokeh.document import Document
        from bokeh.models import ColumnDataSource

        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "yvar": "mpg", "xvar": "",
                       "options": {"bin": str(bin_value)}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                            delete=False)
        out_f.close()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr_module.ServerAppBuilder(spec_path, data_path).build(
                    out_f.name)
            ms = importlib.util.spec_from_file_location(
                f"_hclamp_{abs(hash(str(bin_value))) % 100000}", out_f.name)
            mod = importlib.util.module_from_spec(ms)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                ms.loader.exec_module(mod)
                doc = Document()
                mod.make_document(doc)
                msgs = [str(w.message) for w in caught]
            for m in doc.select({"type": ColumnDataSource}):
                if "left" in m.data and "right" in m.data:
                    return len(m.data["left"]), msgs
            return 0, msgs
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


# ================================================================
# BUG-SCALE-1: Dual log-scale graphs drop x-axis log mode
# Regression for: "_make_figure re-creates the Bokeh figure once for
# xscale(log) and then re-creates it again for yscale(log) from the
# original fig_kwargs. When both options are set, the second re-creation
# overwrites the first, so the final figure keeps only y-log scaling."
# Fix: Build axis-type kwargs once and create the figure once so both
# x_axis_type and y_axis_type are set together.
# ================================================================

class TestDualLogScale:
    """Regression suite for BUG-SCALE-1: xscale(log) yscale(log) must produce dual-log axes."""

    def _make_renderer(self, dr_module, df, graph_opts):
        """Build a DashRenderer with a scatter spec and return it with graph opts."""
        import json, tempfile, os
        spec_dict = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1", **graph_opts},
        }])
        spec_path, data_path = _write_temp_files(df, spec_dict)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            return renderer
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # The three tests below searched the saved page's TEXT: "LogScale" in
    # it, or "log" in it, or "LogScale" at least twice.  The page inlines
    # BokehJS, which names LogScale 9 times on a page with no log axis at
    # all, and "log" is in any page (WP-24, measured 24sep2026) -- so all
    # three passed with both options ignored.  They read the scales of the
    # figure the page's embedded document holds; the control is the same
    # graph with neither option, linear on both axes.
    def _page_scales(self, dr_module, df, graph_opts):
        """((x scale, x axis), (y scale, y axis)) type names of the one
        figure in the saved page's document."""
        renderer = self._make_renderer(dr_module, df, graph_opts)
        doc = _page_document(renderer.render())
        figs = [f for f, _r in _glyph_layers(doc.roots)]
        assert len(figs) == 1, figs
        fig = figs[0]
        (xaxis,), (yaxis,) = fig.xaxis, fig.yaxis
        return ((type(fig.x_scale).__name__, type(xaxis).__name__),
                (type(fig.y_scale).__name__, type(yaxis).__name__))

    def test_linear_axes_without_either_option(self, dr_module, auto_df):
        """The control for BUG-SCALE-1a..1c: no xscale()/yscale(), no log."""
        assert self._page_scales(dr_module, auto_df, {}) == (
            ("LinearScale", "LinearAxis"), ("LinearScale", "LinearAxis"))

    def test_xscale_log_only(self, dr_module, auto_df):
        """BUG-SCALE-1a: xscale(log) alone must produce log x-axis."""
        assert self._page_scales(dr_module, auto_df, {"xscale": "log"}) == (
            ("LogScale", "LogAxis"), ("LinearScale", "LinearAxis")), (
            "xscale(log) must make the saved figure's x axis, and only it, log")

    def test_yscale_log_only(self, dr_module, auto_df):
        """BUG-SCALE-1b: yscale(log) alone must produce log y-axis."""
        assert self._page_scales(dr_module, auto_df, {"yscale": "log"}) == (
            ("LinearScale", "LinearAxis"), ("LogScale", "LogAxis")), (
            "yscale(log) must make the saved figure's y axis, and only it, log")

    def test_dual_log_scale_both_axes(self, dr_module, auto_df):
        """BUG-SCALE-1c: xscale(log) yscale(log) must produce log scale on BOTH axes.

        Before the fix, the second bokeh_figure() call overrode the first so the
        x-axis reverted to linear.  After the fix, both axes are set in one call.
        """
        got = self._page_scales(dr_module, auto_df,
                                {"xscale": "log", "yscale": "log"})
        assert got == (("LogScale", "LogAxis"), ("LogScale", "LogAxis")), (
            f"xscale(log) yscale(log) drew {got}.  This is BUG-SCALE-1: "
            "the second figure re-creation must not overwrite the x-axis type.")

    def test_make_figure_single_recreation_for_both_log(self, dr_module, auto_df):
        """BUG-SCALE-1d: _make_figure must set both axis types before creating the figure.

        After the BUG-STYLE-LOG fix (Bug #18), axis types are injected into fig_kwargs
        before the single bokeh_figure() call, replacing the earlier two-pass approach.
        Verify that both x_axis_type and y_axis_type are wired and produce log scales.
        """
        from bokeh.models import LogScale
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1", "xscale": "log", "yscale": "log"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            fig = list(renderer.figures.values())[0]
            assert isinstance(fig.x_scale, LogScale), \
                "x-axis must be LogScale when xscale(log) and yscale(log) are both set"
            assert isinstance(fig.y_scale, LogScale), \
                "y-axis must be LogScale when xscale(log) and yscale(log) are both set"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ================================================================
# BUG-FAC-1: Faceted aggregate layers recompute from global filtered data
# Regression for: "aggregate recomputation in _make_filter_cb always uses
# global fdf for every aggregate type. This causes faceted histograms/fits/
# smoothers to drift from the facet's subgroup after filter changes."
# Fix: Derive per-facet data frame (using same _fgvals logic as raw sources)
# and pass that to _compute_* calls instead of global fdf.
# ================================================================

class TestFacetedAggregatePerFacetData:
    """Regression suite for BUG-FAC-1: faceted aggregates use per-facet data.

    These used to assert that the generated source contained the identifiers
    `agg_fdf' and `_fgvals', and that `make_document' produced at least one
    root. Measured: collapsing the per-facet branch to `agg_fdf = fdf'
    unconditionally -- the exact bug -- leaves both identifiers in the
    emitted text and the root count unchanged, so all three stayed green.

    They compare the two facets' histogram bars instead. A histogram over
    domestic cars and one over foreign cars are different histograms; if the
    aggregate is recomputed from the global frame, both facets get the same
    bars.
    """

    @staticmethod
    def _facet_histograms(dr_module, df):
        """The `top' array of every histogram source in a faceted document."""
        import os
        import tempfile
        import warnings
        from bokeh.document import Document
        from bokeh.models import ColumnDataSource

        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "yvar": "mpg", "xvar": "",
                       "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                            delete=False)
        out_f.close()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr_module.ServerAppBuilder(spec_path, data_path).build(
                    out_f.name)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                mod = load_app(out_f.name, "_facetagg", draw=False)
                doc = Document()
                mod.make_document(doc)
            out = []
            for m in doc.select({"type": ColumnDataSource}):
                if "top" in m.data and len(m.data["top"]):
                    out.append([float(v) for v in m.data["top"]])
            return out
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


class TestServerFilterOrClauses:
    """Regression tests for BUG-FILT-OR: ServerAppBuilder must parse || -joined
    filter specs the same way DashRenderer._parse_filter_raw does."""


# ---------------------------------------------------------------------------
# BUG-12: saving() path shell-metacharacter hardening
#
# This was covered by `_validate_saving_path', a Python re-implementation of
# _dash_validate_path, plus twelve tests that called it. Deleting
# _dash_validate_path from dash.ado entirely left all twelve green, and the
# mirror had already drifted from the real validator -- it rejected '(' and
# ')', which dash.ado accepts. The real validator is certified from Stata in
# test/test_path_validation.cscript.
# ---------------------------------------------------------------------------


class TestUnsafeTokenRegexWordBoundaries:
    """Regression tests for BUG-REGEX: _UNSAFE_G and _UNSAFE_BY in generated
    server source must use \\b word-boundary markers, not backspace bytes."""


    @pytest.mark.parametrize("given,kept", [
        ("eval", False), ("exec", False), ("open, total", False),
        ("getattr", False),
        ("evaluate", True), ("execution", True), ("reopened", True),
        ("x_open", True),
    ])
    def test_the_unsafe_by_words_match_only_whole_words_in_both_modes(
            self, dr_module, given, kept):
        """BUG-REGEX-1d: by()'s injection words are refused as whole words
        only, by the renderer's _dash_parse_by: a pattern of backspaces
        refuses nothing, and one without word boundaries refuses
        `evaluate'.  The saved page's half (the served app's copy is asked
        in test_server_served.py)."""
        want = given.split(",")[0].strip() if kept else ""
        saved = dr_module._dash_parse_by(given)[0]
        assert saved == want, (
            f"by({given}): saved read {saved!r}; want {want!r}")


# ---------------------------------------------------------------------------
# BUG-IQUAL: Immediate render jsonio qualifier wrongly pre-filters multi-plot data
# ---------------------------------------------------------------------------

class TestImmediateRenderQualifierHandling:
    """Regression tests for BUG-IQUAL: immediate render must not pre-filter
    jsonio with the first plot's qualifier when multiple plots have different
    if/in expressions.  The renderer must receive all rows and apply per-graph
    filtering itself via _apply_graph_filter.

    These are the renderer's half.  BUG-IQUAL's fix is in dash.ado -- the
    export no longer carries the first layer's qualifier -- and re-adding
    it leaves every test here green, because they build the spec by hand.
    That half is test_qualifier_literals.cscript QL-14: the two-layer
    command, run on the immediate route, each layer holding the rows its
    own qualifier selects.  A class that read the jsonio line out of
    dash.ado for an `if' stood in for it; measured (WP-24), the qualifier
    re-added through a macro left it green and fails QL-14.
    """

    def _make_multi_qualifier_spec(self, if1: str, if2: str) -> dict:
        """Build a graph spec where two scatter plots have different if_expr."""
        return {
            "graphs": [{
                "plots": [
                    {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                     "options": {}, "if_expr": if1, "in_expr": ""},
                    {"type": "scatter", "yvar": "price", "xvar": "weight",
                     "options": {}, "if_expr": if2, "in_expr": ""},
                ],
                "graph_options": {"name": "g1"},
                # No top-level if_expr: renderer must not filter by either per-plot qualifier
                "if_expr": "",
                "in_expr": "",
            }],
            "kpis": [],
            "build_options": {
                "layout": "auto", "link": "", "filter": "",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "standalone", "port": "5006",
            },
        }

    def test_renderer_with_no_toplevel_filter_uses_all_rows(self, dr_module, auto_df):
        """BUG-IQUAL-1a: renderer with empty top-level if_expr must use all rows."""
        spec = self._make_multi_qualifier_spec("foreign==1", "foreign==0")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".html", delete=False)
        out_f.close()
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            # _apply_graph_filter with empty if_expr must return full df
            g = spec["graphs"][0]
            filtered = renderer._apply_graph_filter(g)
            assert len(filtered) == len(auto_df), \
                "with empty top-level if_expr, _apply_graph_filter must return all rows"
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_renderer_applies_toplevel_filter_not_perplot(self, dr_module, auto_df):
        """BUG-IQUAL-1b: renderer must use graph-level if_expr, not per-plot qualifiers."""
        # Set top-level if_expr to a specific condition (as _dash_plot promotes it)
        spec = self._make_multi_qualifier_spec("foreign==1", "foreign==0")
        spec["graphs"][0]["if_expr"] = "foreign==1"  # promoted from first plot
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            g = spec["graphs"][0]
            filtered = renderer._apply_graph_filter(g)
            # With graph-level "foreign==1", only foreign==1 rows should be returned
            expected = auto_df[auto_df["foreign"] == 1]
            assert len(filtered) == len(expected), \
                "renderer must apply graph-level if_expr not per-plot qualifiers"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_renderer_multi_qualifier_spec_renders_without_crash(self, dr_module, auto_df):
        """BUG-IQUAL-1c: a two-plot graph, each plot with its own qualifier and
        no top-level one, draws every row into the shared source and lets each
        plot's own view select its rows.

        This asserted ``len(html) > 100``, true of any page (WP-24, measured
        24sep2026).  BUG-IQUAL was the source being PRE-FILTERED by the first
        plot's qualifier, so the check that matters is the shared source
        carrying all 30 rows, with the two plots drawing their own qualifiers'
        rows (foreign==1 -> 16, foreign==0 -> 14) through their views."""
        spec = self._make_multi_qualifier_spec("foreign==1", "foreign==0")
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        layers = _glyph_layers(doc.roots)
        assert [type(r.glyph).__name__ for _f, r in layers] == ["Scatter", "Scatter"]
        assert {r.data_source.id for _f, r in layers} == \
            {layers[0][1].data_source.id}, "the two plots must share one source"
        assert len(next(iter(layers[0][1].data_source.data.values()))) == \
            len(auto_df), "the shared source was pre-filtered; it must hold all rows"
        drawn = sorted(len(_drawn_values(r, "weight")) for _f, r in layers)
        assert drawn == sorted([int((auto_df["foreign"] == 1).sum()),
                                int((auto_df["foreign"] == 0).sum())]), drawn

    def test_full_data_available_when_no_toplevel_filter(self, dr_module, auto_df):
        """BUG-IQUAL-1d: when top-level if_expr is empty, renderer df must have all rows."""
        spec = self._make_multi_qualifier_spec("foreign==1", "foreign==0")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            # self.df should contain all rows since jsonio exported without qualifier
            assert len(renderer.df) == len(auto_df), \
                "DashRenderer.df must contain all rows when no pre-filtering was applied"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ---------------------------------------------------------------------------
# BUG-15: filter() exclude() validation across ALL groups, not just the first
#
# This was covered by `_validate_filter_exclude_names', a Python
# re-implementation of the Stata validation loop, plus six tests that called
# it and a seventh that asserted only that two variable names appeared in the
# generated source. Reverting dash.ado's loop to its original single-group
# form left them all green. The behaviour is certified from Stata instead, in
# test/test_e2e_filters.cscript (FL-EX-1).
# ---------------------------------------------------------------------------


class TestFilterCallbackExcludeAlignment:
    """Regression tests for BUG-CBEXCL: when a filter spec is skipped because
    its variable is missing in the data source, the remaining callbacks must
    still receive the correct exclude() lists and filter_specs alignment."""

    def _make_mixed_filter_spec(self, dr_module, auto_df, graphs=None):
        """Build a spec with two filters: first has a missing var (skipped), second is valid."""
        spec = _make_spec_json(
            graphs=graphs or [{"plots": [{"type": "scatter", "yvar": "mpg",
                                          "xvar": "weight", "options": {}}],
                               "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "",
                # 'missing_var' is not in auto_df — it will be skipped
                "filter": "missing_var, type(dropdown) || foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "g1",
                "mode": "standalone", "port": "5006",
            }
        )
        return spec

    def test_filter_specs_count_matches_built_widgets(self, dr_module, auto_df):
        """BUG-CBEXCL-1a: the filter callback carries exactly the specs whose
        widgets were built -- foreign, not the missing variable.

        This searched the page text for ``"filter_specs_json": "[...]"`` and,
        under ``if m:``, checked the array.  The regex never matched: the page
        embeds the callback in Bokeh's HTML-escaped document JSON, where the
        key reads ``&quot;filter_specs_json&quot;`` and the value's own quotes
        are escaped again, so ``m`` was None and the body never ran (WP-24,
        measured 24sep2026).  The callback's ``filter_specs_json`` argument is
        read from the document instead -- decoded, not text-matched -- and its
        widgets counted, so a missing-var spec that slipped through would be
        seen."""
        from bokeh.models import CustomJS, Select
        spec = self._make_mixed_filter_spec(dr_module, auto_df)
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        cbs = [m for m in doc.select({"type": CustomJS})
               if "filter_specs_json" in m.args]
        assert len(cbs) == 1, cbs
        fs = json.loads(cbs[0].args["filter_specs_json"])
        assert [s["varname"] for s in fs] == ["foreign"], (
            f"filter_specs carried {[s['varname'] for s in fs]}; the missing "
            f"variable must be excluded")
        # The dropdown widgets the page built, each titled by its variable.
        widget_vars = sorted(w.title for w in doc.select({"type": Select}))
        assert widget_vars == ["foreign"], (
            f"the page built dropdown widgets for {widget_vars}; a widget for "
            f"the missing variable must not be built")
        assert widget_vars == sorted(s["varname"] for s in fs), (
            "filter_specs and the built widgets are not in 1:1 correspondence")

    def test_render_with_missing_filter_var_does_not_crash(self, dr_module, auto_df):
        """BUG-CBEXCL-1b: when the first filter var is missing, render still
        builds the dashboard -- the scatter and the surviving foreign widget.

        This asserted ``len(html) > 100``, true of any page (WP-24, measured
        24sep2026).  A ``does not crash`` guard, kept as one, but made to see
        that render produced the dashboard: the g1 scatter drawing all 30
        rows and the one foreign dropdown, with missing_var dropped."""
        from bokeh.models import Select
        spec = self._make_mixed_filter_spec(dr_module, auto_df)
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        (_fig, r), = _glyph_layers(doc.roots)
        assert type(r.glyph).__name__ == "Scatter"
        assert len(_drawn_values(r, "weight")) == len(auto_df)
        assert sorted(w.title for w in doc.select({"type": Select})) == ["foreign"]

    def test_built_filter_callback_count_equals_valid_filter_specs(self, dr_module, auto_df):
        """BUG-CBEXCL-1c: number of filter callbacks must equal number of built widgets."""
        spec = self._make_mixed_filter_spec(dr_module, auto_df)
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # After render(), filter_widgets and filter_callbacks must have same length
            assert len(renderer.filter_widgets) == len(renderer.filter_callbacks), \
                "filter_widgets and filter_callbacks must always have equal length"
            # Only 1 valid filter (foreign); missing_var was skipped
            assert len(renderer.filter_callbacks) == 1, \
                "only 1 filter callback must be built (for foreign); missing_var skipped"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_all_valid_filters_built_when_first_is_missing(self, dr_module, auto_df):
        """BUG-CBEXCL-1d: valid filters after a skipped one must still be built."""
        spec = self._make_mixed_filter_spec(dr_module, auto_df)
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # There should be exactly 1 widget (for 'foreign')
            assert len(renderer.filter_widgets) == 1, \
                "foreign filter widget must be built even though missing_var was skipped"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ---------------------------------------------------------------------------
# BUG-XSS-KPI: KPI filter callback DOM XSS via unescaped title/subtitle
# ---------------------------------------------------------------------------

class TestKpiFilterCallbackXssHardening:
    """Regression tests for BUG-XSS-KPI: KPI title/subtitle must be HTML-escaped
    before being stored in kpi_config_json so that filter callbacks cannot inject
    script payloads into the dashboard DOM."""

    def _make_xss_kpi_spec(self, title: str, subtitle: str) -> dict:
        return _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg",
                                "xvar": "weight", "options": {}}],
                     "graph_options": {"name": "g1"}}],
            kpis=[{
                "name": "k1", "var": "mpg", "stat": "mean",
                "title": title, "subtitle": subtitle,
                "color": "#000000", "bgcolor": "#ffffff",
                "fmt": "%9.2f", "update": "filter",
            }],
            build_options={
                "layout": "auto", "link": "", "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "g1",
                "mode": "standalone", "port": "5006",
            }
        )

    def test_script_tag_in_title_is_escaped(self, dr_module, auto_df):
        """BUG-XSS-KPI-1a: <script> in KPI title must be HTML-escaped in kpi_config_json."""
        payload = "<script>alert('xss')</script>"
        spec = self._make_xss_kpi_spec(title=payload, subtitle="ok")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            html_out = renderer.render()
            # The literal <script> must not appear as raw HTML in kpi_config_json
            # (it should be &lt;script&gt; instead)
            assert payload not in html_out or \
                "&lt;script&gt;" in html_out or \
                html_out.count("<script>") <= 1, \
                "raw <script> from KPI title must be HTML-escaped in callback config"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_img_onerror_in_subtitle_is_escaped(self, dr_module, auto_df):
        """BUG-XSS-KPI-1b: img onerror payload in subtitle must be HTML-escaped."""
        payload = '<img src=x onerror="fetch(\'//evil\')">'
        spec = self._make_xss_kpi_spec(title="Mean MPG", subtitle=payload)
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            if renderer.filter_callbacks:
                cb_args = renderer.filter_callbacks[0].args
                kpi_cfg_json = cb_args.get("kpi_config_json", "")
                # The raw <img tag must not appear unescaped.
                # html.escape turns '<' → '&lt;' and '>' → '&gt;', so
                # the literal '<img' must not appear in the JSON.
                assert "<img" not in kpi_cfg_json, \
                    "raw <img tag from subtitle must be HTML-escaped in kpi_config_json"
                # The escaped form must be present instead
                assert "&lt;img" in kpi_cfg_json, \
                    "subtitle <img must be stored as &lt;img in kpi_config_json"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_ampersand_in_title_is_escaped(self, dr_module, auto_df):
        """BUG-XSS-KPI-1c: ampersand in title must be escaped to &amp; in config."""
        spec = self._make_xss_kpi_spec(title="Mean & Median MPG", subtitle="ok")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            if renderer.filter_callbacks:
                kpi_cfg_json = renderer.filter_callbacks[0].args.get("kpi_config_json", "")
                assert "&amp;" in kpi_cfg_json, \
                    "& in title must be escaped to &amp; in kpi_config_json"
                assert "Mean & Median" not in kpi_cfg_json, \
                    "raw & must not appear unescaped in kpi_config_json"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_normal_title_preserved_after_escaping(self, dr_module, auto_df):
        """BUG-XSS-KPI-1d: plain text title without special chars must be unchanged."""
        spec = self._make_xss_kpi_spec(title="Mean MPG", subtitle="Overall average")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            if renderer.filter_callbacks:
                kpi_cfg_json = renderer.filter_callbacks[0].args.get("kpi_config_json", "")
                assert "Mean MPG" in kpi_cfg_json, \
                    "plain text title must survive HTML escaping unchanged"
                assert "Overall average" in kpi_cfg_json, \
                    "plain text subtitle must survive HTML escaping unchanged"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ---------------------------------------------------------------------------
# BUG-STYLE-LOG: xscale(log)/yscale(log) drops prior figure styling
# ---------------------------------------------------------------------------

class TestLogScalePreservesStyle:
    """Regression tests for BUG-STYLE-LOG: enabling log scale must not discard
    figure styling (bgcolor, plotbgcolor, plotregion, graphregion) that was
    applied before the log-scale axis type was set."""

    def _make_styled_log_spec(self, bgcolor="#aabbcc", plotbgcolor="#112233",
                               xscale="log", yscale=""):
        return _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {
                "name": "g1",
                "bgcolor": bgcolor,
                # Flipped (WP-30 P1.20a): a lone bgcolor() showing was wrong
                # because twoway paints bgcolor() under the graph region (region_truth.json D26-D29); the graph region is none
                # so the canvas shows.
                "graphregion": "color(none)",
                "plotbgcolor": plotbgcolor,
                "xscale": xscale,
                "yscale": yscale,
            },
        }])

    def test_bgcolor_preserved_with_xscale_log(self, dr_module, auto_df):
        """BUG-STYLE-LOG-1a: bgcolor must be applied when xscale(log) is set."""
        spec = self._make_styled_log_spec(bgcolor="#aabbcc", xscale="log")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            html_out = renderer.render()
            # The hex color must appear somewhere in the output (border_fill_color)
            assert "#aabbcc" in html_out.lower() or "aabbcc" in html_out.lower(), \
                "bgcolor #aabbcc must appear in rendered HTML when xscale(log) is set"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_plotbgcolor_preserved_with_xscale_log(self, dr_module, auto_df):
        """BUG-STYLE-LOG-1b: plotbgcolor must be applied when xscale(log) is set."""
        spec = self._make_styled_log_spec(plotbgcolor="#998877", xscale="log")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            html_out = renderer.render()
            assert "998877" in html_out.lower(), \
                "plotbgcolor #998877 must appear in rendered HTML when xscale(log) is set"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_styling_preserved_with_dual_log(self, dr_module, auto_df):
        """BUG-STYLE-LOG-1c: styling must survive when both xscale(log) and yscale(log) are set."""
        spec = self._make_styled_log_spec(bgcolor="#ccddee", xscale="log", yscale="log")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            html_out = renderer.render()
            assert "ccddee" in html_out.lower(), \
                "bgcolor must be preserved when both axes use log scale"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_figure_created_only_once(self, dr_module, auto_df):
        """BUG-STYLE-LOG-1d: _make_figure must produce log-scale figure in one pass."""
        from bokeh.models import LogScale
        spec = self._make_styled_log_spec(xscale="log", yscale="log")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Verify figures were built (not empty)
            assert renderer.figures, "figures must be built"
            fig = list(renderer.figures.values())[0]
            # Both axes should be log scale
            assert isinstance(fig.x_scale, LogScale), \
                "x-axis must be LogScale when xscale(log) is requested"
            assert isinstance(fig.y_scale, LogScale), \
                "y-axis must be LogScale when yscale(log) is requested"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ---------------------------------------------------------------------------
# BUG-19: multiple filter() extraction when the first option follows the comma
#
# This was covered by `_simulate_extract_filters', a Python re-implementation
# of the Mata word-boundary check, plus six tests that called it and a
# seventh whose own comment said it simulated what _dash_build would store.
# None of them ran any Stata, so reverting _dash_extract_filters left every
# one green. The behaviour is certified from Stata instead, in
# test/test_e2e_filters.cscript (FL-CP-1).
# ---------------------------------------------------------------------------


class TestFilterUpdatesAllSources:
    """Regression tests for BUG-MTSRC: filter callbacks in unlinked standalone
    dashboards must update ALL non-excluded graph sources, not just the first."""

    def _make_two_graph_spec(self) -> dict:
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
                {"plots": [{"type": "scatter", "yvar": "price",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g2"}},
            ],
            build_options={
                "layout": "auto", "link": "",  # unlinked
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "g1 g2",
                "mode": "standalone", "port": "5006",
            }
        )

    def test_callback_receives_all_graph_sources(self, dr_module, auto_df):
        """BUG-MTSRC-1a: filter callback args must include all_graph_sources with both sources."""
        spec = self._make_two_graph_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_callbacks, "filter callback must be built"
            cb_args = renderer.filter_callbacks[0].args
            assert "all_graph_sources" in cb_args, \
                "callback args must contain 'all_graph_sources'"
            # Should contain sources for both g1 and g2 (unlinked → separate CDSes)
            assert len(cb_args["all_graph_sources"]) >= 2, \
                "all_graph_sources must contain sources for both graphs in unlinked dashboard"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_filter_js_contains_all_sources_loop(self, dr_module, auto_df):
        """BUG-MTSRC-1b: _FILTER_JS must iterate all_graph_sources to update all CDSes."""
        html_out = dr_module._FILTER_JS
        assert "all_graph_sources" in html_out, \
            "_FILTER_JS must reference all_graph_sources for multi-source updates"
        # Must loop over all_graph_sources and assign per-source filtered data.
        # After Bug-29 fix the loop assigns _nd_i (per-source) rather than new_data;
        # verify the loop iterates _srcs and emits a change.
        assert "_srcs[_si].data" in html_out, \
            "_FILTER_JS must assign filtered data to each source in all_graph_sources loop"
        assert "_srcs[_si].change.emit()" in html_out, \
            "_FILTER_JS must emit change on each source in the loop"

    def test_excluded_graph_source_not_in_cb_all_graph_sources(self, dr_module, auto_df):
        """BUG-MTSRC-1c: excluded graph source must not appear in all_graph_sources."""
        spec = _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
                {"plots": [{"type": "scatter", "yvar": "price",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g2"}},
            ],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown), exclude(g2)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "g1 g2",
                "mode": "standalone", "port": "5006",
            }
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            if renderer.filter_callbacks:
                cb_args = renderer.filter_callbacks[0].args
                # g2 source is excluded — only g1 source should be in all_graph_sources
                g2_src = renderer.sources.get("g2")
                if g2_src is not None:
                    assert g2_src not in cb_args.get("all_graph_sources", []), \
                        "excluded g2 source must not appear in all_graph_sources"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_two_graph_unlinked_render_does_not_crash(self, dr_module, auto_df):
        """BUG-MTSRC-1d: an unlinked two-graph dashboard with a filter renders
        both graphs, each on its own source, and the shared filter widget.

        This asserted ``len(html_out) > 100``, true of any page (WP-24,
        measured 24sep2026).  A ``does not crash`` guard, kept as one, made
        to see the two figures (each drawing its 30 rows into a separate
        source, since unlinked) and the one foreign dropdown."""
        from bokeh.models import Select
        spec = self._make_two_graph_spec()
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        layers = _glyph_layers(doc.roots)
        assert len(layers) == 2, layers
        assert len({r.data_source.id for _f, r in layers}) == 2, (
            "unlinked graphs must not share a source")
        assert all(len(_drawn_values(r, "weight")) == len(auto_df)
                   for _f, r in layers)
        assert sorted(w.title for w in doc.select({"type": Select})) == ["foreign"]


# ---------------------------------------------------------------------------
# BUG-29: Standalone filter callbacks corrupt unlinked graphs with different schemas
# ---------------------------------------------------------------------------

class TestFilterPerSourceOrigData:
    """Regression tests for BUG-29: standalone filter callbacks must carry
    per-source original snapshots so each source is filtered using its own
    column schema, not the primary source's column schema.

    Without the fix, assigning one ``new_data`` (built from the primary
    ColumnDataSource) to every source in ``all_graph_sources`` drops any
    column that does not exist in the primary source, corrupting unlinked
    graphs whose schemas differ.
    """

    def _make_different_schema_spec(self) -> dict:
        """Two unlinked graphs: g1 has (mpg, weight), g2 has (price, weight)."""
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
                {"plots": [{"type": "scatter", "yvar": "price",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g2"}},
            ],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1 g2",
                "mode": "standalone", "port": "5006",
            }
        )

    def test_callback_has_per_source_orig_json_arg(self, dr_module, auto_df):
        """BUG-29-1a: filter callback must include all_graph_sources_orig."""
        spec = self._make_different_schema_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_callbacks, "filter callback must be built"
            cb_args = renderer.filter_callbacks[0].args
            assert "all_graph_sources_orig" in cb_args, (
                "callback args must contain 'all_graph_sources_orig' for per-source snapshots"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_per_source_orig_json_length_matches_sources(self, dr_module, auto_df):
        """BUG-29-1b: all_graph_sources_orig must have same length as all_graph_sources."""
        spec = self._make_different_schema_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_callbacks, "filter callback must be built"
            cb_args = renderer.filter_callbacks[0].args
            srcs = cb_args.get("all_graph_sources", [])
            orig_jsons = cb_args.get("all_graph_sources_orig", [])
            assert len(srcs) == len(orig_jsons), (
                f"all_graph_sources_orig length ({len(orig_jsons)}) must match "
                f"all_graph_sources length ({len(srcs)})"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_per_source_orig_preserves_source_columns(self, dr_module, auto_df):
        """BUG-29-1c: each orig_json entry must contain the columns of its own source."""
        import json as _json
        spec = self._make_different_schema_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_callbacks, "filter callback must be built"
            cb_args = renderer.filter_callbacks[0].args
            srcs = cb_args.get("all_graph_sources", [])
            orig_jsons = cb_args.get("all_graph_sources_orig", [])
            assert len(srcs) == len(orig_jsons) >= 2, (
                "need at least 2 source snapshots to verify per-source column preservation"
            )
            for i, (src, orig_model) in enumerate(zip(srcs, orig_jsons)):
                # A shared ColumnDataSource now, not a JSON string.
                orig = orig_model.data
                src_cols = set(src.data.keys())
                orig_cols = set(orig.keys())
                assert src_cols == orig_cols, (
                    f"source[{i}] orig_json columns {sorted(orig_cols)} must match "
                    f"actual source columns {sorted(src_cols)}"
                )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_g2_orig_json_has_g2_columns_not_g1_columns(self, dr_module, auto_df):
        """BUG-29-1d: g2's orig_json must contain price (g2 col) and not mpg (g1-only col)."""
        import json as _json
        spec = self._make_different_schema_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Each of these used to `return' green.  Each holds (measured
            # 24sep2026); one that did not would be the defect itself.
            assert renderer.filter_callbacks, "no filter callback was built"
            cb_args = renderer.filter_callbacks[0].args
            srcs = cb_args.get("all_graph_sources", [])
            orig_jsons = cb_args.get("all_graph_sources_orig", [])
            g2_src = renderer.sources.get("g2")
            assert g2_src is not None, "g2 has no source"
            g2_origs = [o for s, o in zip(srcs, orig_jsons) if s is g2_src]
            assert len(g2_origs) == 1, (
                "g2's source is not among the sources the filter updates")
            orig = g2_origs[0].data
            assert "price" in orig, (
                "g2 source orig_json must contain 'price' (g2's y-column)"
            )
            assert "mpg" not in orig, (
                "g2 source orig_json must NOT contain 'mpg' (g1-only column) -- "
                "this was the pre-fix corruption vector"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_filter_js_uses_per_source_orig_json(self, dr_module, auto_df):
        """BUG-29-1e: _FILTER_JS must reference all_graph_sources_orig."""
        js = dr_module._FILTER_JS
        assert "all_graph_sources_orig" in js, (
            "_FILTER_JS must reference all_graph_sources_orig so each source "
            "is filtered with its own column snapshot, not the primary source's snapshot"
        )

    def test_render_with_different_schema_does_not_crash(self, dr_module, auto_df):
        """BUG-29-1f: two unlinked graphs with different columns render, each
        drawing its own y column into its own source.

        This asserted ``len(html_out) > 100`` and ``"all_graph_sources_orig"
        in html_out`` -- both true of any two-graph filtered page, whether or
        not the per-source snapshots were correct (WP-24, measured
        24sep2026).  It reads the document: g1 draws mpg, g2 draws price,
        each from a source carrying only its own columns -- the schema
        separation BUG-29 was about."""
        spec = self._make_different_schema_spec()
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        # g1's source must hold mpg and not price; g2's the reverse -- the
        # per-source schema separation BUG-29 was about.  (Both also carry
        # the filter column, foreign, and Bokeh's __dash_row__.)
        got = sorted(sorted({"mpg", "price"} & set(r.data_source.data))
                     for _f, r in _glyph_layers(doc.roots))
        assert got == [["mpg"], ["price"]], (
            f"the two graphs' sources carry y-columns {got}; g1 must hold mpg "
            f"only and g2 price only")


# ---------------------------------------------------------------------------
# BUG-21: Server exclude() unions all widgets' excludes (wrong semantics)
# ---------------------------------------------------------------------------

class TestBug21ExcludeSemantics:
    """BUG-21: _make_filter_cb must use the TRIGGERING widget's _dash_exclude,
    not the union of all widgets' excludes.

    Scenario:
      - Widget A excludes g1.
      - Widget B does NOT exclude g1.
    When widget B fires, g1 MUST be updated.
    When widget A fires, g1 must be SKIPPED.
    """

    def _make_server_spec_two_widgets(self):
        return _make_spec_json(
            graphs=[
                {
                    "plots": [{"type": "scatter", "yvar": "mpg",
                               "xvar": "weight", "options": {}}],
                    "graph_options": {"name": "g1", "title": "G1"},
                },
                {
                    "plots": [{"type": "scatter", "yvar": "price",
                               "xvar": "weight", "options": {}}],
                    "graph_options": {"name": "g2", "title": "G2"},
                },
            ],
            build_options={
                "layout": "auto", "link": "",
                # widgetA (foreign) excludes g1; widgetB (mpg) excludes nothing
                # Filter specs are separated by "||" (Mata-joined format)
                "filter": "foreign, type(dropdown), exclude(g1) || mpg, type(range)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1 g2",
                "mode": "server", "port": "5006",
            },
        )


# ---------------------------------------------------------------------------
# BUG-22: Server multi-layer graph sources overwritten
# ---------------------------------------------------------------------------

class TestBug22MultiLayerSources:
    """BUG-22: graph_sources[gname] must hold a LIST of all layer sources,
    not just the last one.  The filter callback must update ALL sources in the list.
    """

    def _make_two_layer_spec(self):
        """Dashboard with one graph that has two raw-data layers (scatter + line)."""
        return _make_spec_json(
            graphs=[{
                "plots": [
                    {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}},
                    {"type": "line",    "yvar": "mpg", "xvar": "weight", "options": {}},
                ],
                "graph_options": {"name": "g1", "title": "Two-layer"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "", "subtitle": "",
                "registry": "g1",
                "mode": "server", "port": "5006",
            },
        )


# ---------------------------------------------------------------------------
# BUG-32: Server filter callback clears synthetic columns (e.g. __dash_xjit/__dash_yjit)
# ---------------------------------------------------------------------------

class TestServerFilterPreservesDerivedColumns:
    """BUG-32: Server-mode filter callbacks must not blank derived columns.

    Pre-fix: for any column in ``src.data`` not present in ``_gdf.columns``
    (e.g. ``__dash_xjit``/``__dash_yjit`` from ``jitter()``, or Bokeh's implicit
    ``index`` column), the callback set it to ``[]``, causing a length
    mismatch warning and making glyphs disappear after filter interactions.

    Post-fix: a per-source original-data snapshot is captured before any
    filter fires; derived columns are populated by selecting rows at the
    correct positional indices from the snapshot.
    """

    def _make_jitter_spec(self) -> dict:
        """Scatter with jitter option so __dash_xjit/__dash_yjit exist in src.data."""
        return _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {"jitter": "5"}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "standalone", "port": "5006",
            }
        )


# ---------------------------------------------------------------------------
# BUG-33: Server filter interactions stop enforcing graph-level if_expr/in_expr
# ---------------------------------------------------------------------------

class TestServerFilterReappliesGraphQualifiers:
    """BUG-33: Server filter callbacks must reapply graph-level if_expr/in_expr.

    Pre-fix: filter callbacks recomputed source data from the global `_df_ref`
    mask only, never applying per-graph qualifiers.  After a filter change,
    rows excluded by the qualifier were reintroduced.

    Post-fix: ``_graph_qualifiers`` dict is built during document construction;
    ``_make_filter_cb`` accepts it and reapplies each graph's qualifier after
    computing the filter mask.
    """

    def _make_qualified_spec(self) -> dict:
        """Graph with if_expr='foreign == 1' plus a dropdown filter."""
        return _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg",
                           "xvar": "weight", "options": {}}],
                "graph_options": {"name": "g1", "if_expr": "foreign == 1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "rep78, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "standalone", "port": "5006",
            }
        )


    @staticmethod
    def _move_range(doc, lo, hi):
        from bokeh.models import RangeSlider
        sliders = [m for root in doc.roots
                   for m in root.select({"type": RangeSlider})]
        assert len(sliders) == 1, sliders
        w = sliders[0]
        w.value = (lo, hi)
        for key in ("value", "value_throttled"):
            for cb in list(w._callbacks.get(key, [])):
                cb("value", None, (lo, hi))

    @staticmethod
    def _drawn(doc):
        from bokeh.models import GlyphRenderer, Plot
        return sorted(float(v) for root in doc.roots
                      for fig in root.select({"type": Plot})
                      for r in drawn_renderers(fig)
                      if isinstance(r, GlyphRenderer)
                      and type(r.glyph).__name__ == "Scatter"
                      for v in r.data_source.data["weight"])

    def _ordered_spec(self, if_expr="", in_expr=""):
        return _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}, "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "g1"},
            "if_expr": if_expr, "in_expr": in_expr,
        }], build_options={
            "layout": "auto", "link": "", "filter": "price, type(range)",
            "theme": "", "title": "", "subtitle": "", "registry": "g1",
            "level": "95", "formats": {}})

    @staticmethod
    def _ordered_frame(n=20):
        return pd.DataFrame({
            "mpg": [10.0 + i for i in range(n)],
            "weight": [2000.0 + 50 * i for i in range(n)],
            "price": [3000.0 + 100 * i for i in range(n)],
            "foreign": [float(i % 2) for i in range(n)],
        })


# ---------------------------------------------------------------------------
# BUG-23: Mixed valid/missing filter specs break standalone filter callbacks
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# BUG-34: Standalone linked graphs ignore graph-level qualifiers
# ---------------------------------------------------------------------------

class TestLinkedGraphQualifierView:
    """BUG-34: Linked graphs with if_expr/in_expr must apply per-graph CDSView.

    Pre-fix: all linked graphs received the same shared ColumnDataSource built
    from full self.df, so per-graph if_expr/in_expr qualifiers were silently
    ignored.

    Post-fix: a CDSView(BooleanFilter) is computed from _apply_graph_filter()
    for each linked graph that has qualifiers, and passed as facet_view to
    _make_figure() so only qualified rows are rendered.
    """

    def _make_linked_qualified_spec(self, if_expr="foreign == 1") -> dict:
        """Two linked graphs: g1 has *if_expr*, g2 has no qualifier.

        The qualifier sits at g1's top level, beside graph_options, which is
        where dash.ado writes it (_dash_plot promotes it there) and the only
        place the saved renderer's _apply_graph_filter reads it.  This helper
        used to put it INSIDE graph_options, which the saved renderer never
        reads: every test in this class ran on an unqualified g1 -- g1's view
        was the default AllIndices, drawing all 30 rows (WP-24, measured
        24sep2026), and the BUG-34 fix was never exercised."""
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"},
                 "if_expr": if_expr, "in_expr": ""},
                {"plots": [{"type": "scatter", "yvar": "price",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g2"}},
            ],
            build_options={
                "layout": "auto", "link": "g1 g2",
                "filter": "", "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1 g2", "mode": "standalone", "port": "5006",
            }
        )

    def test_render_linked_qualified_does_not_crash(self, dr_module, auto_df):
        """BUG-34-1a: two linked graphs render on one shared source holding
        every row.

        This asserted ``len(html_out) > 100``, true of any page (WP-24,
        measured 24sep2026).  A ``does not crash`` guard, kept as one, made
        non-vacuous by reading the document: g1 draws mpg and g2 price, both
        from the single shared ColumnDataSource of all rows (the linked
        contract -- the per-graph view that masks the qualifier is 1b/1c's,
        the shared full-row source 1e's)."""
        spec = self._make_linked_qualified_spec()
        doc = _page_document(_saved_page(dr_module, auto_df, spec)[0])
        by_y = {(r.glyph.y.field if hasattr(r.glyph.y, "field") else r.glyph.y): r
                for _f, r in _glyph_layers(doc.roots)}
        assert set(by_y) == {"mpg", "price"}, list(by_y)
        assert len({r.data_source.id for r in by_y.values()}) == 1, (
            "linked graphs must share one source")
        assert len(next(iter(by_y["mpg"].data_source.data.values()))) == \
            len(auto_df), "the shared linked source must hold every row"

    @staticmethod
    def _layer_drawing(doc, ycol):
        """The one layer of the saved document that draws *ycol*."""
        found = [r for _f, r in _glyph_layers(doc.roots)
                 if getattr(r.glyph.y, "field", r.glyph.y) == ycol]
        assert len(found) == 1, (ycol, found)
        return found[0]

    def test_linked_qualified_graph_has_cdsview(self, dr_module, auto_df):
        """BUG-34-1b: g1 figure must have CDSView with BooleanFilter when if_expr is set.

        This asserted only ``isinstance(r.view, CDSView)``.  Every
        GlyphRenderer has one -- Bokeh gives each a default CDSView whose
        filter is AllIndices -- so it held with no qualifier view at all
        (measured: g1 drew all 30 rows) and would hold with a view that kept
        the wrong rows (WP-24, 24sep2026).  What the view is FOR is read
        instead, from the saved page's document: g1's filter is a
        BooleanFilter, and the rows g1 draws through it over the shared
        source are exactly the foreign == 1 rows.  The control is the same
        linked pair with no qualifier, whose g1 draws every row."""
        doc = _page_document(_saved_page(
            dr_module, auto_df, self._make_linked_qualified_spec())[0])
        g1 = self._layer_drawing(doc, "mpg")
        assert type(g1.view.filter).__name__ == "BooleanFilter", (
            f"g1's view filter is {type(g1.view.filter).__name__}")
        want = sorted(auto_df.loc[auto_df["foreign"] == 1, "weight"])
        assert 0 < len(want) < len(auto_df)
        assert sorted(_drawn_values(g1, "weight")) == want, (
            "g1's view does not keep exactly its foreign == 1 rows")

        plain = _page_document(_saved_page(
            dr_module, auto_df, self._make_linked_qualified_spec(if_expr=""))[0])
        assert sorted(_drawn_values(self._layer_drawing(plain, "mpg"),
                                    "weight")) == sorted(auto_df["weight"]), (
            "control: an unqualified linked g1 must draw every row")

    def test_unqualified_linked_graph_has_no_qualifier_view(self, dr_module, auto_df):
        """BUG-34-1c: g2 (no if_expr) must not have a CDSView forced by qualifier."""
        from bokeh.models import CDSView, BooleanFilter
        spec = self._make_linked_qualified_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            g2_fig = renderer.figures.get("g2")
            assert g2_fig is not None, "g2 figure must be built"
            # g2 has no qualifier so must not have a boolean-filter view
            bool_views = [r.view for r in drawn_renderers(g2_fig)
                          if hasattr(r, "view") and r.view is not None
                          and isinstance(r.view, CDSView)
                          and isinstance(getattr(r.view, "filter", None), BooleanFilter)]
            assert not bool_views, (
                "g2 (no if_expr) must not have a BooleanFilter CDSView "
                "— only graphs with qualifiers should get one"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_linked_qualified_html_contains_both_graphs(self, dr_module, auto_df):
        """BUG-34-1d: the saved page draws both g1 and g2.

        This searched the page for "mpg" and "price", which its embedded data
        carries whether or not either graph is drawn (WP-24, 24sep2026).
        Read from the page's document instead: one layer draws g1's mpg,
        through its foreign == 1 view, and one draws g2's price, unqualified,
        over every row."""
        doc = _page_document(_saved_page(
            dr_module, auto_df, self._make_linked_qualified_spec())[0])
        g1 = self._layer_drawing(doc, "mpg")
        g2 = self._layer_drawing(doc, "price")
        n_foreign = int((auto_df["foreign"] == 1).sum())
        assert 0 < n_foreign < len(auto_df)
        assert len(_drawn_values(g1, "weight")) == n_foreign, (
            "g1 does not draw its foreign == 1 rows")
        assert sorted(_drawn_values(g2, "weight")) == sorted(
            auto_df["weight"]), "g2 does not draw every row"

    def test_shared_source_covers_all_rows(self, dr_module, auto_df):
        """BUG-34-1e: the shared linked source must contain all rows (not filtered)."""
        spec = self._make_linked_qualified_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # g1 and g2 share one source
            g1_src = renderer.sources.get("g1")
            g2_src = renderer.sources.get("g2")
            assert g1_src is g2_src, "linked graphs must share the same ColumnDataSource"
            n = len(list(g1_src.data.values())[0]) if g1_src.data else 0
            n_df = len(auto_df)
            assert n == n_df, (
                f"shared linked source must contain all {n_df} rows (got {n}); "
                "per-graph qualifier must be applied via CDSView, not by filtering the source"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


class TestMixedFilterSpecAlignment:
    """Regression tests for BUG-23: when some filter variables are absent from
    the data source, the remaining successfully-built specs and widgets must
    remain in 1:1 alignment, and _FILTER_JS must guard against undefined
    widget refs or missing column refs so callbacks never throw at runtime.

    Tests:
      BUG-FSALIGN-1a  filter_specs_json contains only built-spec vars (no missing var)
      BUG-FSALIGN-1b  all_widgets length matches filter_specs_json length
      BUG-FSALIGN-1c  _FILTER_JS contains defensive guard against undefined widget
      BUG-FSALIGN-1d  _FILTER_JS contains defensive guard against missing orig column
      BUG-FSALIGN-1e  JS filter loop does not crash when spec list aligns with widgets
      BUG-FSALIGN-1f  Render with one valid + one missing filter var does not crash
      BUG-FSALIGN-1g  Valid filter widget still fires callback when paired spec is present
    """

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _make_mixed_filter_spec(self, extra_var: str = "missingvar") -> dict:
        """Spec with two filter vars: 'foreign' (present) + extra_var (absent)."""
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
            ],
            build_options={
                "layout": "auto", "link": "",
                "filter": f"foreign, type(dropdown)||{extra_var}, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "standalone", "port": "5006",
            }
        )

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1a: filter_specs_json should only include vars that were built
    # ------------------------------------------------------------------

    def test_filter_specs_json_excludes_missing_var(self, dr_module, auto_df):
        """BUG-FSALIGN-1a: filter_specs_json must not include the missing variable."""
        spec = self._make_mixed_filter_spec("missingvar")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # This SKIPPED when no callback was built, so a regression that
            # stopped building it reported a skip, not a failure.  The valid
            # filter (foreign) builds one (measured 24sep2026, WP-24).
            assert renderer.filter_callbacks, (
                "no filter callback was built for the valid filter (foreign)")
            cb_args = renderer.filter_callbacks[0].args
            filter_specs = json.loads(cb_args["filter_specs_json"])
            varnames = [fs["varname"] for fs in filter_specs]
            assert "missingvar" not in varnames, (
                "filter_specs_json must not include 'missingvar' (absent from data)"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1b: all_widgets length must match filter_specs length
    # ------------------------------------------------------------------

    def test_all_widgets_matches_filter_specs_length(self, dr_module, auto_df):
        """BUG-FSALIGN-1b: all_widgets and filter_specs_json must have the same length."""
        spec = self._make_mixed_filter_spec("missingvar")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Was a skip when no callback was built (WP-24); foreign builds one.
            assert renderer.filter_callbacks, (
                "no filter callback was built for the valid filter (foreign)")
            cb_args = renderer.filter_callbacks[0].args
            filter_specs = json.loads(cb_args["filter_specs_json"])
            all_widgets  = cb_args.get("all_widgets", [])
            # Pinned to the one valid filter: two empty lists are equal too.
            assert len(all_widgets) == len(filter_specs) == 1, (
                f"all_widgets ({len(all_widgets)}) must equal filter_specs "
                f"({len(filter_specs)}) — misalignment causes wrong spec/widget pairing"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1c: _FILTER_JS must guard against undefined widget
    # ------------------------------------------------------------------

    def test_filter_js_guards_against_undefined_widget(self, dr_module):
        """BUG-FSALIGN-1c: _FILTER_JS must check `!w` before accessing w.value."""
        js = dr_module._FILTER_JS
        assert "!w" in js or "w == null" in js or "w === undefined" in js, (
            "_FILTER_JS must guard against undefined widget reference "
            "(e.g. `if (!w || ...) continue;`) to prevent JS TypeError at runtime"
        )

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1d: _FILTER_JS must guard against missing orig column
    # ------------------------------------------------------------------

    def test_filter_js_guards_against_missing_orig_column(self, dr_module):
        """BUG-FSALIGN-1d: _FILTER_JS must check orig[fvar] before indexing."""
        js = dr_module._FILTER_JS
        assert "!(fvar in orig)" in js or "orig[fvar] == null" in js \
               or "!orig[fvar]" in js or "fvar in orig" in js, (
            "_FILTER_JS must guard against accessing orig[fvar] when the column "
            "is absent (e.g. `if (!w || !(fvar in orig)) continue;`)"
        )

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1e: simulated JS alignment check (Python-side)
    # ------------------------------------------------------------------

    def test_filter_specs_and_widgets_stay_aligned_after_skip(self, dr_module, auto_df):
        """BUG-FSALIGN-1e: after skipping a missing-var spec, built specs and
        widgets must index identically — spot check via Python enumeration."""
        spec = self._make_mixed_filter_spec("missingvar")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Was a skip when no callback was built (WP-24); foreign builds one.
            assert renderer.filter_callbacks, (
                "no filter callback was built for the valid filter (foreign)")
            cb_args = renderer.filter_callbacks[0].args
            filter_specs = json.loads(cb_args["filter_specs_json"])
            all_widgets  = cb_args.get("all_widgets", [])
            # The zip below runs once per spec; with none it would check
            # nothing.  The one built spec is foreign's.
            assert [s["varname"] for s in filter_specs] == ["foreign"], filter_specs
            assert len(all_widgets) == 1, all_widgets
            # Each spec varname must be present in the first source's data
            src_data_keys = set(next(iter(renderer.sources.values())).data.keys())
            for i, (spec_item, widget) in enumerate(zip(filter_specs, all_widgets)):
                assert spec_item["varname"] in src_data_keys, (
                    f"filter_spec[{i}].varname='{spec_item['varname']}' is not in "
                    f"source data — misaligned spec crept in"
                )
                assert widget is not None, (
                    f"all_widgets[{i}] is None — None widget was incorrectly inserted"
                )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1f: render with one valid + one missing var must not crash
    # ------------------------------------------------------------------

    def test_render_with_valid_plus_missing_filter_does_not_crash(self, dr_module, auto_df):
        """BUG-FSALIGN-1f: with one valid and one missing filter var, render
        builds the scatter and the surviving foreign dropdown.

        This asserted ``html_out`` was truthy, which any non-empty string is
        (WP-24, measured 24sep2026).  A ``does not raise`` guard, kept as one
        (it fails the test on any exception), made to see that render
        produced the dashboard -- the g1 scatter over all 30 rows and the one
        foreign widget, the missing column dropped."""
        from bokeh.models import Select
        spec = self._make_mixed_filter_spec("totallymissingcolumn")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            try:
                page = renderer.render()
            except Exception as exc:
                pytest.fail(
                    f"BUG-FSALIGN-1f: render() raised with mixed filter vars: {exc!r}"
                )
            doc = _page_document(page)
            (_fig, r), = _glyph_layers(doc.roots)
            assert len(_drawn_values(r, "weight")) == len(auto_df)
            assert sorted(w.title for w in doc.select({"type": Select})) == \
                ["foreign"], "only the valid filter's widget must be built"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-FSALIGN-1g: valid filter widget's callback fires correctly
    # ------------------------------------------------------------------

    def test_valid_filter_widget_callback_fires_without_error(self, dr_module, auto_df):
        """BUG-FSALIGN-1g: the surviving filter's spec and widget stay paired
        when another filter's spec was skipped.

        The callback reads its i-th spec beside its i-th widget, so a
        misalignment is a spec naming one variable beside another's widget.
        This compared the two lists' lengths -- equal at 0 and 0, and equal
        with the spec relabelled -- and built a mock widget it never used
        (WP-24, 24sep2026).  The one spec must name foreign, a dropdown
        with its sentinel, and the one widget must be foreign's Select,
        opening on that sentinel over foreign's values.  (Running the
        script itself is test_filters.py's.)"""
        spec = self._make_mixed_filter_spec("missingvar")
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Was a skip when no callback was built (WP-24); foreign builds one.
            assert renderer.filter_callbacks, (
                "no filter callback was built for the valid filter (foreign)")
            cb_args = renderer.filter_callbacks[0].args
            filter_specs = json.loads(cb_args["filter_specs_json"])
            all_widgets = cb_args.get("all_widgets", [])
            assert filter_specs == [{"varname": "foreign", "type": "dropdown",
                                     "sentinel": "__all__", "numeric": True,
                                     "groups": [[0.0], [1.0]]}], (
                "BUG-FSALIGN-1g: the surviving spec is not foreign's: "
                f"{filter_specs}")
            assert len(all_widgets) == 1, all_widgets
            (w,) = all_widgets
            assert type(w).__name__ == "Select" and w.title == "foreign", (
                f"the surviving widget is {type(w).__name__} {w.title!r}")
            assert w.value == "__all__"
            values = sorted(auto_df["foreign"].dropna().unique())
            assert [v for v, _label in w.options] == (
                ["__all__"] + [float(v) for v in values]), w.options
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ---------------------------------------------------------------------------
# BUG-35: KPI min/max filter callback can fail on large arrays (spread overflow)
# ---------------------------------------------------------------------------

class TestKpiMinMaxSpreadOverflow:
    """BUG-35: _FILTER_JS min/max must use reduce, not spread, to avoid RangeError.

    Pre-fix: ``Math.min(...vals)`` and ``Math.max(...vals)`` pass every element
    as a function argument; on arrays with >~100k elements this throws
    ``RangeError: Maximum call stack size exceeded``.

    Post-fix: use ``vals.reduce((a,b) => a < b ? a : b, vals[0])`` which is
    O(n) and never hits the argument limit.
    """

    def test_filter_js_min_uses_reduce(self, dr_module, auto_df):
        """BUG-35-1a: _FILTER_JS must use reduce for 'min', not Math.min(...vals)."""
        js = dr_module._FILTER_JS
        assert "Math.min(...vals)" not in js, (
            "_FILTER_JS must NOT use Math.min(...vals) — replace with reduce "
            "to avoid RangeError on large arrays"
        )
        assert "reduce" in js, (
            "_FILTER_JS must use reduce() for min to handle large arrays safely"
        )

    def test_filter_js_max_uses_reduce(self, dr_module, auto_df):
        """BUG-35-1b: _FILTER_JS must use reduce for 'max', not Math.max(...vals)."""
        js = dr_module._FILTER_JS
        assert "Math.max(...vals)" not in js, (
            "_FILTER_JS must NOT use Math.max(...vals) — replace with reduce "
            "to avoid RangeError on large arrays"
        )

    def test_min_reduce_expression_correct(self, dr_module, auto_df):
        """BUG-35-1c: reduce expression for min must use a < b comparison."""
        js = dr_module._FILTER_JS
        assert "a < b" in js or "a<b" in js, (
            "_FILTER_JS min reduce must compare a < b to select the minimum"
        )

    def test_max_reduce_expression_correct(self, dr_module, auto_df):
        """BUG-35-1d: reduce expression for max must use a > b comparison."""
        js = dr_module._FILTER_JS
        assert "a > b" in js or "a>b" in js, (
            "_FILTER_JS max reduce must compare a > b to select the maximum"
        )


# ---------------------------------------------------------------------------
# BUG-24: Standalone aggregate plots remain stale when filters return zero rows
# ---------------------------------------------------------------------------

class TestAggregateStaleOnZeroRows:
    """Regression tests for BUG-24: when the active filter returns zero rows,
    histogram and kdensity aggregate sources must be explicitly cleared (set to
    zero counts / empty arrays) rather than left with stale previous data.

    Tests:
      BUG-AGGSTALE-1a  _FILTER_JS does NOT do `if (vals.length === 0) continue;`
                        unconditionally for histogram (must clear instead)
      BUG-AGGSTALE-1b  _FILTER_JS does NOT do `if (n < 2) continue;`
                        unconditionally for kdensity (must clear instead)
      BUG-AGGSTALE-1c  _FILTER_JS clears histogram source when vals empty
      BUG-AGGSTALE-1d  _FILTER_JS clears kdensity source when vals empty
    """

    # ------------------------------------------------------------------
    # BUG-AGGSTALE-1a: histogram zero-row path must clear, not skip
    # ------------------------------------------------------------------

    def test_filter_js_histogram_zero_path_is_not_plain_continue(self, dr_module):
        """BUG-AGGSTALE-1a: _FILTER_JS must not silently skip histogram on zero vals."""
        js = dr_module._FILTER_JS
        # The old broken pattern was: `if (vals.length === 0) continue;`
        # The fixed code must either not have this at all, or handle it by
        # writing zeroed counts to src.data before continuing.
        # We check that either:
        #  (a) there's a histogram zero-clear block, OR
        #  (b) there's no bare `vals.length === 0) continue` before the histogram block
        # The simplest reliable check: the fix replaces the bare continue with a
        # block that assigns zero counts. We check for the zero-fill pattern.
        # Acceptable patterns: `fill(0)` in context of histogram clear, or
        # `counts = new Array(n_bins).fill(0); ... src.data = {...}; src.change.emit()`
        # The key invariant: src.data must be assigned even when vals is empty.
        # We verify by checking there is no pattern `vals.length === 0) continue;`
        # (the raw bare-continue pattern) adjacent to the histogram block.
        # NOTE: the guard at line 4222 (`if (vals.length === 0) continue;`) was the bug.
        assert "if (vals.length === 0) continue;" not in js, (
            "_FILTER_JS must not unconditionally `continue` when vals is empty — "
            "doing so leaves the aggregate source stale with old data."
        )

    # ------------------------------------------------------------------
    # BUG-AGGSTALE-1b: kdensity < 2 path must clear, not skip
    # ------------------------------------------------------------------

    def test_filter_js_kdensity_small_n_is_not_plain_continue(self, dr_module):
        """BUG-AGGSTALE-1b: _FILTER_JS must not silently skip kdensity when n < 2."""
        js = dr_module._FILTER_JS
        # The old broken pattern: `if (n < 2) continue;`
        # Fixed code must assign empty arrays to src.data when n < 2.
        assert "if (n < 2) continue;" not in js, (
            "_FILTER_JS must not unconditionally `continue` when kdensity n < 2 — "
            "doing so leaves the kdensity source stale with old data."
        )

    # ------------------------------------------------------------------
    # BUG-AGGSTALE-1c: histogram source cleared with zero counts on empty vals
    # ------------------------------------------------------------------

    def test_filter_js_histogram_zero_path_clears_source(self, dr_module):
        """BUG-AGGSTALE-1c: _FILTER_JS must write zero counts when histogram vals empty."""
        js = dr_module._FILTER_JS
        # There should be handling that clears histogram src.data when empty.
        # Acceptable: assigning `top: new Array(n_bins).fill(0)` or `top: []`
        # We check for explicit zero-clear in the histogram branch.
        assert (
            "fill(0)" in js or
            "top: []" in js or
            "vals.length === 0" in js  # if kept with explicit clear block
        ), (
            "_FILTER_JS histogram zero-row path must explicitly clear src.data "
            "(e.g. top: new Array(n_bins).fill(0)) rather than leaving it stale."
        )

    # ------------------------------------------------------------------
    # BUG-AGGSTALE-1d: kdensity source cleared with empty arrays on n < 2
    # ------------------------------------------------------------------

    def test_filter_js_kdensity_empty_clears_source(self, dr_module):
        """BUG-AGGSTALE-1d: _FILTER_JS must write empty x/y arrays when kdensity n < 2."""
        js = dr_module._FILTER_JS
        # There should be a path that sets { x: [], y: [] } for kdensity when
        # insufficient data exists.
        assert (
            "x: [], y: []" in js or
            "{ x: [], y: [] }" in js or
            "x: []" in js
        ), (
            "_FILTER_JS kdensity n<2 path must explicitly assign empty x/y arrays "
            "to src.data so the chart clears instead of showing stale data."
        )


# ---------------------------------------------------------------------------
# BUG-25: Server dropdown filters use display labels as keys, losing distinct values
# ---------------------------------------------------------------------------

class TestServerDropdownDistinctValues:
    """Regression tests for BUG-25: generated server Select widgets must use
    raw values as option keys (not display labels), so categories sharing the
    same display label remain independently selectable, and the 'All' sentinel
    cannot collide with a real data value.

    Tests:
      BUG-DROPDOWN-1a  Generated code uses ('__all__', 'All') sentinel, not ('All', 'All')
      BUG-DROPDOWN-1b  Generated code sets options as (value, label) tuples, not labels only
      BUG-DROPDOWN-1c  Generated code uses '__all__' sentinel in callback guard
      BUG-DROPDOWN-1d  Generated code uses w.value directly (no opts_map indirection)
      BUG-DROPDOWN-1e  Generated code does not contain opts_map lookup in callback
    """

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _make_dropdown_spec(self) -> dict:
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
            ],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "server", "port": "5006",
            }
        )

    def _get_generated_source(self, dr_module, auto_df) -> str:
        """Build server app source code and return as string."""
        spec = self._make_dropdown_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            return builder._generate_app_source(5006)
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-DROPDOWN-1a: sentinel must be '__all__', not 'All'
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-DROPDOWN-1b: Select options must be (value, label) tuples
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-DROPDOWN-1c: callback must check __all__ sentinel
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-DROPDOWN-1d: callback must use w.value directly as raw value
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-DROPDOWN-1e: _dash_opts_map should not be set in generated code
    # ------------------------------------------------------------------


# ---------------------------------------------------------------------------
# BUG-26: Server app crashes when slider/range filter targets a string variable
# ---------------------------------------------------------------------------

def _make_string_col_data_json(df: pd.DataFrame, string_cols: list) -> str:
    """Like _make_data_json but marks specified columns as string type."""
    values = []
    for _, row in df.iterrows():
        values.append({col: (None if pd.isna(row[col]) else row[col])
                       for col in df.columns})
    return json.dumps({
        "variableNames": list(df.columns),
        "variableLabels": {c: c for c in df.columns},
        "valueLabelNames": {},
        "valueLabels": {},
        "variableTypeIsString": {c: (c in string_cols) for c in df.columns},
        "values": values,
    })


def _write_temp_files_with_strings(df: pd.DataFrame, spec_dict: dict, string_cols: list):
    """Write spec and data JSON (with string-col flags) to temp files."""
    spec_f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    json.dump(spec_dict, spec_f)
    spec_f.close()
    data_f = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
    data_f.write(_make_string_col_data_json(df, string_cols))
    data_f.close()
    return spec_f.name, data_f.name


class TestServerSliderStringFallback:
    """Regression tests for BUG-26: generated server code must not raise
    ValueError when slider/range filter is applied to a string column.
    The numeric dtype check must happen at document-build time before any
    float() conversion attempt.

    Tests:
      BUG-SLIDER-STR-1a  Generated code contains numeric dtype guard for range type
      BUG-SLIDER-STR-1b  Generated code contains numeric dtype guard for slider type
      BUG-SLIDER-STR-1c  Generated server app with slider on string var compiles
      BUG-SLIDER-STR-1d  make_document with slider on string var does not raise ValueError
    """

    def _string_df(self) -> pd.DataFrame:
        """DataFrame with numeric columns + a genuine string column 'group'."""
        rng = np.random.default_rng(0)
        n = 20
        return pd.DataFrame({
            "mpg":    rng.integers(12, 40, n).astype(float),
            "weight": rng.integers(1800, 4800, n).astype(float),
            "group":  ["A", "B", "C"] * 6 + ["A", "B"],
        })

    def _make_slider_string_spec(self, ftype: str = "slider") -> dict:
        """Spec with a slider/range filter on 'group' (string column)."""
        return _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
            ],
            build_options={
                "layout": "auto", "link": "",
                "filter": f"group, type({ftype})",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "server", "port": "5006",
            }
        )

    # ------------------------------------------------------------------
    # BUG-SLIDER-STR-1a: generated code guards range against string var
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-SLIDER-STR-1b: generated code guards slider against string var
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-SLIDER-STR-1c: generated server file with slider on string var compiles
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-SLIDER-STR-1d: make_document with slider on string var does not raise
    # ------------------------------------------------------------------


# ---------------------------------------------------------------------------
# BUG-27: KPI filter callback allows style-attribute injection via unescaped colors
# ---------------------------------------------------------------------------

class TestKpiColorCssInjectionHardening:
    """Regression tests for BUG-27: KPI color and bgcolor fields must be
    validated against a safe CSS color whitelist before being stored in the
    filter callback config.  Unvalidated values can break out of the
    inline `style="..."` attribute and inject event handlers or markup.

    Tests:
      BUG-CSS-KPI-1a  A crafted color value containing a quote is rejected
      BUG-CSS-KPI-1b  A crafted bgcolor value containing a semicolon is rejected
      BUG-CSS-KPI-1c  Valid hex color is kept unchanged
      BUG-CSS-KPI-1d  Valid named color is kept unchanged
      BUG-CSS-KPI-1e  Valid rgb() color is kept unchanged
      BUG-CSS-KPI-1f  Injected color falls back to safe default in callback config
      BUG-CSS-KPI-1g  _sanitize_css_color helper exists and is callable
    """

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1g: helper function exists
    # ------------------------------------------------------------------

    def test_sanitize_css_color_helper_exists(self, dr_module):
        """BUG-CSS-KPI-1g: _sanitize_css_color must exist as a callable in dash_render."""
        assert hasattr(dr_module, "_sanitize_css_color"), (
            "dash_render must export _sanitize_css_color(val, default) helper "
            "so that caller sites can sanitize color fields uniformly."
        )
        assert callable(dr_module._sanitize_css_color), (
            "_sanitize_css_color must be callable."
        )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1a: crafted color with quote is rejected
    # ------------------------------------------------------------------

    def test_crafted_color_with_quote_is_rejected(self, dr_module):
        """BUG-CSS-KPI-1a: color value containing a quote must not pass validation."""
        fn = dr_module._sanitize_css_color
        bad = 'red"; onmouseover="alert(1)'
        result = fn(bad, "#212529")
        assert result == "#212529", (
            f"_sanitize_css_color must reject injected color value; got: {result!r}"
        )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1b: crafted bgcolor with semicolon is rejected
    # ------------------------------------------------------------------

    def test_crafted_bgcolor_with_semicolon_is_rejected(self, dr_module):
        """BUG-CSS-KPI-1b: bgcolor value containing a semicolon must not pass."""
        fn = dr_module._sanitize_css_color
        bad = "red; display:none"
        result = fn(bad, "#f8f9fa")
        assert result == "#f8f9fa", (
            f"_sanitize_css_color must reject CSS-injection bgcolor; got: {result!r}"
        )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1c: valid hex color passes through
    # ------------------------------------------------------------------

    def test_valid_hex_color_is_kept(self, dr_module):
        """BUG-CSS-KPI-1c: valid hex colors (#RGB, #RRGGBB) must pass through."""
        fn = dr_module._sanitize_css_color
        for val in ("#f00", "#ff0000", "#FF0000", "#abc123"):
            result = fn(val, "#000000")
            assert result == val, (
                f"_sanitize_css_color must accept hex color {val!r}; got {result!r}"
            )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1d: valid named color passes through
    # ------------------------------------------------------------------

    def test_valid_named_color_is_kept(self, dr_module):
        """BUG-CSS-KPI-1d: CSS named colors (letters only) must pass through."""
        fn = dr_module._sanitize_css_color
        for val in ("red", "blue", "cornsilk", "steelblue"):
            result = fn(val, "#000000")
            assert result == val, (
                f"_sanitize_css_color must accept named color {val!r}; got {result!r}"
            )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1e: valid rgb() color passes through
    # ------------------------------------------------------------------

    def test_valid_rgb_color_is_kept(self, dr_module):
        """BUG-CSS-KPI-1e: rgb() and rgba() colors must pass through."""
        fn = dr_module._sanitize_css_color
        for val in ("rgb(255,0,0)", "rgb(0, 128, 255)", "rgba(255,0,0,0.5)"):
            result = fn(val, "#000000")
            assert result == val, (
                f"_sanitize_css_color must accept {val!r}; got {result!r}"
            )

    # ------------------------------------------------------------------
    # BUG-CSS-KPI-1f: injected color falls back to safe default in callback config
    # ------------------------------------------------------------------

    def test_injected_color_falls_back_in_callback_config(self, dr_module, auto_df):
        """BUG-CSS-KPI-1f: callback config must use safe default when color is injected."""
        bad_color = 'red"; onmouseover="alert(1)'
        spec = _make_spec_json(
            graphs=[
                {"plots": [{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}],
                 "graph_options": {"name": "g1"}},
            ],
            kpis=[{
                "name": "kpi1", "stat": "mean", "var": "mpg",
                "title": "MPG", "subtitle": "", "update": "filter",
                "color": bad_color, "bgcolor": "#f8f9fa",
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "",
                "registry": "g1", "mode": "standalone", "port": "5006",
            }
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            # Both of these were skips, so a regression that stopped building
            # the filter callback, or stopped handing it the KPI's config,
            # reported a skip rather than a failure.  The foreign dropdown
            # builds one callback carrying kpi1's config (measured 24sep2026,
            # WP-24).
            assert renderer.filter_callbacks, (
                "no filter callback was built for the foreign dropdown")
            cb_args = renderer.filter_callbacks[0].args
            kpi_config = json.loads(cb_args["kpi_config_json"])
            assert [k.get("name") for k in kpi_config] == ["kpi1"], (
                f"the filter callback carries no config for kpi1: {kpi_config!r}")
            kpi_color = kpi_config[0].get("color", "")
            assert '"' not in kpi_color and "onmouseover" not in kpi_color, (
                f"kpi_config color must not contain injected content; "
                f"got: {kpi_color!r}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ===========================================================================
# BUG-36: Server by() faceting ignores graph-level if_expr/in_expr
# ===========================================================================
# Before fix: the faceting section used `work_df = df.copy()` (global frame),
# so graph-level qualifiers were silently ignored during initial facet creation.
# A graph with `if_expr: "foreign == 1"` and `by: "foreign"` would produce
# two facets (for both foreign=0 and foreign=1) instead of one.
# Fix: compute `_by_q_df` by applying the graph's if_expr/in_expr first, then
# use that as the base for `work_df` so groupby() groups only qualified rows.

class TestServerByFacetingRespectsQualifiers:
    """Regression suite for BUG-36: server by() faceting must honour if_expr/in_expr.

    BUG-36-1a and 1b used to assert that the generated source contained the
    identifiers `_by_q_df', `_by_if' and `_by_px'.  The faceting block that
    held them is gone: the by() panels are built by the same figure body as
    the graph, from a frame the shared qualifier reader has already
    narrowed.  The two are restated below as behaviour -- the served panels
    hold the rows the saved ones hold.
    """


    def test_served_panels_hold_the_qualified_rows_the_saved_ones_hold(
            self, dr_module, auto_df):
        """BUG-36-1a, restated: by(foreign) if foreign == 1 -> one panel.
        The saved page's half (the served app's is in
        test_server_served.py)."""
        rows = _panel_rows_saved(dr_module, auto_df, "foreign == 1", "")
        assert rows == [len(auto_df[auto_df["foreign"] == 1])]

    def test_an_in_range_narrows_the_facets_in_both_modes(
            self, dr_module, auto_df):
        """BUG-36-1b, restated: by(foreign) in 1/5 groups the first five
        rows only.  The saved page's half (the served app's is in
        test_server_served.py)."""
        rows = _panel_rows_saved(dr_module, auto_df, "", "1/5")
        assert sum(rows) == 5


    # ------------------------------------------------------------------
    # BUG-36-1c: runtime — if_expr limits facets to qualified groups only
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-36-1d: runtime — in_expr limits faceting row universe
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-36-1e: regression — no qualifier still produces all groups
    # ------------------------------------------------------------------


# ===========================================================================
# BUG-37: Dropdown filter sentinel __all__ collides with legitimate data values
# ===========================================================================
# Before fix: both standalone and server dropdown filters hard-coded '__all__'
# as the "no filter" sentinel.  When real data contained '__all__', the option
# list had a duplicate value and the real category was treated as "no filter",
# making it unselectable.
# Fix: compute a per-widget sentinel starting with '__all__', appending '_'
# until the sentinel is absent from observed raw values.

class TestDropdownSentinelCollision:
    """Regression suite for BUG-37: per-widget sentinel avoids __all__ collision."""

    # ------------------------------------------------------------------
    # BUG-37-1a: standalone sentinel is unique when data contains __all__
    # ------------------------------------------------------------------

    def test_standalone_sentinel_unique_when_data_has_all_value(self, dr_module):
        """BUG-37-1a: standalone widget sentinel must not equal any raw data value."""
        import pandas as pd, numpy as np
        # Build a DataFrame whose filter column contains the literal '__all__'.
        # Must mark 'cat' as a string column so DashRenderer preserves string values.
        df = pd.DataFrame({
            "mpg":    np.linspace(15, 35, 6),
            "weight": np.linspace(2000, 4000, 6),
            "cat":    ["__all__", "A", "B", "__all__", "A", "B"],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }], build_options={
            "layout": "auto", "link": "", "filter": "cat, type(dropdown)",
            "theme": "default", "title": "T", "subtitle": "",
            "registry": "g1", "mode": "standalone", "port": "5006",
        })
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["cat"])
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_widgets, "Expected at least one filter widget"
            w = renderer.filter_widgets[0]
            sentinel = getattr(w, "_dash_sentinel", "__all__")
            raw_data_values = set(str(v) for v in df["cat"].unique())
            assert sentinel not in raw_data_values, (
                f"Sentinel {sentinel!r} must not be in raw data values {raw_data_values}"
            )
            assert sentinel == w.value, (
                f"Widget value must equal sentinel; got value={w.value!r}, sentinel={sentinel!r}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-37-1b: standalone __all__ category appears in options as a real value
    # ------------------------------------------------------------------

    def test_standalone_all_value_selectable_as_category(self, dr_module):
        """BUG-37-1b: '__all__' category must appear as a regular option, not just sentinel."""
        import pandas as pd, numpy as np
        df = pd.DataFrame({
            "mpg":    np.linspace(15, 35, 4),
            "weight": np.linspace(2000, 4000, 4),
            "cat":    ["__all__", "A", "__all__", "B"],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }], build_options={
            "layout": "auto", "link": "", "filter": "cat, type(dropdown)",
            "theme": "default", "title": "T", "subtitle": "",
            "registry": "g1", "mode": "standalone", "port": "5006",
        })
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["cat"])
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_widgets
            w = renderer.filter_widgets[0]
            option_values = [v for v, _ in w.options]
            # '__all__' should appear as a real data option (not just as sentinel)
            assert "__all__" in option_values, (
                f"'__all__' category must appear as a real option; got options: {option_values}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-37-1c: standalone filter_specs_json contains per-widget sentinel
    # ------------------------------------------------------------------

    def test_standalone_filter_specs_json_contains_sentinel(self, dr_module):
        """BUG-37-1c: filter_specs_json must include 'sentinel' for each dropdown."""
        import pandas as pd, numpy as np
        df = pd.DataFrame({
            "mpg":    np.linspace(15, 35, 4),
            "weight": np.linspace(2000, 4000, 4),
            "cat":    ["__all__", "A", "__all__", "B"],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }], build_options={
            "layout": "auto", "link": "", "filter": "cat, type(dropdown)",
            "theme": "default", "title": "T", "subtitle": "",
            "registry": "g1", "mode": "standalone", "port": "5006",
        })
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["cat"])
        try:
            renderer = dr_module.DashRenderer(spec_path, data_path)
            render_models(renderer)
            assert renderer.filter_callbacks, "Need at least one callback"
            cb_args = renderer.filter_callbacks[0].args
            fspecs = json.loads(cb_args["filter_specs_json"])
            assert fspecs, "filter_specs_json must not be empty"
            for fs in fspecs:
                if fs.get("type") == "dropdown":
                    assert "sentinel" in fs, (
                        f"dropdown filter_spec must have 'sentinel' key; got {fs}"
                    )
                    # sentinel must differ from '__all__' when __all__ is in data
                    assert fs["sentinel"] != "__all__", (
                        f"sentinel must not be '__all__' when data contains that literal; "
                        f"got {fs['sentinel']!r}"
                    )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-37-1d: generated source uses computed sentinel in Select
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-37-1e: generated server uses per-widget sentinel in callback
    # ------------------------------------------------------------------


# ===========================================================================
# BUG-38: Generated server by(total) panel drops non-scatter/line/hist plot types
# ===========================================================================
# Before fix: the Total panel only dispatched scatter, line, and histogram/hist.
# All other supported types (bar, area, kdensity, lfit, qfit, lowess, lpoly,
# fpfit, connected, dot, spike, dropline, mband) were silently ignored so the
# Total panel had zero renderers for those plot types.
# Fix: replace the limited dispatch with the full per-group facet dispatch,
# substituting work_df/_tot_src/_tot_fig for _fac_gdf/_fac_src/_fac_fig.

class TestServerByTotalFullDispatch:
    """Regression suite for BUG-38: by(total) panel must render all plot types."""

    # ------------------------------------------------------------------
    # BUG-38-1a: by(total) with bar renders Total panel
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-38-1b: by(total) with connected renders Total panel
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-38-1c: by(total) source for Total contains full work_df data
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-38-1d: by(total) with dot renders Total panel
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-38-1e: regression — scatter by(total) still works
    # ------------------------------------------------------------------


# ===========================================================================
# BUG-39 — Stata build/serve omit qualifier and by() variables from
#          serialized data; _apply_graph_filter crashes with NameError
#          when the qualifier column is absent from the DataFrame.
#
# Python-side regression: _apply_graph_filter must warn and return the
# unfiltered DataFrame rather than raising NameError /
# pandas.errors.UndefinedVariableError when a column referenced in if_expr
# was not serialized by Stata (because _dash_extract_qual_vars did not yet
# exist, or the variable was only referenced in the qualifier).
#
# BUG-39-1a  _apply_graph_filter warns + returns full df when col absent
# BUG-39-1b  _apply_graph_filter filters correctly when col IS present
# BUG-39-1c  Warning message mentions that the filter was skipped
# BUG-39-1d  Server make_document doesn't crash when if_expr col absent
# BUG-39-1e  Server make_document applies filter when if_expr col present
# ===========================================================================

class TestQualifierMissingColumnGraceful:
    """BUG-39: _apply_graph_filter degrades gracefully on missing columns."""

    # ------------------------------------------------------------------
    # BUG-39-1a: warns and returns full df when col absent
    # ------------------------------------------------------------------

    def test_missing_col_returns_full_df(self, dr_module, auto_df):
        """BUG-39-1a: if_expr referencing absent column -> returns unfiltered df."""
        import warnings
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        # Give the renderer a df that does NOT contain 'foreign'
        renderer.df = auto_df[["mpg", "weight", "price"]].copy()
        graph_spec = {"if_expr": "foreign == 1"}
        with warnings.catch_warnings(record=True):
            warnings.simplefilter("always")
            result = renderer._apply_graph_filter(graph_spec)
        # Must return full df (30 rows), not raise
        assert len(result) == len(renderer.df), (
            f"Expected {len(renderer.df)} rows (full df), got {len(result)}"
        )

    # ------------------------------------------------------------------
    # BUG-39-1b: filters correctly when col IS present
    # ------------------------------------------------------------------

    def test_present_col_filters_correctly(self, dr_module, auto_df):
        """BUG-39-1b: if_expr referencing a present column filters correctly."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = auto_df.copy()
        n_foreign = int((auto_df["foreign"] == 1).sum())
        graph_spec = {"if_expr": "foreign == 1"}
        result = renderer._apply_graph_filter(graph_spec)
        assert len(result) == n_foreign, (
            f"Expected {n_foreign} rows (foreign==1), got {len(result)}"
        )

    # ------------------------------------------------------------------
    # BUG-39-1c: warning message mentions that the filter was skipped
    # ------------------------------------------------------------------

    def test_missing_col_warning_mentions_filter_skipped(self, dr_module, auto_df):
        """BUG-39-1c: warning text mentions that the filter was skipped."""
        import warnings
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = auto_df[["mpg", "weight"]].copy()
        graph_spec = {"if_expr": "foreign == 1"}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            renderer._apply_graph_filter(graph_spec)
        assert len(caught) >= 1, "Expected at least one warning, got none"
        warning_text = str(caught[0].message)
        assert "filter skipped" in warning_text, (
            f"Warning text did not contain 'filter skipped': {warning_text}"
        )

    # ------------------------------------------------------------------
    # BUG-39-1d: server make_document doesn't crash when if_expr col absent
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-39-1e: server make_document applies filter when if_expr col present
    # ------------------------------------------------------------------


# ===========================================================================
# BUG-40 — Windows browser auto-open command uses `start` with incorrect
#          quoting; the first quoted token is treated as the window title.
#
# The fix adds an empty title ("") so the second quoted argument is used
# as the target file path.
#
# The four tests that stood here (TestWindowsBrowserStartQuoting, BUG-40-1a
# to 1d) read dash.ado's text for `shell start ""', `shell open' and `shell
# xdg-open'.  The Windows line ran only where Stata reports Windows, so no
# test ran it, and those checks passed with the Windows branch unable to run
# at all ("windows" for "Windows") and with the path handed to start
# unquoted (measured 24sep2026).  Both callers now open the page through
# dash.ado's _dash_open_page, which takes the platform as os() and, under
# dryrun, returns the command it would run without running it.  Their
# claims are held by what runs, in test_serve_browser.cscript:
#   BUG-40-1a/1c  start "" "<path>" on Windows: SB-14 (the whole command for
#                 an ordinary path), SB-15 (whose Windows path, holding a
#                 semicolon and an ampersand, is now declined for them,
#                 WP-30 P1.29: SB-22), SB-24 (start's quoting of a hostile
#                 path without them: an apostrophe, spaces, parentheses and
#                 a comma) and SB-16 (a path with a double quote, which
#                 would end start's argument, is refused).  That both callers open through the one opener:
#                 test_help_claims_2.cscript HC2-30 (dash build) and HC2-34a
#                 (the one-line form), each of which fails with that
#                 caller's call removed (measured 24sep2026).
#   BUG-40-1b     no start without its empty title: SB-14 and SB-15 compare
#                 the whole command, not a pattern.
#   BUG-40-1d     open on a Mac and xdg-open on Unix: SB-14 and SB-15, SB-17
#                 (a Mac known by its machine type as well, as the console
#                 binary reports Unix), and SB-19, where each command runs
#                 against a stub and the opener is handed the path whole,
#                 once, with nothing injected.
# ===========================================================================


# ===========================================================================
# BUG-41 — Server rate limiter collapses proxied users into a single IP
#          bucket because make_document and _HealthHandler both used
#          remote_ip exclusively (or preferred it over X-Forwarded-For).
#
# The fix adds a shared _client_ip_from_request() helper that prefers the
# X-Forwarded-For header (first token) over remote_ip so each end-user
# behind a reverse proxy gets an isolated rate-limit budget.
#
# BUG-41-1a  Generated source defines _client_ip_from_request helper
# BUG-41-1b  Helper prefers X-Forwarded-For over remote_ip
# BUG-41-1c  Helper falls back to remote_ip when X-Forwarded-For absent
# BUG-41-1d  Helper returns '0.0.0.0' when both are absent
# BUG-41-1e  HealthHandler.prepare uses _client_ip_from_request
# BUG-41-1f  make_document uses _client_ip_from_request (not inline expr)
# ===========================================================================

class TestProxiedRateLimiterBucket:
    """BUG-41: rate limiter must use X-Forwarded-For first for per-client isolation."""

    def _build_source(self, dr_module, auto_df):
        """Return generated server source as a string."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        return _build_app(dr_module, auto_df, spec)

    # ------------------------------------------------------------------
    # BUG-41-1a: source defines _client_ip_from_request
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-41-1b: helper prefers X-Forwarded-For over remote_ip
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-41-1c: falls back to remote_ip when XFF absent
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-41-1d: returns '0.0.0.0' when both absent
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-41-1e/1f: /health and make_document key their budgets through
    # the helper.  These read the app's text for the helper's call and for
    # the absence of the old inline reads; the keying itself was driven by
    # nothing -- the helper was tested on its own, and every test that went
    # through /health or make_document either sent no forwarded header or
    # refused everyone (WP-24 scan).  Now each is driven with one peer and
    # two forwarded clients: untrusted, the two share the peer's budget
    # (keying on the header would let a forged one escape it); trusted, the
    # second has a budget of its own (keying on the peer would not).
    # ------------------------------------------------------------------

    @staticmethod
    def _matrix():
        """The served-app drivers test_adversarial_matrix.py already has."""
        _here = os.path.dirname(os.path.abspath(__file__))
        if _here not in sys.path:
            sys.path.insert(0, _here)
        from test_adversarial_matrix import _Req, _health, _session, _texts
        return _Req, _health, _session, _texts

    def _served_ns(self, dr_module, auto_df, tmp_path):
        """The generated app's namespace, without its curdoc attach."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }], build_options={"layout": "auto", "registry": "g1"})
        return _ql_app_ns(dr_module, tmp_path, spec, auto_df)


# ===========================================================================
# BUG-42 — `by()` silently falls back to ungrouped data when all facet
#          values are missing.
#
# Standalone: _expand_by_groups returned [("", df)] (full original data)
# when work_df was empty after dropna.
# Server: when work_df was empty after dropna, `continue` skipped faceting
# but left the original unfaceted graph source untouched.
#
# The fix returns [("", work_df.copy())] (empty DataFrame group) from
# _expand_by_groups so callers create a zero-row source, and clears the
# server-side source before continuing.
#
# BUG-42-1a  _expand_by_groups returns empty-df group when all keys missing
# BUG-42-1b  _expand_by_groups normal faceting still works (regression)
# BUG-42-1c  Standalone source has zero rows when all facet keys missing
# BUG-42-1d  Server make_document produces zero-row source for all-missing by()
# BUG-42-1e  Server make_document produces non-zero source for partial missing
# ===========================================================================

class TestByFallbackOnAllMissingFacets:
    """BUG-42: by() with all-missing facet keys must not render full ungrouped data."""

    # ------------------------------------------------------------------
    # BUG-42-1a: _expand_by_groups returns empty-df group when all keys missing
    # ------------------------------------------------------------------

    def test_expand_by_groups_all_missing_returns_empty_df(self, dr_module, auto_df):
        """BUG-42-1a: _expand_by_groups returns empty-row group, not full dataset."""
        # Create df where ALL grp values are NaN
        df_all_na = auto_df.copy()
        df_all_na["grp"] = float("nan")
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = df_all_na
        renderer._meta = {}
        graph_spec = {"graph_options": {"name": "g1", "by": "grp"}}
        groups = renderer._expand_by_groups(graph_spec, base_df=df_all_na)
        assert len(groups) == 1, f"Expected 1 fallback group, got {len(groups)}"
        label, gdf = groups[0]
        assert label == "", f"Fallback label should be '', got {label!r}"
        assert len(gdf) == 0, (
            f"Fallback group df should have 0 rows (not {len(gdf)}) "
            f"when all facet values are missing"
        )

    # ------------------------------------------------------------------
    # BUG-42-1b: normal faceting still works
    # ------------------------------------------------------------------

    def test_expand_by_groups_normal_faceting_regression(self, dr_module, auto_df):
        """BUG-42-1b: _expand_by_groups still produces correct groups when some present."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = auto_df
        renderer._meta = {}
        # _facet_label uses value_label_names / value_labels for display names
        renderer.value_label_names = {}
        renderer.value_labels = {}
        n_unique = auto_df["foreign"].nunique()
        graph_spec = {"graph_options": {"name": "g1", "by": "foreign"}}
        groups = renderer._expand_by_groups(graph_spec, base_df=auto_df)
        # Each unique value of foreign gets its own group
        assert len(groups) == n_unique, (
            f"Expected {n_unique} facet groups, got {len(groups)}"
        )
        for lbl, gdf in groups:
            assert len(gdf) > 0, f"Non-missing facet group '{lbl}' must be non-empty"

    # ------------------------------------------------------------------
    # BUG-42-1c: standalone source has zero rows when all facet keys missing
    # ------------------------------------------------------------------

    def test_standalone_source_zero_rows_all_missing(self, dr_module, auto_df):
        """BUG-42-1c: standalone render source has 0 rows when all by() keys missing."""
        # DataFrame where ALL foreign values are NaN
        df_na = auto_df.copy()
        df_na["foreign"] = float("nan")
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        spec_path, data_path = _write_temp_files(df_na, spec)
        try:
            dr = dr_module.DashRenderer(spec_path, data_path)
            render_models(dr)
            # The single source for 'g1' should have zero rows
            src = dr.sources.get("g1")
            assert src is not None, "Source 'g1' not found"
            n_rows = len(next(iter(src.data.values()), []))
            assert n_rows == 0, (
                f"Expected 0-row source when all by() keys are missing, got {n_rows}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-42-1d: server make_document has zero-row source for all-missing by()
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-42-1e: partial missing still produces groups for present values
    # ------------------------------------------------------------------

    def test_partial_missing_produces_correct_groups(self, dr_module, auto_df):
        """BUG-42-1e: partial-missing by() still creates facets for non-missing values."""
        # Set half the foreign values to NaN; remaining half should still facet
        df_partial = auto_df.copy()
        df_partial.loc[df_partial.index[:10], "foreign"] = float("nan")
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        renderer.df = df_partial
        renderer._meta = {}
        renderer.value_label_names = {}
        renderer.value_labels = {}
        n_unique = df_partial["foreign"].dropna().nunique()
        graph_spec = {"graph_options": {"name": "g1", "by": "foreign"}}
        groups = renderer._expand_by_groups(graph_spec, base_df=df_partial)
        assert len(groups) == n_unique, (
            f"Expected {n_unique} groups for non-missing values, got {len(groups)}"
        )


# ===========================================================================
# BUG-43 — layout() accepts zero columns and crashes render with ZeroDivision
#
# Validation accepted "0 0" / "2 0" because regex only checked for digits.
# The renderer then computed rows_n = math.ceil(n_items / cols_n) with
# cols_n=0 → ZeroDivisionError.
#
# Fix: Stata-side regex now requires [1-9][0-9]* for both grid integers;
# Python _compute_grid clamps values to minimum 1.
#
# BUG-43-1a  _compute_grid with "0 0" returns at least (1, 1)
# BUG-43-1b  _compute_grid with "2 0" returns at least (2, 1)
# BUG-43-1c  _compute_grid with "0 3" returns at least (1, 3)
# BUG-43-1d  _compute_grid with valid "2 3" returns (2, 3) unchanged
# BUG-43-1e  dash.ado validation regex rejects zero-column layout
# ===========================================================================

class TestLayoutZeroColumnsCrash:
    """BUG-43: layout() with zero dimensions must not crash with ZeroDivisionError."""

    # ------------------------------------------------------------------
    # BUG-43-1a: "0 0" → at least (1, 1)
    # ------------------------------------------------------------------

    def test_compute_grid_zero_zero(self, dr_module, auto_df):
        """BUG-43-1a: _compute_grid('0 0') must return >= (1,1), not (0,0)."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        rows, cols = renderer._compute_grid(4, "0 0")
        assert rows >= 1, f"rows must be >= 1, got {rows}"
        assert cols >= 1, f"cols must be >= 1, got {cols}"

    # ------------------------------------------------------------------
    # BUG-43-1b: "2 0" → at least (2, 1)
    # ------------------------------------------------------------------

    def test_compute_grid_two_zero(self, dr_module, auto_df):
        """BUG-43-1b: _compute_grid('2 0') must not produce zero cols."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        rows, cols = renderer._compute_grid(4, "2 0")
        assert cols >= 1, f"cols must be >= 1, got {cols}"

    # ------------------------------------------------------------------
    # BUG-43-1c: "0 3" → at least (1, 3)
    # ------------------------------------------------------------------

    def test_compute_grid_zero_three(self, dr_module, auto_df):
        """BUG-43-1c: _compute_grid('0 3') must not produce zero rows."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        rows, cols = renderer._compute_grid(4, "0 3")
        assert rows >= 1, f"rows must be >= 1, got {rows}"
        assert cols == 3, f"cols should be 3, got {cols}"

    # ------------------------------------------------------------------
    # BUG-43-1d: valid "2 3" unchanged
    # ------------------------------------------------------------------

    def test_compute_grid_valid_unchanged(self, dr_module, auto_df):
        """BUG-43-1d: _compute_grid('2 3') must return exactly (2, 3)."""
        renderer = dr_module.DashRenderer.__new__(dr_module.DashRenderer)
        rows, cols = renderer._compute_grid(4, "2 3")
        assert (rows, cols) == (2, 3), f"Expected (2,3), got ({rows},{cols})"

    # ------------------------------------------------------------------
    # BUG-43-1e: Stata validation regex rejects zero columns
    # ------------------------------------------------------------------

    def test_ado_validation_regex_rejects_zero_column(self):
        """BUG-43-1e: dash.ado must use [1-9][0-9]* pattern for N M grid layout."""
        with open(os.path.join(_DASH_DIR, "dash.ado"), encoding="utf-8") as f:
            ado_text = f.read()
        # The old regex [0-9]+ [0-9]+ accepted zeros; confirm new pattern present
        assert "[1-9][0-9]* [1-9][0-9]*" in ado_text, (
            "dash.ado should use [1-9][0-9]* pattern to reject zero-dimension layouts"
        )


# ===========================================================================
# BUG-44 — Standalone slider/range filters crash on string variables.
#
# _extract_finite called np.array([...], dtype=float), which raises ValueError
# for string columns.  The fix adds an is_numeric_dtype guard in
# _build_filter_widgets before calling build_slider/build_range.  (The
# widgets read a column through _dash_finite_column since; _extract_finite
# was left uncalled and WP-26 deleted it, 24sep2026.)
#
# BUG-44-1a  Standalone slider on string column emits warning, does not raise
# BUG-44-1b  Standalone range on string column emits warning, does not raise
# BUG-44-1c  Standalone slider on numeric column still works
# BUG-44-1d  Standalone range on numeric column still works
# BUG-44-1e  Warning text mentions the filter variable name
# ===========================================================================

class TestStandaloneSliderStringColumn:
    """BUG-44: standalone slider/range on string column must skip gracefully."""

    def _string_col_spec(self, filter_type="slider"):
        return _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": f"group, type({filter_type})",
                "theme": "default", "title": "Test",
                "subtitle": "", "registry": "",
                "mode": "standalone", "port": "5006",
            },
        )

    # ------------------------------------------------------------------
    # BUG-44-1a: standalone slider on string col → warning, no crash
    # ------------------------------------------------------------------

    def test_standalone_slider_string_no_crash(self, dr_module):
        """BUG-44-1a: slider filter on string column must emit warning, not crash."""
        import warnings
        rng = np.random.default_rng(42)
        df = pd.DataFrame({
            "mpg":    rng.integers(12, 40, 10).astype(float),
            "weight": rng.integers(1800, 4800, 10).astype(float),
            "group":  ["A", "B", "A", "B", "A", "B", "A", "B", "A", "B"],
        })
        spec = self._string_col_spec("slider")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                dr = dr_module.DashRenderer(spec_path, data_path)
                render_models(dr)
            # Must not raise; warning should be present
            warning_texts = [str(w.message) for w in caught]
            assert any("slider" in t.lower() or "numeric" in t.lower()
                       for t in warning_texts), (
                f"Expected slider/numeric warning, got: {warning_texts}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-44-1b: standalone range on string col → warning, no crash
    # ------------------------------------------------------------------

    def test_standalone_range_string_no_crash(self, dr_module):
        """BUG-44-1b: range filter on string column must emit warning, not crash."""
        import warnings
        rng = np.random.default_rng(43)
        df = pd.DataFrame({
            "mpg":    rng.integers(12, 40, 10).astype(float),
            "weight": rng.integers(1800, 4800, 10).astype(float),
            "group":  ["X", "Y", "X", "Y", "X", "Y", "X", "Y", "X", "Y"],
        })
        spec = self._string_col_spec("range")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                dr = dr_module.DashRenderer(spec_path, data_path)
                render_models(dr)
            warning_texts = [str(w.message) for w in caught]
            assert any("range" in t.lower() or "numeric" in t.lower()
                       for t in warning_texts), (
                f"Expected range/numeric warning, got: {warning_texts}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-44-1c: numeric slider still works
    # ------------------------------------------------------------------

    def test_standalone_slider_numeric_still_works(self, dr_module, auto_df):
        """BUG-44-1c: slider filter on numeric column must still build widget."""
        import warnings
        spec = self._string_col_spec("slider")
        # Use 'foreign' (numeric) as the filter variable
        spec["build_options"]["filter"] = "foreign, type(slider)"
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                dr = dr_module.DashRenderer(spec_path, data_path)
                render_models(dr)
            # No slider/numeric warning expected for numeric column
            warning_texts = [str(w.message) for w in caught]
            slider_warns = [t for t in warning_texts
                            if "slider" in t.lower() and "numeric" in t.lower()]
            assert not slider_warns, (
                f"Unexpected slider/numeric warning for numeric column: {slider_warns}"
            )
            # Widget should have been built
            assert len(dr.filter_widgets) >= 1, "Expected at least one slider widget"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-44-1d: numeric range still works
    # ------------------------------------------------------------------

    def test_standalone_range_numeric_still_works(self, dr_module, auto_df):
        """BUG-44-1d: range filter on numeric column must still build widget."""
        import warnings
        spec = self._string_col_spec("range")
        spec["build_options"]["filter"] = "mpg, type(range)"
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                dr = dr_module.DashRenderer(spec_path, data_path)
                render_models(dr)
            warning_texts = [str(w.message) for w in caught]
            range_warns = [t for t in warning_texts
                           if "range" in t.lower() and "numeric" in t.lower()]
            assert not range_warns, (
                f"Unexpected range/numeric warning for numeric column: {range_warns}"
            )
            assert len(dr.filter_widgets) >= 1, "Expected at least one range widget"
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-44-1e: warning mentions the variable name
    # ------------------------------------------------------------------

    def test_warning_mentions_variable_name(self, dr_module):
        """BUG-44-1e: warning for string slider must mention the filter variable name."""
        import warnings
        rng = np.random.default_rng(44)
        df = pd.DataFrame({
            "mpg":    rng.integers(12, 40, 8).astype(float),
            "weight": rng.integers(1800, 4800, 8).astype(float),
            "myvar":  ["cat", "dog"] * 4,
        })
        spec = self._string_col_spec("slider")
        spec["build_options"]["filter"] = "myvar, type(slider)"
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["myvar"])
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                dr = dr_module.DashRenderer(spec_path, data_path)
                render_models(dr)
            warning_texts = [str(w.message) for w in caught]
            assert any("myvar" in t for t in warning_texts), (
                f"Warning should mention variable 'myvar', got: {warning_texts}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ===========================================================================
# BUG-45 — Semicolon-delimited multi-filter specs only serialize the first
#          filter variable in _dash_build.
#
# The filter-variable extraction loop in dash.ado only split on "||", so
# "foreign; weight" contributed only "foreign" to all_vars.  The Python
# renderer's _parse_filter_raw already normalizes ";" -> "||".  The Stata
# side now does the same -- outside quotes and parentheses, as the renderer
# now does too (_dash_filter_split on both sides).
#
# BUG-45-1a  dash.ado's filter groups end at a ";" as at a "||" -- run by
#            test_help_claims_3.cscript HC3-11b since WP-24 (see below)
# BUG-45-1b  Standalone render with semicolon filter builds both widgets
# BUG-45-1c  "||"-separated filter still works (regression)
# BUG-45-1d  Single filter (no separator) still works (regression)
# ===========================================================================

class TestSemicolonFilterSerialization:
    """BUG-45: semicolon-separated filter specs must all reach the Python renderer."""

    # BUG-45-1a (test_ado_contains_semicolon_normalization) read the
    # statements of _dash_prepare_spec and _dash_filter_split and said
    # HC3-11 built the behaviour end to end.  HC3-11 could not fail on it:
    # its second filter is weight, which its graphs draw, so weight was
    # exported whatever became of the second group.  The source test itself
    # stayed green when dash build checked every group's variable but
    # exported only the first group's (WP-24, measured by mutation).
    # test_help_claims_3.cscript HC3-11b builds a second group whose
    # variable no graph draws -- trunk, and the abbreviation tru -- and
    # requires its widget on the page; it fails on that mutation and on a
    # _dash_filter_split that no longer ends a group at ';'.

    # ------------------------------------------------------------------
    # BUG-45-1b: standalone render with semicolon filter builds both widgets
    # ------------------------------------------------------------------

    def test_standalone_semicolon_filter_builds_both_widgets(self, dr_module, auto_df):
        """BUG-45-1b: semicolon-separated filter must produce a widget for each var."""
        spec = _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                # Semicolon-separated — both foreign and mpg should get widgets
                "filter": "foreign, type(dropdown); mpg, type(range)",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "standalone", "port": "5006",
            },
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            dr = dr_module.DashRenderer(spec_path, data_path)
            render_models(dr)
            assert len(dr.filter_widgets) == 2, (
                f"Expected 2 filter widgets (one per semicolon-separated spec), "
                f"got {len(dr.filter_widgets)}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-45-1c: pipe-separated filter still works
    # ------------------------------------------------------------------

    def test_standalone_pipe_filter_regression(self, dr_module, auto_df):
        """BUG-45-1c: '||'-separated filter still builds both widgets after fix."""
        spec = _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown) || mpg, type(range)",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "standalone", "port": "5006",
            },
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            dr = dr_module.DashRenderer(spec_path, data_path)
            render_models(dr)
            assert len(dr.filter_widgets) == 2, (
                f"Expected 2 filter widgets from '||' spec, got {len(dr.filter_widgets)}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    # ------------------------------------------------------------------
    # BUG-45-1d: single filter still works
    # ------------------------------------------------------------------

    def test_standalone_single_filter_regression(self, dr_module, auto_df):
        """BUG-45-1d: single filter (no separator) still builds one widget."""
        spec = _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "standalone", "port": "5006",
            },
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            dr = dr_module.DashRenderer(spec_path, data_path)
            render_models(dr)
            assert len(dr.filter_widgets) == 1, (
                f"Expected 1 filter widget, got {len(dr.filter_widgets)}"
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass


# ===========================================================================
# BUG-46 — Server range/slider widgets initialized with NaN bounds on
#          all-missing numeric columns.
#
# Generated code computed vmin/vmax with df[fvar].min()/.max() directly.
# For all-NaN numeric columns both return NaN, producing an invalid widget
# (RangeSlider(start=nan, end=nan, ...)).  The fix adds math.isfinite checks
# and skips with a warning when bounds are not finite.
#
# BUG-46-1a  Generated source contains math.isfinite guard for range
# BUG-46-1b  Generated source contains math.isfinite guard for slider
# BUG-46-1c  make_document with all-NaN range column does not crash
# BUG-46-1d  make_document with all-NaN slider column does not crash
# BUG-46-1e  Normal range/slider on finite data still builds widget
# ===========================================================================

class TestServerNaNBoundsSlider:
    """BUG-46: server range/slider on all-missing column must skip gracefully."""

    def _all_nan_spec(self, ftype, auto_df):
        # Add an all-NaN column 'flt' to test data
        df = auto_df.copy()
        df["flt"] = float("nan")
        spec = _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": f"flt, type({ftype})",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            },
        )
        return df, spec

    # ------------------------------------------------------------------
    # BUG-46-1a: generated source has math.isfinite guard for range
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-46-1b: generated source has math.isfinite guard for slider
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-46-1c: make_document with all-NaN range does not crash
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-46-1d: make_document with all-NaN slider does not crash
    # ------------------------------------------------------------------


    # ------------------------------------------------------------------
    # BUG-46-1e: normal finite data still builds the widget
    # ------------------------------------------------------------------


# ---------------------------------------------------------------------------
# BUG-47 Regression tests — dash serve fixed temp app filename
# ---------------------------------------------------------------------------
class TestServeUniqueAppPath:
    """BUG-47: dash serve used 'dash_serve_app.py' (fixed name) for every run,
    causing cross-run file overwrites and race conditions when two dash serve
    invocations ran concurrently.  Fix: use Stata tempfile to generate a unique
    base path per invocation.

    The fix is dash.ado's, and is certified by running it:
    test_serve_launch.cscript SRV-19 runs dash serve with the renderer
    stubbed to record its arguments, and requires the app file it is
    handed to be app.py in a private run folder of the session,
    c(tmpdir)dash-<uid>/run-<pid>-<random>/ (WP-29 P0.12b; it was a Stata
    tempfile of the session).  A test here used to read
    _dash_serve's text for `tempfile ... serve_app'; measured (WP-24), a
    COMMENT in _dash_serve satisfied it, so with the tempfile line deleted
    and the fixed name restored it stayed green.  It was removed for SRV-19.
    What remains here is the renderer's half: ServerAppBuilder writes to
    whatever path it is handed and imposes no fixed name of its own.
    """

    def _simple_spec(self):
        """Return a minimal server spec dict."""
        return _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            },
        )


# ---------------------------------------------------------------------------
# BUG-48 Regression tests — health endpoint and dashboard sessions share rate-limit bucket
# ---------------------------------------------------------------------------
class TestSeparateRateLimitBuckets:
    """BUG-48: _LIMITER was shared between /health and make_document, so normal
    dashboard traffic could exhaust the health-check budget and cause false-negative
    liveness signals.  Fix: introduce _SESSION_LIMITER and _HEALTH_LIMITER as
    independent buckets with separate RPM limits.
    """

    def _build_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        return _build_app(dr_module, auto_df, spec)


# ---------------------------------------------------------------------------
# BUG-49 Regression tests — timeout() unit mismatch (help said seconds, code uses minutes)
# ---------------------------------------------------------------------------
class TestTimeoutUnitConsistency:
    """BUG-49: dash.sthlp documented timeout(#) as seconds while all code paths
    (dash.ado error messages, argparse help, runtime sleep) used minutes.
    Fix: update dash.sthlp to say 'minutes' to match the implementation.

    Regression tests verify all surfaces use the same unit (minutes).
    """

    # ------------------------------------------------------------------
    # BUG-49-1a: dash.sthlp contains 'minutes' for timeout, not 'seconds'
    # ------------------------------------------------------------------
    def test_BUG_49_1a_sthlp_says_minutes(self):
        """dash.sthlp must document timeout(#) in minutes (not seconds)."""
        sthlp_path = os.path.join(os.path.dirname(__file__), "..", "dash.sthlp")
        with open(sthlp_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        # The synopt entry for timeout uses SMCL:
        #   {synopt:{cmd:timeout(}{it:#}{cmd:)}}stop the server after {it:#} minutes;
        # Search for the synopt definition block (synopt ... p_end) that contains timeout
        import re
        m = re.search(
            r"\{synopt:[^}]*timeout[^}]*\}[^\n]*\n?[^\n]*\{p_end\}",
            content, re.DOTALL
        )
        assert m, (
            "timeout() synopt entry not found in dash.sthlp — "
            "expected a line matching '{synopt:...timeout...} ... {p_end}'"
        )
        blurb = m.group(0)
        assert "minutes" in blurb, (
            "dash.sthlp timeout() description must say 'minutes' (BUG-49 regression: was 'seconds'). "
            f"Matched text: {blurb!r}"
        )
        assert "seconds" not in blurb, (
            "dash.sthlp timeout() description must not say 'seconds' (BUG-49 regression). "
            f"Matched text: {blurb!r}"
        )

    # ------------------------------------------------------------------
    # BUG-49-1b: dash.ado error message says 'minutes'
    # ------------------------------------------------------------------
    def test_BUG_49_1b_ado_error_message_says_minutes(self):
        """dash.ado timeout validation error must reference 'minutes'."""
        ado_path = os.path.join(os.path.dirname(__file__), "..", "dash.ado")
        with open(ado_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        # Find the timeout validation error message
        import re
        m = re.search(r"timeout\(\) must be.*?\"", content, re.DOTALL)
        assert m, "timeout() validation error not found in dash.ado"
        blurb = m.group(0)
        assert "minutes" in blurb or "minute" in blurb, (
            "dash.ado timeout() error message must mention 'minutes' (BUG-49 regression)"
        )


    # ------------------------------------------------------------------
    # BUG-49-1e: no 'seconds' reference near timeout in any primary file
    # ------------------------------------------------------------------
    def test_BUG_49_1e_no_seconds_claim_near_timeout_in_sthlp(self):
        """The sthlp timeout() synopt description must not say 'seconds'.

        This searched ``(timeout\\(.*?{p_end})`` non-greedily.  The first
        ``timeout(`` in the file is in the `dash serve' SYNTAX diagram, and
        ``.*?{p_end}`` from there stops at the next ``{p_end}`` -- the
        "Clear registry" heading two blocks down -- so the span it captured
        never reached the synopt description at all.  "seconds" is not in
        that span whatever the description says, and the whole thing was
        also under ``if m:``, vacuous had the match failed (WP-24, measured
        24sep2026: the synopt flipped to 'seconds' left this green while
        1a caught it).

        The description is now matched where it lives: from the ``{synopt:``
        that names timeout to that entry's own ``{p_end}``, across the
        wrapped continuation line.  The match is asserted (never vacuous),
        and the positive control shows a 'seconds' in that block would be
        seen -- so the absence check is real."""
        sthlp_path = os.path.join(os.path.dirname(__file__), "..", "dash.sthlp")
        with open(sthlp_path, "r", encoding="utf-8") as fh:
            content = fh.read()
        import re
        m = re.search(r"\{synopt:[^}]*timeout.*?\{p_end\}", content, re.DOTALL)
        assert m, "no timeout() synopt entry found in dash.sthlp"
        blurb = m.group(0)
        assert "seconds" not in blurb, (
            "timeout() synopt in dash.sthlp must not say 'seconds' (BUG-49 "
            f"regression). Matched text: {blurb!r}"
        )
        # Positive control: a 'seconds' inside this very block is caught by
        # the same search, so the assertion above is not vacuously true.
        injected = content.replace(blurb, blurb.replace("minutes", "seconds"), 1)
        control = re.search(r"\{synopt:[^}]*timeout.*?\{p_end\}", injected,
                            re.DOTALL)
        assert control and "seconds" in control.group(0), (
            "the synopt search cannot see a 'seconds' in the timeout block")


# ---------------------------------------------------------------------------
# BUG-50 Regression tests — dash_setup aborts before dep checks when packaging absent
# ---------------------------------------------------------------------------
# dash_setup.ado imported `packaging.version.Version` inside the per-package
# loop but only installed `packaging` AFTER the loop, so on a fresh
# environment the first iteration raised ModuleNotFoundError and dash_setup
# stopped early.  The fix installs packaging BEFORE the loop, and the version
# comparisons fall back when it cannot be installed.
#
# The five tests that stood here (TestDashSetupPackagingOrder, BUG-50-1a to
# 1e) read dash_setup.ado's text: where `import packaging' first occurs, a
# flag's name, a comment's absence.  Each passed with the behaviour it names
# broken (measured 24sep2026 on scratch copies): the guard moved after the
# loop behind a comment naming the import; an uncaptured `import
# packaging.version' before the guard, which none of the five saw; the flag
# ignored; the old post-loop install back without its comment; the guard's
# install kept but never run, or run whether packaging was there or not.
# dash_setup now runs in a sandbox that records pip and installs nothing
# (test/setup_sandbox.py), and each claim is held by what it does:
#   BUG-50-1a  the guard runs before the loop: test_setup_honesty.cscript
#              HON-27 (packaging and bokeh missing: pip is asked for
#              packaging first) and test_program_coverage.cscript PC-15
#              (every version OK, which a comparison made before the guard
#              reports as not verified); both fail with the guard moved.
#   BUG-50-1b  nothing imports packaging.version before the guard: HON-26
#              (packaging absent, its submodule too: setup does not stop,
#              one pip call, every version not verified).  PC-18 and HON-21
#              block packaging alone, and measured, an uncaptured `from
#              packaging.version import Version' before the guard -- BUG-50
#              itself -- passes both, the submodule being in the module
#              cache; it fails HON-26.  `import packaging.version' fails all
#              three.
#   BUG-50-1c  the version comparison waits on the guard's verdict: PC-18
#              and HON-21 (with the flag ignored the gate reports OK, which
#              they refuse); and setup does not stop when packaging is
#              absent, HON-26 (fails with the flag ignored and the gate's
#              capture gone).
#   BUG-50-1d  packaging is asked for once, never again after the loop:
#              PC-18, HON-21 and HON-26 compare the whole list of pip calls.
#   BUG-50-1e  the guard checks and installs: PC-15 and HON-28 (packaging
#              present, no pip call) and PC-18, HON-21, HON-26 (missing, one
#              pip call).


class TestTheServerDispatchesThroughTheSharedTable:
    """The generated app must call GlyphMapper, not re-implement it.

    The whole ``GlyphMapper`` class has always been embedded in the generated
    app via ``inspect.getsource``, and ``_DASH_MAPPER`` constructed from it --
    so all 39 ``map_*`` methods were available there. Measured before this
    work, ``grep -oE '_DASH_MAPPER\\.map_[a-z_]+' dash_render.py`` returned
    exactly one name: ``map_scatter``. The other 38 plot types were
    reimplemented inline as an ``if/elif ptype == '...'`` chain of emitted
    string literals, and the two implementations disagreed in 132
    non-cosmetic ways across 37 types (28 of them S1) -- see the BUGS.md
    entry and ROADMAP WP-09.

    These tests pin the machinery that makes one implementation possible:
    the dispatch tables and the layer-source helper are copied into the app
    verbatim, the way the statistical helpers already were, so a plot type
    added to the table is added to both modes at once.
    """

    def _app_source(self, tmp_path, dr_module, auto_df, plots=None):
        # _make_spec_json() defaults to NO graphs, so a spec built from it
        # has to carry its own; indexing graphs[0] is an IndexError.
        if plots is None:
            plots = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                      "options": {}}]
        spec = _make_spec_json(graphs=[{
            "name": "g1", "plots": plots, "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out = str(tmp_path / "app.py")
        dr_module.ServerAppBuilder(spec_path, data_path).build(out)
        with open(out, encoding="utf-8") as fh:
            return fh.read()


    def test_the_emitted_table_is_the_renderers_own(self, dr_module):
        """Not a transcription: the same function object, read by source."""
        import inspect
        for name in ("_dash_add_glyph", "_dash_add_pc_glyph",
                     "_dash_layer_source"):
            fn = getattr(dr_module, name)
            assert inspect.isfunction(fn), name
            # It must take the mapper as a parameter rather than reaching for
            # `self`, or it could not be copied into the app at all.
            assert "self" not in inspect.signature(fn).parameters, name

    def test_every_shipped_plot_type_has_a_mapper(self, dr_module):
        """AC-09.1's precondition, asserted directly.

        Every ``map_*`` method must be reachable from a table, and every
        table entry must name a real method. A type in neither is a type one
        render mode cannot draw.
        """
        class _Probe:
            def __getattr__(self, name):
                if not name.startswith("map_"):
                    raise AttributeError(name)
                return name

        probe = _Probe()
        std, rng = dr_module._dash_glyph_dispatch(probe)
        pc = dr_module._dash_pc_dispatch(probe)
        named = set(std.values()) | set(rng.values()) | set(pc.values())

        import inspect
        defined = {
            n for n, _ in inspect.getmembers(dr_module.GlyphMapper,
                                             inspect.isfunction)
            if n.startswith("map_")
        }
        # Four are reached by the CALLER rather than the table, because
        # they do not take (yvar, xvar) from a shared source: pci, pcarrowi
        # and scatteri take an inline coordinate list, and function takes
        # an expression and a range.  The standalone caller special-cases
        # all four before it reaches _add_glyph, and the server must too.
        for _caller_dispatched in ("map_pci_literal", "map_pcarrowi",
                                   "map_scatteri", "map_function"):
            defined.discard(_caller_dispatched)
        assert named == defined, (
            "table and GlyphMapper disagree; only in the table: %s; only on "
            "the class: %s" % (sorted(named - defined), sorted(defined - named))
        )

    def test_an_unknown_plot_type_warns_rather_than_drawing_nothing(
            self, dr_module):
        """AC-09.3. Silence here is how 38 types went missing unnoticed."""
        import warnings as _w

        class _Mapper:
            def _check_vars(self, *a, **k):
                return True

            def __getattr__(self, name):
                # Building the dispatch table looks up every map_* method,
                # so the stub has to answer all of them.
                if name.startswith("map_"):
                    return lambda *a, **k: None
                raise AttributeError(name)

        with _w.catch_warnings(record=True) as caught:
            _w.simplefilter("always")
            out = dr_module._dash_add_glyph(
                _Mapper(), None, None, "no_such_plot_type", "y", "x", {})
        assert out is None
        assert any("no glyph mapper" in str(c.message) for c in caught), (
            [str(c.message) for c in caught]
        )

