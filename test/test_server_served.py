"""The served application's tests of test_server.py.

Split from test_server.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server.py.
"""
import pytest  # noqa: F401

import test_server as _src
from split_helpers import helpers_of
from test_server import (  # noqa: F401
    _MLS, _QL_CASES, _QL_IDS, _QL_MAKES, _assert_served_layer_refits,
    _both_figures, _build_app, _build_function_app,
    _count_glyph_renderers, _dr_mod, _drawn_values, _exec_doc,
    _exec_function_app, _glyph_layers, _load_app_module,
    _make_spec_json, _mls_all, _page_document, _panel_curves,
    _panel_name, _panel_rows_both_modes, _ql_app_ns, _ql_kpi_value,
    _ql_saved, _ql_scatter, _ql_served, _ql_spec, _ql_weights,
    _range_data, _saved_page, _served_layer, _write_temp_files,
    _write_temp_files_with_strings, ast, auto_df, base64, dr_module,
    drawn_renderers, exec_app, hashlib, json, load_app, np, os, pd, sys,
    tempfile, token_args, types)

pytestmark = pytest.mark.batch


def test_generated_file_compiles(dr_module, auto_df):
    """P4-57: compile() on generated source succeeds without SyntaxError."""
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": "MPG vs Weight"},
        }],
    )
    source = _build_app(dr_module, auto_df, spec)
    try:
        code = compile(source, "<generated>", "exec")
    except SyntaxError as exc:
        pytest.fail("P4-57: the generated app is not valid Python: %s" % exc)
    # ...and the module it compiles to defines the entry point bokeh serve
    # calls -- its code object, not the name, which the module-level call
    # to it would put in co_names by itself.
    assert "make_document" in {c.co_name for c in code.co_consts
                               if isinstance(c, types.CodeType)}


def test_generated_contains_make_document(dr_module, auto_df):
    """P4-58: Generated source contains 'def make_document(doc):'."""
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
    )
    source = _build_app(dr_module, auto_df, spec)
    assert "def make_document(doc):" in source


def test_generated_contains_main_block(dr_module, auto_df):
    """P4-59: Generated source contains '__main__' block."""
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
    )
    source = _build_app(dr_module, auto_df, spec)
    assert "if __name__ == '__main__':" in source


def test_generated_contains_server_and_websocket_origin(dr_module, auto_df):
    """P4-60: Server and allow_websocket_origin present in generated source."""
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
    )
    source = _build_app(dr_module, auto_df, spec)
    assert "Server" in source
    assert "allow_websocket_origin" in source


def test_make_document_callable(dr_module, auto_df):
    """P4-61: make_document builds the dashboard the spec describes.

    This asserted ``len(doc.roots) > 0``.  The app adds one layout column
    for every document, so the count is 1 with the scatter drawn from no
    rows and no KPI card at all (WP-24, measured 24sep2026).  It now
    reads the document: the one figure, titled "Scatter", draws the 30
    (weight, mpg) points, and the KPI card holds mpg's mean in its
    %9.1f -- computed from the data, not the spec's stale "21.0"."""
    from bokeh.document import Document
    from bokeh.models import Div

    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": "Scatter"},
        }],
        kpis=[{
            "name": "k1", "stat": "mean", "var": "mpg",
            "value": "21.0", "display": "21.0", "fmt": "%9.1f",
            "title": "Avg MPG", "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter",
        }],
    )
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name, port=5006)

        # Load and execute the generated module
        app_mod = load_app(out_f.name, "_test_app", draw=False)

        doc = Document()
        app_mod.make_document(doc)
        assert len(doc.roots) == 1, doc.roots
        layers = _glyph_layers(doc.roots)
        assert [(f.title.text, type(r.glyph).__name__) for f, r in layers] \
            == [("Scatter", "Scatter")], layers
        _fig, r = layers[0]
        assert sorted(zip(_drawn_values(r, "weight"), _drawn_values(r, "mpg"))) \
            == sorted(zip(auto_df["weight"], auto_df["mpg"])), (
            "the served scatter does not draw the data's 30 points")
        card = _ql_kpi_value(list(doc.select({"type": Div})))
        assert card == "%.1f" % auto_df["mpg"].mean(), card
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_filter_callback_recomputes_histogram(dr_module, auto_df):
    """P4-62: the served histogram recounts when a filter drops rows."""
    plot = {"type": "histogram", "yvar": "mpg", "xvar": "",
            "options": {"bin": "10", "frequency": "frequency"}}
    full, half = _served_layer(dr_module, auto_df, plot, "top",
                               filter_move=("foreign", "0.0"), mod="_t_hist_f")
    assert len(full["top"]) == 10 and len(half["top"]) == 10
    assert sum(full["top"]) == len(auto_df)
    assert sum(half["top"]) == int((auto_df["foreign"] == 0).sum())


def test_filter_callback_recomputes_lfit(dr_module, auto_df):
    """P4-63: the served lfit refits when a filter drops rows."""
    plot = {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}
    full, sub = _served_layer(dr_module, auto_df, plot, "y",
                              filter_move=("foreign", "1.0"), mod="_t_lfit_f")
    assert len(full["x"]) == 100 and len(sub["x"]) == 100
    assert not np.allclose(full["y"], sub["y"], atol=1.0), \
        "lfit should produce different values for full vs filtered data"


def test_filter_callback_updates_kpi_div(dr_module, auto_df):
    """P4-64: _compute_kpi returns correct mean; filter changes the value."""
    from bokeh.document import Document

    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
        kpis=[{
            "name": "k1", "stat": "mean", "var": "mpg",
            "value": "", "display": "", "fmt": "%9.1f",
            "title": "Avg MPG", "subtitle": "", "color": "", "bgcolor": "",
            "update": "filter",
        }],
    )
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)

        app_mod = load_app(out_f.name, "_test_app_kpi")

        full_mean = app_mod._compute_kpi(auto_df, "mean", "mpg")
        sub_df = auto_df[auto_df["foreign"] == 1]
        sub_mean = app_mod._compute_kpi(sub_df, "mean", "mpg")

        assert abs(full_mean - float(auto_df["mpg"].mean())) < 0.01
        assert abs(sub_mean - float(sub_df["mpg"].mean())) < 0.01
        assert full_mean != sub_mean, "KPI mean should differ for full vs filtered data"
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_brush_callback_updates_kpi(dr_module, auto_df):
    """P4-65: _compute_kpi on a selection subset gives correct result."""
    from bokeh.document import Document

    spec = _make_spec_json(
        kpis=[{
            "name": "k_brush", "stat": "mean", "var": "mpg",
            "value": "", "display": "", "fmt": "",
            "title": "Selection Avg MPG", "subtitle": "", "color": "", "bgcolor": "",
            "update": "brush",
        }],
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
    )
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)

        app_mod = load_app(out_f.name, "_test_app_brush")

        indices = [0, 1, 2, 3, 4]  # first 5 rows
        sel_df = auto_df.iloc[indices]
        sel_mean = app_mod._compute_kpi(sel_df, "mean", "mpg")
        expected = float(auto_df.iloc[indices]["mpg"].mean())
        assert abs(sel_mean - expected) < 0.01
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_base64_round_trip(dr_module, auto_df):
    """P4-66: base64 encode then decode gives back identical JSON."""
    spec = _make_spec_json()
    spec_path, data_path = _write_temp_files(auto_df, spec)

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        spec_b64, data_b64 = builder._embed_data()

        decoded_spec = json.loads(base64.b64decode(spec_b64).decode("utf-8"))
        decoded_data = json.loads(base64.b64decode(data_b64).decode("utf-8"))

        assert decoded_spec == spec, "Spec round-trip failed"
        assert "variableNames" in decoded_data, "Data round-trip missing variableNames"
        assert list(decoded_data["variableNames"]) == list(auto_df.columns)
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)


def test_xss_title_escaped(dr_module, auto_df):
    """P4-67: <script>alert(1)</script> in title — XSS protection is two-layer.

    Layer 1 (static):  The raw title is embedded only inside the base64-encoded
    _SPEC_B64 constant.  It must never appear as a raw string literal in any
    non-base64 line of the generated source, preventing code-injection into the
    generated Python file itself.

    Layer 2 (runtime): make_document calls html.escape() on the decoded title
    before inserting it into any Bokeh Div, preventing browser XSS.  We verify
    this by calling make_document and checking the resulting document title does
    not contain a raw '<script>' tag.
    """
    from bokeh.document import Document

    xss_title = "<script>alert(1)</script>"
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
        build_options={
            "layout": "auto", "link": "", "filter": "", "theme": "default",
            "title": xss_title, "subtitle": "", "registry": "s1",
            "mode": "server", "port": "5006",
        },
    )
    source = _build_app(dr_module, auto_df, spec)

    # --- Layer 1: <script> must not appear outside the base64 constant lines ---
    non_b64_lines = [
        line for line in source.splitlines()
        if "_SPEC_B64" not in line and "_DATA_B64" not in line
    ]
    for line in non_b64_lines:
        assert "<script>" not in line, (
            f"XSS Layer 1: raw <script> found outside base64 constants: {line!r}"
        )

    # --- Layer 1b: html.escape is called somewhere in the generated source ---
    assert "html.escape" in source, (
        "XSS Layer 1b: html.escape not found in generated source — runtime escaping absent"
    )

    # --- Layer 2: make_document runtime escaping — doc.title must not contain raw tag ---
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()
    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name, port=5006)
        app_mod = load_app(out_f.name, "_test_xss_app", draw=False)
        doc = Document()
        app_mod.make_document(doc)
        # --- Layer 2: the PAGE.  doc.title used to be set to the already
        # escaped text, and this asserted on the model; but Bokeh's page
        # template escapes the title itself (measured: a raw "R&D <b>" is
        # rendered as "R&amp;D &lt;b&gt;", a pre-escaped one as
        # "R&amp;amp;D &amp;lt;b&amp;gt;"), so the double escape showed
        # in the browser tab as "&amp;".  The title is raw on the model
        # and the rendered <title> is what must carry no tag.
        import re as _re
        from bokeh.embed import file_html as _file_html
        from bokeh.resources import INLINE as _INLINE
        _page = _file_html(doc, _INLINE)
        _m = _re.search(r"<title>(.*?)</title>", _page, _re.S)
        assert _m is not None, "the rendered page has no <title>"
        assert "<script>" not in _m.group(1), (
            f"XSS Layer 2: raw <script> in the rendered <title>: {_m.group(1)!r}"
        )
        assert "&amp;lt;" not in _m.group(1), (
            f"the title is escaped twice: {_m.group(1)!r}"
        )
        # The header Div escapes once, too.
        from bokeh.models import Div as _Div
        _divs = [m for m in doc.select({"type": _Div}) if "db-title" in m.text]
        assert _divs and "<script>" not in _divs[0].text.replace(
            "&lt;script&gt;", "")
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_escape_chars_in_data_do_not_break_syntax(dr_module):
    """P4-68: Data with backslashes and single quotes does not break generated Python."""
    df = pd.DataFrame({
        "mpg":   [21.0, 19.0, 15.0],
        "label": ["it\\'s fine", "line\\nbreak", "tab\\there"],
    })
    spec = _make_spec_json(
        graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "mpg", "options": {}}],
            "graph_options": {"name": "s1", "title": ""},
        }],
    )
    source = _build_app(dr_module, df, spec)
    # ast.parse verifies no SyntaxError — base64 encoding should prevent any issues
    try:
        ast.parse(source)
    except SyntaxError as e:
        pytest.fail(f"P4-68: Generated file has SyntaxError with escape chars in data: {e}")


def test_compute_histogram_structure(dr_module, auto_df):
    """P4-70: the served histogram has top/left/right, one per bin.

    The heights are a DENSITY by default, as Stata's histogram is (this
    once asserted raw counts, Stata's `frequency', which was the defect);
    frequency() asks for the counts, and then they are the counts.
    """
    plot = {"type": "histogram", "yvar": "mpg", "xvar": "",
            "options": {"bin": "15"}}
    result = _served_layer(dr_module, auto_df, plot, "top", mod="_t_hist_s")
    assert {"top", "left", "right"} <= set(result.keys())
    assert len(result["top"]) == len(result["left"]) == len(result["right"]) == 15
    assert all(v >= 0 for v in result["top"])
    _area = sum(t * (r - l) for t, l, r
                in zip(result["top"], result["left"], result["right"]))
    assert abs(_area - 1.0) < 1e-9
    plot["options"]["frequency"] = "frequency"
    counts = _served_layer(dr_module, auto_df, plot, "top", mod="_t_hist_c")
    assert sum(counts["top"]) == auto_df["mpg"].dropna().shape[0]


def test_compute_kpi_mean_and_dcount(dr_module, auto_df):
    """P4-71: _compute_kpi mean and dcount return correct values."""
    spec = _make_spec_json()
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)

        app_mod = load_app(out_f.name, "_test_kpi_vals")

        mean_val = app_mod._compute_kpi(auto_df, "mean", "mpg")
        assert abs(mean_val - float(auto_df["mpg"].mean())) < 0.001

        dcount_val = app_mod._compute_kpi(auto_df, "dcount", "foreign")
        assert dcount_val == float(auto_df["foreign"].nunique()), \
            f"dcount expected {auto_df['foreign'].nunique()}, got {dcount_val}"
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_compute_lfit_100_points(dr_module, auto_df):
    """P4-72: the served lfit has 100 x-points and 100 y-points, x rising
    (Stata's fit grid, _gs_x_create.ado: n() 100 over the observed range)."""
    plot = {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}
    result = _served_layer(dr_module, auto_df, plot, "y", mod="_t_lfit_pts")
    assert len(result["x"]) == 100, f"Expected 100 x-points, got {len(result['x'])}"
    assert len(result["y"]) == 100, f"Expected 100 y-points, got {len(result['y'])}"
    assert result["x"][0] < result["x"][-1]


def test_compute_kpi_sd_uses_ddof1(dr_module, auto_df):
    """Regression: _compute_kpi sd result matches pandas ddof=1 (Stata's unbiased SD).

    Ensures the generated server code uses series.std(ddof=1), not the
    population-SD default of numpy/ddof=0, so server-mode KPI values match
    standalone-mode values exactly.
    """
    spec = _make_spec_json()
    spec_path, data_path = _write_temp_files(auto_df, spec)
    out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
    out_f.close()

    try:
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)

        app_mod = load_app(out_f.name, "_test_sd_ddof")

        sd_val = app_mod._compute_kpi(auto_df, "sd", "mpg")
        expected_ddof1 = float(auto_df["mpg"].std(ddof=1))
        expected_ddof0 = float(auto_df["mpg"].std(ddof=0))

        # Must match ddof=1 (sample SD, Stata default)
        assert abs(sd_val - expected_ddof1) < 1e-9, (
            f"sd mismatch: got {sd_val}, expected ddof=1 value {expected_ddof1} "
            f"(ddof=0 would give {expected_ddof0})"
        )
    finally:
        os.unlink(spec_path)
        os.unlink(data_path)
        os.unlink(out_f.name)


def test_compute_kdensity_constant_data_returns_empty(dr_module, auto_df):
    """Regression: a served kdensity on constant data draws twoway's flat
    points at the constant, and does not crash.

    scipy.stats.gaussian_kde raised LinAlgError on zero-variance data, and
    the served app's own `_compute_kdensity' guarded against it.  That copy
    was dead once the served app drew computed layers through the mapper,
    and WP-18 deleted it; the guard that matters is the one on the path the
    served app runs, so this builds and serves the layer.  A constant
    column and a single row each give an empty kdensity source; ordinary
    data give the 300-point curve, so the empty source is not the only
    thing the layer can produce.
    """
    import warnings
    from bokeh.document import Document

    spec = _make_spec_json(graphs=[{
        "plots": [{"type": "kdensity", "yvar": "mpg", "options": {}}],
        "graph_options": {"name": "g1"},
    }])

    def _served_lengths(df, mod_name):
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
                mod = load_app(out_f.name, mod_name, draw=False)
                doc = Document()
                mod.make_document(doc)
            figs = [m for m in doc.select({"type": object})
                    if type(m).__name__ == "figure"]
            return [len(r.data_source.data.get("y", ()))
                    for f in figs for r in drawn_renderers(f)]
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    # Flipped: WP-32 -- a constant column is twoway's 300 points at
    # (22, 0) (measured 19oct2026), where dash drew none (BUGS.md "An
    # all-missing scatter, a constant-x lowess and a constant kdensity
    # keep dash's "drew nothing" note").
    const_df = auto_df.copy()
    const_df["mpg"] = 22.0
    assert _served_lengths(const_df, "_test_kde_const") == [300]
    assert _served_lengths(auto_df.iloc[:1].copy(), "_test_kde_one") == [0]
    assert _served_lengths(auto_df, "_test_kde_ok") == [300]


class TestServerDispatchConnected(helpers_of(_src.TestServerDispatchConnected)):
    def test_connected_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "c1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.line(" in source, "connected should produce fig.line"
        assert "fig.scatter(" in source, "connected should produce fig.scatter"


class TestServerDispatchDot(helpers_of(_src.TestServerDispatchDot)):
    def test_dot_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dot", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "d1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.scatter(" in source, "dot should produce fig.scatter"


class TestServerDispatchLfitci(helpers_of(_src.TestServerDispatchLfitci)):
    def test_lfitci_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lfitci", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "lc1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.line(" in source, "lfitci should produce fig.line"
        assert "fig.varea(" in source, "lfitci should produce fig.varea"


class TestServerDispatchQfitci(helpers_of(_src.TestServerDispatchQfitci)):
    def test_qfitci_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "qfitci", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "qc1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.line(" in source, "qfitci should produce fig.line"
        assert "fig.varea(" in source, "qfitci should produce fig.varea"


class TestServerDispatchRarea(helpers_of(_src.TestServerDispatchRarea)):
    def test_rarea_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rarea", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "ra1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        assert "fig.varea(" in source, "rarea should produce fig.varea"


class TestServerDispatchRbar(helpers_of(_src.TestServerDispatchRbar)):
    def test_rbar_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rbar", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rb1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        assert "fig.vbar(" in source, "rbar should produce fig.vbar"


class TestServerDispatchRspike(helpers_of(_src.TestServerDispatchRspike)):
    def test_rspike_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rspike", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rs1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        assert "fig.segment(" in source, "rspike should produce fig.segment"


class TestServerDispatchRcap(helpers_of(_src.TestServerDispatchRcap)):
    def test_rcap_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rcap", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rc1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        # rcap produces spine + 2 cap segments = at least 3 fig.segment calls
        assert source.count("fig.segment(") >= 3, "rcap should produce >=3 fig.segment calls"


class TestServerDispatchRline(helpers_of(_src.TestServerDispatchRline)):
    def test_rline_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rline", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rl1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        # rline produces 2 fig.line calls (one for each boundary)
        assert source.count("fig.line(") >= 2, "rline should produce >=2 fig.line calls"


class TestServerDispatchRconnected(helpers_of(_src.TestServerDispatchRconnected)):
    def test_rconnected_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rn1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        assert source.count("fig.line(") >= 2, "rconnected should produce >=2 fig.line"
        assert source.count("fig.scatter(") >= 2, "rconnected should produce >=2 fig.scatter"


class TestServerDispatchDropline(helpers_of(_src.TestServerDispatchDropline)):
    def test_dropline_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dropline", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "dl1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.segment(" in source, "dropline should emit fig.segment"
        assert "fig.scatter(" in source, "dropline should emit fig.scatter"


class TestServerDispatchRcapsym(helpers_of(_src.TestServerDispatchRcapsym)):
    def test_rcapsym_in_server_source(self, dr_module):
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rcapsym", "yvar1": "lo", "yvar2": "hi", "xvar": "x", "options": {}}],
            "graph_options": {"name": "rcs1"},
        }])
        source = _build_app(dr_module, rdf, spec)
        # rcapsym: spine + 2 caps (segments) + 2 scatter markers
        assert source.count("fig.segment(") >= 3, "rcapsym should produce >=3 fig.segment calls"
        assert source.count("fig.scatter(") >= 2, "rcapsym should produce >=2 fig.scatter calls"


class TestServerDispatchScatteri(helpers_of(_src.TestServerDispatchScatteri)):
    def test_scatteri_in_server_source(self, dr_module, auto_df):
        spec = _make_spec_json(graphs=[{
            "plots": [{
                "type": "scatteri",
                "values": [[1.0, 2.0], [3.0, 4.0]],
                "options": {},
            }],
            "graph_options": {"name": "si1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "fig.scatter(" in source, "scatteri should emit fig.scatter"


class TestServerGraphOptions(helpers_of(_src.TestServerGraphOptions)):
    def test_xtitle_code_in_server_source(self, dr_module, auto_df):
        """P6-15: generated server app contains logic to apply xtitle."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xtitle": "My X Axis"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # Generated code must read xtitle from graph_options at runtime
        assert "xtitle" in source, "generated source should reference 'xtitle'"

    def test_ytitle_code_in_server_source(self, dr_module, auto_df):
        """P6-15: generated server app contains logic to apply ytitle."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "ytitle": "My Y Axis"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "ytitle" in source, "generated source should reference 'ytitle'"

    def test_aspectratio_in_server_source(self, dr_module, auto_df):
        """P6-15: aspectratio in graph_options is applied in server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "aspectratio": "1.5"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "aspect_ratio" in source, "aspectratio should produce aspect_ratio= in server source"

    def test_note_code_in_server_source(self, dr_module, auto_df):
        """P6-15: generated server app contains logic to apply note annotation."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "note": "Source: auto dataset"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # The generated code must have note-handling logic
        assert "'note'" in source or "note" in source, "generated source should contain note-handling code"


class TestServerGraphOptionsExtended(helpers_of(_src.TestServerGraphOptionsExtended)):
    def test_subtitle_code_in_server_source(self, dr_module, auto_df):
        """P6-19: subtitle logic present in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "subtitle": "My subtitle"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "subtitle" in source

    def test_xlabel_code_in_server_source(self, dr_module, auto_df):
        """P6-19: xlabel tick logic present in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xlabel": "0 10 20 30"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "xlabel" in source and "FixedTicker" in source

    def test_ylabel_code_in_server_source(self, dr_module, auto_df):
        """P6-19: ylabel tick logic present in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "ylabel": "10 20 30 40"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "ylabel" in source and "FixedTicker" in source


class TestServerXlineYline(helpers_of(_src.TestServerXlineYline)):
    def test_xline_span_code_generated(self, dr_module, auto_df):
        """xline option generates Span code with dimension='height' in server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xline": "99.5"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "Span" in source, "xline must generate Span in server app"
        assert "height" in source, "xline Span must use dimension='height'"
        assert "xline" in source, "xline key must appear in the generated code"

    def test_yline_span_code_generated(self, dr_module, auto_df):
        """yline option generates Span code with dimension='width' in server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "yline": "9876.5"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "Span" in source, "yline must generate Span in server app"
        assert "width" in source, "yline Span must use dimension='width'"
        assert "yline" in source, "yline key must appear in the generated code"

    def test_xline_and_yline_both_handled(self, dr_module, auto_df):
        """Both xline and yline can be specified together in server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xline": "25", "yline": "3000"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "Span" in source
        assert "height" in source and "width" in source


class TestServerLogScale(helpers_of(_src.TestServerLogScale)):
    def test_xscale_log_generates_x_axis_type(self, dr_module, auto_df):
        """xscale(log) in graph options must generate x_axis_type='log' in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xscale": "log"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "x_axis_type" in source, "xscale(log) must produce x_axis_type in server app"
        assert "log" in source

    def test_yscale_log_draws_a_log_y_axis_in_both_modes(
            self, dr_module, auto_df, tmp_path):
        """yscale(log) gives a log y axis and leaves x linear, in both modes.

        This asserted that "y_axis_type" and "log" appeared in the generated
        app, which they do for every spec -- the code that reads yscale()
        is written out whether or not a graph asks for it -- and no served
        test drew a figure with yscale(log) (WP-24 scan)."""
        from bokeh.models import LinearScale, LogScale
        scatter = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                   "options": {}}
        for mode, fig in zip(("saved", "served"), _both_figures(
                dr_module, tmp_path, auto_df, scatter, yscale="log")):
            assert isinstance(fig.y_scale, LogScale), (mode, fig.y_scale)
            assert isinstance(fig.x_scale, LinearScale), (mode, fig.x_scale)

    def test_both_log_scales_draw_two_log_axes_in_both_modes(
            self, dr_module, auto_df, tmp_path):
        """xscale(log) with yscale(log): both axes log, in both modes -- the
        shape BUG-SCALE-1 got wrong on the saved page, where the figure was
        rebuilt for one axis and lost the other.  This asserted the two
        axis-type words appeared in the generated app, which they always
        do."""
        from bokeh.models import LogScale
        scatter = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                   "options": {}}
        for mode, fig in zip(("saved", "served"), _both_figures(
                dr_module, tmp_path, auto_df, scatter,
                xscale="log", yscale="log")):
            assert isinstance(fig.x_scale, LogScale), (mode, fig.x_scale)
            assert isinstance(fig.y_scale, LogScale), (mode, fig.y_scale)

    def test_log_scale_is_conditional_in_generated_code(self, dr_module, auto_df):
        """Generated code must use a runtime conditional for log scale (xscale/yscale check)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xscale": "log"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # The generated code should check xscale/yscale at runtime
        assert "xscale" in source
        assert "yscale" in source


class TestServerPcarrowPcbarrow(helpers_of(_src.TestServerPcarrowPcbarrow)):
    def test_pcarrow_generates_arrow_in_server(self, dr_module, auto_df):
        """pcarrow in server mode must generate Arrow/OpenHead code, not just segment."""
        pc_df = pd.DataFrame({
            "y1": [0.0, 1.0, 2.0], "x1": [0.0, 1.0, 2.0],
            "y2": [1.0, 2.0, 3.0], "x2": [1.0, 2.0, 3.0],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcarrow",
                       "y1var": "y1", "x1var": "x1",
                       "y2var": "y2", "x2var": "x2",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, pc_df, spec)
        assert "Arrow" in source or "OpenHead" in source, \
            "pcarrow server dispatch must generate Arrow annotation code"
        # WP-31 C1: the heads are drawn by the shared head script.
        assert "_DASH_ARROW_HEAD_JS" in source
        assert "_dash_arrow_head_hooks" in source

    def test_pcbarrow_generates_arrow_in_server(self, dr_module, auto_df):
        """pcbarrow in server mode must generate bidirectional Arrow/NormalHead code."""
        pc_df = pd.DataFrame({
            "y1": [0.0, 1.0], "x1": [0.0, 1.0],
            "y2": [1.0, 2.0], "x2": [1.0, 2.0],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcbarrow",
                       "y1var": "y1", "x1var": "x1",
                       "y2var": "y2", "x2var": "x2",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, pc_df, spec)
        assert "Arrow" in source or "NormalHead" in source, \
            "pcbarrow server dispatch must generate bidirectional Arrow code"

    def test_pcspike_generates_segment_in_server(self, dr_module, auto_df):
        """pcspike (no arrow) must still generate segment in server mode."""
        pc_df = pd.DataFrame({
            "y1": [0.0, 1.0], "x1": [0.0, 1.0],
            "y2": [1.0, 2.0], "x2": [1.0, 2.0],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcspike",
                       "y1var": "y1", "x1var": "x1",
                       "y2var": "y2", "x2var": "x2",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, pc_df, spec)
        assert "segment" in source.lower(), \
            "pcspike must generate segment glyph in server mode"

    def test_server_xrange_sets_range(self, dr_module, auto_df):
        """xrange in server mode must generate x_range.start/end code."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xrange": "5 35"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "x_range" in source or "xrange" in source, \
            "xrange option must appear in server-mode generated code"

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
        """yscale(range()) bounds the y axis, in both modes.

        This asserted that "y_range" or "yrange" appeared in the generated
        app for a spec carrying a ``yrange`` key -- a key dash.ado never
        writes and neither renderer reads (test_axis_options.py pins that
        it is gone), in text written out for every spec.  The option a
        user types is yscale(range()); no served test drew it (WP-24)."""
        from bokeh.models import Range1d
        scatter = {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                   "options": {}}
        want = bounds(auto_df)
        ends = []
        for mode, fig in zip(("saved", "served"), _both_figures(
                dr_module, tmp_path, auto_df, scatter, yscale=given)):
            assert isinstance(fig.y_range, Range1d), (mode, fig.y_range)
            assert dr_module._dash_range_hull(fig.y_range) == pytest.approx(
                want), (mode, fig.y_range.start, fig.y_range.end, want)
            ends.append((fig.y_range.start, fig.y_range.end))
        assert ends[0] == ends[1], ends


class TestServerLegendLabelOverrides(helpers_of(_src.TestServerLegendLabelOverrides)):
    def test_legend_label_override_in_server(self, dr_module, auto_df):
        """Generated server app must contain label() override parsing code (regex loop)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "legend": 'label(1 "My Label")'},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # The generated code must contain the label() regex finditer loop
        assert "finditer" in source, \
            "server-mode legend must contain finditer loop for label() overrides"
        assert "html.escape" in source, \
            "server-mode legend label text must be XSS-escaped"

    def test_legend_off_still_works_in_server(self, dr_module, auto_df):
        """legend(off) must still set visible=False in server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "legend": "off"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "visible" in source and "False" in source, \
            "legend(off) must produce visible=False in server code"


class TestServerBarSpikeParity(helpers_of(_src.TestServerBarSpikeParity)):
    def test_bar_base_option_uses_bottom_param(self, dr_module, auto_df):
        """bar server code must emit 'bottom' parameter and read 'base' option."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "bar", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "bottom" in source, \
            "server-mode bar must use 'bottom' parameter in vbar call"
        assert "'base'" in source or '"base"' in source, \
            "server-mode bar must read 'base' option from opts dict"

    def test_bar_barwidth_option_applied(self, dr_module, auto_df):
        """bar server code must read 'barwidth' option from opts."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "bar", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'barwidth'" in source or '"barwidth"' in source, \
            "server-mode bar must read 'barwidth' option from opts"

    def test_bar_bfcolor_applied(self, dr_module, auto_df):
        """bar server code must read 'bfcolor' option for fill color."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "bar", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'bfcolor'" in source or '"bfcolor"' in source, \
            "server-mode bar must read 'bfcolor' option for fill color"

    def test_bar_blcolor_applied(self, dr_module, auto_df):
        """bar server code must read 'blcolor' option for line color."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "bar", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'blcolor'" in source or '"blcolor"' in source, \
            "server-mode bar must read 'blcolor' option for line color"

    def test_spike_base_option_code_present(self, dr_module, auto_df):
        """spike server code must read 'base' option for y0 baseline."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "spike", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'base'" in source or '"base"' in source, \
            "server-mode spike must read 'base' option for baseline"

    def test_area_base_option_code_present(self, dr_module, auto_df):
        """area server code must read 'base' option for lower boundary."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "area", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'base'" in source or '"base"' in source, \
            "server-mode area must read 'base' option for lower boundary"

    def test_scatter_mfcolor_code_present(self, dr_module, auto_df):
        """scatter server code must read 'mfcolor' for independent fill color."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'mfcolor'" in source or '"mfcolor"' in source, \
            "server-mode scatter must read 'mfcolor' option"


class TestServerLinePlotOpts(helpers_of(_src.TestServerLinePlotOpts)):
    def test_line_lwidth_code_present(self, dr_module, auto_df):
        """line server code must read 'lwidth' option."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "line", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'lwidth'" in source or '"lwidth"' in source, \
            "server-mode line must read 'lwidth' option from opts"

    def test_line_lpattern_code_present(self, dr_module, auto_df):
        """line server code must read 'lpattern' option."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "line", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'lpattern'" in source or '"lpattern"' in source, \
            "server-mode line must read 'lpattern' option from opts"

    @pytest.mark.parametrize("ptype,glyph,opts,attr", [
        ("spike", "Segment", {"lwidth": "thick"}, "line_width"),
        ("spike", "Segment", {"lpattern": "dash"}, "line_dash"),
        ("bar", "VBar", {"lwidth": "thick"}, "line_width"),
    ], ids=["spike_lwidth", "spike_lpattern", "bar_lwidth"])
    def test_the_line_option_reaches_the_served_glyph(
            self, dr_module, auto_df, tmp_path, ptype, glyph, opts, attr):
        """The option changes the served glyph, and to what the saved page
        draws.

        These asserted that the words 'lwidth' and 'lpattern' appeared in
        the generated app, which they do for any spec -- GlyphMapper is
        copied into it whole -- and no served test set either option on a
        spike or a bar (WP-24 scan)."""
        from bokeh.models import GlyphRenderer

        def _value(fig):
            got = [getattr(r.glyph, attr) for r in drawn_renderers(fig)
                   if isinstance(r, GlyphRenderer)
                   and type(r.glyph).__name__ == glyph]
            assert len(got) == 1, (glyph, got)
            v = got[0]
            return list(v) if isinstance(v, (list, tuple)) else v

        plain = {"type": ptype, "yvar": "mpg", "xvar": "weight", "options": {}}
        styled = dict(plain, options=dict(opts))
        s0, v0 = _both_figures(dr_module, tmp_path, auto_df, plain)
        s1, v1 = _both_figures(dr_module, tmp_path, auto_df, styled)
        assert _value(v1) != _value(v0), (
            f"{ptype} {opts}: the served {glyph}'s {attr} is the default "
            f"{_value(v0)!r} with the option given")
        assert _value(v1) == _value(s1), (
            f"{ptype} {opts}: served {_value(v1)!r}, saved {_value(s1)!r}")

    def test_scatter_msymbol_code_present(self, dr_module, auto_df):
        """scatter server code must read 'msymbol' option."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'msymbol'" in source or '"msymbol"' in source, \
            "server-mode scatter must read 'msymbol' option from opts"

    def test_scatter_msize_code_present(self, dr_module, auto_df):
        """scatter server code must read 'msize' option."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'msize'" in source or '"msize"' in source, \
            "server-mode scatter must read 'msize' option from opts"


class TestServerLineWidthAllTypes(helpers_of(_src.TestServerLineWidthAllTypes)):
    def test_lfit_applies_lwidth(self, dr_module, auto_df):
        """lfit with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lfit", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode lfit must apply lwidth(thick)=3.072 to line renderer"

    def test_qfit_applies_lwidth(self, dr_module, auto_df):
        """qfit with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "qfit", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode qfit must apply lwidth(thick)=3.072 to line renderer"

    def test_connected_applies_lwidth(self, dr_module, auto_df):
        """connected with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode connected must apply lwidth(thick)=3.072 to line renderer"

    def test_lowess_applies_lwidth(self, dr_module, auto_df):
        """lowess with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lowess", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode lowess must apply lwidth(thick)=3.072 to line renderer"

    def test_kdensity_applies_lwidth(self, dr_module, auto_df):
        """kdensity with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "kdensity", "yvar": "mpg", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode kdensity must apply lwidth(thick)=3.072 to line renderer"

    def test_mspline_applies_lwidth(self, dr_module, auto_df):
        """mspline with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "mspline", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode mspline must apply lwidth(thick)=3.072 to line renderer"

    def test_tsline_applies_lwidth(self, dr_module, auto_df):
        """tsline with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "tsline", "yvar": "mpg", "xvar": "weight",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode tsline must apply lwidth(thick)=3.072 to line renderer"

    def test_rspike_applies_lwidth(self, dr_module, auto_df):
        """rspike with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rspike", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode rspike must apply lwidth(thick)=3.072 to segment renderer"

    def test_rline_applies_lwidth(self, dr_module, auto_df):
        """rline with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rline", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode rline must apply lwidth(thick)=3.072 to line renderer"

    def test_function_applies_lwidth(self, dr_module, auto_df):
        """function with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "function", "expr": "x", "range": [0, 10],
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode function must apply lwidth(thick)=3.072 to line renderer"

    def test_tsrline_applies_lwidth(self, dr_module, auto_df):
        """tsrline with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "tsrline", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode tsrline must apply lwidth(thick)=3.072 to line renderer"

    def test_rconnected_applies_lwidth(self, dr_module, auto_df):
        """rconnected with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode rconnected must apply lwidth(thick)=3.072 to line renderer"

    def test_rcapsym_applies_lwidth(self, dr_module, auto_df):
        """rcapsym with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rcapsym", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode rcapsym must apply lwidth(thick)=3.072 to segment renderer"

    def test_pcspike_applies_lwidth(self, dr_module, auto_df):
        """pcspike with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcspike", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode pcspike must apply lwidth(thick)=3.072 to segment renderer"

    def test_pcarrow_applies_lwidth(self, dr_module, auto_df):
        """pcarrow with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcarrow", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode pcarrow must apply lwidth(thick)=3.072 to segment renderer"

    def test_pcbarrow_applies_lwidth(self, dr_module, auto_df):
        """pcbarrow with lwidth(thick)=3.072 must produce a renderer with line_width≈3.072."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcbarrow", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        assert self._has_renderer_with_lw(renderers, self._THICK_PX), \
            "server-mode pcbarrow must apply lwidth(thick)=3.072 to segment renderer"

    def test_pcarrow_lwidth_applies_to_arrow_annotations(self, dr_module, auto_df):
        """pcarrow lwidth(thick)=3.072 must be applied to Arrow annotation objects, not just segment."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcarrow", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        # Flipped (WP-31 C1): the head at the shaft's thick was wrong
        # because twoway's line options are the shaft's; the head is
        # markerstyle p#arrow at the scheme's arrow width (measured
        # 13oct2026), drawn as a glyph (no Arrow annotation).
        renderers, arrow_annots = self._exec_make_document_with_arrows(
            dr_module, auto_df, spec)
        assert not arrow_annots
        heads = [r for r in renderers if "dash-arrowhead" in (r.tags or [])]
        assert len(heads) == 1, "server-mode pcarrow must draw its head glyph"
        assert abs(heads[0].glyph.line_width - self._THICK_PX) > 0.05
        assert any(type(r.glyph).__name__ == "Segment"
                   and abs(r.glyph.line_width - self._THICK_PX) < 0.05
                   for r in renderers)

    def test_pcbarrow_lwidth_applies_to_arrow_annotations(self, dr_module, auto_df):
        """pcbarrow lwidth(thick)=3.072 must be applied to Arrow annotation objects, not just segment."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcbarrow", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        # Flipped (WP-31 C1): the head at the shaft's thick was wrong
        # because twoway's line options are the shaft's; the head is
        # markerstyle p#arrow at the scheme's arrow width (measured
        # 13oct2026), drawn as a glyph (no Arrow annotation).
        renderers, arrow_annots = self._exec_make_document_with_arrows(
            dr_module, auto_df, spec)
        assert not arrow_annots
        heads = [r for r in renderers if "dash-arrowhead" in (r.tags or [])]
        assert len(heads) == 1, "server-mode pcbarrow must draw its head glyph"
        assert abs(heads[0].glyph.line_width - self._THICK_PX) > 0.05
        assert any(type(r.glyph).__name__ == "Segment"
                   and abs(r.glyph.line_width - self._THICK_PX) < 0.05
                   for r in renderers)


class TestServerRconnectedRcapsymMarkers(helpers_of(_src.TestServerRconnectedRcapsymMarkers)):
    def test_rconnected_mcolor_applied_to_scatter(self, dr_module, auto_df):
        """rconnected mcolor must change scatter marker fill_color from default."""
        spec_default = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        spec_colored = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"mcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        from bokeh.models.glyphs import Scatter
        def _scatter_fills(renderers):
            return [r.glyph.fill_color for r in renderers
                    if hasattr(r, 'glyph') and isinstance(r.glyph, Scatter)]
        fills_default = _scatter_fills(
            self._exec_make_document(dr_module, auto_df, spec_default, "_trcmd"))
        fills_colored = _scatter_fills(
            self._exec_make_document(dr_module, auto_df, spec_colored, "_trcmc"))
        assert fills_colored, "rconnected must produce scatter renderers"
        assert fills_colored != fills_default, \
            "rconnected mcolor(red) must change scatter fill_color from default"

    def test_rconnected_msize_applied_to_scatter(self, dr_module, auto_df):
        """rconnected msize must change scatter marker size from default."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"msize": "large"}}],
            "graph_options": {"name": "g1"},
        }])
        from bokeh.models.glyphs import Scatter
        renderers = self._exec_make_document(dr_module, auto_df, spec, "_trcms")
        scatter_sizes = [r.glyph.size for r in renderers
                         if hasattr(r, 'glyph') and isinstance(r.glyph, Scatter)]
        assert scatter_sizes, "rconnected must produce scatter renderers"
        # "large" maps to a size > default 7
        assert any(s > 7 for s in scatter_sizes), \
            f"rconnected msize(large) must produce size > 7, got {scatter_sizes}"

    def test_rcapsym_mcolor_applied_to_markers(self, dr_module, auto_df):
        """rcapsym mcolor must change scatter marker fill_color from default."""
        spec_default = _make_spec_json(graphs=[{
            "plots": [{"type": "rcapsym", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        spec_colored = _make_spec_json(graphs=[{
            "plots": [{"type": "rcapsym", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"mcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        from bokeh.models.glyphs import Scatter
        def _scatter_fills(renderers):
            return [r.glyph.fill_color for r in renderers
                    if hasattr(r, 'glyph') and isinstance(r.glyph, Scatter)]
        fills_default = _scatter_fills(
            self._exec_make_document(dr_module, auto_df, spec_default, "_trcsd"))
        fills_colored = _scatter_fills(
            self._exec_make_document(dr_module, auto_df, spec_colored, "_trcsc"))
        assert fills_colored, "rcapsym must produce scatter renderers"
        assert fills_colored != fills_default, \
            "rcapsym mcolor(red) must change scatter fill_color from default"

    def test_rcapsym_msize_applied_to_markers(self, dr_module, auto_df):
        """rcapsym msize must change scatter marker size from default."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rcapsym", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"msize": "large"}}],
            "graph_options": {"name": "g1"},
        }])
        from bokeh.models.glyphs import Scatter
        renderers = self._exec_make_document(dr_module, auto_df, spec, "_trcsz")
        scatter_sizes = [r.glyph.size for r in renderers
                         if hasattr(r, 'glyph') and isinstance(r.glyph, Scatter)]
        assert scatter_sizes, "rcapsym must produce scatter renderers"
        assert any(s > 7 for s in scatter_sizes), \
            f"rcapsym msize(large) must produce size > 7, got {scatter_sizes}"


class TestServerNamedColors(helpers_of(_src.TestServerNamedColors)):
    def test_mcolor_named_colour_translates(self, dr_module, auto_df):
        """mcolor(magenta) must produce fill_color=#ff00ff on scatter renderer.

        This was navy, s2color's own first colour: the marker is navy with
        mcolor() ignored, and the test passed with it taken away (measured
        24sep2026).  Magenta is in no s2color slot.
        """
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"mcolor": "magenta"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        colors = [getattr(getattr(r, 'glyph', None), 'fill_color', None)
                  for r in renderers if r is not None]
        assert "#ff00ff" in colors, \
            "server-mode scatter mcolor(magenta) must produce fill_color=#ff00ff"

    def test_lcolor_named_red_translates(self, dr_module, auto_df):
        """lcolor(red) must produce line_color=#ff0000 on line renderer."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "line", "yvar": "mpg", "xvar": "weight",
                       "options": {"lcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        colors = [getattr(getattr(r, 'glyph', None), 'line_color', None)
                  for r in renderers if r is not None]
        assert "#ff0000" in colors, \
            "server-mode line lcolor(red) must produce line_color=#ff0000"

    def test_bgcolor_named_color_in_server_app(self, dr_module, auto_df):
        """bgcolor(navy) in server app must set border_fill_color=#1a476f on figure.

        This asserted `"#1a476f" in source or "bgcolor" in source', true of
        every generated app: its own code handles bgcolor.  The served
        figure's border is read now, beside the same app with no bgcolor(),
        whose border is the scheme's #eaf2f3 (measured 24sep2026) -- so
        navy, a series colour and never a border one, comes only from the
        option.
        """
        from bokeh.document import Document
        from bokeh.models import Plot
        borders = {}
        for bg in ("", "navy"):
            # Flipped (WP-30 P1.20a): bgcolor() on the border alone was
            # wrong because twoway paints bgcolor() under the graph region (region_truth.json D26-D29); the graph region
            # is none in both runs, so the canvas is what shows.
            go = {"name": "g1", "graphregion": "color(none)"}
            if bg:
                go["bgcolor"] = bg
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": go,
            }])
            spec_path, data_path = _write_temp_files(auto_df, spec)
            out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py",
                                                delete=False)
            out_f.close()
            try:
                dr_module.ServerAppBuilder(spec_path, data_path).build(
                    out_f.name)
                app_mod = load_app(out_f.name, "_ta2_bg_" + (bg or "none"), draw=False)
                doc = Document()
                app_mod.make_document(doc)
                borders[bg] = [p.border_fill_color for p in doc.models
                               if isinstance(p, Plot)]
            finally:
                for p in (spec_path, data_path, out_f.name):
                    try:
                        os.unlink(p)
                    except OSError:
                        pass
        assert borders["navy"] == ["#1a476f"], borders
        assert borders[""] and "#1a476f" not in borders[""], borders


class TestServerMfcolorNamed(helpers_of(_src.TestServerMfcolorNamed)):
    def test_mfcolor_named_colour_applied(self, dr_module, auto_df):
        """mfcolor(magenta) must produce fill_color=#ff00ff on scatter renderer.

        This was navy, the marker's default: it passed with mfcolor() taken
        away (measured 24sep2026).  Magenta is in no s2color slot.
        """
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"mfcolor": "magenta"}}],
            "graph_options": {"name": "g1"},
        }])
        renderers = self._exec_make_document(dr_module, auto_df, spec)
        colors = [getattr(getattr(r, 'glyph', None), 'fill_color', None)
                  for r in renderers if r is not None]
        assert "#ff00ff" in colors, \
            "server-mode scatter mfcolor(magenta) must produce fill_color=#ff00ff"

    def test_mlabposition_in_server_scatter_source(self, dr_module, auto_df):
        """mlabposition option must be referenced in generated server scatter mlabel code."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign", "mlabposition": "3"}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "mlabposition" in source, \
            "server-mode scatter with mlabposition must reference that option"


class TestServerMlabel(helpers_of(_src.TestServerMlabel)):
    def test_mlabel_in_server_app_source(self, dr_module, auto_df):
        """scatter with mlabel() option must reference LabelSet in generated source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "LabelSet" in source, \
            "server-mode scatter with mlabel() must emit LabelSet in generated app"

    def test_mlabel_produces_label_renderer_in_server(self, dr_module, auto_df):
        """scatter with mlabel() must produce a LabelSet annotation in the document."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        # auto_df needs a 'foreign' column (it already does as a fixture)
        doc = self._exec_make_document_doc(dr_module, auto_df, spec)
        # Collect all objects including annotation panels (center/above/below)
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
                        if c is not None:
                            _collect(c)
                elif child is not None:
                    _collect(child)
        for root in doc.roots:
            _collect(root)
        has_labelset = any(isinstance(o, _MLS) for o in _mls_all(all_objs))
        assert has_labelset, \
            "server-mode scatter with mlabel() must produce a LabelSet annotation"


class TestServerMlabelNonScatter(helpers_of(_src.TestServerMlabelNonScatter)):
    def test_mlabel_in_line_draws_no_labelset(self, dr_module, auto_df):
        """line with mlabel(): twoway draws no marker label, and neither does dash."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "line", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmline")
        assert not any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode line with mlabel() must draw no LabelSet (twoway draws none)"

    def test_mlabel_in_connected_produces_labelset(self, dr_module, auto_df):
        """connected with mlabel() must produce a LabelSet annotation in the document."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmconn")
        assert any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode connected with mlabel() must produce a LabelSet annotation"

    def test_mlabel_in_dot_produces_labelset(self, dr_module, auto_df):
        """dot with mlabel() must produce a LabelSet annotation in the document."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dot", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmdot")
        assert any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode dot with mlabel() must produce a LabelSet annotation"

    def test_mlabel_in_tsline_draws_no_labelset(self, dr_module, auto_df):
        """tsline with mlabel(): twoway draws no marker label, and neither does dash."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "tsline", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmtsline")
        assert not any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode tsline with mlabel() must draw no LabelSet (twoway draws none)"

    def test_mlabel_in_dropline_produces_labelset(self, dr_module, auto_df):
        """dropline with mlabel() must produce a LabelSet annotation in the document."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dropline", "yvar": "mpg", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmdropline")
        assert any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode dropline with mlabel() must produce a LabelSet annotation"

    def test_mlabel_on_rspike_draws_no_labelset(self, dr_module, auto_df):
        """rspike with mlabel(): twoway draws no marker label, and neither does dash."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rspike", "yvar1": "mpg", "yvar2": "price", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmrspike_mlab")
        assert not any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode rspike with mlabel() must draw no LabelSet (twoway draws none)"

    def test_mlabel_on_rline_draws_no_labelset(self, dr_module, auto_df):
        """rline with mlabel(): twoway draws no marker label, and neither does dash."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rline", "yvar1": "mpg", "yvar2": "price", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmrline_mlab")
        assert not any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode rline with mlabel() must draw no LabelSet (twoway draws none)"

    def test_mlabel_on_rbar_draws_no_labelset(self, dr_module, auto_df):
        """rbar with mlabel(): twoway draws no marker label, and neither does dash."""
        from bokeh.models import LabelSet
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rbar", "yvar1": "mpg", "yvar2": "price", "xvar": "weight",
                       "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        all_objs = self._exec_and_collect(dr_module, auto_df, spec, "_tmrbar_mlab")
        assert not any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode rbar with mlabel() must draw no LabelSet (twoway draws none)"


class TestServerPerGraphFilter(helpers_of(_src.TestServerPerGraphFilter)):
    _BLOCKED_BUT_VALID = _src.TestServerPerGraphFilter._BLOCKED_BUT_VALID

    def test_in_expr_filters_rows(self, dr_module, auto_df):
        """in_expr '1/5' must produce a CDS with exactly 5 rows."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1", "in_expr": "1/5"},
        }])
        doc = self._exec_make_document(dr_module, auto_df, spec)
        lengths = self._collect_cds_lengths(doc)
        assert any(n == 5 for n in lengths), \
            f"in_expr '1/5' must produce a CDS with 5 rows, got lengths: {lengths}"

    def test_in_expr_two_graphs_independent(self, dr_module, auto_df):
        """Two graphs with different in_expr must produce independent CDS sizes."""
        spec = _make_spec_json(graphs=[
            {
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight"}],
                "graph_options": {"name": "g1", "in_expr": "1/3"},
            },
            {
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight"}],
                "graph_options": {"name": "g2", "in_expr": "1/7"},
            },
        ])
        doc = self._exec_make_document(dr_module, auto_df, spec)
        lengths = self._collect_cds_lengths(doc)
        assert 3 in lengths, f"graph g1 in_expr '1/3' → 3 rows expected, got: {lengths}"
        assert 7 in lengths, f"graph g2 in_expr '1/7' → 7 rows expected, got: {lengths}"

    def test_if_expr_filters_by_condition(self, dr_module, auto_df):
        """if_expr must filter rows matching condition."""
        # auto_df has foreign column; filter for foreign==1 should give fewer rows
        n_foreign = int((auto_df["foreign"] == 1).sum())
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1", "if_expr": "foreign == 1"},
        }])
        doc = self._exec_make_document(dr_module, auto_df, spec)
        lengths = self._collect_cds_lengths(doc)
        assert any(n == n_foreign for n in lengths), \
            f"if_expr 'foreign == 1' must produce {n_foreign} rows, got: {lengths}"

    @pytest.mark.parametrize("label,expr",
                             _BLOCKED_BUT_VALID,
                             ids=[x[0] for x in _BLOCKED_BUT_VALID])
    def test_a_blocked_if_expr_leaves_the_data_unfiltered(
            self, dr_module, auto_df, label, expr):
        n_total = len(auto_df)
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1", "if_expr": expr},
        }])
        doc = self._exec_make_document(dr_module, auto_df, spec)
        lengths = self._collect_cds_lengths(doc)
        assert lengths, "no ColumnDataSource was built at all"
        # Equality, not "not partially filtered": the original assertion was
        # `not any(0 < n < n_total)`, which n == 0 also satisfies, so a
        # regression that silently emptied every graph passed it too.
        assert all(n == n_total for n in lengths), (
            f"{label}: a blocked if_expr must leave the data unfiltered; "
            f"got {lengths} of {n_total}"
        )

    def test_lfit_fits_only_the_rows_in_expr_keeps(self, dr_module, auto_df):
        """The regression must be computed on the restricted sample.

        This built both documents, collected both sets of CDS lengths, and
        then asserted only ``len(lengths_filt) > 0`` -- its own comment
        admitted it merely checked that the app "compiles and executes
        without error".  lfit always emits 100 output points whatever the
        input, so lengths could never distinguish the two.  The fitted LINE
        can: Stata's ``in`` restricts the estimation sample, so the two fits
        must differ.
        """
        spec_full = _make_spec_json(graphs=[{
            "plots": [{"type": "lfit", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1"},
        }])
        spec_filt = _make_spec_json(graphs=[{
            "plots": [{"type": "lfit", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1", "in_expr": "1/5"},
        }])
        full = self._lfit_endpoints(
            self._exec_make_document(dr_module, auto_df, spec_full))
        filt = self._lfit_endpoints(
            self._exec_make_document(dr_module, auto_df, spec_filt))
        assert full is not None and filt is not None, (full, filt)
        assert full != pytest.approx(filt), (
            f"the fit over all rows and the fit over rows 1-5 are identical "
            f"({full}); in() did not restrict the estimation sample"
        )

    def test_histogram_respects_in_expr(self, dr_module, auto_df):
        """histogram with in_expr must bin only filtered rows."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "yvar": "mpg"}],
            "graph_options": {"name": "g1", "in_expr": "1/5"},
        }])
        doc = self._exec_make_document(dr_module, auto_df, spec)
        lengths = self._collect_cds_lengths(doc)
        # The histogram CDS (top/left/right arrays) has length == nbins (default 20)
        # but the sum of the bar heights (counts) should be <= 5 (filtered rows)
        from bokeh.models import ColumnDataSource
        all_cdses = []
        def _collect_cdses(obj, seen=set()):
            if id(obj) in seen: return
            seen.add(id(obj))
            src = getattr(obj, 'data_source', None)
            if isinstance(src, ColumnDataSource) and 'top' in src.data:
                all_cdses.append(src)
            for r in getattr(obj, 'renderers', []): _collect_cdses(r, seen)
            for panel in ('above','below','center','left','right'):
                for item in getattr(obj, panel, []): _collect_cdses(item, seen)
            for ch in getattr(obj, 'children', []):
                if isinstance(ch, (list,tuple)):
                    for c in ch:
                        if c is not None: _collect_cdses(c, seen)
                elif ch is not None: _collect_cdses(ch, seen)
        for root in doc.roots: _collect_cdses(root)
        assert all_cdses, "histogram must produce a CDS with 'top' key"
        total_count = sum(all_cdses[0].data['top'])
        assert total_count <= 5, \
            f"histogram with in_expr '1/5' must count only 5 rows, got {total_count}"


class TestServerFitCIBand(helpers_of(_src.TestServerFitCIBand)):
    def test_lfitci_band_has_nonzero_width(self, dr_module, auto_df):
        """lfitci CI band varea must use y_lower/y_upper keys (not y/y)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lfitci", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1"},
        }])
        vareas = self._exec_collect_vareas(dr_module, auto_df, spec, "_tlfci")
        assert vareas, "lfitci must produce at least one VArea renderer"
        r = vareas[0]
        y1_key = r.glyph.y1
        y2_key = r.glyph.y2
        src_data = r.data_source.data
        assert y1_key in src_data and y2_key in src_data, \
            f"lfitci varea must reference distinct y1/y2 keys, got {y1_key}/{y2_key}"
        import numpy as np
        if len(src_data[y1_key]) > 0:
            band_width = np.max(np.abs(
                np.array(src_data[y2_key]) - np.array(src_data[y1_key])
            ))
            assert band_width > 0, "lfitci CI band must have non-zero width"

    def test_qfitci_band_has_nonzero_width(self, dr_module, auto_df):
        """qfitci CI band varea must use y_lower/y_upper keys (not y/y)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "qfitci", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1"},
        }])
        vareas = self._exec_collect_vareas(dr_module, auto_df, spec, "_tqfci")
        assert vareas, "qfitci must produce at least one VArea renderer"
        r = vareas[0]
        y1_key = r.glyph.y1
        y2_key = r.glyph.y2
        src_data = r.data_source.data
        assert y1_key in src_data and y2_key in src_data, \
            f"qfitci varea must reference distinct y1/y2 keys, got {y1_key}/{y2_key}"
        import numpy as np
        if len(src_data[y1_key]) > 0:
            band_width = np.max(np.abs(
                np.array(src_data[y2_key]) - np.array(src_data[y1_key])
            ))
            assert band_width > 0, "qfitci CI band must have non-zero width"


class TestServerFitCIFilterRecompute(helpers_of(_src.TestServerFitCIFilterRecompute)):
    def test_lfitci_registered_in_agg_sources(self, dr_module, auto_df):
        """lfitci plot must register its source in agg_sources with type 'lfitci'."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lfitci", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_tlfci_reg")
        assert "'lfitci'" in src, \
            "lfitci plot must register agg_sources entry with type='lfitci'"

    def test_qfitci_registered_in_agg_sources(self, dr_module, auto_df):
        """qfitci plot must register its source in agg_sources with type 'qfitci'."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "qfitci", "yvar": "mpg", "xvar": "weight"}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_tqfci_reg")
        assert "'qfitci'" in src, \
            "qfitci plot must register agg_sources entry with type='qfitci'"

    def test_lfitci_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served lfitci layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_lfitci" and "atype == 'lfitci'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "lfitci")

    def test_qfitci_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served qfitci layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_qfitci" and "atype == 'qfitci'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "qfitci")

    def test_mspline_registered_in_agg_sources(self, dr_module, auto_df):
        """A-90: mspline must register its source in agg_sources for filter updates."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "mspline", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_tmsp_reg")
        assert "agg_sources" in src and "'mspline'" in src, \
            "mspline must register agg_sources entry with type='mspline'"

    def test_mspline_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served mspline layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_mspline" and "atype == 'mspline'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "mspline")

    def test_mband_registered_in_agg_sources(self, dr_module, auto_df):
        """A-91: mband must register its source in agg_sources for filter updates."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "mband", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_tmb_reg")
        assert "agg_sources" in src and "'mband'" in src, \
            "mband must register agg_sources entry with type='mband'"

    def test_mband_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served mband layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_mband" and "atype == 'mband'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "mband")

    def test_rscatter_registered_in_agg_sources(self, dr_module, auto_df):
        """A-92: rscatter must register its source in agg_sources for filter updates."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rscatter", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_trs_reg")
        assert "agg_sources" in src and "'rscatter'" in src, \
            "rscatter must register agg_sources entry with type='rscatter'"

    def test_rscatter_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served rscatter layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_rscatter" and "atype == 'rscatter'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "rscatter")

    def test_a_filter_move_leaves_a_pci_segment_where_it_was(
            self, dr_module, auto_df, tmp_path):
        """A-93: the served filter callback must handle a pci layer.

        This asserted that the generated app contained
        ``graph_sources[gname] = `` -- text the generator writes for every
        spec, pci or not, so it could not fail.  And the rule it stood for
        has changed: pci draws the coordinates it is given, which no filter
        and no qualifier reaches (twoway draws them wherever the data are).
        So after a dropdown move the scatter beside it draws the rows the
        move keeps and the pci segment is exactly where it was.
        """
        from bokeh.models import GlyphRenderer, Plot, Select
        spec = _make_spec_json(graphs=[{
            "plots": [
                {"type": "scatter", "yvar": "mpg", "xvar": "weight",
                 "options": {}, "if_expr": "", "in_expr": ""},
                {"type": "pci", "values": [[20.0, 3000.0, 30.0, 4000.0]],
                 "options": {}, "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }], build_options={
            "layout": "auto", "link": "", "filter": "foreign, type(dropdown)",
            "theme": "", "title": "", "subtitle": "", "registry": "g1",
            "level": "95", "formats": {}})
        doc, _ = _ql_served(dr_module, tmp_path, spec, auto_df)

        def _layers():
            out = {}
            for root in doc.roots:
                for fig in root.select({"type": Plot}):
                    for r in drawn_renderers(fig):
                        if isinstance(r, GlyphRenderer):
                            out.setdefault(type(r.glyph).__name__, []).append(
                                {k: [float(x) for x in v]
                                 for k, v in r.data_source.data.items()
                                 if k != "index"})
            return out

        segment = {"x0": [3000.0], "y0": [20.0], "x1": [4000.0], "y1": [30.0]}
        before = _layers()
        assert before["Segment"] == [segment], before.get("Segment")
        sel = [m for root in doc.roots for m in root.select({"type": Select})]
        assert len(sel) == 1, sel
        w = sel[0]
        pick = [v for v, lab in w.options if lab == "1"]
        assert pick, w.options
        w.value = pick[0]
        for key in ("value", "value_throttled"):
            for cb in list(w._callbacks.get(key, [])):
                cb("value", None, pick[0])
        after = _layers()
        n_foreign = int((auto_df["foreign"] == 1).sum())
        assert 0 < n_foreign < len(auto_df)
        assert [len(s["weight"]) for s in after["Scatter"]] == [n_foreign], (
            "the move changed nothing, so the check below proves nothing")
        assert after["Segment"] == [segment], (
            f"a filter move moved the pci segment: {after['Segment']}")

    def test_pcscatter_registered_in_agg_sources(self, dr_module, auto_df):
        """A-94: pcscatter must register its source in agg_sources for filter updates."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcscatter", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "length", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        src = self._get_source(dr_module, auto_df, spec, "_tpcs_reg")
        assert "agg_sources" in src and "'pcscatter'" in src, \
            "pcscatter must register agg_sources entry with type='pcscatter'"

    def test_pcscatter_filter_callback_recomputes(self, dr_module, auto_df):
        """After a filter move the served pcscatter layer equals a saved one built
        from the filtered rows.

        This asserted that the generated source contained the text
        "_compute_pcscatter" and "atype == 'pcscatter'".  Both were true while the layer
        was NOT recomputed: no registration site ever wrote that type, so
        the branch was unreachable, and the text-level check passed over a
        served layer that went stale (or, once the mapper-built source was
        refreshed by row index, over ten points of the old curve).  The
        served app now redraws a computed layer through the same mapper on
        the filtered frame; the check is against the saved renderer on
        those rows.
        """
        _assert_served_layer_refits(dr_module, auto_df, "pcscatter")

    def test_mspline_compute_fn_changes_with_filter(self, dr_module, auto_df):
        """A-90: the served mspline curve changes when a filter drops rows."""
        before, after = self._served_curve_before_and_after_filter(
            dr_module, auto_df, "mspline", "y_sp")
        assert len(before) > 0 and len(after) > 0
        assert (len(before) != len(after)
                or not np.allclose(before, after, atol=1.0)), \
            "the served mspline did not change when the filter dropped rows"

    def test_mband_compute_fn_changes_with_filter(self, dr_module, auto_df):
        """A-91: the served mband curve changes when a filter drops rows."""
        before, after = self._served_curve_before_and_after_filter(
            dr_module, auto_df, "mband", "y_mb")
        assert len(before) > 0 and len(after) > 0
        assert (len(before) != len(after)
                or not np.allclose(before, after, atol=1.0)), \
            "the served mband did not change when the filter dropped rows"


class TestServerAreaOptions(helpers_of(_src.TestServerAreaOptions)):
    def test_area_fcolor_applied(self, dr_module, auto_df):
        """area with fcolor(red) is filled red at the area's intensity,
        #ff3333 (WP-30 P1.2b; twoway's SVG, plan section 16 Evidence E3)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "area", "yvar": "mpg", "xvar": "weight",
                       "options": {"fcolor": "#ff0000"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_tar_fc")
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert "#ff3333" in fill_colors, \
            f"area fcolor '#ff0000' must fill #ff3333; got {fill_colors}"

    def test_area_fintensity_blends_the_colour(self, dr_module, auto_df):
        """area with fintensity(50) is navy at 50, #8da3b7, opaque: an
        intensity is a colour, never an alpha (WP-30 P1.2b; twoway's SVG, plan section 16 Evidence E3)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "area", "yvar": "mpg", "xvar": "weight",
                       "options": {"fintensity": "50"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_tar_fi")
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert "#8da3b7" in fill_colors, fill_colors
        alphas = [getattr(r.glyph, 'fill_alpha', None) for r in renderers]
        assert all(a == 1.0 for a in alphas if a is not None), alphas


class TestServerHistogramOptions(helpers_of(_src.TestServerHistogramOptions)):
    def test_histogram_fcolor_applied(self, dr_module, auto_df):
        """histogram with fcolor(#ff0000) must appear in fill_color."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "yvar": "mpg",
                       "options": {"fcolor": "#ff0000"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_th_fc")
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert "#ff0000" in fill_colors, \
            f"histogram fcolor must appear in fill_color; got {fill_colors}"

    def test_histogram_lwidth_applied(self, dr_module, auto_df):
        """histogram with lwidth(thick) must set line_width > 1.5."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "yvar": "mpg",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_th_lw")
        lwidths = [getattr(r.glyph, 'line_width', None) for r in renderers]
        assert any(w is not None and w > 1.5 for w in lwidths), \
            f"histogram lwidth(thick) must set line_width>1.5; got {lwidths}"


class TestServerRareaOptions(helpers_of(_src.TestServerRareaOptions)):
    def test_rarea_fcolor_applied_functional(self, dr_module):
        """rarea with fcolor(#ff0000) is filled at rarea's intensity,
        #ff3333 (WP-30 P1.2b; twoway's SVG, plan section 16 Evidence E3)."""
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rarea", "yvar1": "lo", "yvar2": "hi", "xvar": "x",
                       "options": {"fcolor": "#ff0000"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, rdf, spec, "_tra_fc2")
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert "#ff3333" in fill_colors, \
            f"rarea fcolor must appear in fill_color; got {fill_colors}"


class TestServerRbarOptions(helpers_of(_src.TestServerRbarOptions)):
    def test_rbar_bfcolor_applied(self, dr_module):
        """rbar with bfcolor(#ff0000) is filled at rbar's intensity,
        #ff3333 (WP-30 P1.2b; twoway's SVG, plan section 16 Evidence E3)."""
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rbar", "yvar1": "lo", "yvar2": "hi", "xvar": "x",
                       "options": {"bfcolor": "#ff0000"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, rdf, spec, "_trb_bfc")
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert "#ff3333" in fill_colors, \
            f"rbar bfcolor must appear in fill_color; got {fill_colors}"

    def test_rbar_lwidth_applied(self, dr_module):
        """rbar with lwidth(thick) must set line_width > 1.5."""
        rdf = _range_data()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rbar", "yvar1": "lo", "yvar2": "hi", "xvar": "x",
                       "options": {"lwidth": "thick"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, rdf, spec, "_trb_lw")
        lwidths = [getattr(r.glyph, 'line_width', None) for r in renderers]
        assert any(w is not None and w > 1.5 for w in lwidths), \
            f"rbar lwidth(thick) must set line_width>1.5; got {lwidths}"


class TestServerDotOptions(helpers_of(_src.TestServerDotOptions)):
    def test_dot_mcolor_applied(self, dr_module, auto_df):
        """dot with mcolor(red) must set fill_color on scatter renderer."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dot", "yvar": "mpg", "xvar": "weight",
                       "options": {"mcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_td_mc")
        try:
            from dash_render import OptionTranslator
            expected = OptionTranslator.translate_mcolor("red")
        except Exception:
            expected = "#ff0000"
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert expected in fill_colors, \
            f"dot mcolor(red) must appear in fill_color; got {fill_colors}"

    def test_dot_msize_applied(self, dr_module, auto_df):
        """dot with msize(large) must set size > 8 on scatter renderer."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dot", "yvar": "mpg", "xvar": "weight",
                       "options": {"msize": "large"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_td_ms")
        sizes = [getattr(r.glyph, 'size', None) for r in renderers]
        assert any(s is not None and s > 8 for s in sizes), \
            f"dot msize(large) must set size>8; got {sizes}"


class TestServerConnectedOptions(helpers_of(_src.TestServerConnectedOptions)):
    def test_connected_mcolor_applied(self, dr_module, auto_df):
        """connected with mcolor(red) must set fill_color on scatter renderer."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight",
                       "options": {"mcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_tconn_mc")
        try:
            from dash_render import OptionTranslator
            expected = OptionTranslator.translate_mcolor("red")
        except Exception:
            expected = "#ff0000"
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert expected in fill_colors, \
            f"connected mcolor(red) must appear in fill_color; got {fill_colors}"

    def test_connected_msize_applied(self, dr_module, auto_df):
        """connected with msize(large) must set size > 8 on scatter component."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight",
                       "options": {"msize": "large"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_tconn_ms")
        sizes = [getattr(r.glyph, 'size', None) for r in renderers]
        assert any(s is not None and s > 8 for s in sizes), \
            f"connected msize(large) must set size>8; got {sizes}"


class TestServerScatteriOptions(helpers_of(_src.TestServerScatteriOptions)):
    def test_scatteri_mcolor_applied(self, dr_module, auto_df):
        """scatteri with mcolor(red) must set fill_color on scatter renderer."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatteri", "values": [[1, 2], [3, 4], [5, 6]],
                       "options": {"mcolor": "red"}}],
            "graph_options": {"name": "g1"},
        }])
        _, renderers = _exec_doc(dr_module, auto_df, spec, "_tsi_mc")
        try:
            from dash_render import OptionTranslator
            expected = OptionTranslator.translate_mcolor("red")
        except Exception:
            expected = "#ff0000"
        fill_colors = [getattr(r.glyph, 'fill_color', None) for r in renderers]
        assert expected in fill_colors, \
            f"scatteri mcolor(red) must appear in fill_color; got {fill_colors}"


class TestServerByFaceting(helpers_of(_src.TestServerByFaceting)):
    def test_by_scatter_compiles(self, dr_module, auto_df):
        """by(foreign) scatter → generated source compiles."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        try:
            code = compile(source, "<generated_by>", "exec")
        except SyntaxError as exc:
            pytest.fail("a by() app is not valid Python: %s" % exc)
        assert "make_document" in {c.co_name for c in code.co_consts
                                   if isinstance(c, types.CodeType)}

    def test_by_creates_facet_figures(self, dr_module, auto_df):
        """by(foreign) -> make_document draws one figure per group, each with
        that group's rows alone.

        This asserted `"g1__by__0" in source or "__by__" in source or
        "facet" in source.lower()', which the generated app's own code
        satisfies whatever the spec asks for.
        """
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        facets = self._facets(dr_module, auto_df, spec, "_by_figs")
        counts = auto_df["foreign"].value_counts()
        assert len(facets) == len(counts) == 2, facets
        assert sorted(facets.values()) == sorted([n] for n in counts.tolist()), (
            f"each panel must draw its own group's rows: {facets}")

    def test_by_doc_has_roots(self, dr_module, auto_df):
        """by(foreign) -> make_document's one root holds both panels, each
        drawing its own group's (weight, mpg) points.

        This asserted ``len(doc.roots) > 0``: the layout column is a root
        whether or not any panel was built -- with the graph drawn from no
        rows it is still the one root (WP-24, measured 24sep2026).  The
        panels are read from the root itself, not from the document's
        model set, so a panel that is built but never placed fails too."""
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_by_test", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            assert len(doc.roots) == 1, doc.roots
            panels = {}
            for fig, r in _glyph_layers(doc.roots[:1]):
                panels.setdefault(_panel_name(fig), []).append(sorted(zip(
                    _drawn_values(r, "weight"), _drawn_values(r, "mpg"))))
            want = {"%d" % g: [sorted(zip(sub["weight"], sub["mpg"]))]
                    for g, sub in auto_df.groupby("foreign")}
            assert len(want) == 2
            assert panels == want, (
                f"the root's panels drew {sorted(panels)}; by(foreign) "
                f"draws one panel per group, {sorted(want)}")
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_by_facet_labels_in_source(self, dr_module, auto_df):
        """by(foreign) -> each panel is titled by its group, and holds that
        group's rows.

        This asserted `"by" in source.lower() or ...' of the generated
        source, which holds for any app at all.  foreign has no value
        label here, so each panel is titled by its value, as twoway's by()
        titles it.
        """
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        facets = self._facets(dr_module, auto_df, spec, "_by_labels")
        counts = auto_df["foreign"].value_counts()
        assert facets == {"%d" % g: [int(n)] for g, n in counts.items()}, (
            f"panels and their rows: {facets}")

    def test_by_with_histogram_compiles(self, dr_module, auto_df):
        """by(foreign) with histogram → generated source compiles."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "histogram", "var": "mpg", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        try:
            code = compile(source, "<generated_by_hist>", "exec")
        except SyntaxError as exc:
            pytest.fail("a by() histogram app is not valid Python: %s" % exc)
        assert "make_document" in {c.co_name for c in code.co_consts
                                   if isinstance(c, types.CodeType)}

    @pytest.mark.parametrize("flag,total", [("1", True), ("0", False)])
    def test_the_by_total_key_adds_a_total_panel_in_both_modes(
            self, dr_module, auto_df, tmp_path, flag, total):
        """graph_options["by_total"] == "1" adds the Total panel, in both
        modes.  dash.ado writes the total as by()'s own sub-option; this
        key is what a spec written by hand may carry, and both renderers
        honour it.  This used to assert only that the word "Total" appeared
        in the generated app -- which it does for every by() graph, since
        the facet code that names the panel is written out either way."""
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
        doc, _ = _ql_served(dr_module, tmp_path, spec, auto_df)
        for mode, panels in (("saved", _panels([r._last_layout_root])),
                             ("served", _panels(doc.roots))):
            assert ("Total" in panels) is total, (mode, panels)
            assert len(panels) == (3 if total else 2), (mode, panels)
            if total:
                assert panels["Total"] == [len(auto_df)], (mode, panels)

    def test_by_total_suboption_in_raw_string(self, dr_module, auto_df):
        """by('foreign, total') in raw string → Total facet in generated source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign, total"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "Total" in source, "by suboption 'total' in raw string should produce 'Total' facet"

    def test_facet_group_vals_in_source(self, dr_module, auto_df):
        """by(foreign) → generated source contains _facet_group_vals dict."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "_facet_group_vals" in source, \
            "_facet_group_vals dict should be in generated source for filter callback"

    def test_filter_callback_uses_facet_group_vals(self, dr_module, auto_df):
        """Filter callback references _fgvals to re-split faceted data."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # The callback should reference _fgvals (the facet group values parameter)
        assert "_fgvals" in source, \
            "_make_filter_cb should accept _fgvals for per-facet re-filtering"


class TestServerPlotregionGraphregion(helpers_of(_src.TestServerPlotregionGraphregion)):
    def test_plotregion_color_in_generated_source(self, dr_module, auto_df):
        """plotregion(color(#aabbcc)) → background_fill_color in generated source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "plotregion": "color(#aabbcc)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "background_fill_color" in source, \
            "plotregion(color()) must set background_fill_color in generated code"

    def test_graphregion_color_in_generated_source(self, dr_module, auto_df):
        """graphregion(color(#112233)) → border_fill_color in generated source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "graphregion": "color(#112233)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "border_fill_color" in source, \
            "graphregion(color()) must set border_fill_color in generated code"


class TestServerNewPlotTypes(helpers_of(_src.TestServerNewPlotTypes)):
    def test_mband_generates_valid_app(self, dr_module, auto_df):
        """mband plot type must produce a compilable server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "mband", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "mband" in source, "mband must appear in generated server app code"

    def test_pci_generates_valid_app(self, dr_module, auto_df):
        """pci plot type must produce a compilable server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pci", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "pci" in source, "pci must appear in generated server app code"

    def test_pcscatter_generates_valid_app(self, dr_module, auto_df):
        """pcscatter plot type must produce a compilable server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "pcscatter", "y1var": "mpg", "x1var": "weight",
                       "y2var": "price", "x2var": "foreign", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "pcscatter" in source, "pcscatter must appear in generated server app code"

    def test_rscatter_generates_valid_app(self, dr_module, auto_df):
        """rscatter plot type must produce a compilable server app."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rscatter", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "rscatter" in source, "rscatter must appear in generated server app code"

    def test_mband_make_document_runs(self, dr_module, auto_df):
        """mband make_document() draws twoway's median-band line.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with the mband drawn from no rows (WP-24, measured
        24sep2026).  The served line is held to twoway's own rule, as
        stat_truth.json records it (reproduced there for every probe):
        B = round(min(10*log10(N), sqrt(N))) equal-width bands on x, and
        the median of x and of y in each non-empty band, in x order --
        5 bands for these 30 rows."""
        import math
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "mband", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_tmmband")
        x = auto_df["weight"].to_numpy()
        y = auto_df["mpg"].to_numpy()
        bands = int(round(min(10 * math.log10(len(x)), math.sqrt(len(x)))))
        lo, width = x.min(), (x.max() - x.min()) / bands
        band = np.minimum(np.floor((x - lo) / width) + 1, bands)
        want = [(float(np.median(x[band == b])), float(np.median(y[band == b])))
                for b in range(1, bands + 1) if (band == b).any()]
        assert bands == len(want) == 5, (bands, want)
        assert _panel_curves(doc.roots, "x_mb", "y_mb") == {"": want}, (
            "the served mband is not twoway's median-band line")


class TestServerPlotregionLwidth(helpers_of(_src.TestServerPlotregionLwidth)):
    def test_plotregion_lwidth_in_generated_source(self, dr_module, auto_df):
        """plotregion(lwidth(2)) → outline_line_width in generated source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "plotregion": "lwidth(2)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "outline_line_width" in source, \
            "plotregion(lwidth()) must set outline_line_width in generated code"


class TestServerRconnectedMlabel(helpers_of(_src.TestServerRconnectedMlabel)):
    def test_mlabel_on_rconnected_produces_labelset(self, dr_module, auto_df):
        """rconnected with mlabel() must produce a LabelSet annotation."""
        from bokeh.models import LabelSet
        import tempfile, importlib.util
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "rconnected", "yvar1": "mpg", "yvar2": "price",
                       "xvar": "weight", "options": {"mlabel": "foreign"}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        builder = dr_module.ServerAppBuilder(spec_path, data_path)
        builder.build(out_f.name)
        app_mod = load_app(out_f.name, "_tmrconn_mlab", draw=False)
        doc = Document()
        app_mod.make_document(doc)
        all_objs = []
        def collect(obj):
            all_objs.append(obj)
            for r in getattr(obj, 'renderers', []): collect(r)
            for panel in ('above', 'below', 'center', 'left', 'right'):
                for item in getattr(obj, panel, []): all_objs.append(item)
            for child in getattr(obj, 'children', []):
                if isinstance(child, (list, tuple)):
                    for c in child:
                        if c is not None: collect(c)
                elif child is not None: collect(child)
        for root in doc.roots: collect(root)
        assert any(isinstance(o, _MLS) for o in _mls_all(all_objs)), \
            "server-mode rconnected with mlabel() must produce a LabelSet"


class TestServerLpolyFpfit(helpers_of(_src.TestServerLpolyFpfit)):
    def test_lpoly_generates_valid_app(self, dr_module, auto_df):
        """lpoly must produce compilable server app source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        compile(source, "<generated>", "exec")
        assert "_compute_lpoly" in source

    def test_lpolyci_generates_valid_app(self, dr_module, auto_df):
        """lpolyci must produce compilable server app source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpolyci", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        compile(source, "<generated>", "exec")
        assert "_compute_lpoly" in source

    def test_fpfit_generates_valid_app(self, dr_module, auto_df):
        """fpfit must produce compilable server app source.

        A structural guard, deliberately: ONE fractional-polynomial fit --
        GlyphMapper's, copied in -- and no second `_compute_fpfit' in the
        app.  A dead or identical second copy draws the same curve, so no
        drawing can show it; the drawing itself is test_mode_parity.py's
        [fpfit] case."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        compile(source, "<generated>", "exec")
        # _fp_fit is the fit map_fpfit runs.  This named _fit_fp2, a
        # test-only wrapper of it that WP-26 deleted (24sep2026); and
        # _fp_prepare, gone since the fp search is the page's (ARCH-4
        # option B), which prepares x itself.
        assert "def _fp_fit(" in source and "def _fp_prepare(" not in source
        assert "_compute_fpfit" not in source

    def test_fpfitci_generates_valid_app(self, dr_module, auto_df):
        """fpfitci must produce compilable server app source.

        A structural guard, deliberately, as the test above: one fit and
        one band (_fp_stdp), GlyphMapper's.  The drawing is
        test_mode_parity.py's [fpfitci] and [fpfitci at level(90)]."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfitci", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        compile(source, "<generated>", "exec")
        # _fp_fit, as above; this named the deleted _fit_fp2 too.
        assert "def _fp_fit(" in source and "def _fp_stdp(" in source
        assert "_compute_fpfit" not in source

    def test_lpoly_bwidth_in_generated_source(self, dr_module, auto_df):
        """bwidth() option must be encoded in generated lpoly server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                       "options": {"bwidth": "0.8"}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "0.8" in source, "bwidth value must appear in generated source"

    def test_lpoly_degree_in_generated_source(self, dr_module, auto_df):
        """degree() option must be encoded in generated lpoly server source (via _SPEC_B64)."""
        import re, base64 as _b64
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                       "options": {"degree": "2"}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        # Spec is stored base64-encoded in _SPEC_B64; decode and verify option is present
        m = re.search(r'_SPEC_B64\s*=\s*"([^"]+)"', source)
        assert m, "_SPEC_B64 must be present in generated source"
        decoded = _b64.b64decode(m.group(1)).decode("utf-8")
        assert '"degree": "2"' in decoded or "'degree': '2'" in decoded or '"degree":"2"' in decoded, \
            "degree=2 must be preserved in _SPEC_B64 encoded spec"

    def test_lpoly_make_document_runs(self, dr_module, auto_df):
        """lpoly make_document() draws the saved page's lpoly curve.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with the curve drawn from no rows (WP-24, measured
        24sep2026).  The served curve must be the saved one, point for
        point: lpoly's default grid is min(N, 50) = 30 equally spaced
        points from the least x to the greatest, and at Stata's default
        bandwidth on this frame (r(bwidth) 63.42135953323416, WP-29 P0.7)
        27 of them hold at least two observations in their window --
        Stata's r(ngrid) is 27; the other 3 are gaps, Stata's null rule.
        The saved lpoly is held to Stata's
        own in test_statistical_truth.py."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_tm_lpoly")
        served = _panel_curves(doc.roots, "x_lp", "y_lp")
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_lp", "y_lp")
        # WP-29 P0.7: 21 under dash's old 0.65 quartic rule; 27 is Stata's
        # r(ngrid) (test/fixtures/lpoly_rot_truth.json, server30).
        assert list(served) == [""] and len(served[""]) == 27, served
        grid = np.linspace(auto_df["weight"].min(), auto_df["weight"].max(), 30)
        assert all(np.isclose(grid, px).any() for px, _py in served[""]), (
            "a served lpoly point is off lpoly's default grid")
        np.testing.assert_allclose(served[""], saved[""], rtol=1e-12,
                                   err_msg="served lpoly is not the saved one")

    def test_fpfit_make_document_runs(self, dr_module, auto_df):
        """fpfit make_document() draws the saved page's fpfit curve.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with the curve drawn from no rows (WP-24, measured
        24sep2026).  twoway fpfit predicts at every distinct x, sorted
        (twoway__fpfit_serset; stat_truth.json), and the served curve must
        be the saved one there -- which test_statistical_truth.py holds to
        Stata's."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_tm_fpfit")
        served = _panel_curves(doc.roots, "x_fp", "y_fp")
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_fp", "y_fp")
        assert list(served) == [""], served
        assert [px for px, _py in served[""]] == \
            sorted(auto_df["weight"].unique().tolist()), (
            "the served fpfit is not predicted at every distinct x")
        np.testing.assert_allclose(served[""], saved[""], rtol=1e-12,
                                   err_msg="served fpfit is not the saved one")

    def test_lpoly_faceted_bwidth_respected(self, dr_module, auto_df):
        """A faceted lpoly honours bwidth(0.3): its panels differ from the default's.

        This asserted the generated source contained "opts.get('bwidth'".  The
        by() panels are drawn by the same mapper as the graph now, which
        reads the option under its own name, so the text is gone and the
        behaviour is what is checked: the curve with the option is not the
        curve without it, in every panel.
        """
        from bokeh.document import Document
        import warnings

        def _curves(options):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                           "options": options}],
                "graph_options": {"name": "g1", "by": "foreign"},
            }])
            spec_path, data_path = _write_temp_files(auto_df, spec)
            out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
            out_f.close()
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
                    mod = load_app(out_f.name, "_lpf_bwidth", draw=False)
                    doc = Document()
                    mod.make_document(doc)
                out = []
                for m in doc.select({"type": object}):
                    d = getattr(m, "data", None)
                    if isinstance(d, dict) and "y_lp" in d:
                        out.append([round(float(v), 6) for v in d["y_lp"]])
                return sorted(out)
            finally:
                for _p in (spec_path, data_path, out_f.name):
                    try: os.unlink(_p)
                    except OSError: pass

        # bwidth() is in x-units.  weight spans 1800-4800 over 14 and 16
        # rows per panel, so 800 is a wide window that draws a full curve
        # in both panels, unlike the default's.  bwidth(0.3), which this
        # test used to use, holds fewer than two observations in every
        # window, and lpoly draws nothing there (WP-18, Stata's null rule):
        # both panels empty is also the option reaching them.
        with_opt = _curves({"bwidth": "800"})
        plain = _curves({})
        narrow = _curves({"bwidth": "0.3"})
        assert len(with_opt) == len(plain) == len(narrow) == 2, (with_opt, plain)
        assert all(len(c) > 2 for c in with_opt + plain), (with_opt, plain)
        assert with_opt != plain, "bwidth(800) changed nothing in the served panels"
        assert narrow == [[], []], "bwidth(0.3) drew points no window supports"

    def test_lpoly_faceted_degree_respected(self, dr_module, auto_df):
        """A faceted lpoly honours degree(2): its panels differ from the default's.

        This asserted the generated source contained "opts.get('degree'".  The
        by() panels are drawn by the same mapper as the graph now, which
        reads the option under its own name, so the text is gone and the
        behaviour is what is checked: the curve with the option is not the
        curve without it, in every panel.
        """
        from bokeh.document import Document
        import warnings

        def _curves(options):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                           "options": options}],
                "graph_options": {"name": "g1", "by": "foreign"},
            }])
            spec_path, data_path = _write_temp_files(auto_df, spec)
            out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
            out_f.close()
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
                    mod = load_app(out_f.name, "_lpf_degree", draw=False)
                    doc = Document()
                    mod.make_document(doc)
                out = []
                for m in doc.select({"type": object}):
                    d = getattr(m, "data", None)
                    if isinstance(d, dict) and "y_lp" in d and len(d["y_lp"]):
                        out.append([round(float(v), 6) for v in d["y_lp"]])
                return out
            finally:
                for _p in (spec_path, data_path, out_f.name):
                    try: os.unlink(_p)
                    except OSError: pass

        with_opt = _curves({"degree": "2"})
        plain = _curves({})
        assert len(with_opt) == len(plain) == 2, (with_opt, plain)
        assert with_opt != plain, "degree(2) changed nothing in the served panels"

    def test_lpoly_faceted_make_document_runs(self, dr_module, auto_df):
        """lpoly with by() and a custom bwidth/degree: each panel draws what
        twoway draws with those options.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with the options ignored or no panel built (WP-24,
        measured 24sep2026).  bwidth() is in x units: 0.4 lb holds fewer
        than two observations in every window, so Stata's null rule draws
        nothing in either panel -- and a panel that fell back to the
        default bandwidth would draw a curve.  The positive control:
        bwidth(800) degree(1) draws in both panels, the saved page's
        curves point for point, so the reader does see a drawn curve."""
        def _served_and_saved(options, tag):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "lpoly", "yvar": "mpg", "xvar": "weight",
                           "options": options}],
                "graph_options": {"name": "g1", "by": "foreign"},
            }])
            doc, _ = _exec_doc(dr_module, auto_df, spec, tag)
            page, _ = _saved_page(dr_module, auto_df, spec)
            return (_panel_curves(doc.roots, "x_lp", "y_lp"),
                    _panel_curves(_page_document(page).roots, "x_lp", "y_lp"))

        served, saved = _served_and_saved({"bwidth": "0.4", "degree": "1"},
                                          "_tm_lpoly_fac")
        assert served == saved == {"0": [], "1": []}, (served, saved)
        wide, wide_saved = _served_and_saved({"bwidth": "800", "degree": "1"},
                                             "_tm_lpoly_fac_w")
        assert sorted(wide) == ["0", "1"] and all(wide.values()), wide
        for panel in ("0", "1"):
            np.testing.assert_allclose(wide[panel], wide_saved[panel],
                                       rtol=1e-12, err_msg=panel)

    def test_fpfit_faceted_make_document_runs(self, dr_module, auto_df):
        """fpfit with by(): each panel draws its own group's fit, at every
        distinct x of that group, as the saved page draws it.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with no panel built (WP-24, measured 24sep2026)."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "fpfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_tm_fpfit_fac")
        served = _panel_curves(doc.roots, "x_fp", "y_fp")
        page, _ = _saved_page(dr_module, auto_df, spec)
        saved = _panel_curves(_page_document(page).roots, "x_fp", "y_fp")
        groups = {"%d" % g: sorted(sub["weight"].unique().tolist())
                  for g, sub in auto_df.groupby("foreign")}
        assert sorted(served) == sorted(groups) == ["0", "1"], served
        for panel, xs in groups.items():
            assert [px for px, _py in served[panel]] == xs, panel
            np.testing.assert_allclose(served[panel], saved[panel],
                                       rtol=1e-12, err_msg=panel)


class TestServerXscaleYscaleReverse(helpers_of(_src.TestServerXscaleYscaleReverse)):
    def test_xscale_reverse_in_server_source(self, dr_module, auto_df):
        """P4-74: xscale(reverse) flips the served x range, and only it."""
        fig = self._figure(dr_module, auto_df, "_xsr_x", xscale="reverse")
        assert dr_module._dash_range_reversed(fig.x_range) is True
        assert not dr_module._dash_range_reversed(fig.y_range)

    def test_yscale_reverse_in_server_source(self, dr_module, auto_df):
        """P4-75: yscale(reverse) flips the served y range, and only it."""
        fig = self._figure(dr_module, auto_df, "_xsr_y", yscale="reverse")
        assert dr_module._dash_range_reversed(fig.y_range) is True
        assert not dr_module._dash_range_reversed(fig.x_range)

    def test_xscale_log_reverse_server_source(self, dr_module, auto_df):
        """P4-76: xscale(log reverse) gives a log x scale AND a flipped range."""
        from bokeh.models import LogScale
        fig = self._figure(dr_module, auto_df, "_xsr_lr", xscale="log reverse")
        assert isinstance(fig.x_scale, LogScale), type(fig.x_scale)
        assert dr_module._dash_range_reversed(fig.x_range) is True

    def test_xscale_log_only_uses_runtime_conditional_for_flip(self, dr_module, auto_df):
        """P4-74b: xscale(log) alone is a log scale and NOT a flip."""
        from bokeh.models import LogScale
        fig = self._figure(dr_module, auto_df, "_xsr_l", xscale="log")
        assert isinstance(fig.x_scale, LogScale), type(fig.x_scale)
        assert not dr_module._dash_range_reversed(fig.x_range)


class TestServerAxisAngle(helpers_of(_src.TestServerAxisAngle)):
    def test_xlabel_angle_in_server_source(self, dr_module, auto_df):
        """P4-77: xlabel with angle(45) produces major_label_orientation in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xlabel": "0 10 20, angle(45)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "major_label_orientation" in source

    def test_ylabel_angle_vertical_in_server_source(self, dr_module, auto_df):
        """P4-78: ylabel with angle(vertical) produces orientation assignment in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "ylabel": ", angle(vertical)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "major_label_orientation" in source

    def test_angle_make_document_runs(self, dr_module, auto_df):
        """P4-79: xlabel(0 20 40, angle(45)) -- the served x axis labels
        the three ticks asked for, turned 45 degrees.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with angle() ignored (WP-24, measured 24sep2026).
        twoway's angle(45) turns the labels 45 degrees counter-clockwise;
        Bokeh's major_label_orientation is that angle in radians, and the
        saved page draws pi/4 (test_graph_options.py's TestAxisLabelAngle).
        The y axis, asked nothing, takes s2color's vertical_tick anglestyle
        (pi/2, WP-30 P1.2a): the control."""
        import math
        import tempfile, importlib.util
        from bokeh.document import Document
        from bokeh.models import Plot
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "xlabel": "0 20 40, angle(45)"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm_axangle", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            figs = [m for m in doc.select({"type": Plot})]
            assert len(figs) == 1, figs
            (xaxis,), (yaxis,) = figs[0].xaxis, figs[0].yaxis
            assert xaxis.major_label_orientation == pytest.approx(math.pi / 4), (
                f"angle(45) served as {xaxis.major_label_orientation!r}")
            assert list(xaxis.ticker.ticks) == [0.0, 20.0, 40.0], xaxis.ticker
            # Flipped (WP-30 P1.2a): "horizontal" was wrong because twoway
            # draws s2color's y labels vertical (anglestyle vertical_tick
            # vertical, register P1.2.1), and S15 draws them so served.
            assert yaxis.major_label_orientation == pytest.approx(
                math.pi / 2), yaxis.major_label_orientation
        finally:
            import os
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


class TestServerHealthAndRateLimit(helpers_of(_src.TestServerHealthAndRateLimit)):
    def test_health_handler_class_in_generated_source(self, dr_module, auto_df):
        """P4-80: Generated source contains _HealthHandler class definition."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "_HealthHandler" in source, "Generated source must define _HealthHandler"

    def test_health_route_in_main_block(self, dr_module, auto_df):
        """P4-81: Generated __main__ block contains /health extra_patterns entry."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "'/health'" in source or '"/health"' in source, \
            "Generated source must register /health route"
        assert "extra_patterns" in source

    def test_rate_limiter_class_in_generated_source(self, dr_module, auto_df):
        """P4-82: Generated source contains _RateLimiter class."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "_RateLimiter" in source, "Generated source must define _RateLimiter"
        assert "_LIMITER" in source, "Generated source must instantiate _LIMITER"

    def test_rate_limiter_constant_configurable(self, dr_module, auto_df):
        """P4-83: Generated source contains _RATE_LIMIT_RPM constant."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "_RATE_LIMIT_RPM" in source

    def test_rate_limiter_allows_under_limit(self, dr_module, auto_df):
        """P4-85: _RateLimiter allows first N requests under the cap."""
        import tempfile, importlib.util
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm_rl_allow")
            limiter = app_mod._RateLimiter(max_rpm=5)
            for i in range(5):
                assert limiter.is_allowed("127.0.0.1") is True, \
                    f"Request {i+1} should be allowed under cap of 5"
        finally:
            import os
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass

    def test_rate_limiter_blocks_over_limit(self, dr_module, auto_df):
        """P4-86: _RateLimiter blocks the (N+1)th request within the window."""
        import tempfile, importlib.util
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm_rl_block")
            limiter = app_mod._RateLimiter(max_rpm=5)
            for _ in range(5):
                limiter.is_allowed("10.0.0.1")
            assert limiter.is_allowed("10.0.0.1") is False, \
                "6th request within window must be blocked"
        finally:
            import os
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass

    def test_rate_limiter_rapid_requests_trigger_limit(self, dr_module, auto_df):
        """P4-87 (adversarial): 100 rapid requests to a low-limit limiter — at least one blocked."""
        import tempfile, importlib.util
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm_rl_burst")
            limiter = app_mod._RateLimiter(max_rpm=10)
            results = [limiter.is_allowed("192.168.1.1") for _ in range(100)]
            assert not all(results), "At least one of 100 rapid requests must be blocked"
        finally:
            import os
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass

    def test_generated_source_compiles_with_health(self, dr_module, auto_df):
        """P4-88: Generated source with health/rate-limit code must compile without SyntaxError."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        try:
            compile(source, "<generated>", "exec")
        except SyntaxError as e:
            raise AssertionError(f"Generated source has SyntaxError: {e}")


class TestServerLegendColsRows(helpers_of(_src.TestServerLegendColsRows)):
    def test_legend_cols_in_server_source(self, dr_module, auto_df):
        """legend(cols(2)) must produce ncols assignment in generated server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "legend": "cols(2)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "ncols" in source, "legend(cols(2)) must produce ncols in server source"

    def test_legend_rows_in_server_source(self, dr_module, auto_df):
        """legend(rows(3)) must produce nrows assignment in generated server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "legend": "rows(3)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "nrows" in source, "legend(rows(3)) must produce nrows in server source"

    def test_legend_cols_rows_combined_in_server_source(self, dr_module, auto_df):
        """legend(cols(2) rows(4)) must produce both ncols and nrows in server source."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "legend": "cols(2) rows(4)"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "ncols" in source
        assert "nrows" in source

    def test_legend_cols_make_document_runs(self, dr_module, auto_df):
        """make_document() lays the served legend out in the columns
        legend(cols()) asks for.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with cols() ignored (WP-24, measured 24sep2026).  It
        asked for cols(2), which is s2color's own legend_cols -- the legend
        has two columns whether or not the option arrives -- so it asks for
        three.  Stata treats cols() and rows() as alternatives: rows goes
        back to "auto".  (``top`` is not a legend() sub-option; dash names
        it as ignored.)  The control is the same graph with no cols(),
        whose legend has the scheme's two."""
        import tempfile, importlib.util
        from bokeh.document import Document
        from bokeh.models import Legend

        def _legends(legend_opt, tag):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1", "legend": legend_opt},
            }])
            spec_path, data_path = _write_temp_files(auto_df, spec)
            out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
            out_f.close()
            try:
                builder = dr_module.ServerAppBuilder(spec_path, data_path)
                builder.build(out_f.name)
                app_mod = load_app(out_f.name, tag, draw=False)
                doc = Document()
                app_mod.make_document(doc)
                return [(lg.ncols, lg.nrows) for lg in doc.select({"type": Legend})]
            finally:
                import os
                for p in (spec_path, data_path, out_f.name):
                    try: os.unlink(p)
                    except OSError: pass

        # Flipped (WP-31 D4): the rows were "auto"; twoway's legend_g sets
        # them, 1 + int((n-1)/cols): one row for these keys.
        assert _legends("top cols(3)", "_tm_leg_cols") == [(3, 1)]
        assert _legends("", "_tm_leg_none") == [(2, 1)]


class TestServerMsangle(helpers_of(_src.TestServerMsangle)):
    def test_msangle_in_server_source(self, dr_module, auto_df):
        """msangle option must appear in generated server source as angle parameter."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"msangle": "45"}}],
            "graph_options": {"name": "g1"},
        }])
        source = _build_app(dr_module, auto_df, spec)
        assert "msangle" in source or "angle" in source, \
            "msangle option must produce angle-related code in server source"

    def test_msangle_make_document_runs(self, dr_module, auto_df):
        """msangle(30) turns the served markers 30 degrees.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with msangle() ignored (WP-24, measured 24sep2026).
        Bokeh's marker angle is in radians and counter-clockwise, as
        Stata's is in degrees; the saved page draws 30 degrees as
        0.5236 radians, and an unturned marker is 0 -- measured, the
        control that the reader tells the two apart."""
        import math
        import tempfile, importlib.util
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {"msangle": "30"}}],
            "graph_options": {"name": "g1"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_tm_msangle", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            layers = _glyph_layers(doc.roots)
            assert [type(r.glyph).__name__ for _f, r in layers] == ["Scatter"]
            glyph = layers[0][1].glyph
            assert glyph.angle == pytest.approx(math.radians(30)), glyph.angle
            assert glyph.angle_units == "rad"
            assert len(_drawn_values(layers[0][1], "weight")) == len(auto_df)
            plain = dict(spec)
            plain["graphs"] = [{"plots": [{"type": "scatter", "yvar": "mpg",
                                           "xvar": "weight", "options": {}}],
                                "graph_options": {"name": "g1"}}]
            _doc, (unturned,) = _exec_doc(dr_module, auto_df, plain,
                                          "_tm_msangle_0")
            assert unturned.glyph.angle == 0.0, unturned.glyph.angle
        finally:
            import os
            for p in (spec_path, data_path, out_f.name):
                try: os.unlink(p)
                except OSError: pass


class TestRateLimiterEnforcement(helpers_of(_src.TestRateLimiterEnforcement)):
    # ------------------------------------------------------------------
    # BUG-RL-1: _RateLimiter unit behaviour
    # ------------------------------------------------------------------
    def test_rate_limiter_allows_within_limit(self, dr_module, auto_df):
        """BUG-RL-1a: _RateLimiter must allow requests below the configured limit."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=3)
        for _ in range(3):
            assert limiter.is_allowed("10.0.0.1"), \
                "_RateLimiter must allow calls within the burst window"

    def test_rate_limiter_blocks_above_limit(self, dr_module, auto_df):
        """BUG-RL-1b: _RateLimiter must block the (max+1)-th request in the window."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=3)
        for _ in range(3):
            limiter.is_allowed("10.0.0.2")
        assert not limiter.is_allowed("10.0.0.2"), \
            "_RateLimiter must return False once the burst limit is exceeded"

    def test_rate_limiter_tracks_ips_independently(self, dr_module, auto_df):
        """BUG-RL-1c: _RateLimiter must track separate budgets per client IP."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=2)
        limiter.is_allowed("192.168.1.1")
        limiter.is_allowed("192.168.1.1")
        assert not limiter.is_allowed("192.168.1.1"), "IP A should be limited"
        assert limiter.is_allowed("192.168.1.2"), \
            "IP B must not be affected by IP A exhaustion"

    # ------------------------------------------------------------------
    # BUG-RL-2: _HealthHandler.prepare() enforces the limiter
    # ------------------------------------------------------------------
    def test_health_handler_has_prepare_method(self, dr_module, auto_df):
        """BUG-RL-2a: _HealthHandler must define a prepare() method."""
        source = _build_app(dr_module, auto_df, self._minimal_spec())
        assert "def prepare(self):" in source, \
            "_HealthHandler must define prepare() to enforce rate limiting"

    def test_health_handler_prepare_calls_limiter(self, dr_module, auto_df):
        """BUG-RL-2b: _HealthHandler.prepare() must call a limiter's is_allowed and set 429.
        Updated for BUG-48: health handler now uses _HEALTH_LIMITER (separate from
        _SESSION_LIMITER) so infrastructure checks don't deplete the session budget."""
        source = _build_app(dr_module, auto_df, self._minimal_spec())
        # Either _HEALTH_LIMITER or _LIMITER (legacy alias) must be called in the handler
        assert "_HEALTH_LIMITER.is_allowed" in source or "_LIMITER.is_allowed" in source, \
            "Generated source must call a rate-limiter's is_allowed from _HealthHandler"
        assert "429" in source, \
            "Generated source must set HTTP status 429 for rate-limited requests"

    def test_health_handler_prepare_blocks_and_returns_429(self, dr_module, auto_df):
        """BUG-RL-2c: _HealthHandler.prepare() must set 429 and finish() when blocked.
        Updated for BUG-48: replace _HEALTH_LIMITER (not _LIMITER) to force a block."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())

        # BUG-48 fix: health handler uses _HEALTH_LIMITER; replace that to force block
        original_health_limiter = app_mod._HEALTH_LIMITER
        original_limiter = app_mod._LIMITER
        blocking_limiter = app_mod._RateLimiter(max_rpm=0)  # always blocks
        app_mod._HEALTH_LIMITER = blocking_limiter
        # Also keep _LIMITER alias in sync in case handler references it
        app_mod._LIMITER = blocking_limiter
        captured = {}

        class _MockRequest:
            remote_ip = "127.0.0.1"

        class _MockHandler(app_mod._HealthHandler):
            request = _MockRequest()
            def set_status(self, code):
                captured["status"] = code
            def set_header(self, k, v):
                captured.setdefault("headers", {})[k] = v
            def finish(self, body=""):
                captured["finished"] = True
                captured["body"] = body

        try:
            handler = object.__new__(_MockHandler)
            handler.request = _MockRequest()
            handler.prepare()
            assert captured.get("status") == 429, \
                "prepare() must set HTTP 429 when rate limit is exceeded"
            assert captured.get("finished"), \
                "prepare() must call finish() so the request is terminated"
        finally:
            app_mod._HEALTH_LIMITER = original_health_limiter
            app_mod._LIMITER = original_limiter

    # ------------------------------------------------------------------
    # BUG-RL-3/4: make_document enforces the rate limiter
    # ------------------------------------------------------------------
    def test_make_document_source_contains_limiter_check(self, dr_module, auto_df):
        """BUG-RL-3a: make_document must contain a rate-limiter is_allowed call.
        Updated for BUG-48: make_document now uses _SESSION_LIMITER."""
        source = _build_app(dr_module, auto_df, self._minimal_spec())
        make_doc_start = source.find("def make_document(")
        assert make_doc_start != -1
        make_doc_body = source[make_doc_start:]
        # Accept either _SESSION_LIMITER (new) or _LIMITER (legacy alias)
        assert "_SESSION_LIMITER.is_allowed" in make_doc_body or \
               "_LIMITER.is_allowed" in make_doc_body, (
            "make_document must call a rate-limiter's is_allowed at session-creation time"
        )

    def test_make_document_adds_429_div_when_rate_limited(self, dr_module, auto_df):
        """BUG-RL-3b: make_document must add a 429 Div and return early when blocked.
        Updated for BUG-48: replace _SESSION_LIMITER (not _LIMITER) to force a block.

        This asserted ``len(roots) > 0`` and that SOME Div read "429": a
        make_document that added the refusal and then built the whole
        dashboard passed both (WP-24, measured 24sep2026).  Returning early
        is what it names, so the refusal is the document's one model with
        a layout -- no figure, no layout column.  The fake session is
        handed to the document as Bokeh's own session_context property
        reads it, a callable; this used to replace that property on the
        Document CLASS, for every document the worker built afterwards."""
        from bokeh.document import Document
        from bokeh.models import Div as BkDiv, LayoutDOM, Plot
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())

        # BUG-48 fix: make_document uses _SESSION_LIMITER; replace that to force block
        original_session_limiter = app_mod._SESSION_LIMITER
        original_limiter = app_mod._LIMITER
        blocking_limiter = app_mod._RateLimiter(max_rpm=0)
        app_mod._SESSION_LIMITER = blocking_limiter
        app_mod._LIMITER = blocking_limiter  # keep alias in sync

        try:
            doc = Document()

            class _FakeSessionContext:
                class request:
                    remote_ip = "10.1.1.1"
                    headers = {}
                    # WP-29 P0.12a: the session carries the key.
                    arguments = token_args()

            doc._session_context = lambda: _FakeSessionContext
            assert doc.session_context.request.remote_ip == "10.1.1.1"

            app_mod.make_document(doc)

            assert len(doc.roots) == 1 and isinstance(doc.roots[0], BkDiv), (
                doc.roots)
            assert "429 Too Many Requests" in doc.roots[0].text, (
                doc.roots[0].text)
            assert list(doc.select({"type": LayoutDOM})) == [doc.roots[0]], (
                "a refused session built more than its refusal")
            assert not list(doc.select({"type": Plot}))
        finally:
            app_mod._SESSION_LIMITER = original_session_limiter
            app_mod._LIMITER = original_limiter

    def test_make_document_proceeds_normally_when_allowed(self, dr_module, auto_df):
        """BUG-RL-4: make_document must build the full dashboard when not rate-limited.
        Updated for BUG-48: set _SESSION_LIMITER permissive (not just _LIMITER).

        This asserted ``len(doc.roots) > 0`` and no 429 root: a
        make_document that returned early with any other root passed
        (WP-24, measured 24sep2026).  The full dashboard is its one
        figure drawing the 30 points, no refusal anywhere in it -- and the
        session counted once, against its own client's address."""
        from bokeh.document import Document
        from bokeh.models import Div as BkDiv
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())

        # BUG-48 fix: make_document uses _SESSION_LIMITER
        original_session_limiter = app_mod._SESSION_LIMITER
        original_limiter = app_mod._LIMITER
        permissive_limiter = app_mod._RateLimiter(max_rpm=1000)
        app_mod._SESSION_LIMITER = permissive_limiter
        app_mod._LIMITER = permissive_limiter  # keep alias in sync

        doc = Document()

        class _FakeSessionContext:
            class request:
                remote_ip = "10.2.2.2"
                headers = {}
                # WP-29 P0.12a: the session carries the key.
                arguments = token_args()

        doc._session_context = lambda: _FakeSessionContext

        try:
            app_mod.make_document(doc)

            assert len(doc.roots) == 1, doc.roots
            layers = _glyph_layers(doc.roots)
            assert [type(r.glyph).__name__ for _f, r in layers] == ["Scatter"]
            assert sorted(zip(_drawn_values(layers[0][1], "weight"),
                              _drawn_values(layers[0][1], "mpg"))) == \
                sorted(zip(auto_df["weight"], auto_df["mpg"]))
            bad = [d for d in doc.select({"type": BkDiv}) if "429" in d.text]
            assert not bad, \
                "No 429 Div should appear when the request is within the rate limit"
            assert {k: len(v) for k, v in permissive_limiter._store.items()} \
                == {"10.2.2.2": 1}, permissive_limiter._store
        finally:
            app_mod._SESSION_LIMITER = original_session_limiter
            app_mod._LIMITER = original_limiter


class TestRateLimiterBoundedMemory(helpers_of(_src.TestRateLimiterBoundedMemory)):
    def test_empty_entry_deleted_after_timestamps_expire(self, dr_module, auto_df):
        """BUG-30-1a: _store key must be absent after all its timestamps expire."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=60)
        # Manually add a stale timestamp for an IP
        import time as _time
        stale_ts = _time.monotonic() - 120  # 2 min ago — definitely expired
        limiter._store["10.99.0.1"] = [stale_ts]
        # is_allowed should prune the stale timestamp and delete the key
        result = limiter.is_allowed("10.99.0.1")
        assert result, "stale-then-fresh IP must be allowed after timestamp expires"
        # After pruning the stale ts, a fresh one was appended — key must exist
        assert "10.99.0.1" in limiter._store, \
            "key must exist after fresh ts appended post-prune"
        # Now simulate the new ts also expiring
        limiter._store["10.99.0.1"] = [stale_ts]  # replace with stale
        # Directly verify pruning deletes the key — simulate is_allowed logic
        limiter._store["10.99.0.2"] = [stale_ts]
        limiter.is_allowed("10.99.0.2")  # prunes 10.99.0.2's stale ts, appends fresh
        # Set 10.99.0.2's list to empty manually to test deletion path
        limiter._store["10.99.0.3"] = [stale_ts]
        limiter.is_allowed("10.99.0.3")
        # Force all timestamps to stale, then call again to trigger prune+delete
        for ip_key in list(limiter._store.keys()):
            limiter._store[ip_key] = [stale_ts]
        before = len(limiter._store)
        for ip_key in list(limiter._store.keys()):
            limiter.is_allowed(ip_key)  # prunes stale, appends fresh
        # Each IP still has one fresh timestamp — keys must survive
        # (they were re-added with fresh ts)
        assert len(limiter._store) == before, \
            "_store size must be stable when IPs keep getting fresh requests"

    def test_expired_ip_key_removed_from_store(self, dr_module, auto_df):
        """BUG-30-1b: after all timestamps expire and no new request arrives, key must not linger."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=60)
        import time as _time
        # Seed a stale entry
        stale = _time.monotonic() - 120
        limiter._store["zombie.ip"] = [stale]
        assert "zombie.ip" in limiter._store, "key must be seeded for test setup"
        # A second (different) IP's is_allowed call should NOT affect zombie.ip,
        # but when zombie.ip itself calls is_allowed, its entry should be cleaned
        limiter.is_allowed("zombie.ip")  # triggers prune → delete zombie.ip's stale ts
        # Key is re-added with fresh ts (because request is allowed) — that is fine
        # Now manually empty it to verify the delete path
        limiter._store["zombie.ip"] = [stale]  # stale again
        # Patch to prevent re-append: set max to 0 so request is blocked
        limiter._max = 0
        limiter.is_allowed("zombie.ip")  # prunes → empty → should delete key
        assert "zombie.ip" not in limiter._store, \
            "empty per-IP list must be deleted from _store to prevent unbounded growth"

    def test_high_cardinality_ip_churn_store_bounded(self, dr_module, auto_df):
        """BUG-30-1c: _store size must not exceed _MAX_IPS under high-cardinality churn.

        Updated for TR-19.5. With the defaults, first contact from keys the
        limiter is not tracking now shares one window of max_rpm, so this
        churn tracked 60 keys and never came near the cap: the assertion
        still held, but no longer tested the cap. The first-contact and
        total bounds are opened wide here so that every one of the
        _MAX_IPS + 500 keys is admitted and the cap is what bounds the
        store; the bound asserted is unchanged, and the test now also
        fails if the store never reaches the cap.
        """
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        max_ips = app_mod._RateLimiter._MAX_IPS
        limiter = app_mod._RateLimiter(max_rpm=60,
                                       new_clients=max_ips + 500,
                                       total_rpm=max_ips + 500)
        # Issue requests from many more IPs than _MAX_IPS
        for i in range(max_ips + 500):
            limiter.is_allowed(f"192.0.2.{i // 256}.{i % 256}")
        assert len(limiter._store) <= max_ips, (
            f"_store size {len(limiter._store)} must not exceed _MAX_IPS={max_ips}"
        )
        assert len(limiter._store) == max_ips, (
            f"_store holds {len(limiter._store)} keys, so the churn never "
            f"reached _MAX_IPS={max_ips} and the cap went untested"
        )

    def test_rate_limiter_has_max_ips_attribute(self, dr_module, auto_df):
        """BUG-30-1d: _RateLimiter must define _MAX_IPS to enforce global store cap."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=60)
        assert hasattr(limiter, "_MAX_IPS"), \
            "_RateLimiter must have _MAX_IPS attribute for global IP cap"
        assert limiter._MAX_IPS > 0, "_MAX_IPS must be a positive integer"

    def test_rate_limiting_still_works_after_fix(self, dr_module, auto_df):
        """BUG-30-1e: normal rate-limiting behavior must be preserved after fix."""
        app_mod = _load_app_module(dr_module, auto_df, self._minimal_spec())
        limiter = app_mod._RateLimiter(max_rpm=2)
        assert limiter.is_allowed("10.0.0.99"), "first request must be allowed"
        assert limiter.is_allowed("10.0.0.99"), "second request must be allowed"
        assert not limiter.is_allowed("10.0.0.99"), \
            "third request must be blocked when max_rpm=2"


class TestServerFunctionExpressionOperators(helpers_of(_src.TestServerFunctionExpressionOperators)):
    # BUG-FE-1a: the generated app still validates the expression, and still
    # permits arithmetic.
    def test_the_generated_app_validates_the_expression(self, dr_module,
                                                        auto_df):
        """BUG-FE-1a, restated against behaviour rather than a spelling.

        This used to assert that the string ``_ast.operator`` appeared in the
        generated source, because the app carried its own inline ``_val_node``
        which skipped operator nodes via that base class. The app now calls
        ``GlyphMapper.map_function``, whose ``_validate_expr_node`` whitelists
        the operator classes individually (``_ast.Add``, ``_ast.Sub``, ...)
        instead. That is the same guarantee -- arguably a tighter one, being
        an explicit list rather than a skipped base class -- but it does not
        contain the old string, so the old assertion failed on a change that
        removed nothing.

        What must remain true is that the app still validates before it
        evaluates. The seven behavioural cases below check the other half:
        that ordinary arithmetic is permitted.

        Flipped (WP-29 P0.6): the whitelist and eval() are gone; a spec
        without points is parsed by Stata's grammar (_stata_fn_parse) and
        only its tree is evaluated (_stata_fn_eval), so those two are what
        the app must carry, and no eval( or compile( of the text.
        """
        source = _build_function_app(dr_module, "x + 1")
        assert "def _stata_fn_parse(" in source, (
            "the generated app evaluates a user-supplied expression with no "
            "grammar in sight"
        )
        assert "def _stata_fn_eval(" in source, (
            "the fallback's evaluator is not in the generated app"
        )
        # And nothing still calls the retired inline validator.
        assert "_val_node(" not in source, (
            "the app calls _val_node, which is no longer emitted"
        )

    # BUG-FE-1b: addition (BinOp with Add)
    def test_function_addition_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1b: x + 1 must not raise ValueError in server make_document."""
        doc = _exec_function_app(dr_module, "x + 1")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for 'x + 1' was not drawn"
        )

    # BUG-FE-1c: subtraction (BinOp with Sub)
    def test_function_subtraction_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1c: x - 1 must not raise ValueError in server make_document."""
        doc = _exec_function_app(dr_module, "x - 1")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for 'x - 1' was not drawn"
        )

    # BUG-FE-1d: multiplication (BinOp with Mult)
    def test_function_multiplication_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1d: x * 2 must not raise ValueError in server make_document."""
        doc = _exec_function_app(dr_module, "x * 2")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for 'x * 2' was not drawn"
        )

    # BUG-FE-1e: division (BinOp with Div)
    def test_function_division_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1e: x / 2 must not raise ValueError in server make_document."""
        doc = _exec_function_app(dr_module, "x / 2")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for 'x / 2' was not drawn"
        )

    # BUG-FE-1f: exponentiation (BinOp with Pow)
    def test_function_power_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1f: x ^ 2 must not raise ValueError in server make_document.

        Flipped (WP-29 P0.6): ``x ** 2`` is not Stata's (twoway r(198)) and
        draws nothing; Stata's power is ``^``, and its values are drawn."""
        doc = _exec_function_app(dr_module, "x ^ 2")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for 'x ^ 2' was not drawn"
        )
        (_fig, r), = _glyph_layers(doc.roots)
        xs = _drawn_values(r, "x_fn")
        assert _drawn_values(r, "y_fn") == [v ** 2 for v in xs]

    # BUG-FE-1g: unary negation (UnaryOp with USub)
    def test_function_unary_negation_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1g: -x must not raise ValueError in server make_document."""
        doc = _exec_function_app(dr_module, "-x")
        assert _count_glyph_renderers(doc) > 0, (
            "the function layer for '-x' was not drawn"
        )

    # BUG-FE-1h: complex nested expression
    def test_function_complex_expr_does_not_raise(self, dr_module, auto_df):
        """BUG-FE-1h: sin(x) + x^2 - 1 must not raise ValueError.

        Flipped (WP-29 P0.6): written with Stata's ``^``; ``**`` is
        refused as twoway refuses it."""
        doc = _exec_function_app(dr_module, "sin(x) + x^2 - 1")
        assert _count_glyph_renderers(doc) > 0, (
            "make_document must add roots for complex expression 'sin(x) + x^2 - 1'"
        )

    # Safety: unsafe names must be blocked — generated source must contain _SAFE_NAMES guard
    def test_function_unsafe_name_guard_in_source(self, dr_module, auto_df):
        """BUG-FE-1 safety: generated source must contain _SAFE_NAMES to block disallowed names.

        The try/except around _val_node intentionally swallows ValueError so a bad
        expression does not crash the whole dashboard.  The security property is that
        eval() is never reached with the unsafe code, not that make_document raises.
        Verify the guard exists in the generated source.
        """
        # Flipped (WP-29 P0.6): the names are now refused by the grammar,
        # _stata_fn_parse, which takes x and _pi alone.
        source = _build_function_app(dr_module, "x + 1")
        assert "def _stata_fn_parse(" in source, (
            "generated server source must contain _stata_fn_parse to block disallowed names"
        )
        assert '"unknown name"' in source, (
            "generated server source must contain the parser's refusal of any other name"
        )

    # Safety: unsafe function calls must be blocked — generated source must contain _SAFE_FUNCS guard
    def test_function_unsafe_call_guard_in_source(self, dr_module, auto_df):
        """BUG-FE-1 safety: generated source must contain _SAFE_FUNCS to block disallowed calls.

        Same rationale as test_function_unsafe_name_guard_in_source: the try/except
        silences the error but the eval() path is never reached for unsafe expressions.
        """
        # Flipped (WP-29 P0.6): the parser's function-name table and its
        # refusal of any other call.
        source = _build_function_app(dr_module, "x + 1")
        # Flipped (WP-31 F2): the table is the arity dict, ending invnormal.
        assert '"invnormal": (1, 1)}' in source, (
            "generated server source must contain the parser's function-name table"
        )
        assert '"unknown function"' in source, (
            "generated server source must contain the parser's refusal of any other call"
        )

    # Safety: unsafe expression silently skipped (dashboard still loads, no line from unsafe expr)
    def test_function_unsafe_expr_document_still_loads(self, dr_module, auto_df):
        """BUG-FE-1 safety: make_document must not crash for an unsafe expression.

        The validator detects the unsafe expression, the try/except swallows the error,
        and the dashboard loads without the function plot.  This is correct behavior.

        This asserted only ``doc is not None``, which make_document's return
        guarantees whatever the validator does: with the whitelist call
        deleted from map_function it stayed green (WP-24, measured
        24sep2026).  The served grammar must REFUSE the expression -- it
        never reaches _stata_fn_eval, so it is never evaluated (WP-29 P0.6) --
        and the figure loads with its function layer empty.  The control is
        a plain expression, which the same count sees accepted once and the
        same reader sees drawn at all 20 points.
        """
        from bokeh.models import Plot
        accepted = []
        doc = _exec_function_app(dr_module, "os.system('id')", accepted)
        assert accepted == [], (
            "the served validator accepted os.system('id'); only its "
            "evaluation failing would keep it from running")
        assert len(doc.roots) == 1, doc.roots
        assert len(list(doc.select({"type": Plot}))) == 1
        layers = _glyph_layers(doc.roots)
        assert [len(r.data_source.data["x_fn"]) for _f, r in layers] == [0], (
            "the refused expression's layer was not drawn empty")

        control = []
        doc = _exec_function_app(dr_module, "x + 1", control)
        assert len(control) == 1, control
        (_fig, r), = _glyph_layers(doc.roots)
        assert _drawn_values(r, "y_fn") == [v + 1 for v in _drawn_values(r, "x_fn")]
        assert len(r.data_source.data["x_fn"]) == 20


class TestServerFunctionConstantExpressions(helpers_of(_src.TestServerFunctionConstantExpressions)):
    def test_constant_pi_renders_glyph(self, dr_module, auto_df):
        """BUG-31-1a: function expression '_pi' must produce a glyph renderer.

        Flipped (WP-29 P0.6): Stata's constant is ``_pi``; twoway refuses
        ``pi`` (r(111))."""
        doc = _exec_function_app(dr_module, "_pi")
        assert _count_glyph_renderers(doc) > 0, (
            "function expression '_pi' must produce at least one glyph renderer"
        )

    def test_constant_integer_renders_glyph(self, dr_module, auto_df):
        """BUG-31-1b: function expression '3' must produce a glyph renderer."""
        doc = _exec_function_app(dr_module, "3")
        assert _count_glyph_renderers(doc) > 0, (
            "function expression '3' must produce at least one glyph renderer"
        )

    def test_constant_float_renders_glyph(self, dr_module, auto_df):
        """BUG-31-1c: function expression '2.718' must produce a glyph renderer."""
        doc = _exec_function_app(dr_module, "2.718")
        assert _count_glyph_renderers(doc) > 0, (
            "function expression '2.718' must produce at least one glyph renderer"
        )

    def test_generated_source_has_scalar_broadcast(self, dr_module, auto_df):
        """BUG-31-1d: generated source must contain scalar-broadcast guard (ndim == 0)."""
        source = _build_function_app(dr_module, "pi")
        assert "_y_arr.ndim == 0" in source or "ndim == 0" in source, (
            "generated server source must broadcast scalar function results to a vector "
            "(add 'if _y_arr.ndim == 0: _y_arr = np.full(len(_x), float(_y_arr))')"
        )

    def test_variable_expression_still_renders(self, dr_module, auto_df):
        """BUG-31-1e: variable expression 'x' must still produce a glyph renderer after fix."""
        doc = _exec_function_app(dr_module, "x")
        assert _count_glyph_renderers(doc) > 0, (
            "function expression 'x' must still work correctly after scalar-broadcast fix"
        )


class TestServerFunctionNClamp(helpers_of(_src.TestServerFunctionNClamp)):
    def test_an_ordinary_n_is_honoured(self, dr_module, auto_df):
        """The control: without this, a clamp to a constant would pass."""
        assert self._fn_grid(dr_module, 200) == 200

    def test_a_huge_n_is_clamped(self, dr_module, auto_df):
        """BUG-FE-2b: n(1000000) must not allocate a million points."""
        n = self._fn_grid(dr_module, 1_000_000)
        assert 0 < n <= 10_000, (
            f"n(1000000) produced a {n}-point grid; the clamp is 10000"
        )

    def test_n_below_the_minimum_is_raised_to_two(self, dr_module, auto_df):
        """BUG-FE-2c: np.linspace needs at least two points."""
        assert self._fn_grid(dr_module, 1) == 2
        assert self._fn_grid(dr_module, 0) == 2


class TestCLIServeFlagsAccepted(helpers_of(_src.TestCLIServeFlagsAccepted)):
    def test_server_mode_generates_app_file(self, dr_module, auto_df):
        """BUG-CLI-1e: --mode server must generate a .py app file without launching server."""
        import tempfile, os
        spec_path, data_path = _write_temp_files(auto_df, _make_spec_json())
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            # main() is the programmatic API (no CLI flag parsing); use it directly
            dr_module.main(spec_path, data_path, out_f.name, "server")
            assert os.path.exists(out_f.name), \
                "main(..., mode='server') must write a .py file"
            with open(out_f.name) as fh:
                src = fh.read()
            assert "make_document" in src, \
                "generated server app must contain make_document function"
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_main_accepts_server_mode(self, dr_module, auto_df):
        """BUG-CLI-1f: main() must accept mode='server' without raising ValueError."""
        import tempfile, os
        spec_path, data_path = _write_temp_files(auto_df, _make_spec_json())
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            # Must not raise -- and what it accepted it acted on: the file
            # (created empty above) now holds Python defining the entry
            # point bokeh serve calls.  Flipped (WP-29 P0.12b): main()
            # returns the written app's identity and digest, which the
            # launcher verifies before it runs the app; it returned None.
            _written = dr_module.main(spec_path, data_path, out_f.name,
                                      "server")
            with open(out_f.name, "rb") as fh:
                assert _written.sha256 == hashlib.sha256(
                    fh.read()).hexdigest()
            with open(out_f.name, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
            assert "make_document" in {
                n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass


class TestIfExprQuoteHandling(helpers_of(_src.TestIfExprQuoteHandling)):
    @pytest.mark.parametrize("label,qualifier,rows", _QL_CASES, ids=_QL_IDS)
    def test_the_served_app_draws_the_rows_stata_selects(
            self, dr_module, tmp_path, label, qualifier, rows):
        doc, warned = _ql_served(dr_module, tmp_path, _ql_spec(qualifier))
        carried, drawn = _ql_scatter(doc.roots)
        assert not [m for m in warned if "skipped" in m], (label, warned)
        assert drawn == _ql_weights(rows), (
            f"{label}: `if {qualifier}' drew the rows at x={drawn} in the "
            f"served app; Stata selects x={_ql_weights(rows)}")
        assert carried == len(rows), (label, carried, len(rows))

    @pytest.mark.parametrize("label,qualifier,rows", _QL_CASES, ids=_QL_IDS)
    def test_a_kpi_sums_the_rows_stata_selects_in_both_modes(
            self, dr_module, tmp_path, label, qualifier, rows):
        from bokeh.models import Div
        spec = _ql_spec(qualifier, kpi=True)
        r, _ = _ql_saved(dr_module, tmp_path, spec)
        saved = _ql_kpi_value(r.kpi_divs.values())
        doc, _ = _ql_served(dr_module, tmp_path, spec)
        served = _ql_kpi_value([d for root in doc.roots
                                for d in root.select({"type": Div})])
        want = "%.0f" % sum(_ql_weights(rows))
        assert (saved, served) == (want, want), (
            f"{label}: `dash kpi sum(weight) if {qualifier}' reads saved "
            f"{saved!r}, served {served!r}; Stata sums {want}")

    @pytest.mark.parametrize("label,qualifier,rows", _QL_CASES, ids=_QL_IDS)
    def test_a_filter_move_keeps_the_graphs_qualifier_when_served(
            self, dr_module, tmp_path, label, qualifier, rows):
        """The served filter callback applies the graph's qualifier again
        after every move, through its own copy of the translation; a
        qualifier it cannot read would let the move bring back every row
        the qualifier excluded."""
        from bokeh.models import RangeSlider
        doc, _ = _ql_served(dr_module, tmp_path,
                            _ql_spec(qualifier, filt="mpg, type(range)"))
        sliders = [m for root in doc.roots
                   for m in root.select({"type": RangeSlider})]
        assert len(sliders) == 1, sliders
        w = sliders[0]
        lo, hi = 10.0, 21.0            # mpg 10..21: rows 0..11
        w.value = (lo, hi)
        for key in ("value", "value_throttled"):
            for cb in list(w._callbacks.get(key, [])):
                cb("value", None, (lo, hi))
        _carried, drawn = _ql_scatter(doc.roots)
        kept = {i for i in rows if lo <= 10 + i <= hi}
        assert drawn == _ql_weights(kept), (
            f"{label}: after the move the served scatter drew x={drawn}; "
            f"the qualifier and the range keep x={_ql_weights(kept)}")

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
        is skipped with a warning -- every row drawn, nothing run."""
        sentinel = os.path.join(str(tmp_path), "SENTINEL")
        q = qualifier.replace("SENTINEL", sentinel)
        r, saved_warned = _ql_saved(dr_module, tmp_path, _ql_spec(q))
        doc, served_warned = _ql_served(dr_module, tmp_path, _ql_spec(q))
        assert not os.path.exists(sentinel), "the qualifier ran code"
        all_rows = _ql_weights(range(len(_QL_MAKES)))
        assert _ql_scatter([r._last_layout_root])[1] == all_rows
        assert _ql_scatter(doc.roots)[1] == all_rows
        assert [m for m in saved_warned if "skipped" in m], saved_warned
        assert [m for m in served_warned if "skipped" in m], served_warned


class TestGraphQualifierPropagation(helpers_of(_src.TestGraphQualifierPropagation)):
    def test_a_top_level_qualifier_draws_only_its_rows_in_both_modes(
            self, dr_module, auto_df, tmp_path):
        """BUG-QUAL-1c: the qualifier dash.ado promotes sits at the graph's
        top level, beside graph_options -- where neither renderer looked
        before the fix.  No plot and no graph_options carries one here, so
        only the top-level key can restrict the rows."""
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
        doc, served_warned = _ql_served(dr_module, tmp_path, spec, auto_df)
        saved = _ql_scatter([r._last_layout_root])
        served = _ql_scatter(doc.roots)
        assert saved == (len(want), want), (saved, want, saved_warned)
        assert served == (len(want), want), (served, want, served_warned)


class TestServerHistogramBinClamp(helpers_of(_src.TestServerHistogramBinClamp)):
    def test_an_ordinary_bin_count_is_honoured(self, dr_module, auto_df):
        """The control: a clamp to a constant would otherwise pass."""
        n, _msgs = self._bars(dr_module, auto_df, 20)
        assert n == 20

    def test_a_huge_bin_count_is_clamped(self, dr_module, auto_df):
        """BUG-HIST-1b: bin(100000) must not draw 100,000 bars."""
        n, _msgs = self._bars(dr_module, auto_df, 100_000)
        assert 0 < n <= 1000, (
            f"bin(100000) drew {n} bars; the clamp is 1000"
        )

    def test_the_clamp_is_reported(self, dr_module, auto_df):
        """Clamping silently is how the user never learns what happened."""
        _n, msgs = self._bars(dr_module, auto_df, 100_000)
        assert any("bin" in m and "1000" in m for m in msgs), (
            f"the bin count was clamped without a word: {msgs}"
        )

    def test_a_bin_count_below_one_is_raised(self, dr_module, auto_df):
        n, _msgs = self._bars(dr_module, auto_df, 0)
        assert n >= 1


class TestFacetedAggregatePerFacetData(helpers_of(_src.TestFacetedAggregatePerFacetData)):
    def test_there_are_two_facets_to_compare(self, dr_module, auto_df):
        """Guards the guard: one histogram would make the check vacuous."""
        tops = self._facet_histograms(dr_module, auto_df)
        assert len(tops) >= 2, (
            f"a by(foreign) histogram produced {len(tops)} histogram "
            f"source(s); the comparison below needs two"
        )

    def test_each_facet_is_binned_from_its_own_rows(self, dr_module, auto_df):
        """BUG-FAC-1: the two facets must not hold identical bars."""
        tops = self._facet_histograms(dr_module, auto_df)
        assert tops[0] != tops[1], (
            "both facets hold the same histogram, so the aggregate was "
            "recomputed from the global frame rather than each facet's rows"
        )

    def test_a_facets_bars_match_its_own_data(self, dr_module, auto_df):
        """The bars must be the histogram of that facet, not of anything."""
        import numpy as np
        tops = self._facet_histograms(dr_module, auto_df)
        expected = []
        for _key, grp in auto_df.groupby("foreign"):
            arr = grp["mpg"].dropna().to_numpy(dtype=float)
            edges, ymode = dr_module.GlyphMapper._histogram_grid(arr, {})
            counts, _ = np.histogram(arr, bins=edges)
            expected.append(
                [float(v) for v in
                 dr_module._histogram_heights(counts, edges, ymode)])
        for want in expected:
            assert any(
                len(want) == len(got)
                and all(abs(a - b) < 1e-9 for a, b in zip(want, got))
                for got in tops), (
                f"no facet's bars match the histogram of its own rows: "
                f"wanted {want[:4]}..., got {[t[:4] for t in tops]}"
            )


class TestServerFilterOrClauses(helpers_of(_src.TestServerFilterOrClauses)):
    def test_single_filter_still_works(self, dr_module, auto_df):
        """BUG-FILT-OR-1a: single filter spec produces one widget in generated code."""
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "", "filter": "foreign, type(dropdown)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            }
        )
        src = _build_app(dr_module, auto_df, spec)
        assert "foreign" in src, "single filter var must appear in generated source"

    def test_pipe_separated_two_filters_both_appear(self, dr_module, auto_df):
        """BUG-FILT-OR-1b: two filters joined with || must both appear in generated code."""
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown) || weight, type(range)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            }
        )
        src = _build_app(dr_module, auto_df, spec)
        assert "foreign" in src, "first || filter var must appear in generated source"
        assert "weight" in src, "second || filter var must appear in generated source"

    def test_pipe_separated_filter_specs_count(self, dr_module, auto_df):
        """BUG-FILT-OR-1c: two filters joined with || must produce two _filter_specs entries."""
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown) || weight, type(range)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            }
        )
        src = _build_app(dr_module, auto_df, spec)
        # Count filter spec entries: each produces a {'var':..., 'type':...} dict
        import ast as _ast
        count = src.count("_filter_specs")
        # At minimum the definition must appear once and reference both vars
        assert src.count("'foreign'") >= 1, "foreign must appear in _filter_specs definition"
        assert src.count("'weight'") >= 1, "weight must appear in _filter_specs definition"

    def test_semicolon_separated_still_works(self, dr_module, auto_df):
        """BUG-FILT-OR-1d: legacy semicolon separator must still produce both widgets."""
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown);weight, type(range)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            }
        )
        src = _build_app(dr_module, auto_df, spec)
        assert "foreign" in src, "first ; filter var must appear in generated source"
        assert "weight" in src, "second ; filter var must appear in generated source"

    def test_three_filters_all_appear(self, dr_module, auto_df):
        """BUG-FILT-OR-1e: three filters joined with || must all appear in generated code."""
        spec = _make_spec_json(
            graphs=[{"plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                                "options": {}}],
                     "graph_options": {"name": "g1"}}],
            build_options={
                "layout": "auto", "link": "",
                "filter": "foreign, type(dropdown) || weight, type(range) || mpg, type(range)",
                "theme": "default", "title": "T", "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            }
        )
        src = _build_app(dr_module, auto_df, spec)
        assert "foreign" in src, "first filter var must appear"
        assert "weight" in src, "second filter var must appear"
        assert "'mpg'" in src, "third filter var must appear"


class TestUnsafeTokenRegexWordBoundaries(helpers_of(_src.TestUnsafeTokenRegexWordBoundaries)):
    def test_unsafe_g_uses_word_boundary_not_backspace(self, dr_module, auto_df,
                                                       tmp_path):
        """BUG-REGEX-1a: the served if_expr guard refuses an exact injection
        token but admits a column whose name merely contains one.

        This walked ``src`` for a line holding both ``_UNSAFE_G`` and
        ``compile`` and, on that line, asserted no backspace byte.  The
        served app carries no ``_UNSAFE_G`` at all now -- the guard is the
        shared AST whitelist -- so the loop ran zero times and asserted
        nothing; only ``"_safe_g" in src`` remained, a spelling (WP-24,
        measured 24sep2026: 0 matching lines).  The property BUG-REGEX
        names -- a whole word, not a run of backspaces, and not a substring
        match -- is asked of the served guard itself: it must refuse
        ``eval(...)`` and admit a column literally named ``evaluate``."""
        ns = _ql_app_ns(dr_module, tmp_path, _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }]), auto_df)
        guard = ns["_validate_if_expr"]
        cols = ["mpg", "weight", "evaluate"]
        assert guard("evaluate > 5", cols) is True, (
            "the served guard refused a column named 'evaluate' -- it is "
            "matching 'eval' as a substring, not as a whole word")
        assert guard("eval('1==1')", cols) is False, (
            "the served guard admitted eval(...)")
        assert guard("__import__('os')", cols) is False

    def test_unsafe_g_blocks_bare_eval(self, dr_module, auto_df, tmp_path):
        """BUG-REGEX-1b: the served guard REFUSES an eval(...) if_expr -- the
        graph draws every row and warns skipped -- and ADMITS a real one.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies whether the qualifier ran or not (WP-24, measured
        24sep2026).  A drawn-rows check alone cannot tell a guard refusal
        from a query that raised (both leave the rows unfiltered and warn),
        so the served guard's own verdict on the eval expression is read too
        -- False, refused before query -- as the function-plot security tests
        read theirs.  The control, a valid ``foreign == 1``, is admitted and
        draws its 16 rows: the guard is not simply refusing everything."""
        ns = _ql_app_ns(dr_module, tmp_path, _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }]), auto_df)
        cols = list(auto_df.columns)
        assert ns["_validate_if_expr"]("eval('1==1')", cols) is False, (
            "the served guard admitted eval(...); only a query error would "
            "then keep it from running")

        def _served(if_expr):
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1", "if_expr": if_expr},
            }])
            doc, warned = _ql_served(dr_module, tmp_path, spec, auto_df)
            (_fig, r), = _glyph_layers(doc.roots)
            return len(_drawn_values(r, "weight")), warned

        drawn, warned = _served("eval('1==1')")
        assert drawn == len(auto_df) and [m for m in warned if "skipped" in m], (
            drawn, warned)
        control, cwarned = _served("foreign == 1")
        assert control == int((auto_df["foreign"] == 1).sum()), control
        assert not [m for m in cwarned if "skipped" in m], cwarned

    def test_unsafe_g_allows_evaluate_variable_name(self, dr_module, auto_df,
                                                    tmp_path):
        """BUG-REGEX-1c: _UNSAFE_G must NOT block variable names containing 'eval' as substring.

        With backspace chars instead of word boundaries, 'evaluate' would not be blocked
        (backspace-eval-backspace doesn't match 'evaluate'). With real \\b, 'evaluate'
        is also not blocked because the 'e' after 'eval' prevents the word-boundary match.
        Both scenarios should allow 'evaluate' as a valid column name in df.query.

        This compiled a pattern typed into the test itself and asked THAT the
        question, so it passed whatever the product's guard did (WP-24).  The
        served app's own guard is asked instead -- _validate_if_expr from the
        app's namespace, as BUG-REGEX-1a reads it -- and the qualifier is run
        end to end through df.query: a served graph ``if evaluate > 5`` over
        data holding an ``evaluate`` column draws exactly the rows it selects,
        with no "skipped" warning, while ``eval('1==1')`` is still refused."""
        df = auto_df.assign(evaluate=np.arange(len(auto_df), dtype=float))
        spec = _ql_spec("evaluate > 5")
        guard = _ql_app_ns(dr_module, tmp_path, spec, df)["_validate_if_expr"]
        cols = list(df.columns)
        assert guard("evaluate > 5", cols) is True, (
            "the served guard refused a column named 'evaluate'")
        assert guard("eval('1==1')", cols) is False, (
            "the served guard admitted eval(...)")
        doc, warned = _ql_served(dr_module, tmp_path, spec, df)
        want = sorted(df.loc[df["evaluate"] > 5, "weight"])
        assert 0 < len(want) < len(df)
        assert _ql_scatter(doc.roots)[1] == want, (
            "the served graph did not draw exactly the rows `evaluate > 5' "
            "selects")
        assert not [m for m in warned if "skipped" in m], warned

    @pytest.mark.parametrize("given,kept", [
        ("eval", False), ("exec", False), ("open, total", False),
        ("getattr", False),
        ("evaluate", True), ("execution", True), ("reopened", True),
        ("x_open", True),
    ])
    def test_the_unsafe_by_words_match_only_whole_words_in_both_modes(
            self, dr_module, auto_df, tmp_path, given, kept):
        """BUG-REGEX-1d: by()'s injection words are refused as whole words
        only, by the renderer's _dash_parse_by and by the served app's copy
        -- whose pattern the app writes out again, which is where the
        backspace bytes of BUG-REGEX lived: a pattern of backspaces refuses
        nothing, and one without word boundaries refuses `evaluate'.

        This read the generated app's text for the pattern's spelling; the
        spelling was right while nothing asked the pattern a question.  No
        other test hands by() a whole injection word, or a name holding one
        (WP-24 scan)."""
        ns = _ql_app_ns(dr_module, tmp_path, _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }], build_options={"layout": "auto", "registry": "g1"}), auto_df)
        want = given.split(",")[0].strip() if kept else ""
        saved = dr_module._dash_parse_by(given)[0]
        served = ns["_dash_parse_by"](given)[0]
        assert (saved, served) == (want, want), (
            f"by({given}): saved read {saved!r}, served read {served!r}; "
            f"want {want!r}")


class TestBug21ExcludeSemantics(helpers_of(_src.TestBug21ExcludeSemantics)):
    def test_generated_source_compiles(self, dr_module, auto_df):
        """BUG-21a: Generated server app with two filter widgets must compile."""
        spec = self._make_server_spec_two_widgets()
        source = _build_app(dr_module, auto_df, spec)
        try:
            compile(source, "<generated>", "exec")
        except SyntaxError as exc:
            pytest.fail(f"Generated server app has syntax error: {exc}")

    @pytest.mark.parametrize("moved", ["the_widget_that_excludes_g1",
                                       "the_widget_that_excludes_nothing"])
    def test_a_move_skips_only_the_graphs_its_own_widget_excludes(
            self, dr_module, auto_df, tmp_path, moved):
        """BUG-21b/c/d: the graphs a move leaves alone are the MOVED widget's
        exclude() list -- not every widget's.

        These read the generated app for the parameter name `_trig_widget',
        for the absence of a loop that unioned the lists, and for the
        per-widget wiring call.  Every served exclude test had ONE widget,
        where the moved widget's list and the union are the same list, so
        nothing could tell (WP-24 scan).  Here widget A excludes g1 and
        widget B excludes nothing: moving B must narrow both graphs, and
        moving A must narrow g2 alone.
        """
        from bokeh.models import GlyphRenderer, Plot, RangeSlider, Select
        spec = self._make_server_spec_two_widgets()
        doc, _ = _ql_served(dr_module, tmp_path, spec, auto_df)

        def _rows():
            out = {}
            for root in doc.roots:
                for fig in root.select({"type": Plot}):
                    n = [len(r.data_source.data["weight"])
                         for r in drawn_renderers(fig)
                         if isinstance(r, GlyphRenderer)
                         and type(r.glyph).__name__ == "Scatter"]
                    if n:
                        out[fig.title.text if fig.title else ""] = n[0]
            return out

        def _fire(w, value):
            w.value = value
            for key in ("value", "value_throttled"):
                for cb in list(w._callbacks.get(key, [])):
                    cb("value", None, value)

        n = len(auto_df)
        assert _rows() == {"G1": n, "G2": n}, _rows()
        if moved == "the_widget_that_excludes_g1":
            w = [m for root in doc.roots for m in root.select({"type": Select})]
            assert len(w) == 1, w
            pick = [v for v, lab in w[0].options if lab == "1"]
            _fire(w[0], pick[0])
            kept = int((auto_df["foreign"] == 1).sum())
            want = {"G1": n, "G2": kept}
        else:
            w = [m for root in doc.roots
                 for m in root.select({"type": RangeSlider})]
            assert len(w) == 1, w
            lo = float(auto_df["mpg"].median())
            hi = float(auto_df["mpg"].max())
            _fire(w[0], (lo, hi))
            kept = int(((auto_df["mpg"] >= lo) & (auto_df["mpg"] <= hi)).sum())
            want = {"G1": kept, "G2": kept}
        assert 0 < kept < n
        assert _rows() == want, (
            f"after moving {moved.replace('_', ' ')}: {_rows()}, want {want}")

    def test_excluding_widget_skips_target_graph(self, dr_module, auto_df):
        """BUG-21e: Widget with exclude(g1) must have _dash_exclude=['g1'];
        widget without exclude() must have empty _dash_exclude.
        Filter specs are separated by '||' (Mata-joined format).
        """
        from bokeh.models import Select, RangeSlider
        from bokeh.document import Document

        # widget_a (foreign, dropdown) excludes g1
        # widget_b (weight, range) excludes nothing
        spec = _make_spec_json(
            graphs=[
                {
                    "plots": [{"type": "scatter", "yvar": "mpg",
                               "xvar": "weight", "options": {}}],
                    "graph_options": {"name": "g1", "title": "G1"},
                },
            ],
            build_options={
                "layout": "auto", "link": "",
                # "||" is the Mata-joined separator for multiple filter specs
                "filter": "foreign, type(dropdown), exclude(g1) || weight, type(range)",
                "theme": "default", "title": "", "subtitle": "",
                "registry": "g1",
                "mode": "server", "port": "5006",
            },
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)

            app_mod = load_app(out_f.name, "_bug21_app", draw=False)

            doc = Document()
            app_mod.make_document(doc)

            # Find filter widgets by traversing all doc models
            all_models = list(doc.models)
            widget_a = next(
                (m for m in all_models
                 if isinstance(m, Select) and getattr(m, '_dash_var', '') == 'foreign'),
                None,
            )
            widget_b = next(
                (m for m in all_models
                 if isinstance(m, RangeSlider) and getattr(m, '_dash_var', '') == 'weight'),
                None,
            )

            assert widget_a is not None, (
                "widget_a (foreign dropdown) not found in generated app models"
            )
            assert widget_b is not None, (
                "widget_b (weight range slider) not found in generated app models"
            )

            # Verify exclude semantics
            excl_a = getattr(widget_a, '_dash_exclude', [])
            excl_b = getattr(widget_b, '_dash_exclude', [])
            assert 'g1' in excl_a, (
                f"widget_a (foreign) must have _dash_exclude=['g1'], got {excl_a!r}"
            )
            assert 'g1' not in excl_b, (
                f"widget_b (weight) must NOT exclude g1, got {excl_b!r}"
            )
        finally:
            os.unlink(spec_path)
            os.unlink(data_path)
            os.unlink(out_f.name)


class TestBug22MultiLayerSources(helpers_of(_src.TestBug22MultiLayerSources)):
    def test_generated_source_compiles(self, dr_module, auto_df):
        """BUG-22a: Generated server app with two-layer graph must compile."""
        spec = self._make_two_layer_spec()
        source = _build_app(dr_module, auto_df, spec)
        try:
            compile(source, "<generated>", "exec")
        except SyntaxError as exc:
            pytest.fail(f"Generated server app has syntax error: {exc}")

    def test_graph_sources_stores_list(self, dr_module, auto_df):
        """BUG-22b: graph_sources[gname] must be a list of CDS objects for a multi-layer graph."""
        spec = self._make_two_layer_spec()
        source = _build_app(dr_module, auto_df, spec)
        # The generated code must use list-append semantics for graph_sources
        assert "graph_sources[gname] = []" in source or \
               "graph_sources[gname].append(" in source, (
            "BUG-22: Generated code must initialise graph_sources[gname] as a list "
            "and append each layer's CDS"
        )

    def test_filter_cb_iterates_list_of_sources(self, dr_module, auto_df):
        """BUG-22c: Filter callback must iterate over srcs list, not a single src."""
        spec = self._make_two_layer_spec()
        source = _build_app(dr_module, auto_df, spec)
        # The filter callback section (between _all_sources loop markers) must iterate srcs
        assert "for src in srcs:" in source or "for gname, srcs in _all_sources.items():" in source, (
            "BUG-22c: Filter callback must unpack list of sources per gname"
        )

    def test_two_layer_graph_make_document(self, dr_module, auto_df):
        """BUG-22d: make_document draws BOTH layers of the two-layer graph.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies with one layer, or none (WP-24, measured 24sep2026).
        BUG-22 was graph_sources keeping only the last layer, so the check
        that matters is that the served graph draws its scatter AND its line,
        each from a source of all 30 rows -- and the foreign dropdown."""
        from bokeh.models import Select
        spec = self._make_two_layer_spec()
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_bug22_app")
        layers = _glyph_layers(doc.roots)
        assert sorted(type(r.glyph).__name__ for _f, r in layers) == \
            ["Line", "Scatter"], layers
        assert all(len(_drawn_values(r, "weight")) == len(auto_df)
                   for _f, r in layers)
        assert [w.title for w in doc.select({"type": Select})] == ["foreign"]

    def test_filter_callback_updates_all_layer_sources(self, dr_module, auto_df):
        """BUG-22e: Filter callback invocation on a 2-layer graph must not raise.
        Verifies that the generated filter callback correctly handles the list-of-sources
        structure for graph_sources[gname] when updating data after a filter change.
        """
        from bokeh.document import Document
        from bokeh.models import Select

        spec = self._make_two_layer_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)

            app_mod = load_app(out_f.name, "_bug22e_app", draw=False)

            doc = Document()
            app_mod.make_document(doc)

            # Find the filter widget (Select for 'foreign') and trigger its callback
            # to verify the callback handles the list-of-sources structure without error.
            all_models = list(doc.models)
            filter_widget = next(
                (m for m in all_models
                 if isinstance(m, Select) and getattr(m, '_dash_var', '') == 'foreign'),
                None,
            )
            assert filter_widget is not None, (
                "foreign Select filter widget not found in generated 2-layer app"
            )

            # Simulate a filter change — this must not raise even for a 2-layer graph
            old_val = filter_widget.value
            new_val = next(
                (v for v in filter_widget.options if v != 'All'),
                'All',
            )
            try:
                # Manually invoke all on_change callbacks that were registered
                for cb_desc in filter_widget._callbacks.get('value', []):
                    cb_desc('value', old_val, new_val)
            except Exception as exc:
                pytest.fail(
                    f"BUG-22e: Filter callback raised on 2-layer graph: {exc!r}"
                )
        finally:
            os.unlink(spec_path)
            os.unlink(data_path)
            os.unlink(out_f.name)


class TestServerFilterPreservesDerivedColumns(helpers_of(_src.TestServerFilterPreservesDerivedColumns)):
    @pytest.mark.parametrize("opts,column", [
        # G1 (WP-28): the marker-label column is named under the __dash
        # prefix now (dr._DASH_MLABEL_PREFIX + "foreign").
        ({"mlabel": "foreign"}, "__dash_mlabel_foreign"),
        # WP-29 P0.16: the colour column is named under __dash_cvar, one
        # per layer; None here is resolved to the Scatter's colour field.
        ({"colorvar": "foreign", "colordiscrete": "colordiscrete"}, None),
    ], ids=["marker_labels", "colour_bins"])
    def test_a_derived_column_keeps_each_kept_rows_value_after_a_move(
            self, dr_module, auto_df, tmp_path, opts, column):
        """BUG-32-1a/1b: a column the layer source derives -- the marker-label
        text, the colour bin -- is not a frame column, so after a filter
        move it is taken from the pre-move snapshot, row by row: every kept
        row keeps its own value, and every column keeps one value per row.

        These read the generated app for the snapshot's NAME.  The one
        behavioural BUG-32 test (below) uses jitter, whose offsets now live
        in a source that is redrawn rather than snapshot-subset, so nothing
        moved a filter under a layer that carries such a column (WP-24
        scan)."""
        import warnings as _w
        from bokeh.models import GlyphRenderer, Plot, RangeSlider
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": dict(opts), "if_expr": "", "in_expr": ""}],
            "graph_options": {"name": "g1"},
            "if_expr": "", "in_expr": "",
        }], build_options={
            "layout": "auto", "link": "", "filter": "price, type(range)",
            "theme": "", "title": "", "subtitle": "", "registry": "g1",
            "level": "95", "formats": {}})
        labels = ({"origin": {"0": "Domestic", "1": "Foreign"}},
                  {"foreign": "origin"})
        doc, _ = _ql_served(dr_module, tmp_path, spec, auto_df, labels)
        if column is None:
            import colour_bins as cb
            (rend,) = [r for r in cb.colour_renderers(doc)
                       if type(r.glyph).__name__ == "Scatter"]
            column = cb.colour_field(rend)

        def _layer():
            found = [r.data_source for root in doc.roots
                     for fig in root.select({"type": Plot})
                     for r in drawn_renderers(fig)
                     if isinstance(r, GlyphRenderer)
                     and type(r.glyph).__name__ == "Scatter"
                     # Flipped (WP-42 CV-7): the layer's hidden legend
                     # proxy shares its source and is not the layer
                     # (drawn_renderers drops it).
                     and column in r.data_source.data]
            assert len(found) == 1, found
            return found[0]

        before = dict(_layer().data)
        value_of = dict(zip([int(i) for i in before["index"]],
                            list(before[column])))
        assert len(set(value_of.values())) > 1, value_of
        w = [m for root in doc.roots for m in root.select({"type": RangeSlider})]
        assert len(w) == 1, w
        lo = float(auto_df["price"].median())
        hi = float(auto_df["price"].max())
        w[0].value = (lo, hi)
        with _w.catch_warnings(record=True) as caught:
            _w.simplefilter("always")
            for key in ("value", "value_throttled"):
                for cb in list(w[0]._callbacks.get(key, [])):
                    cb("value", None, (lo, hi))
        after = dict(_layer().data)
        kept = [int(i) for i in auto_df.index[
            (auto_df["price"] >= lo) & (auto_df["price"] <= hi)]]
        assert 0 < len(kept) < len(auto_df)
        assert not [str(m.message) for m in caught
                    if "same length" in str(m.message)], caught
        assert {k: len(v) for k, v in after.items()} == \
            {k: len(kept) for k in after}, (
            f"after the move the columns hold "
            f"{ {k: len(v) for k, v in after.items()} } values; "
            f"{len(kept)} rows are kept")
        assert sorted(int(i) for i in after["index"]) == kept
        assert [after[column][j] for j in range(len(kept))] == \
            [value_of[int(i)] for i in after["index"]], (
            f"{column} lost its rows' own values after the move")
        if column == "__dash_mlabel_foreign":
            assert set(after[column]) <= {"Domestic", "Foreign"}, after[column]

    def test_generated_callback_handles_index_column(self, dr_module, auto_df):
        """BUG-32-1c: generated callback must repopulate 'index' from _gdf.index, not blank it."""
        spec = self._make_jitter_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            src = builder._generate_app_source(5006)
            # Must have special handling for 'index' column
            assert "col == 'index'" in src or "_src_idx" in src, (
                "generated callback must handle 'index' column specially "
                "(repopulate from _gdf.index, not blank it)"
            )
        finally:
            for _p in (spec_path, data_path):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_make_document_with_filter_does_not_raise(self, dr_module, auto_df):
        """BUG-32-1d: make_document draws the jittered scatter and its derived
        offset columns for every row.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies whether the jitter columns were built or not (WP-24,
        measured 24sep2026).  jitter() adds the derived __dash_xjit/__dash_yjit that
        BUG-32 could blank; the served scatter must carry both, one value per
        row, over all 30 rows, and the foreign dropdown."""
        from bokeh.document import Document
        from bokeh.models import Select
        spec = self._make_jitter_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)
            app_mod = load_app(out_f.name, "_bug32_app", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            (_fig, r), = _glyph_layers(doc.roots)
            assert type(r.glyph).__name__ == "Scatter"
            data = r.data_source.data
            # G1 (WP-28): the jitter columns are named under the __dash prefix.
            assert {dr_module._DASH_JITTER_X, dr_module._DASH_JITTER_Y} \
                <= set(data), (
                f"jitter's derived columns are missing: {sorted(data)}")
            assert {len(v) for v in data.values()} == {len(auto_df)}, (
                "every column, jitter's included, must hold one value per row")
            assert [w.title for w in doc.select({"type": Select})] == ["foreign"]
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_filter_callback_preserves_derived_column_length(self, dr_module, auto_df):
        """BUG-32-1e: after filter callback fires, derived columns must match data column lengths."""
        import warnings
        from bokeh.document import Document
        from bokeh.models import Select
        spec = self._make_jitter_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)
            app_mod = load_app(out_f.name, "_bug32e_app", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            # Find filter widget and trigger it
            from bokeh.models import GlyphRenderer
            all_models = list(doc.models)
            fw = next(
                (m for m in all_models
                 if isinstance(m, Select) and getattr(m, "_dash_var", "") == "foreign"),
                None,
            )
            # This returned green when the widget was missing.  It is built
            # (measured 24sep2026); a missing one is a failure.
            assert fw is not None, "the foreign filter widget was not built"
            srcs = [m.data_source for m in drawn_renderers(all_models)
                    if isinstance(m, GlyphRenderer)
                    and type(m.glyph).__name__ == "Scatter"]
            assert len(srcs) == 1, srcs
            non_all = [v for v, _l in fw.options if v != "__all__"]
            assert non_all, fw.options
            new_val = non_all[0]
            want = int((auto_df["foreign"] == float(new_val)).sum())
            # The callback reads the widget's value, not its arguments: the
            # value itself is set, as a browser sets it.  Called by hand with
            # a new value, it refiltered on the unchanged "All".
            with warnings.catch_warnings(record=True) as w_list:
                warnings.simplefilter("always")
                fw.value = new_val
            lengths = {k: len(v) for k, v in srcs[0].data.items()}
            # G1 (WP-28): the jitter columns are named under the __dash prefix.
            assert {dr_module._DASH_JITTER_X, dr_module._DASH_JITTER_Y} \
                <= set(lengths), lengths
            assert set(lengths.values()) == {want}, (
                "BUG-32: after foreign=%s every column, derived ones "
                "included, must hold the %d rows kept; got %r"
                % (new_val, want, lengths))
            length_warnings = [w for w in w_list
                                if "same length" in str(w.message).lower()]
            assert not length_warnings, (
                "BUG-32: filter callback must not produce 'columns must be of the same "
                f"length' warnings after fix; got: {length_warnings}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass


class TestServerFilterReappliesGraphQualifiers(helpers_of(_src.TestServerFilterReappliesGraphQualifiers)):
    def test_a_graphs_if_holds_after_a_move(self, dr_module, tmp_path):
        """BUG-33, the `if' half: after a filter move the served graph still
        draws only the rows its own `if' selects, of those the move keeps.

        Replaces BUG-33-1a and 1b, which asserted that the names
        _graph_qualifiers and _gquals appeared in the generated app.  A
        callback that never reapplies the qualifier still carries both
        names: with the reapplication removed (WP-24 mutation cb4) both
        passed, and this fails."""
        df = self._ordered_frame()
        doc, _ = _ql_served(dr_module, tmp_path,
                            self._ordered_spec(if_expr="foreign == 1"), df)
        assert self._drawn(doc) == sorted(df.loc[df["foreign"] == 1,
                                                 "weight"])
        self._move_range(doc, 3500.0, 5000.0)
        want = sorted(df.loc[(df["foreign"] == 1) & (df["price"] >= 3500.0)
                             & (df["price"] <= 5000.0), "weight"])
        assert 0 < len(want) < int((df["foreign"] == 1).sum())
        assert self._drawn(doc) == want, (
            f"after the move the served graph drew x={self._drawn(doc)}; "
            f"the rows with foreign == 1 that the range keeps are x={want}")

    def test_make_document_with_qualified_graph_does_not_crash(self, dr_module, auto_df):
        """BUG-33-1c: make_document draws only the graph's if_expr rows.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies whether the qualifier was applied or not (WP-24, measured
        24sep2026).  The served graph (if foreign==1) must draw the 16
        foreign rows; the control, the same graph with no qualifier, draws
        all 30, so the reader sees the qualifier do the reducing."""
        from bokeh.document import Document
        spec = self._make_qualified_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)
            app_mod = load_app(out_f.name, "_bug33_app", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            (_fig, r), = _glyph_layers(doc.roots)
            assert len(_drawn_values(r, "weight")) == \
                int((auto_df["foreign"] == 1).sum()), (
                "the served graph did not restrict to its if foreign==1 rows")
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass
        # Control: the same graph with no qualifier draws every row.
        plain = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        _doc, (control,) = _exec_doc(dr_module, auto_df, plain, "_bug33_ctl")
        assert len(_drawn_values(control, "weight")) == len(auto_df)

    def test_filter_callback_does_not_reintroduce_qualified_out_rows(self, dr_module, auto_df):
        """BUG-33-1d: filter callback must not expand qualified graph source beyond if_expr rows.

        This had never checked anything.  It filtered on rep78, which the
        fixture data does not carry -- "dash: filter(rep78): the variable is
        not in the data; no widget was built" -- and returned green when the
        widget was missing; the module-level graph_sources it read next is
        empty too (both measured 24sep2026).  The data now carries rep78,
        the source is found in the document, and the widget's value is set
        as a browser sets it: the callback reads the value, not its
        arguments.
        """
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer, Select
        df = auto_df.assign(
            rep78=(np.arange(len(auto_df)) % 5 + 1).astype(float))
        spec = self._make_qualified_spec()
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name, port=5006)
            app_mod = load_app(out_f.name, "_bug33d_app", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            all_models = list(doc.models)
            # Find filter widget for rep78
            fw = next(
                (m for m in all_models
                 if isinstance(m, Select) and getattr(m, "_dash_var", "") == "rep78"),
                None,
            )
            assert fw is not None, "the rep78 filter widget was not built"
            g1_srcs = [m.data_source for m in drawn_renderers(all_models)
                       if isinstance(m, GlyphRenderer)
                       and type(m.glyph).__name__ == "Scatter"]
            assert len(g1_srcs) == 1, g1_srcs
            g1_src = g1_srcs[0]
            qualified = df["foreign"] == 1
            # The qualifier applies from the start ...
            assert len(g1_src.data["mpg"]) == int(qualified.sum())
            # ... and is reapplied when a filter moves: rep78 == 2 among
            # the foreign cars, not among all of them.
            want = int((qualified & (df["rep78"] == 2)).sum())
            assert want != int((df["rep78"] == 2).sum()), (
                "the data cannot tell a reapplied qualifier from a lost one")
            fw.value = "2"
            assert len(g1_src.data["mpg"]) == want, (
                f"BUG-33: rep78 == 2 left {len(g1_src.data['mpg'])} rows in g1; "
                f"{want} of them satisfy the graph's `if foreign == 1'")
            # "All" is the full qualified set again, never the whole data.
            fw.value = "__all__"
            assert len(g1_src.data["mpg"]) == int(qualified.sum()), (
                "BUG-33: choosing All brought back rows the graph's qualifier "
                "excludes")
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try:
                    os.unlink(_p)
                except OSError:
                    pass

    def test_a_graphs_in_counts_observations_after_a_move(
            self, dr_module, tmp_path):
        """BUG-33, the `in' half: after a filter move the graph's `in 3/8'
        still names observations 3 to 8 of the data, as twoway and the
        initial draw read it -- not the 3rd to 8th rows the move left.

        Measured 24sep2026 (WP-24): the served callback applied the graph's
        `in' with its own iloc over the FILTERED frame, so moving price to
        3500..5000 drew the rows at x = 2350..2600 where observations 3..8
        that the range keeps are x = 2250, 2300, 2350."""
        df = self._ordered_frame()
        doc, _ = _ql_served(dr_module, tmp_path,
                            self._ordered_spec(in_expr="3/8"), df)
        assert self._drawn(doc) == [2100.0, 2150.0, 2200.0, 2250.0,
                                    2300.0, 2350.0]
        self._move_range(doc, 3500.0, 5000.0)
        obs = df.iloc[2:8]
        want = sorted(obs.loc[(obs["price"] >= 3500.0)
                              & (obs["price"] <= 5000.0), "weight"])
        assert want == [2250.0, 2300.0, 2350.0]
        assert self._drawn(doc) == want, (
            f"after the move the served graph drew x={self._drawn(doc)}; "
            f"observations 3..8 that the range keeps are x={want}")

    @pytest.mark.parametrize("qual", [
        {"in_expr": "3/12"},
        {"if_expr": "mpg >= 16"},
    ], ids=["in", "if"])
    def test_a_by_panels_qualifier_holds_after_a_move(
            self, dr_module, tmp_path, qual):
        """BUG-33 in a by() graph: after a move every panel still draws the
        rows of its own level that the graph's qualifier and the move both
        keep.  The callback finds a panel's qualifier through
        _gfac_to_orig (panel name -> graph name); no unlinked move reached
        that lookup before (WP-24), and `in' counts observations of the
        data, not rows of a panel."""
        from bokeh.models import GlyphRenderer, Plot
        df = self._ordered_frame()
        spec = self._ordered_spec(**qual)
        spec["graphs"][0]["graph_options"]["by"] = "foreign"
        doc, _ = _ql_served(dr_module, tmp_path, spec, df)

        def panels():
            out = []
            for root in doc.roots:
                for fig in root.select({"type": Plot}):
                    xs = sorted(float(v) for r in drawn_renderers(fig)
                                if isinstance(r, GlyphRenderer)
                                and type(r.glyph).__name__ == "Scatter"
                                for v in r.data_source.data["weight"])
                    if xs:
                        out.append(xs)
            return sorted(out)

        if "in_expr" in qual:
            owned = df.iloc[2:12]
        else:
            owned = df[df["mpg"] >= 16]

        def want(rows):
            return sorted(sorted(rows.loc[rows["foreign"] == lvl, "weight"])
                          for lvl in (0.0, 1.0))

        assert panels() == want(owned)
        self._move_range(doc, 3500.0, 4200.0)
        kept = owned[(owned["price"] >= 3500.0) & (owned["price"] <= 4200.0)]
        assert 0 < len(kept) < len(owned)
        assert panels() == want(kept), (
            f"after the move the panels drew {panels()}; the rows of each "
            f"level the qualifier and the range keep are {want(kept)}")

    def test_a_qualifier_too_deep_to_parse_does_not_break_a_move(
            self, dr_module, tmp_path):
        """CLAUDE.md rule 18, resource exhaustion: a graph qualifier the
        whitelist cannot even parse is refused at the first draw (WP-20)
        and must be refused again after a move -- the move still applies.

        Measured 24sep2026 (WP-24): the callback's own whitelist caught
        SyntaxError only, so 50,000 `~' raised MemoryError ("Parser stack
        overflowed") out of the callback on every move, and the move never
        reached the graph: it kept all 20 rows where the range keeps 15."""
        df = self._ordered_frame()
        doc, warned = _ql_served(dr_module, tmp_path, self._ordered_spec(
            if_expr="~" * 50000 + "foreign"), df)
        assert [m for m in warned if "skipped" in m], warned
        assert len(self._drawn(doc)) == len(df)
        self._move_range(doc, 3500.0, 5000.0)
        want = sorted(df.loc[(df["price"] >= 3500.0)
                             & (df["price"] <= 5000.0), "weight"])
        assert self._drawn(doc) == want, (
            f"after the move the served graph drew {len(self._drawn(doc))} "
            f"rows; the range keeps {len(want)}")

    def test_an_in_bound_too_long_for_int_does_not_break_a_move(
            self, dr_module, tmp_path):
        """CLAUDE.md rule 18, resource exhaustion: an `in' bound of 5,000
        digits reads as past the data's end at the first draw (WP-20's
        bound) and must read so again after a move.

        Measured 24sep2026 (WP-24): the callback's own int() raised
        ValueError ("Exceeds the limit (4300 digits) for integer string
        conversion") out of every move, while the first draw drew
        observations 3 to 20."""
        df = self._ordered_frame()
        doc, _ = _ql_served(dr_module, tmp_path, self._ordered_spec(
            in_expr="3/" + "9" * 5000), df)
        assert self._drawn(doc) == sorted(df["weight"].iloc[2:])
        self._move_range(doc, 3500.0, 5000.0)
        obs = df.iloc[2:]
        want = sorted(obs.loc[(obs["price"] >= 3500.0)
                              & (obs["price"] <= 5000.0), "weight"])
        assert self._drawn(doc) == want, (
            f"after the move the served graph drew {len(self._drawn(doc))} "
            f"rows; observations 3 on that the range keeps are {len(want)}")

    def test_the_filter_callback_does_not_run_a_hostile_qualifier(
            self, dr_module, auto_df, tmp_path):
        """BUG-33-1e: the qualifier the served filter callback applies again
        after a move passes the callback's whitelist before DataFrame.query.

        This asserted that the whitelist's NAME appeared in the generated
        app.  The callback's whitelist was then emitted text of its own, not
        the shared _validate_if_expr; since WP-24 the callback reads the
        qualifier through _dash_layer_frame, as the first draw does.  Either
        way a name in the source proves nothing about the route the
        callback takes, so running the callback is the only proof that it
        guards.  The build refuses this qualifier and warns; the raw text
        still travels with the graph to the callback.  The payload is one
        pandas' python engine runs by itself -- measured, it resolves @os
        from the calling module and calls os.system -- so only dash's guard
        stands between the qualifier and a shell.  CLAUDE.md rule 18,
        injection.
        """
        from bokeh.models import GlyphRenderer, Plot, RangeSlider
        marker = os.path.join(str(tmp_path), "BUG33_RAN")
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
            "if_expr": "@os.system('touch %s') == 0" % marker,
        }], build_options={
            "layout": "auto", "link": "", "filter": "price, type(range)",
            "theme": "", "title": "", "subtitle": "", "registry": "g1",
            "level": "95", "formats": {}})
        doc, warned = _ql_served(dr_module, tmp_path, spec, auto_df)
        assert not os.path.exists(marker), "the build ran the qualifier"
        assert [m for m in warned if "skipped" in m], warned
        sliders = [m for root in doc.roots
                   for m in root.select({"type": RangeSlider})]
        assert len(sliders) == 1, sliders
        w = sliders[0]
        lo = float(auto_df["price"].quantile(0.25))
        hi = float(auto_df["price"].max())
        w.value = (lo, hi)
        for key in ("value", "value_throttled"):
            for cb in list(w._callbacks.get(key, [])):
                cb("value", None, (lo, hi))
        assert not os.path.exists(marker), (
            "the served filter callback handed the qualifier to "
            "DataFrame.query, which ran it")
        kept = sorted(float(v) for v in auto_df.loc[
            (auto_df["price"] >= lo) & (auto_df["price"] <= hi), "weight"])
        drawn = sorted(float(v) for root in doc.roots
                       for fig in root.select({"type": Plot})
                       for r in drawn_renderers(fig)
                       if isinstance(r, GlyphRenderer)
                       and type(r.glyph).__name__ == "Scatter"
                       for v in r.data_source.data["weight"])
        assert 0 < len(kept) < len(auto_df)
        assert drawn == kept, (
            "after the move the refused qualifier must leave the rows the "
            f"range keeps: drew {len(drawn)}, the range keeps {len(kept)}")


class TestServerDropdownDistinctValues(helpers_of(_src.TestServerDropdownDistinctValues)):
    def test_generated_code_uses_dunder_all_sentinel(self, dr_module, auto_df):
        """BUG-DROPDOWN-1a: generated opts sentinel must be '__all__' not 'All'."""
        src = self._get_generated_source(dr_module, auto_df)
        assert "'__all__'" in src or '"__all__"' in src, (
            "Generated server code must use '__all__' as the sentinel value "
            "for the 'All' dropdown option to avoid colliding with real data values"
        )

    def test_generated_code_uses_tuple_options(self, dr_module, auto_df):
        """BUG-DROPDOWN-1b: generated Select options must be (raw, label) tuples."""
        src = self._get_generated_source(dr_module, auto_df)
        # Old broken pattern: options=[o[1] for o in opts]  (labels only)
        assert "options=[o[1] for o in opts]" not in src, (
            "Generated server code must NOT use labels-only options list; "
            "use (value, label) tuples so raw values are widget option keys."
        )

    def test_generated_callback_checks_dunder_all_sentinel(self, dr_module, auto_df):
        """BUG-DROPDOWN-1c: generated callback must compare w.value against '__all__'."""
        src = self._get_generated_source(dr_module, auto_df)
        assert ("__all__" in src), (
            "Generated callback must guard on w.value != '__all__' not != 'All'"
        )
        # The old broken pattern
        assert "w.value != 'All'" not in src, (
            "Generated callback must not guard on 'All' — use '__all__' sentinel."
        )

    def test_generated_callback_uses_widget_value_directly(self, dr_module, auto_df):
        """BUG-DROPDOWN-1d: callback must use w.value directly, not opts_map lookup."""
        src = self._get_generated_source(dr_module, auto_df)
        # With tuple options, w.value IS the raw value; no opts_map needed.
        # Old broken pattern: raw_val = raw_map.get(w.value, w.value)
        assert "raw_map.get(w.value" not in src, (
            "Generated callback must not use opts_map to translate label -> raw value; "
            "with tuple options, w.value is already the raw value."
        )

    def test_generated_code_does_not_set_opts_map(self, dr_module, auto_df):
        """BUG-DROPDOWN-1e: generated code must not build _dash_opts_map (redundant)."""
        src = self._get_generated_source(dr_module, auto_df)
        assert "_dash_opts_map" not in src, (
            "Generated server code must not set _dash_opts_map — "
            "with tuple-valued Select options the opts_map reverse lookup is unnecessary."
        )


class TestServerSliderStringFallback(helpers_of(_src.TestServerSliderStringFallback)):
    def test_generated_code_has_numeric_guard_for_range(self, dr_module):
        """BUG-SLIDER-STR-1a: generated code must check numeric dtype before range build."""
        df = self._string_df()
        spec = self._make_slider_string_spec("range")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            src = builder._generate_app_source(5006)
            assert (
                "is_numeric_dtype" in src or
                "api.types" in src or
                "pd.to_numeric" in src or
                "dtype" in src
            ), (
                "Generated code must guard range filter with a numeric dtype check "
                "to prevent float(df[fvar].min()) from raising ValueError on strings."
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_generated_code_has_numeric_guard_for_slider(self, dr_module):
        """BUG-SLIDER-STR-1b: generated code must check numeric dtype before slider build."""
        df = self._string_df()
        spec = self._make_slider_string_spec("slider")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            src = builder._generate_app_source(5006)
            assert (
                "is_numeric_dtype" in src or
                "api.types" in src or
                "pd.to_numeric" in src or
                "dtype" in src
            ), (
                "Generated code must guard slider filter with a numeric dtype check."
            )
        finally:
            for _p in (spec_path, data_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_generated_server_file_compiles_with_slider_on_string(self, dr_module):
        """BUG-SLIDER-STR-1c: server file with slider on string column must compile."""
        df = self._string_df()
        spec = self._make_slider_string_spec("slider")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False) as out_f:
            out_path = out_f.name
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_path)
            import ast
            with open(out_path) as f:
                src = f.read()
            try:
                ast.parse(src)
            except SyntaxError as exc:
                pytest.fail(
                    f"BUG-SLIDER-STR-1c: generated server file has syntax error: {exc}"
                )
        finally:
            for _p in (spec_path, data_path, out_path):
                try: os.unlink(_p)
                except OSError: pass

    def test_make_document_with_slider_on_string_does_not_raise(self, dr_module):
        """BUG-SLIDER-STR-1d: make_document must not raise ValueError when slider
        targets a string column (must skip/warn rather than crash)."""
        df = self._string_df()
        spec = self._make_slider_string_spec("slider")
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["group"])
        with tempfile.NamedTemporaryFile(suffix=".py", delete=False) as out_f:
            out_path = out_f.name
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_path)
            mod = load_app(out_path, "_test_slider_app", draw=False)
            from bokeh.document import Document
            doc = Document()
            try:
                mod.make_document(doc)
            except ValueError as exc:
                pytest.fail(
                    f"BUG-SLIDER-STR-1d: make_document raised ValueError for "
                    f"slider on string column: {exc!r}"
                )
        finally:
            for _p in (spec_path, data_path, out_path):
                try: os.unlink(_p)
                except OSError: pass


class TestServerByFacetingRespectsQualifiers(helpers_of(_src.TestServerByFacetingRespectsQualifiers)):
    def test_served_panels_hold_the_qualified_rows_the_saved_ones_hold(
            self, dr_module, auto_df):
        """BUG-36-1a, restated: by(foreign) if foreign == 1 -> one panel, both modes."""
        rows = _panel_rows_both_modes(dr_module, auto_df, "foreign == 1", "")
        assert rows["served"] == rows["saved"] == [len(auto_df[auto_df["foreign"] == 1])]

    def test_an_in_range_narrows_the_facets_in_both_modes(
            self, dr_module, auto_df):
        """BUG-36-1b, restated: by(foreign) in 1/5 groups the first five rows only."""
        rows = _panel_rows_both_modes(dr_module, auto_df, "", "1/5")
        assert rows["served"] == rows["saved"]
        assert sum(rows["served"]) == 5

    def test_if_expr_limits_facets_to_qualified_groups(self, dr_module, auto_df):
        """BUG-36-1c: if_expr == foreign==1 with by(foreign) must produce only 1 facet."""
        from bokeh.document import Document
        # Build a DataFrame where foreign has values 0 and 1
        df = auto_df.copy()
        assert df["foreign"].nunique() == 2, "Need both foreign=0 and foreign=1 in test data"

        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign", "if_expr": "foreign == 1"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b36c", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            # With fix: 1 facet (foreign==1 only) → 1 scatter renderer
            # Without fix: 2 facets (foreign=0 + foreign=1) → 2 renderers
            assert n_renderers == 1, (
                f"With if_expr='foreign==1' and by(foreign), expected 1 facet renderer "
                f"(only qualified group), got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_in_expr_limits_faceting_row_universe(self, dr_module):
        """BUG-36-1d: in_expr '1/N' must restrict which rows feed the by() groupby."""
        from bokeh.document import Document
        import pandas as pd, numpy as np

        # Construct data where only the first 5 rows have foreign=1;
        # rows 6+ have foreign=0.  With in_expr="1/5" only foreign=1 rows
        # are selected, so by(foreign) should produce exactly 1 facet.
        n = 20
        df = pd.DataFrame({
            "mpg":    np.linspace(15, 35, n),
            "weight": np.linspace(2000, 4000, n),
            "foreign": [1.0] * 5 + [0.0] * 15,
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign", "in_expr": "1/5"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b36d", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            # Only rows 1-5 are selected by in_expr; all have foreign=1 → 1 facet
            assert n_renderers == 1, (
                f"With in_expr='1/5' (all rows have foreign=1), expected 1 facet "
                f"renderer, got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_no_qualifier_produces_all_groups(self, dr_module, auto_df):
        """BUG-36-1e: without qualifier, by(foreign) must still create 2 facets."""
        from bokeh.document import Document
        df = auto_df.copy()
        assert df["foreign"].nunique() == 2, "Need both foreign values for regression guard"

        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b36e", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            # No qualifier → all rows → 2 foreign groups → 2 scatter renderers
            assert n_renderers == 2, (
                f"Without qualifier, by(foreign) should produce 2 facet renderers, "
                f"got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass


class TestDropdownSentinelCollision(helpers_of(_src.TestDropdownSentinelCollision)):
    def test_server_dropdown_uses_computed_sentinel(self, dr_module):
        """BUG-37-1d: the served widget's sentinel is absent from the data.

        Stated as behaviour: this used to assert the NAMES of the
        generated app's own sentinel loop (`_sent', `_uniq_strs'), which
        went away when the widget builder became the one the saved
        renderer runs.  The served widget must do what BUG-37-1a requires
        of the saved one -- a data value equal to the literal string
        "__all__" does not collide with the "All" option.
        """
        import tempfile
        import pandas as pd, numpy as np
        from bokeh.document import Document
        from bokeh.models import Select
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
            "registry": "g1", "mode": "server", "port": "5006",
        })
        spec_path, data_path = _write_temp_files_with_strings(df, spec, ["cat"])
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name, port=5006)
            app_mod = load_app(out_f.name, "_bug37_app", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            selects = [m for m in doc.select({"type": Select})]
            assert selects, "the served document must carry the dropdown"
            w = selects[0]
            sentinel = getattr(w, "_dash_sentinel", "__all__")
            raw_values = {str(v) for v in df["cat"].unique()}
            assert sentinel not in raw_values, (
                f"served sentinel {sentinel!r} collides with the data {raw_values}")
            assert w.value == sentinel
            assert "__all__" in [v for v, _ in w.options], (
                "the data's own '__all__' must stay selectable as a category")
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_the_served_callback_filters_on_the_widgets_own_sentinel(
            self, dr_module, tmp_path):
        """BUG-37-1e: when the data hold the literal "__all__", the served
        recompute takes the WIDGET's sentinel for "no filter" -- so choosing
        the data's own "__all__" category keeps its rows, and choosing the
        sentinel keeps every row.

        This read the generated app for the sentinel attribute's name and
        for the absence of a hard-coded '__all__'.  The widget's sentinel
        was checked (the test above) but nothing moved it, and the mask
        helper's own test uses the default sentinel only, so a mask that
        compared with a hard-coded '__all__' passed every test (WP-24)."""
        from bokeh.models import GlyphRenderer, Plot, Select
        df = pd.DataFrame({
            "make": ["__all__", "A", "B", "__all__", "A", "B"],
            "mpg": [15.0, 19.0, 23.0, 27.0, 31.0, 35.0],
            "weight": [2000.0, 2400.0, 2800.0, 3200.0, 3600.0, 4000.0],
        })
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                       "options": {}}],
            "graph_options": {"name": "g1"},
        }], build_options={
            "layout": "auto", "link": "", "filter": "make, type(dropdown)",
            "theme": "", "title": "", "subtitle": "", "registry": "g1",
            "level": "95", "formats": {}})
        doc, _ = _ql_served(dr_module, tmp_path, spec, df)
        sel = [m for root in doc.roots for m in root.select({"type": Select})]
        assert len(sel) == 1, sel
        w = sel[0]
        sentinel = getattr(w, "_dash_sentinel", "__all__")
        assert sentinel != "__all__", (
            "the data hold '__all__', so the widget's sentinel must differ")

        def _drawn():
            return sorted(float(v) for root in doc.roots
                          for fig in root.select({"type": Plot})
                          for r in drawn_renderers(fig)
                          if isinstance(r, GlyphRenderer)
                          and type(r.glyph).__name__ == "Scatter"
                          for v in r.data_source.data["weight"])

        def _fire(value):
            w.value = value
            for key in ("value", "value_throttled"):
                for cb in list(w._callbacks.get(key, [])):
                    cb("value", None, value)

        _fire("__all__")
        assert _drawn() == [2000.0, 3200.0], (
            f"choosing the data's '__all__' drew x={_drawn()}; its two rows "
            f"are x=2000 and x=3200")
        _fire(sentinel)
        assert _drawn() == sorted(df["weight"].tolist()), (
            f"choosing the sentinel ({sentinel!r}) drew x={_drawn()}; it "
            f"filters nothing")


class TestServerByTotalFullDispatch(helpers_of(_src.TestServerByTotalFullDispatch)):
    def test_by_total_bar_produces_renderer(self, dr_module, auto_df):
        """BUG-38-1a: by(foreign, total) bar → Total panel has a vbar renderer."""
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "bar", "yvar": "mpg", "xvar": "foreign", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign, total"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b38a", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            # 2 foreign groups + 1 total panel = 3 bar renderers minimum
            assert n_renderers >= 3, (
                f"by(foreign, total) bar should produce at least 3 renderers "
                f"(2 groups + 1 total), got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_by_total_connected_produces_renderer(self, dr_module, auto_df):
        """BUG-38-1b: by(foreign, total) connected → Total panel has renderers."""
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "connected", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign, total"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b38b", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            # connected = line + scatter per panel → 2 groups + total → >= 6 renderers
            assert n_renderers >= 6, (
                f"by(foreign, total) connected should produce >= 6 renderers "
                f"(line+scatter per group, + total), got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_by_total_source_in_generated_source(self, dr_module, auto_df):
        """BUG-38-1c, restated: the Total panel's fit is the fit of ALL rows.

        This asserted "_compute_lfit(work_df" appeared in the generated
        source.  The Total panel is drawn by the same figure body as the
        graph now, from the whole (qualified) frame, so the text is gone and
        the fit itself is checked: it equals the unfaceted graph's fit and
        differs from each group's.
        """
        from bokeh.document import Document
        import warnings

        def _fits(by):
            go = {"name": "g1"}
            if by:
                go["by"] = by
            spec = _make_spec_json(graphs=[{
                "plots": [{"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}],
                "graph_options": go,
            }])
            spec_path, data_path = _write_temp_files(auto_df, spec)
            out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
            out_f.close()
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    dr_module.ServerAppBuilder(spec_path, data_path).build(out_f.name)
                    mod = load_app(out_f.name, "_tot_fit", draw=False)
                    doc = Document()
                    mod.make_document(doc)
                out = []
                for f in [m for m in doc.select({"type": object}) if type(m).__name__ == "figure"]:
                    for r in drawn_renderers(f):
                        d = getattr(getattr(r, "data_source", None), "data", {})
                        if "y" in d and len(d["y"]):
                            out.append((_panel_name(f), [round(float(v), 6) for v in d["y"]]))
                return out
            finally:
                for _p in (spec_path, data_path, out_f.name):
                    try: os.unlink(_p)
                    except OSError: pass

        panels = dict(_fits("foreign, total"))
        whole = dict(_fits(""))
        assert "Total" in panels, list(panels)
        assert panels["Total"] == whole[""], "the Total panel's fit is not the fit of all rows"
        assert all(panels["Total"] != v for k, v in panels.items() if k != "Total")

    def test_by_total_dot_produces_renderer(self, dr_module, auto_df):
        """BUG-38-1d: by(foreign, total) dot → Total panel has a scatter renderer."""
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "dot", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign, total"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b38d", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            assert n_renderers >= 3, (
                f"by(foreign, total) dot should produce >= 3 renderers "
                f"(2 groups + 1 total), got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_by_total_scatter_regression(self, dr_module, auto_df):
        """BUG-38-1e: scatter by(total) must still produce Total renderer after fix."""
        from bokeh.document import Document
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign, total"},
        }])
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b38e", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            assert n_renderers >= 3, (
                f"by(foreign, total) scatter should produce >= 3 renderers "
                f"(2 groups + 1 total), got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass


class TestQualifierMissingColumnGraceful(helpers_of(_src.TestQualifierMissingColumnGraceful)):
    def test_server_make_document_missing_if_expr_col(self, dr_module, auto_df):
        """BUG-39-1d: server make_document renders when if_expr col is absent from data."""
        import warnings
        from bokeh.document import Document
        # Build a spec with if_expr referencing 'foreign', but omit 'foreign'
        # from the serialized data (simulating missing _dash_extract_qual_vars).
        df_no_foreign = auto_df[["mpg", "weight", "price"]].copy()
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "if_expr": "foreign == 1"},
        }])
        spec_path, data_path = _write_temp_files(df_no_foreign, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b39d", draw=False)
            doc = Document()
            # Must not raise — should render with unfiltered data
            with warnings.catch_warnings(record=True):
                warnings.simplefilter("always")
                app_mod.make_document(doc)
            n_renderers = _count_glyph_renderers(doc)
            assert n_renderers >= 1, (
                f"make_document should render at least 1 glyph even when "
                f"if_expr column is absent; got {n_renderers}"
            )
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_server_make_document_if_expr_filters_when_col_present(
            self, dr_module, auto_df):
        """BUG-39-1e: server make_document draws only the if_expr rows when
        the qualifier's column is in the data.

        This walked ``doc.roots`` one level deep for the figure's renderers,
        but the figures sit inside a GridPlot two levels down, so that walk
        found none and the ``if glyph_renderers:`` body -- the only check of
        the row count -- never ran; the earlier ``n_renderers >= 1`` used a
        deep walk and passed whatever the filter did (WP-24, measured
        24sep2026).  The layer is read from the document properly now: it
        draws the 16 foreign==1 (weight, mpg) points, and the control -- the
        same graph with no qualifier -- draws all 30, so the reader sees the
        qualifier do the reducing."""
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "if_expr": "foreign == 1"},
        }])
        doc, _ = _exec_doc(dr_module, auto_df, spec, "_b39e")
        (_fig, r), = _glyph_layers(doc.roots)
        want = auto_df.loc[auto_df["foreign"] == 1]
        assert 0 < len(want) < len(auto_df)
        assert sorted(zip(_drawn_values(r, "weight"), _drawn_values(r, "mpg"))) \
            == sorted(zip(want["weight"], want["mpg"])), (
            "the served graph did not draw exactly the foreign==1 rows")
        plain = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1"},
        }])
        _doc, (control,) = _exec_doc(dr_module, auto_df, plain, "_b39e_ctl")
        assert len(_drawn_values(control, "weight")) == len(auto_df), (
            "the control graph without a qualifier must draw every row")


class TestProxiedRateLimiterBucket(helpers_of(_src.TestProxiedRateLimiterBucket)):
    def test_source_defines_helper(self, dr_module, auto_df):
        """BUG-41-1a: generated source must define _client_ip_from_request."""
        src = self._build_source(dr_module, auto_df)
        assert "def _client_ip_from_request(" in src, (
            "Generated source missing _client_ip_from_request helper"
        )

    def test_helper_prefers_xff_when_the_proxy_is_trusted(self, dr_module,
                                                          auto_df):
        """BUG-41-1b, now behind the trust flag.

        This asserted that the helper preferred X-Forwarded-For with no flag
        set. That is the behaviour that made the rate limiter bypassable:
        measured against a running server, 700 requests with a varying
        spoofed header got 700 x 200 and not one 429, where the same burst
        without the header was cut off at 600. The header is
        client-settable unless a proxy you control overwrites it.

        BUG-41's actual complaint -- that every user behind a proxy shared
        one bucket -- is still addressed, but only when the operator says
        there IS such a proxy. Do not delete the flag to make this green; see
        test_server_rate_limit.py.

        The value is also validated as an IP and key-spaced, so a forwarded
        10.0.0.1 cannot land in the real 10.0.0.1's bucket -- hence the
        assertion is on containment rather than equality.
        """
        src = self._build_source(dr_module, auto_df)
        mod = types.ModuleType("_b41_mod")
        exec_app(src, "<test>", mod.__dict__)
        helper = getattr(mod, "_client_ip_from_request")

        class _FakeReq:
            remote_ip = "10.0.0.1"  # proxy IP
            headers = {"X-Forwarded-For": "203.0.113.55, 198.51.100.7"}

        assert helper(_FakeReq()).endswith("10.0.0.1"), (
            "untrusted by default, the helper must use the peer address"
        )
        mod._TRUST_FORWARDED_FOR = True
        got = helper(_FakeReq())
        assert "198.51.100.7" in got, (
            f"with the proxy trusted, the hop the proxy appended must be the "
            f"bucket key; got {got!r}"
        )

    def test_helper_falls_back_to_remote_ip(self, dr_module, auto_df):
        """BUG-41-1c: _client_ip_from_request returns remote_ip when XFF absent."""
        src = self._build_source(dr_module, auto_df)
        mod = types.ModuleType("_b41c_mod")
        exec_app(src, "<test>", mod.__dict__)
        helper = getattr(mod, "_client_ip_from_request")

        class _FakeReq:
            remote_ip = "192.168.1.1"
            headers = {}

        assert helper(_FakeReq()) == "192.168.1.1", (
            "Helper should return remote_ip when X-Forwarded-For is absent"
        )

    def test_helper_returns_zero_ip_when_both_absent(self, dr_module, auto_df):
        """BUG-41-1d: helper returns '0.0.0.0' when remote_ip and XFF both absent."""
        src = self._build_source(dr_module, auto_df)
        mod = types.ModuleType("_b41d_mod")
        exec_app(src, "<test>", mod.__dict__)
        helper = getattr(mod, "_client_ip_from_request")

        class _FakeReq:
            remote_ip = None
            headers = {}

        assert helper(_FakeReq()) == "0.0.0.0", (
            "Helper should return '0.0.0.0' when both remote_ip and XFF are absent"
        )

    @pytest.mark.parametrize("trusted", [False, True],
                             ids=["untrusted", "trusted"])
    def test_health_keys_its_budget_through_the_helper(
            self, dr_module, auto_df, tmp_path, monkeypatch, trusted):
        """BUG-41-1e: /health's budget is the helper's key."""
        _Req, _health, _session, _texts = self._matrix()
        ns = self._served_ns(dr_module, auto_df, tmp_path)
        monkeypatch.setitem(ns, "_TRUST_FORWARDED_FOR", trusted)
        monkeypatch.setitem(ns, "_HEALTH_LIMITER", ns["_RateLimiter"](
            3, 10, 100, what="/health request"))
        peer = "10.7.7.9"
        spent = [_health(ns, _Req(peer, **{
            "X-Forwarded-For": "203.0.113.5"}))[0] for _ in range(4)]
        assert spent == [200, 200, 200, 429], spent
        other = _health(ns, _Req(peer, **{
            "X-Forwarded-For": "203.0.113.6"}))[0]
        assert other == (200 if trusted else 429), (
            f"trusted={trusted}: a second forwarded client behind the same "
            f"peer got {other}")

    @pytest.mark.parametrize("trusted", [False, True],
                             ids=["untrusted", "trusted"])
    def test_make_document_keys_its_budget_through_the_helper(
            self, dr_module, auto_df, tmp_path, monkeypatch, trusted):
        """BUG-41-1f: a session's budget is the helper's key."""
        _Req, _health, _session, _texts = self._matrix()
        ns = self._served_ns(dr_module, auto_df, tmp_path)
        monkeypatch.setitem(ns, "_TRUST_FORWARDED_FOR", trusted)
        monkeypatch.setitem(ns, "_SESSION_LIMITER", ns["_RateLimiter"](
            2, 10, 100, what="session"))
        peer = "10.7.7.10"

        def refused(xff):
            doc = _session(ns, _Req(peer, **{"X-Forwarded-For": xff}))
            return "429" in _texts(doc)

        assert [refused("203.0.113.5") for _ in range(3)] == \
            [False, False, True]
        other = refused("203.0.113.6")
        assert other is (not trusted), (
            f"trusted={trusted}: a second forwarded client behind the same "
            f"peer was {'refused' if other else 'served'}")


class TestByFallbackOnAllMissingFacets(helpers_of(_src.TestByFallbackOnAllMissingFacets)):
    def test_server_source_zero_rows_all_missing(self, dr_module, auto_df):
        """BUG-42-1d: server make_document draws nothing when every by() key
        is missing -- not the full ungrouped dataset.

        This walked ``doc.roots`` one level deep for glyph renderers, but the
        figures sit inside a GridPlot two levels down, so the walk found none
        and the ``for gr in glyph_renderers:`` loop -- the only assertion --
        ran zero times (WP-24, measured 24sep2026: the full 30 rows would
        have passed just as silently).  The layers are read from the document
        properly now: there is at least one, and each draws 0 rows.  The
        control -- the same by() over real values -- draws 30 rows across its
        panels, so an empty draw is a real absence, not an empty document."""
        df_na = auto_df.copy()
        df_na["foreign"] = float("nan")
        spec = _make_spec_json(graphs=[{
            "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}],
            "graph_options": {"name": "g1", "by": "foreign"},
        }])
        doc, _ = _exec_doc(dr_module, df_na, spec, "_b42d")
        layers = _glyph_layers(doc.roots)
        assert layers, "no glyph layer was drawn at all"
        assert [len(r.data_source.data["mpg"]) for _f, r in layers] \
            == [0] * len(layers), (
            "an all-missing by() drew rows; the ungrouped data leaked in")
        _doc, _ = _exec_doc(dr_module, auto_df, spec, "_b42d_ctl")
        assert sum(len(r.data_source.data["mpg"])
                   for _f, r in _glyph_layers(_doc.roots)) == len(auto_df), (
            "the control by() over real values must draw the rows")


class TestServerNaNBoundsSlider(helpers_of(_src.TestServerNaNBoundsSlider)):
    def test_generated_source_has_finite_guard_range(self, dr_module, auto_df):
        """BUG-46-1a: generated source must contain math.isfinite guard for range."""
        df, spec = self._all_nan_spec("range", auto_df)
        src = _build_app(dr_module, df, spec)
        assert "math.isfinite" in src, (
            "Generated source missing math.isfinite guard for range widget"
        )

    def test_generated_source_has_finite_guard_slider(self, dr_module, auto_df):
        """BUG-46-1b: generated source must contain math.isfinite guard for slider."""
        df, spec = self._all_nan_spec("slider", auto_df)
        src = _build_app(dr_module, df, spec)
        assert "math.isfinite" in src, (
            "Generated source missing math.isfinite guard for slider widget"
        )

    def test_make_document_all_nan_range_no_crash(self, dr_module, auto_df):
        """BUG-46-1c: make_document must not crash when range filter column is all-NaN."""
        import warnings
        from bokeh.document import Document
        df, spec = self._all_nan_spec("range", auto_df)
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b46c", draw=False)
            doc = Document()
            with warnings.catch_warnings(record=True):
                warnings.simplefilter("always")
                app_mod.make_document(doc)  # must not raise
            n_renderers = _count_glyph_renderers(doc)
            assert n_renderers >= 1
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_make_document_all_nan_slider_no_crash(self, dr_module, auto_df):
        """BUG-46-1d: make_document must not crash when slider filter column is all-NaN."""
        import warnings
        from bokeh.document import Document
        df, spec = self._all_nan_spec("slider", auto_df)
        spec_path, data_path = _write_temp_files(df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b46d", draw=False)
            doc = Document()
            with warnings.catch_warnings(record=True):
                warnings.simplefilter("always")
                app_mod.make_document(doc)  # must not raise
            assert _count_glyph_renderers(doc) >= 1
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass

    def test_make_document_finite_range_builds_widget(self, dr_module, auto_df):
        """BUG-46-1e: range filter on finite numeric column still builds widget."""
        from bokeh.document import Document
        spec = _make_spec_json(
            graphs=[{
                "plots": [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                           "options": {}}],
                "graph_options": {"name": "g1"},
            }],
            build_options={
                "layout": "auto", "link": "",
                "filter": "mpg, type(range)",
                "theme": "default", "title": "T",
                "subtitle": "", "registry": "",
                "mode": "server", "port": "5006",
            },
        )
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out_f = tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False)
        out_f.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out_f.name)
            app_mod = load_app(out_f.name, "_b46e", draw=False)
            doc = Document()
            app_mod.make_document(doc)
            # Should have a RangeSlider widget in the layout
            src_text = open(out_f.name).read()
            assert "RangeSlider" in src_text, "Generated source should create RangeSlider"
        finally:
            for _p in (spec_path, data_path, out_f.name):
                try: os.unlink(_p)
                except OSError: pass


class TestServeUniqueAppPath(helpers_of(_src.TestServeUniqueAppPath)):
    # ------------------------------------------------------------------
    # BUG-47-1b: ServerAppBuilder.build() accepts any caller-provided path
    # ------------------------------------------------------------------
    def test_BUG_47_1b_builder_writes_to_arbitrary_path(self, dr_module, auto_df):
        """ServerAppBuilder.build() should honour any output path supplied."""
        spec = self._simple_spec()
        spec_path, data_path = _write_temp_files(auto_df, spec)
        out = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
        out.close()
        try:
            builder = dr_module.ServerAppBuilder(spec_path, data_path)
            builder.build(out.name)
            assert os.path.exists(out.name), "Output .py file was not created"
            with open(out.name) as fh:
                assert "make_document" in fh.read()
        finally:
            for p in (spec_path, data_path, out.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    # ------------------------------------------------------------------
    # BUG-47-1c: Two concurrent builds use different paths without conflict
    # ------------------------------------------------------------------
    def test_BUG_47_1c_two_builds_independent_files(self, dr_module, auto_df):
        """Two separate ServerAppBuilder.build() calls to distinct paths produce
        independent files — writing path B does not overwrite path A."""
        import time as _time
        spec = self._simple_spec()
        sp1, dp1 = _write_temp_files(auto_df, spec)
        sp2, dp2 = _write_temp_files(auto_df, spec)
        out_a = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
        out_a.close()
        out_b = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
        out_b.close()
        # Confirm the two output paths are distinct (tempfile uniqueness)
        assert out_a.name != out_b.name
        try:
            dr_module.ServerAppBuilder(sp1, dp1).build(out_a.name)
            dr_module.ServerAppBuilder(sp2, dp2).build(out_b.name)
            # Each file is a real server app -- it defines make_document --
            # not merely non-empty (getsize > 0 passed on any byte).
            def _defines_make_document(path):
                with open(path, encoding="utf-8") as fh:
                    tree = ast.parse(fh.read())
                return "make_document" in {n.name for n in tree.body
                                           if isinstance(n, ast.FunctionDef)}
            assert _defines_make_document(out_a.name), "File A is not an app"
            assert _defines_make_document(out_b.name), "File B is not an app"
            # Overwriting B must not affect A
            mtime_a_before = os.path.getmtime(out_a.name)
            _time.sleep(0.05)
            dr_module.ServerAppBuilder(sp2, dp2).build(out_b.name)
            mtime_a_after = os.path.getmtime(out_a.name)
            assert abs(mtime_a_before - mtime_a_after) < 0.02, (
                "Rebuilding path B changed path A's mtime — files are not independent"
            )
        finally:
            for p in (sp1, dp1, sp2, dp2, out_a.name, out_b.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    # ------------------------------------------------------------------
    # BUG-47-1d: Output path does NOT contain hard-coded "dash_serve_app"
    # ------------------------------------------------------------------
    def test_BUG_47_1d_no_fixed_serve_app_name_in_generated_source(self, dr_module, auto_df):
        """The generated server .py should not reference 'dash_serve_app' as a
        module name — that constant should no longer exist anywhere."""
        spec = self._simple_spec()
        sp, dp = _write_temp_files(auto_df, spec)
        out = tempfile.NamedTemporaryFile(suffix=".py", delete=False)
        out.close()
        try:
            dr_module.ServerAppBuilder(sp, dp).build(out.name)
            with open(out.name) as fh:
                src = fh.read()
            assert "dash_serve_app" not in src, (
                "Generated server source still references 'dash_serve_app' (BUG-47 regression)"
            )
        finally:
            for p in (sp, dp, out.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass

    # ------------------------------------------------------------------
    # BUG-47-1e: Generated app is importable from a uniquely-named path
    # ------------------------------------------------------------------
    def test_BUG_47_1e_generated_app_importable_from_unique_path(self, dr_module, auto_df):
        """make_document draws the dashboard when the .py file has an unusual
        (unique / tempfile-style) name rather than 'dash_serve_app'.

        This asserted ``len(doc.roots) > 0``, which the layout column
        satisfies even from an empty draw (WP-24, measured 24sep2026).  The
        served scatter is read: all 30 (weight, mpg) points, from an app
        whose filename is a Stata tempfile style ST_99999.* -- so the fixed
        name is gone and the unique one still runs."""
        from bokeh.document import Document as _Doc
        spec = self._simple_spec()
        # Use a decidedly non-standard filename (mirrors Stata tempfile style)
        out = tempfile.NamedTemporaryFile(
            prefix="ST_99999.", suffix=".py", delete=False
        )
        out.close()
        sp, dp = _write_temp_files(auto_df, spec)
        try:
            dr_module.ServerAppBuilder(sp, dp).build(out.name)
            mod = load_app(out.name, "_dash_bug47_test", draw=False)
            doc = _Doc()
            mod.make_document(doc)
            (_fig, r), = _glyph_layers(doc.roots)
            assert type(r.glyph).__name__ == "Scatter"
            assert sorted(zip(_drawn_values(r, "weight"),
                              _drawn_values(r, "mpg"))) == \
                sorted(zip(auto_df["weight"], auto_df["mpg"]))
        finally:
            for p in (sp, dp, out.name):
                try:
                    os.unlink(p)
                except OSError:
                    pass


class TestSeparateRateLimitBuckets(helpers_of(_src.TestSeparateRateLimitBuckets)):
    # ------------------------------------------------------------------
    # BUG-48-1a: generated source defines _SESSION_LIMITER
    # ------------------------------------------------------------------
    def test_BUG_48_1a_session_limiter_defined(self, dr_module, auto_df):
        """Generated source must define _SESSION_LIMITER for dashboard connections."""
        src = self._build_source(dr_module, auto_df)
        assert "_SESSION_LIMITER" in src, (
            "Generated source missing _SESSION_LIMITER (BUG-48 regression)"
        )

    # ------------------------------------------------------------------
    # BUG-48-1b: generated source defines _HEALTH_LIMITER
    # ------------------------------------------------------------------
    def test_BUG_48_1b_health_limiter_defined(self, dr_module, auto_df):
        """Generated source must define _HEALTH_LIMITER for /health endpoint."""
        src = self._build_source(dr_module, auto_df)
        assert "_HEALTH_LIMITER" in src, (
            "Generated source missing _HEALTH_LIMITER (BUG-48 regression)"
        )

    # ------------------------------------------------------------------
    # BUG-48-1c: _HealthHandler uses _HEALTH_LIMITER, not _SESSION_LIMITER
    # ------------------------------------------------------------------
    def test_BUG_48_1c_health_handler_uses_health_limiter(self, dr_module, auto_df):
        """_HealthHandler.prepare must consume _HEALTH_LIMITER, not _SESSION_LIMITER."""
        import re
        src = self._build_source(dr_module, auto_df)
        # Extract the _HealthHandler class body
        m = re.search(r"class _HealthHandler.*?def get\(", src, re.DOTALL)
        assert m, "_HealthHandler class not found in generated source"
        section = m.group(0)
        assert "_HEALTH_LIMITER.is_allowed" in section, (
            "_HealthHandler.prepare should call _HEALTH_LIMITER.is_allowed (BUG-48 regression)"
        )
        assert "_SESSION_LIMITER.is_allowed" not in section, (
            "_HealthHandler.prepare must not use _SESSION_LIMITER (cross-bucket pollution)"
        )

    # ------------------------------------------------------------------
    # BUG-48-1d: make_document uses _SESSION_LIMITER, not _HEALTH_LIMITER
    # ------------------------------------------------------------------
    def test_BUG_48_1d_make_document_uses_session_limiter(self, dr_module, auto_df):
        """make_document must consume _SESSION_LIMITER, not _HEALTH_LIMITER."""
        import re
        src = self._build_source(dr_module, auto_df)
        m = re.search(r"def make_document\(.*", src, re.DOTALL)
        assert m, "make_document not found in generated source"
        fn_body = src[m.start():]
        # Only consider up to next top-level def / end-of-file
        next_def = re.search(r"\ndef [a-zA-Z_]", fn_body[10:])
        if next_def:
            fn_body = fn_body[: next_def.start() + 10]
        assert "_SESSION_LIMITER.is_allowed" in fn_body, (
            "make_document should call _SESSION_LIMITER.is_allowed (BUG-48 regression)"
        )
        assert "_HEALTH_LIMITER.is_allowed" not in fn_body, (
            "make_document must not use _HEALTH_LIMITER"
        )

    # ------------------------------------------------------------------
    # BUG-48-1e: session budget exhaustion does not block /health checks
    # ------------------------------------------------------------------
    def test_BUG_48_1e_session_exhaustion_does_not_block_health(self, dr_module, auto_df):
        """Exhausting _SESSION_LIMITER for an IP must not affect _HEALTH_LIMITER."""
        src = self._build_source(dr_module, auto_df)
        mod = types.ModuleType("_b48e_mod")
        exec_app(src, "<test>", mod.__dict__)
        session_lim = getattr(mod, "_SESSION_LIMITER")
        health_lim = getattr(mod, "_HEALTH_LIMITER")
        ip = "10.0.0.1"
        # Exhaust session limiter for ip
        for _ in range(session_lim._max + 5):
            session_lim.is_allowed(ip)
        # Session should now be blocked
        assert not session_lim.is_allowed(ip), (
            "_SESSION_LIMITER should be exhausted after max+5 calls"
        )
        # Health limiter for the same IP must still allow requests
        assert health_lim.is_allowed(ip), (
            "After exhausting _SESSION_LIMITER, _HEALTH_LIMITER should still allow "
            "health checks for the same IP (BUG-48 regression: shared bucket)"
        )


class TestTimeoutUnitConsistency(helpers_of(_src.TestTimeoutUnitConsistency)):
    # ------------------------------------------------------------------
    # BUG-49-1c: dash_render.py argparse help says 'minutes'
    # ------------------------------------------------------------------
    def test_BUG_49_1c_argparse_help_says_minutes(self, tmp_path):
        """--timeout is described in minutes where a user reads it: the
        --help of dash_render.py and the --help of the app it generates.

        This read the 400 characters after '"--timeout"' in dash_render.py's
        TEXT: any "minutes" in that window passed it -- a comment, or the
        next option's help -- and the app's own --timeout, emitted from the
        same file with other quotes, was never read (WP-24).  Each program
        is now asked for its help, and its --timeout entry read."""
        import re
        import subprocess
        import warnings

        def _entry(text):
            m = re.search(r"^\s*--timeout TIMEOUT\s+(.*?)(?=^\s*-|\Z)",
                          text, re.M | re.S)
            assert m, text
            return " ".join(m.group(1).split())

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cli = subprocess.run(
            [sys.executable, os.path.join(root, "dash_render.py"), "--help"],
            capture_output=True, text=True, timeout=120)
        assert cli.returncode == 0, cli.stderr
        entry = _entry(cli.stdout)
        assert "minutes" in entry and "second" not in entry, entry

        _here = os.path.dirname(os.path.abspath(__file__))
        for _p in (root, _here):
            if _p not in sys.path:
                sys.path.insert(0, _p)
        from conftest import make_spec as _ms, make_data_json as _md
        sp, dp, ap = (str(tmp_path / n) for n in ("s.json", "d.json",
                                                  "app.py"))
        with open(sp, "w") as fh:
            json.dump(_ms([{"type": "scatter", "yvar": "mpg",
                            "xvar": "weight", "options": {}}]), fh)
        with open(dp, "w") as fh:
            json.dump(_md(pd.DataFrame({"mpg": [1.0, 2.0],
                                        "weight": [3.0, 4.0]})), fh)
        import dash_render as _dr
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _dr.ServerAppBuilder(sp, dp).build(ap)
        app = subprocess.run([sys.executable, ap, "--help"],
                             capture_output=True, text=True, timeout=120)
        assert app.returncode == 0, app.stderr
        entry = _entry(app.stdout)
        assert "minutes" in entry and "second" not in entry, entry

    # ------------------------------------------------------------------
    # BUG-49-1d: runtime multiplies timeout by 60 (minutes → seconds)
    # ------------------------------------------------------------------
    def test_BUG_49_1d_runtime_uses_minutes_multiplier(self):
        """--timeout is in MINUTES, wherever the shutdown is scheduled.

        This grepped dash_render.py for the literal
        ``_time.sleep(args.timeout * 60)`` -- a thread that no longer exists.
        The auto-shutdown moved into the generated app, which schedules it on
        the Bokeh io loop instead of sleeping a thread, because dash's
        launcher now runs the app directly rather than shelling out to
        `bokeh serve' (that is what gives /health somewhere to live).

        The BEHAVIOUR being guarded is unchanged and is what is asserted:
        the number the user passes is minutes, so it is multiplied by 60
        before it becomes seconds.
        """
        import re
        import tempfile

        import numpy as _np
        import pandas as _pd
        _here = os.path.dirname(os.path.abspath(__file__))
        for _p in (os.path.join(_here, ".."), _here):
            if _p not in sys.path:
                sys.path.insert(0, _p)
        from dash_render import ServerAppBuilder
        from conftest import make_spec as _ms, make_data_json as _md

        d = tempfile.mkdtemp()
        df = _pd.DataFrame({"mpg": _np.linspace(12.0, 41.0, 8)})
        spec = _ms([{"type": "scatter", "yvar": "mpg", "xvar": "mpg",
                     "options": {}}])
        sp = os.path.join(d, "s.json")
        dp = os.path.join(d, "d.json")
        op = os.path.join(d, "app.py")
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(_md(df), f)
        ServerAppBuilder(sp, dp).build(op)
        with open(op, encoding="utf-8") as fh:
            app_src = fh.read()

        assert re.search(r"timeout\s*\*\s*60", app_src), (
            "the generated app schedules its auto-shutdown without "
            "converting minutes to seconds"
        )
        # And the option still describes itself as minutes.
        assert re.search(r"--timeout[\s\S]{0,200}minute", app_src), (
            "--timeout no longer documents its unit"
        )


class TestTheServerDispatchesThroughTheSharedTable(helpers_of(_src.TestTheServerDispatchesThroughTheSharedTable)):
    def test_the_dispatch_tables_are_copied_into_the_app(self, tmp_path,
                                                         dr_module, auto_df):
        src = self._app_source(tmp_path, dr_module, auto_df)
        for name in ("_dash_glyph_dispatch", "_dash_pc_dispatch",
                     "_dash_add_glyph", "_dash_add_pc_glyph",
                     "_dash_layer_source"):
            assert ("def %s(" % name) in src, (
                "%s is not emitted into the generated app, so the app cannot "
                "share the renderer's dispatch" % name
            )

    def test_the_type_categories_are_shared_not_recopied(self, tmp_path,
                                                         dr_module, auto_df):
        """The app used to carry its own copies inside the chain."""
        src = self._app_source(tmp_path, dr_module, auto_df)
        for name in ("_DASH_RANGE_TYPES", "_DASH_UNIVARIATE_TYPES",
                     "_DASH_PC_TYPES"):
            assert ("%s =" % name) in src, name

    def test_the_swapped_types_call_the_mapper_in_the_app(self, tmp_path,
                                                          dr_module, auto_df):
        """The six types moved onto the shared dispatch in this change."""
        plots = [{"type": t, "yvar": "mpg", "xvar": "weight", "options": {}}
                 for t in ("dot", "qfit", "lfitci", "qfitci", "fpfit",
                           "fpfitci")]
        src = self._app_source(tmp_path, dr_module, auto_df, plots)
        # WP-09 left one branch per type, each the same eleven lines; WP-11
        # folded them into ONE dispatch by plot-type family, which the by()
        # panels and the filter redraw call as well.  So: no per-type branch
        # for these six, and the shared dispatch functions are what is
        # called.
        # WP-32 (BUGS.md "Harness guards"): the hand count of the text that
        # stood here -- no "elif ptype == '<type>':" for the six and one
        # "def _dash_draw_layer(" -- is now counted from the app's syntax
        # tree, every spelling and every type, by
        # test_server_dispatch.py::TestTheAppHasNoDispatchOfItsOwn.
        assert "_dash_add_glyph(" in src and "_dash_add_pc_glyph(" in src
