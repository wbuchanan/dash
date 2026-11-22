"""test_scheme_consumption.py — S11: the renderer must USE the translated schemes.

An earlier batch authored fourteen faithful translations. This section is about
the renderer consuming them.

Today only *hue* varies across series. Marker symbol, marker size, line pattern
and line width are identical for every plot, because the keys carrying them are
parsed and dropped — ``default_symbol()`` and ``default_line_pattern()`` exist
with no call sites at all.

And ``css_block()`` — one of only three consumers of the parsed scheme — is
inert twice over:

  * its selectors are ``.dash-title``, ``.dash-subtitle`` and ``.kpi-card``
    while the HTML emits ``db-title``, ``db-subtitle`` and inline-styled KPI
    divs, so all three match nothing;
  * under ``layout(bs)`` the block is embedded **inside another ``<style>``
    element**, because ``css_block()`` returns its own wrapper. Measured: the
    Bootstrap output contains six ``<style>`` tokens with one nested open at
    offset 1269202, so the ``body, .bk-root`` rule is discarded by CSS error
    recovery. ``layout(auto)`` has four, correctly balanced.

The last test class is the one that stops this recurring: every selector
``css_block()`` emits must match a class the HTML actually uses.
"""
import json
import math
import os
import re
import sys
import tempfile

import numpy as np
import pandas as pd
import pytest

# WP-50 50-03: the batch tier (make test-batch, make release; make test-all until 22nov2026), ruled 13nov2026 at 50-01-04.
pytestmark = pytest.mark.batch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import dash_render
from dash_render import DashRenderer, SchemeParser

from conftest import make_spec, make_data_json, exec_app
from test_scheme_resolution import each  # noqa: E402


from conftest import render_models  # noqa: E402
from conftest import drawn_renderers  # noqa: E402


def _df(n=30):
    return pd.DataFrame({
        "mpg": np.linspace(12.0, 41.0, n),
        "weight": np.linspace(1760.0, 4840.0, n),
        "price": np.linspace(3291.0, 15906.0, n),
        "length": np.linspace(142.0, 233.0, n),
    })


_THREE_SERIES = [
    {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}},
    {"type": "scatter", "yvar": "price", "xvar": "weight", "options": {}},
    {"type": "scatter", "yvar": "length", "xvar": "weight", "options": {}},
]


def _render(plots=None, *, scheme="", theme="", layout="auto", kpis=None,
            title="", subtitle=""):
    plots = plots or _THREE_SERIES
    spec = make_spec(plots)
    spec["build_options"]["layout"] = layout
    if title:
        spec["build_options"]["title"] = title
    if subtitle:
        spec["build_options"]["subtitle"] = subtitle
    if scheme:
        spec["build_options"]["scheme"] = scheme
    if theme:
        spec["build_options"]["theme"] = theme
    if kpis:
        spec["kpis"] = kpis
        spec["build_options"]["registry"] = "k1 g1"
    sp = tempfile.mkstemp(".json")[1]
    dp = tempfile.mkstemp(".json")[1]
    op = tempfile.mkstemp(".html")[1]
    with open(sp, "w") as f:
        json.dump(spec, f)
    with open(dp, "w") as f:
        json.dump(make_data_json(_df()), f)
    dr = DashRenderer(sp, dp, op)
    out = dr.render()
    for p in (sp, dp, op):
        try:
            os.unlink(p)
        except OSError:
            pass
    return out, dr


def _served(*, scheme="", layout="auto", kpis=None, title="",
            subtitle=""):
    """(document, app module): the served app built from the spec _render
    builds, run through make_document as `bokeh serve' runs it."""
    import warnings
    from bokeh.document import Document
    from conftest import load_app
    spec = make_spec(_THREE_SERIES)
    bo = spec["build_options"]
    bo["layout"] = layout
    for k, v in (("title", title), ("subtitle", subtitle),
                 ("scheme", scheme)):
        if v:
            bo[k] = v
    if kpis:
        spec["kpis"] = kpis
        bo["registry"] = "k1 g1"
    d = tempfile.mkdtemp(prefix="dash_css_served_")
    sp, dp, ap = (os.path.join(d, n) for n in ("s.json", "d.json", "app.py"))
    with open(sp, "w") as f:
        json.dump(spec, f)
    with open(dp, "w") as f:
        json.dump(make_data_json(_df()), f)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dash_render.ServerAppBuilder(sp, dp).build(ap)
        mod = load_app(ap, "_css_served_%s_%s" % (layout, os.getpid()), draw=False)
        doc = Document()
        mod.make_document(doc)
    return doc, mod


def _scatter_glyphs(dr):
    out = []
    for fig in dr.figures.values():
        for r in drawn_renderers(fig):
            g = getattr(r, "glyph", None)
            if g is not None and type(g).__name__ == "Scatter":
                out.append(g)
    return out


_DASH_RENDER_PATH = os.path.join(_HERE, "..", "dash_render.py")
_SCHEME_TREE = []


def _scheme_tree():
    """dash_render.py's syntax tree, parsed once per process."""
    if not _SCHEME_TREE:
        import ast
        with open(_DASH_RENDER_PATH, encoding="utf-8") as fh:
            _SCHEME_TREE.append(ast.parse(fh.read()))
    return _SCHEME_TREE[0]


_SCHEME_READS = {}


def _scheme_reads():
    """{attribute: [line, ...]}: every read of a SCHEME's attribute in
    dash_render.py, from one walk of its syntax tree.

    A read is a load of ``self.<attr>`` inside class SchemeParser, of
    ``scheme.<attr>`` or ``<anything>.scheme.<attr>`` (``self.scheme``,
    ``self.mapper.scheme``) elsewhere, or ``getattr(<x>, "<attr>")`` where
    *x* is one of those or an expression naming a scheme (``getattr(
    getattr(fig, "_dash_scheme", None) or SchemeParser.fallback(), ...)``,
    WP-32).  Assignments are stores and do not count, and neither does a
    Bokeh property that shares the name (``glyph.fill_alpha = ...``,
    ``fig.title.text_font_size = ...``): its base is no scheme.
    """
    if _SCHEME_READS:
        return _SCHEME_READS
    import ast

    def _is_scheme(node, in_parser):
        if isinstance(node, ast.Name):
            return node.id == "scheme" or (in_parser and node.id == "self")
        return isinstance(node, ast.Attribute) and node.attr == "scheme"

    def _names_a_scheme(node, in_parser):
        for n in ast.walk(node):
            if _is_scheme(n, in_parser):
                return True
            if isinstance(n, ast.Name) and n.id == "SchemeParser":
                return True
            if (isinstance(n, ast.Constant) and n.value == "_dash_scheme"):
                return True
        return False

    reads = {}

    def _walk(node, in_parser):
        for child in ast.iter_child_nodes(node):
            inside = in_parser
            if isinstance(child, ast.ClassDef):
                inside = child.name == "SchemeParser"
            if (isinstance(child, ast.Attribute)
                    and isinstance(child.ctx, ast.Load)
                    and _is_scheme(child.value, inside)):
                reads.setdefault(child.attr, []).append(child.lineno)
            if (isinstance(child, ast.Call)
                    and isinstance(child.func, ast.Name)
                    and child.func.id == "getattr"
                    and len(child.args) >= 2
                    and isinstance(child.args[1], ast.Constant)
                    and isinstance(child.args[1].value, str)
                    and _names_a_scheme(child.args[0], inside)):
                reads.setdefault(child.args[1].value, []).append(
                    child.lineno)
            _walk(child, inside)

    _walk(_scheme_tree(), False)
    _SCHEME_READS.update(reads)
    return _SCHEME_READS


def _scheme_attr_reads(attr):
    """Line numbers in dash_render.py that READ the scheme attribute *attr*
    (:func:`_scheme_reads`)."""
    return list(_scheme_reads().get(attr, []))


def _parsed_scheme_keys():
    """Every public attribute SchemeParser._init_properties assigns
    (``self.<name> = ...`` or ``self.<name>: T = ...``), in source order:
    the keys the scheme is parsed into, read from the code rather than
    listed by hand (WP-32, BUGS.md "Harness guards")."""
    import ast
    cls = next(n for n in _scheme_tree().body
               if isinstance(n, ast.ClassDef) and n.name == "SchemeParser")
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
              and n.name == "_init_properties")
    out = []
    for n in ast.walk(fn):
        if (isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store)
                and isinstance(n.value, ast.Name) and n.value.id == "self"
                and not n.attr.startswith("_") and n.attr not in out):
            out.append(n.attr)
    return out


#: Parsed keys nothing reads, each with why, measured 18oct2026 (WP-32)
#: when the enumeration replaced the hand-written list of 22.  A key that
#: gains a reader fails test_an_unread_key_is_still_unread: delete it here.
_UNREAD_KEYS = {
    # By design: Stata's note textbox reads `gsize small_body', not this.
    "note_font_size": "gsize note: Stata's note() box does not read it",
    # BUGS.md "Five scheme keys are parsed and read by nothing".
    # by_legend_ring gained its reader in _dash_by_keys (WP-32).
    # zyx2_ring gained its reader in GlyphMapper._colorvar_key_place
    # (WP-32).
    # text_option_vertical gained its reader in _dash_added_text (WP-32).
    # numticks_minor gained its reader in _dash_apply_axis_options (WP-32).
    # legend_span gained its reader in _dash_apply_legend (WP-32).
}


# ======================================================================
# The per-series style cycle
# ======================================================================

class TestPerSeriesStyleCycle:
    """Only hue varies today. twoway varies four things."""

    def test_three_overlaid_series_get_three_colours(self):
        """The control — this is the one thing that already works."""
        _, dr = _render(scheme="s2color")
        colours = {str(g.fill_color) for g in _scatter_glyphs(dr)}
        assert len(colours) >= 3, colours

    def test_three_overlaid_series_get_different_symbols(self):
        _, dr = _render(scheme="s1mono")
        markers = [str(g.marker) for g in _scatter_glyphs(dr)]
        assert len(markers) >= 3, markers
        assert len(set(markers)) >= 2, (
            f"every series drew the same marker {markers}; the scheme's "
            f"symbol cycle is parsed and discarded"
        )

    def test_the_symbols_come_from_the_scheme(self):
        sp = SchemeParser("s1mono")
        want = [sp.default_symbol(i) for i in range(3)]
        _, dr = _render(scheme="s1mono")
        got = [str(g.marker) for g in _scatter_glyphs(dr)]
        assert got[:3] == want[:3], (got, want)

    def test_default_symbol_has_a_caller(self):
        """It existed only to be unit-tested."""
        src = open(os.path.join(_HERE, "..", "dash_render.py")).read()
        code = "\n".join(l.split("#", 1)[0] for l in src.splitlines())
        assert code.count("default_symbol(") >= 2, (
            "default_symbol() is defined and never called"
        )

    def test_default_line_pattern_has_a_caller(self):
        src = open(os.path.join(_HERE, "..", "dash_render.py")).read()
        code = "\n".join(l.split("#", 1)[0] for l in src.splitlines())
        assert code.count("default_line_pattern(") >= 2, (
            "default_line_pattern() is defined and never called"
        )

    def test_three_overlaid_lines_get_different_dash_patterns(self):
        """Measured in Stata: a LINE chart takes its pattern from
        ``linepattern p#lineplot``, not from ``linepattern p#line``.

        ``p#line`` governs only the connecting line of ``twoway connected``.
        s2mono and sj declare ``p#lineplot`` and do render dashed; s1mono does
        not declare it and Stata draws all three lines solid. No translated
        scheme in ``schemes/`` carries the key at all, so the cycle cannot
        vary until the translation is completed.
        """
        plots = [
            {"type": "line", "yvar": "mpg", "xvar": "weight", "options": {}},
            {"type": "line", "yvar": "price", "xvar": "weight", "options": {}},
            {"type": "line", "yvar": "length", "xvar": "weight",
             "options": {}},
        ]
        _, dr = _render(plots, scheme="s2mono")
        dashes = []
        for fig in dr.figures.values():
            for r in drawn_renderers(fig):
                g = getattr(r, "glyph", None)
                if g is not None and type(g).__name__ == "Line":
                    dashes.append(str(g.line_dash))
        # Three lines, three patterns: s2mono declares p1lineplot solid,
        # p2lineplot dash and p3lineplot vshortdash, and dash drew
        # ['[]', '[8, 4]', '[3, 3]'] (measured 24sep2026).  The floors of
        # three lines and two patterns passed a third line that repeated
        # the second's dash.
        assert len(dashes) == 3, dashes
        assert len(set(dashes)) == 3, (
            f"every line used the same dash pattern {dashes}"
        )
        sp = SchemeParser("s2mono")
        assert dashes == [str(sp.default_line_pattern(i))
                          for i in range(3)], dashes

    def test_a_colour_scheme_draws_every_series_with_a_circle(self):
        """Measured: stcolor, s2color and economist all use circle for p1-p3.

        Only the mono schemes vary the symbol. A fix that made every scheme
        cycle through symbols would be WRONG.
        """
        for name in ("stcolor", "s2color", "economist"):
            _, dr = _render(scheme=name)
            markers = {str(g.marker) for g in _scatter_glyphs(dr)}
            assert markers == {"circle"}, (
                f"{name} should draw circles for all three series; got "
                f"{markers}"
            )

    def test_a_line_chart_takes_its_colour_from_p_hash_not_p_hash_line(self):
        """s1mono declares color p#line black; Stata draws #606060/#A0A0A0/
        #808080 for a plain line chart, because p#line is for connected."""
        plots = [
            {"type": "line", "yvar": "mpg", "xvar": "weight", "options": {}},
            {"type": "line", "yvar": "price", "xvar": "weight", "options": {}},
            {"type": "line", "yvar": "length", "xvar": "weight",
             "options": {}},
        ]
        _, dr = _render(plots, scheme="s1mono")
        colours = []
        for fig in dr.figures.values():
            for r in drawn_renderers(fig):
                g = getattr(r, "glyph", None)
                if g is not None and type(g).__name__ == "Line":
                    colours.append(str(g.line_color).lower())
        assert len(colours) == 3, colours
        assert not all(c in ("#000000", "black") for c in colours), (
            f"every line is black; s1mono's color p#line was applied to a "
            f"plain line chart, where Stata reads color p#: {colours}"
        )
        # The colours Stata draws, from the docstring's measurement.  Not
        # all black passed a chart whose third line alone took p3line's
        # black (24sep2026).
        assert colours == ["#606060", "#a0a0a0", "#808080"], (
            f"s1mono's line chart is drawn {colours}; Stata draws "
            f"#606060 / #a0a0a0 / #808080 from color p#"
        )

    def test_marker_size_comes_from_the_scheme_not_a_literal(self):
        a, dra = _render(scheme="s2color")
        b, drb = _render(scheme="economist")
        sa = {float(g.size) for g in _scatter_glyphs(dra)}
        sb = {float(g.size) for g in _scatter_glyphs(drb)}
        assert sa and sb
        assert sa != sb or len(sa) > 1, (
            f"marker size is the same literal under both schemes: {sa}"
        )

    @pytest.mark.parametrize("opt,key", [
        ({"msymbol": "diamond"}, "marker"),
        ({"msize": "12"}, "size"),
    ])
    def test_an_explicit_option_beats_the_scheme(self, opt, key):
        plots = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                  "options": opt}]
        _, dr = _render(plots, scheme="s1mono")
        g = _scatter_glyphs(dr)[0]
        if key == "marker":
            # Flipped (WP-47 PIC-2): Bokeh's diamond was wrong because twoway's D is
            # a square on its point, drawn by dash's @dash_diamond defs marker.
            assert str(g.marker) == "@dash_diamond"
        else:
            # WP-30 P1.12a: msize(12) is 12 Stata units, 3.84px each
            # (twoway's relative unit; was read as 12 px).
            assert float(g.size) == pytest.approx(46.08)


# ======================================================================
# The dead CSS
# ======================================================================

class TestSchemeCssActuallyApplies:

    @pytest.mark.parametrize("layout", ["auto", "bs"])
    def test_the_style_elements_are_balanced_and_not_nested(self, layout):
        """css_block() returns its own <style>; the Bootstrap head wraps it
        in another one, which invalidates the first rule."""
        out, _ = _render(scheme="economist", layout=layout)
        depth = 0
        nested = 0
        for m in re.finditer(r"</?style>", out):
            if m.group() == "<style>":
                depth += 1
                if depth > 1:
                    nested += 1
            else:
                depth -= 1
        assert depth == 0, f"layout({layout}): unbalanced <style> elements"
        assert nested == 0, (
            f"layout({layout}): a <style> element is nested inside another, "
            f"so CSS error recovery discards the rule that follows it"
        )

    @pytest.mark.parametrize("layout", ["auto", "bs"])
    def test_every_selector_matches_a_class_the_html_emits(self, layout):
        """The mechanical check that stops this recurring.

        The dashboard carries a title, a subtitle and a KPI so that every
        selector css_block() emits has something it could match; a title
        selector on a dashboard with no title proves nothing either way.
        """
        out, dr = _render(scheme="economist", layout=layout,
                          title="A title", subtitle="A subtitle",
                          kpis=[{"name": "k1", "stat": "mean", "var": "mpg",
                                 "title": "T", "fmt": "%9.1f"}])
        block = dr.scheme.css_block()
        selectors = set(re.findall(r"\.([A-Za-z][\w-]*)\s*\{", block))
        assert selectors, "css_block() emits no class selectors at all"
        # Two spellings, because the dashboard has two kinds of markup.
        # Page chrome is written into the document directly; a KPI card is
        # the text of a Bokeh Div, which reaches the file inside Bokeh's
        # JSON with its quotes escaped as \".  The browser applies the class
        # either way, so a check that saw only the first spelling reported a
        # live class as missing.
        emitted = set(re.findall(r'class="([^"]*)"', out))
        emitted |= set(re.findall(r'class=\\+"([^"\\]+)\\+"', out))
        classes = {c for group in emitted for c in group.split()}
        missing = sorted(s for s in selectors if s not in classes)
        assert not missing, (
            f"layout({layout}): css_block() styles {missing}, which appear "
            f"nowhere in the emitted HTML"
        )

    @pytest.mark.parametrize("layout", ["auto", "bs"])
    def test_every_selector_matches_a_class_the_served_app_emits(
            self, layout):
        """The served arm of the check above (WP-32, BUGS.md "Harness
        guards"): the served app has no page head of its own, and a Bokeh 3
        Div renders in a shadow root, so a selector reaches its element
        only through a stylesheet attached to the Div that carries the
        class.  Every class selector css_block() emits must be a class of
        some served Div, and every Div carrying it must carry the rule."""
        from bokeh.models import Div
        kpi = [{"name": "k1", "stat": "mean", "var": "mpg", "title": "T",
                "fmt": "%9.1f"}]
        doc, mod = _served(scheme="economist", layout=layout,
                           title="A title", subtitle="A subtitle", kpis=kpi)
        block = mod._DASH_SCHEME.css_block()
        assert block == SchemeParser("economist").css_block()
        selectors = set(re.findall(r"\.([A-Za-z][\w-]*)\s*\{", block))
        assert selectors, "css_block() emits no class selectors at all"
        divs = list(doc.select({"type": Div}))
        carriers = {}
        for d in divs:
            for group in re.findall(r'class="([^"]*)"', d.text or ""):
                for c in group.split():
                    carriers.setdefault(c, []).append(d)
        missing = sorted(sel for sel in selectors if sel not in carriers)
        assert not missing, (
            f"layout({layout}): css_block() styles {missing}, which no "
            f"served Div carries")
        bare = sorted(
            sel for sel in selectors for d in carriers[sel]
            if not any(re.search(r"\." + re.escape(sel) + r"\s*\{",
                                 getattr(ss, "css", "") or "")
                       for ss in (d.stylesheets or [])))
        assert not bare, (
            f"layout({layout}): served Divs carry {bare} with no stylesheet "
            f"holding the rule, so the shadow root never applies it")

    def test_the_scheme_background_reaches_the_document(self):
        out, dr = _render(scheme="economist", layout="bs")
        bg = dr.scheme.background_color
        assert bg and bg.startswith("#")
        assert bg in out, (
            f"the scheme background {bg} appears nowhere in the output"
        )


# ======================================================================
# Scheme selection
# ======================================================================

class TestSchemeSelection:

    def test_a_build_level_scheme_is_honoured(self):
        _, dr = _render(scheme="economist")
        assert dr.scheme.name == "economist", dr.scheme.name

    def test_a_graph_level_scheme_is_honoured(self):
        """Parsed, escaped into graph_options, and never read."""
        spec = make_spec(_THREE_SERIES)
        spec["graphs"][0]["graph_options"]["scheme"] = "economist"
        sp = tempfile.mkstemp(".json")[1]
        dp = tempfile.mkstemp(".json")[1]
        op = tempfile.mkstemp(".html")[1]
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(_df()), f)
        dr = DashRenderer(sp, dp, op)
        render_models(dr)
        for p in (sp, dp, op):
            try:
                os.unlink(p)
            except OSError:
                pass
        colours = [str(g.fill_color) for g in _scatter_glyphs(dr)]
        econ = SchemeParser("economist")
        want = [econ.default_color(i, "scatter") for i in range(3)]
        # All three series, in order: an overlap of one colour passed a
        # graph whose scheme reached its first series only (24sep2026).
        # economist's first three colours are none of s2color's, the
        # build's scheme here, so this cannot pass by the build's.
        assert not set(want) & {SchemeParser("s2color").default_color(
            i, "scatter") for i in range(3)}
        assert colours == want, (
            f"graph-level scheme(economist) had no effect: drew {colours}, "
            f"economist would give {want}"
        )

    def test_an_unknown_theme_is_reported_not_silently_substituted(self):
        """A name that is neither a theme alias nor a scheme must be named.

        This used to be written against theme(dark), which was documented
        and absent from the map. The better fix was to make the documented
        name work -- dark is s1rcolor, Stata's own dark scheme, which dash
        ships -- so the case is now tested with a name that really is
        unknown. test_theme_aliases.py covers the six that resolve.
        """
        import warnings
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _render(theme="chartreuse")
        msgs = " ".join(str(w.message) for w in caught)
        assert "chartreuse" in msgs, (
            "an unknown theme fell back to s2color in silence"
        )

    def test_theme_dark_draws_statas_dark_scheme(self):
        """The name the help has always advertised now resolves."""
        import warnings
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _render(theme="dark")
        msgs = " ".join(str(w.message) for w in caught)
        assert "dark" not in msgs, (
            f"theme(dark) is still reported as unknown: {msgs}"
        )

    def test_the_report_names_the_supported_set(self):
        import warnings
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            _render(scheme="notarealscheme")
        msgs = " ".join(str(w.message) for w in caught)
        assert "s2color" in msgs or "economist" in msgs, (
            f"the message does not name any supported scheme: {msgs}"
        )

    def test_the_session_scheme_is_the_default(self):
        """c(scheme) — dash.ado looks up only c(level), c(sysdir_plus), c(os)."""
        spec = make_spec(_THREE_SERIES)
        spec["build_options"]["scheme"] = ""
        spec["build_options"]["theme"] = ""
        spec["build_options"]["session_scheme"] = "economist"
        sp = tempfile.mkstemp(".json")[1]
        dp = tempfile.mkstemp(".json")[1]
        op = tempfile.mkstemp(".html")[1]
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(_df()), f)
        dr = DashRenderer(sp, dp, op)
        render_models(dr)
        for p in (sp, dp, op):
            try:
                os.unlink(p)
            except OSError:
                pass
        assert dr.scheme.name == "economist", (
            f"c(scheme) was ignored; used {dr.scheme.name}"
        )

    def test_an_explicit_scheme_beats_the_session_scheme(self):
        spec = make_spec(_THREE_SERIES)
        spec["build_options"]["scheme"] = "s1mono"
        spec["build_options"]["session_scheme"] = "economist"
        sp = tempfile.mkstemp(".json")[1]
        dp = tempfile.mkstemp(".json")[1]
        op = tempfile.mkstemp(".html")[1]
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(_df()), f)
        dr = DashRenderer(sp, dp, op)
        render_models(dr)
        for p in (sp, dp, op):
            try:
                os.unlink(p)
            except OSError:
                pass
        assert dr.scheme.name == "s1mono"


# ======================================================================
# The remaining discarded keys
# ======================================================================

class TestNoParsedKeyIsDiscarded:

    def test_legend_styling_comes_from_the_scheme(self):
        """legend_bg_color and legend_border_color had zero consumers."""
        plots = [
            {"type": "scatter", "yvar": "mpg", "xvar": "weight",
             "options": {}},
            {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}},
        ]
        _, dr = _render(plots, scheme="economist")
        legends = [l for fig in dr.figures.values() for l in fig.legend]
        assert legends, "no legend was drawn on a two-key figure"
        bg = dr.scheme.legend_bg_color
        assert bg, "the scheme records no legend background"
        assert any(str(l.background_fill_color) == bg for l in legends), (
            f"the legend background is "
            f"{[str(l.background_fill_color) for l in legends]}, not the "
            f"scheme's {bg}"
        )

    def test_the_discrete_colorvar_palette_comes_from_the_scheme(self):
        plots = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                  "options": {"colorvar": "length", "colordiscrete": "yes"}}]
        _, dr = _render(plots, scheme="economist")
        from bokeh.models import CategoricalColorMapper
        mappers = [m for fig in dr.figures.values()
                   for m in fig.select({"type": CategoricalColorMapper})]
        # colorvar() with colordiscrete builds one categorical mapper
        # (measured 24sep2026).  This used to skip when none was built, so
        # losing the mapper -- the very thing under test -- read as a skip.
        assert len(mappers) == 1, (
            f"colorvar(length) colordiscrete built {len(mappers)} "
            f"categorical colour mappers, not one"
        )
        pal = list(mappers[0].palette)
        # Flipped (WP-31 C8b): the scheme's p# cycle was wrong because
        # twoway colours the levels by the scheme's colour rule -- under
        # economist, intensity of its edkblue in n + 1 steps
        # (colorvar_options_truth.json schemes economist) -- which the
        # scheme still decides: s2color's would be hue.
        n = len(mappers[0].factors)
        assert n == 30, n
        rule, start, end = dash_render._dash_colorrule_default(dr.scheme)
        assert rule == "intensity" and end == "#3e647d"
        assert pal == dash_render._dash_colorrule_palette(
            rule, start, end, n + 1)[:n], (
            f"the discrete palette {pal[:4]} ignores the scheme's rule"
        )

    def test_a_schemes_area_intensity_and_minor_grid_reach_both_modes(
            self, tmp_path, monkeypatch):
        """`color minor_grid' reaches the figure, in both modes, and
        `intensity area' -- graph bar's key, which twoway's area ignores
        (measured: a scheme with `intensity area inten40' draws the area
        #486C8C, opaque) -- changes nothing: the area is s2color's p1 at its
        p1area intensity, #486c8c, at 1.0 (WP-30 P1.2b; twoway's SVG, plan
        section 16 Evidence E3).  No shipped scheme draws a minor grid, so
        a scheme written here says otherwise (WP-24)."""
        import warnings
        from bokeh.document import Document
        from bokeh.models import GlyphRenderer, Plot
        monkeypatch.chdir(tmp_path)
        (tmp_path / "wp24probe.scheme").write_text(
            "#include s2color\n"
            "intensity area inten40\n"
            "yesno draw_minor_hgrid yes\n"
            "color minor_grid red\n", encoding="utf-8")
        spec = make_spec([{"type": "area", "yvar": "mpg", "xvar": "weight",
                           "options": {}}])
        spec["build_options"]["scheme"] = "wp24probe"
        sp, dp, ap = (str(tmp_path / n) for n in ("s.json", "d.json", "app.py"))
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(_df()), f)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr = DashRenderer(sp, dp)
            render_models(dr)
            dash_render.ServerAppBuilder(sp, dp).build(ap)
        with open(ap, encoding="utf-8") as fh:
            src = fh.read()
        attach = "if __name__ != '__main__':\n    make_document(curdoc())"
        assert attach in src
        ns = {"__name__": "_wp24_scheme_app"}
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            exec_app(src.replace(attach, "pass"), "_wp24_scheme_app.py", ns)
            doc = Document()
            ns["make_document"](doc)
        served = [f for root in doc.roots for f in root.select({"type": Plot})]
        assert len(served) == 1, served
        for mode, fig in (("saved", dr.figures["g1"]), ("served", served[0])):
            areas = [r.glyph for r in drawn_renderers(fig)
                     if isinstance(r, GlyphRenderer)
                     and type(r.glyph).__name__ == "VArea"]
            assert [a.fill_alpha for a in areas] == [1.0], (mode, areas)
            assert [str(a.fill_color).lower() for a in areas] == \
                ["#486c8c"], (mode, areas)
            # draw_minor_hgrid is the HORIZONTAL axis's grid: the x grid.
            assert [str(g.minor_grid_line_color) for g in fig.xgrid] == \
                ["#ff0000"], (mode, [g.minor_grid_line_color for g in fig.xgrid])
            assert [g.minor_grid_line_color for g in fig.ygrid] == [None], mode

    @pytest.mark.parametrize("attr", [
        a for a in _parsed_scheme_keys() if a not in _UNREAD_KEYS])
    def test_the_key_is_read_somewhere(self, attr):
        """A parsed key with no consumer is a key that does nothing.

        Read from dash_render.py's syntax tree: a load of the SCHEME's
        attribute, not a count of the bare name.  area_alpha and
        minor_grid_color, which only this covered, are also run by the test
        above, since no shipped scheme can show either.

        text_font_size (`gsize text') was parsed and read by nothing, and
        passed the old count only because `.text_font_size' is also Bokeh's
        own name (WP-24, 24sep2026).  It is retired, not given a consumer:
        see test_gsize_text_is_retired_because_stata_draws_nothing_with_it.

        WP-32 (BUGS.md "Harness guards"): the keys are every attribute
        _init_properties assigns, read from its syntax tree; the
        hand-written list named 22 of them."""
        sp = SchemeParser("s2color")
        assert hasattr(sp, attr), (
            f"SchemeParser assigns {attr} but s2color does not carry it")
        # The reads of the SCHEME's attribute, not of any attribute that
        # happens to share its name: `.fill_alpha' occurs in eleven
        # glyph.fill_alpha writes and `.text_font_size' in Bokeh's
        # fig.title.text_font_size, so the old count of the bare name
        # (>= 2, the definition included) could not fail for either
        # (measured 24sep2026).
        reads = _scheme_attr_reads(attr)
        assert reads, f"scheme.{attr} is parsed and never read"

    @pytest.mark.parametrize("attr", sorted(_UNREAD_KEYS))
    def test_an_unread_key_is_still_unread(self, attr):
        """Each exemption is a parsed key nothing reads; the day one gains
        a reader, it is taken off _UNREAD_KEYS (and its BUGS.md entry
        closed)."""
        assert attr in _parsed_scheme_keys(), attr
        assert hasattr(SchemeParser("s2color"), attr), attr
        assert _scheme_attr_reads(attr) == [], (attr,
                                                _scheme_attr_reads(attr))

    def test_the_enumeration_reads_the_code(self):
        keys = _parsed_scheme_keys()
        # Measured 18oct2026: 140 public attributes.
        assert len(keys) >= 140, len(keys)
        for a in ("fill_alpha", "minor_grid_color", "legend_ring",
                  "axis_title_gap_px", "note_font_size"):
            assert a in keys, a
        assert not [a for a in keys if a.startswith("_")]
        assert len(set(keys)) == len(keys)
        # The widened getattr reader: axis_title_gap_px is read only as
        # getattr(getattr(fig, "_dash_scheme", None) or
        # SchemeParser.fallback(), "axis_title_gap_px", None).
        assert _scheme_attr_reads("axis_title_gap_px")


    def test_gsize_text_is_retired_because_stata_draws_nothing_with_it(self):
        """BUGS.md "The scheme's gsize text is parsed and read by nothing".

        Stata's scheme_other.sthlp lists `gsize text' among the entries
        "rarely, if ever, used by schemes shipped with Stata" ("default text
        size when other size not specified").  Every text dash draws is
        drawn by Stata through a text box style that names its own size key
        -- title() heading, subtitle() subheading, caption() body, note()
        `textboxstyle note', axis titles axis_title, tick labels tick_label,
        legend keys key_label -- and no file under StataNow 19.5's
        ado/base/style sets a size from `scheme text'.  So the directive
        stays in the shipped files as a faithful transcription, like
        `draw_major_grid', and SchemeParser no longer offers an attribute
        nothing may read."""
        sp = SchemeParser("s2color")
        assert not hasattr(sp, "text_font_size")
        assert not hasattr(SchemeParser.fallback(), "text_font_size")
        assert _scheme_attr_reads("text_font_size") == []
        # The directive itself is still parsed and carried.
        assert sp._props.get("gsize text") == "medium"
        boxes = _SCHEME_TRUTH_META()["textbox_styles"]
        assert all(v.get("size") != "gsize text" for v in boxes.values()
                   if isinstance(v, dict)), boxes

    @pytest.mark.parametrize("attr", ["bar_alpha", "area_alpha"])
    def test_graph_bars_intensity_keys_are_retired_because_twoway_ignores_them(
            self, attr):
        """`intensity bar' and `intensity area' are graph bar's keys.
        twoway's bar and area ignore them: measured (StataNow 19.5, SVG,
        03oct2026), a scheme of `#include s2color', `intensity bar inten40'
        and `intensity area inten40' draws its bar and area #486C8C, s2color's
        own, while `intensity p1bar inten40' and `intensity p1area inten40'
        draw both #A3B5C5 (plan section 16 Evidence E3, register P1.2.8).
        So SchemeParser no longer offers bar_alpha or area_alpha, as
        `gsize text' was retired (WP-30 P1.2b)."""
        assert not hasattr(SchemeParser("s2color"), attr)
        assert _scheme_attr_reads(attr) == []


# ======================================================================
# The reference line, the plot region's border and note()'s text box,
# from the scheme (S3 batch).  Stata's values are the fixture's, which
# scripts/extract_scheme_truth.py resolves through Stata's own style
# files; test_scheme_visual_truth.py holds four schemes to Stata's SVG.
# ======================================================================

_TRUTH_PATH = os.path.join(_HERE, "fixtures", "scheme_truth.json")


def _SCHEME_TRUTH():
    with open(_TRUTH_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def _SCHEME_TRUTH_META():
    return _SCHEME_TRUTH()["_meta"]


_ALL_SCHEMES = sorted(SchemeParser._BUILTIN_NAMES)


def _both_modes(tmp_path, plots, scheme, gopts=None):
    """The g1 figure of a saved build and of the served app, one spec."""
    import warnings
    from bokeh.document import Document
    from bokeh.models import Plot
    spec = make_spec(plots)
    spec["graphs"][0]["graph_options"].update(gopts or {})
    spec["build_options"]["scheme"] = scheme
    sp, dp, ap = (str(tmp_path / n) for n in ("s.json", "d.json", "app.py"))
    with open(sp, "w") as f:
        json.dump(spec, f)
    with open(dp, "w") as f:
        json.dump(make_data_json(_df()), f)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr = DashRenderer(sp, dp)
        render_models(dr)
        dash_render.ServerAppBuilder(sp, dp).build(ap)
    with open(ap, encoding="utf-8") as fh:
        src = fh.read()
    attach = "if __name__ != '__main__':\n    make_document(curdoc())"
    assert attach in src
    ns = {"__name__": "_s3_scheme_app"}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exec_app(src.replace(attach, "pass"), "_s3_scheme_app.py", ns)
        doc = Document()
        ns["make_document"](doc)
    served = [f for root in doc.roots for f in root.select({"type": Plot})]
    assert len(served) == 1, served
    return {"saved": dr.figures["g1"], "served": served[0]}


def _spans(fig):
    from bokeh.models import Span
    return [m for m in list(fig.center) + list(fig.renderers)
            if isinstance(m, Span)]


def _labels(fig, text):
    """The text boxes reading *text*: a Label (economist's in-band note) or
    a side-panel Title.  Flipped (WP-30 P1.2a): Labels only was wrong
    because twoway places the boxes by the scheme's clock, which S15 draws
    as side-panel Titles."""
    from bokeh.models import Label, Title
    return [m for side in ("below", "above", "center", "left", "right")
            for m in getattr(fig, side)
            if (isinstance(m, Label) or (isinstance(m, Title)
                                         and m is not fig.title))
            and m.text == text]


_ONE_SCATTER = [{"type": "scatter", "yvar": "mpg", "xvar": "weight",
                 "options": {}}]


class TestTheReferenceLineIsTheSchemes:
    """BUGS.md "xline() and yline() are drawn black and dashed under every
    scheme, where s2color draws them cranberry and solid".  Measured
    24sep2026 from twoway's SVG export of `twoway scatter mpg weight,
    xline(3000) yline(20)': s2color one solid #C10534 segment, stcolor
    black and dashed.  Stata's chain: the gridlinestyle class default ->
    `linestyle xyline' -> `color xyline', `linepattern xyline',
    `linewidth xyline'."""

    def test_the_two_measured_schemes(self):
        s2, st = SchemeParser("s2color"), SchemeParser("stcolor")
        assert (s2.xyline_color, s2.xyline_dash) == ("#c10534", [])
        assert st.xyline_color == "#000000" and st.xyline_dash, (
            st.xyline_color, st.xyline_dash)

    @each("name", _ALL_SCHEMES)
    def test_every_scheme_reads_what_stata_resolves(self, name):
        e = _SCHEME_TRUTH()[name]
        sp = SchemeParser(name)
        T = dash_render.OptionTranslator
        assert sp.xyline_color == e["xyline_color"], name
        assert sp.xyline_dash == T.translate_lpattern(e["xyline_pattern"])
        assert sp.xyline_width == T.translate_lwidth(
            e["xyline_line_width"]["name"]), name

    @pytest.mark.parametrize("scheme", ["s2color", "stcolor", "s1rcolor"])
    def test_both_modes_draw_it(self, tmp_path, scheme):
        sp = SchemeParser(scheme)
        figs = _both_modes(tmp_path, _ONE_SCATTER, scheme,
                           {"xline": "3000", "yline": "20"})
        for mode, fig in figs.items():
            spans = _spans(fig)
            assert len(spans) == 2, (mode, spans)
            for s in spans:
                assert str(s.line_color).lower() == sp.xyline_color, (
                    mode, s.line_color)
                assert list(s.line_dash) == list(sp.xyline_dash), (
                    mode, s.line_dash)
                assert s.line_width == sp.xyline_width, (mode, s.line_width)

    def test_an_explicit_suboption_still_wins(self, tmp_path):
        figs = _both_modes(
            tmp_path, _ONE_SCATTER, "s2color",
            {"xline": "3000, lcolor(blue) lpattern(dash) lwidth(thick)"})
        T = dash_render.OptionTranslator
        for mode, fig in figs.items():
            (s,) = _spans(fig)
            assert str(s.line_color).lower() == "#0000ff", mode
            assert list(s.line_dash) == T.translate_lpattern("dash"), mode
            assert s.line_width == T.translate_lwidth("thick"), mode

    def test_a_users_scheme_sets_it(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        (tmp_path / "s3xy.scheme").write_text(
            "#include s2color\ncolor xyline #123456\n"
            "linepattern xyline shortdash\nlinewidth xyline vthick\n",
            encoding="utf-8")
        sp = SchemeParser("s3xy")
        T = dash_render.OptionTranslator
        assert sp.xyline_color == "#123456"
        assert sp.xyline_dash == T.translate_lpattern("shortdash")
        assert sp.xyline_width == T.translate_lwidth("vthick")


class TestThePlotRegionBorderIsTheSchemes:
    """BUGS.md "Every scheme outlines the plot region in black where
    Stata's stcolor, s2color and economist draw no border".  Stata's chain:
    plotregionstyle twoway -> areastyle twoway_plotregion -> its linestyle
    (s2color `plotregion': `color plotregion_line' white; s1color
    `foreground': black; economist `areastyle twoway_plotregion none')."""

    @each("name", _ALL_SCHEMES)
    def test_every_scheme_reads_what_stata_resolves(self, name):
        e = _SCHEME_TRUTH()[name]
        sp = SchemeParser(name)
        if not e["plotregion_line_drawn"]:
            assert sp.plotregion_line_color is None, name
            return
        assert sp.plotregion_line_color == e["plotregion_line_color"], name
        assert sp.plotregion_line_width == \
            dash_render.OptionTranslator.translate_lwidth(
                e["plotregion_line_line_width"]["name"]), name

    @pytest.mark.parametrize("scheme", ["s2color", "economist", "s1mono"])
    def test_both_modes_draw_it(self, tmp_path, scheme):
        sp = SchemeParser(scheme)
        figs = _both_modes(tmp_path, _ONE_SCATTER, scheme)
        for mode, fig in figs.items():
            got = fig.outline_line_color
            if sp.plotregion_line_color is None:
                assert got is None, (mode, got)
            else:
                assert str(got).lower() == sp.plotregion_line_color, (mode,
                                                                     got)
                assert fig.outline_line_width == sp.plotregion_line_width

    def test_plotregion_lcolor_still_wins(self, tmp_path):
        figs = _both_modes(tmp_path, _ONE_SCATTER, "economist",
                           {"plotregion": "lcolor(red)"})
        for mode, fig in figs.items():
            assert str(fig.outline_line_color).lower() in ("red", "#ff0000"), (
                mode, fig.outline_line_color)


class TestNoteIsDrawnInItsTextbox:
    """BUGS.md "economist's note() is drawn as a small black body note
    where Stata draws its reverse_big box".  Measured (truth.json
    fonts.note): 4.1660% of the height, medlarge, #FFFFFF; the box's fill
    is `color reverse_big', emidblue, read from scheme-economist.scheme."""

    @each("name", _ALL_SCHEMES)
    def test_every_scheme_reads_what_stata_resolves(self, name):
        e = _SCHEME_TRUTH()[name]
        sp = SchemeParser(name)
        assert sp.note_textbox == e["note_textbox"]["name"], name
        assert sp.note_text_color == e["note_text_color"], name
        probe = SchemeParser.fallback()
        probe._props = {"gsize x": e["note_text_size"]["name"]}
        assert sp.note_text_font_size == probe._gsize("gsize x"), name
        assert sp.note_box_fill_color == e["note_box_fill_color"], name

    @pytest.mark.parametrize("scheme", ["economist", "s2color", "s1manual"])
    def test_both_modes_draw_it(self, tmp_path, scheme):
        sp = SchemeParser(scheme)
        figs = _both_modes(tmp_path, _ONE_SCATTER, scheme,
                           {"note": "A note"})
        for mode, fig in figs.items():
            (lab,) = _labels(fig, "A note")
            assert lab.text_font_size == sp.note_text_font_size, mode
            assert str(lab.text_color).lower() == sp.note_text_color, mode
            fill = lab.background_fill_color
            if sp.note_box_fill_color is None:
                assert fill is None, (mode, fill)
            else:
                assert str(fill).lower() == sp.note_box_fill_color, mode

    def test_economist_is_white_on_emidblue_at_medlarge(self):
        sp = SchemeParser("economist")
        assert (sp.note_textbox, sp.note_text_font_size, sp.note_text_color,
                sp.note_box_fill_color) == ("reverse_big", "12pt", "#ffffff",
                                            "#7b92a8")

    def test_an_explicit_size_and_colour_still_win(self, tmp_path):
        figs = _both_modes(tmp_path, _ONE_SCATTER, "economist",
                           {"note": "A note, size(small) color(red)"})
        for mode, fig in figs.items():
            (lab,) = _labels(fig, "A note")
            assert str(lab.text_color).lower() in ("red", "#ff0000"), mode
            assert lab.text_font_size != "12pt", mode


class TestHostileSchemeValuesForTheNewKeys:
    """Adversarial (CLAUDE.md rule 18): the new keys read text from a
    user's scheme file in the working directory."""

    def _parse(self, tmp_path, monkeypatch, body):
        import warnings
        monkeypatch.chdir(tmp_path)
        (tmp_path / "s3bad.scheme").write_text(
            "#include s2color\n" + body, encoding="utf-8")
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            sp = SchemeParser("s3bad")
        return sp, [str(x.message) for x in w]

    @pytest.mark.parametrize("name", [
        "../../../../etc/passwd", "<script>alert(1)</script>",
        "small_body;rm", pytest.param("x" * 5000, id="5000-chars"),
        "__class__"])
    def test_an_unknown_note_textbox_is_refused_aloud(
            self, tmp_path, monkeypatch, name):
        """Injection: a box name is a key into a table, never a path or an
        attribute; an unknown one is small_body, said aloud, and the
        warning echoes no markup and not more than 80 characters of it."""
        sp, w = self._parse(tmp_path, monkeypatch,
                            "textboxstyle note %s\n" % name)
        assert sp.note_textbox == "small_body"
        assert sp.note_text_font_size == sp.small_body_font_size
        assert sp.note_text_color == sp.small_body_color
        assert sp.note_box_fill_color is None
        msgs = [m for m in w if "textboxstyle note" in m]
        assert len(msgs) == 1, w
        assert "<script>" not in msgs[0] and len(msgs[0]) < 400, msgs[0]

    @pytest.mark.parametrize("value", [
        "javascript:alert(1)", "#12345g", "url(x)", "‮#ff0000"])
    def test_a_colour_that_is_no_colour_falls_back(
            self, tmp_path, monkeypatch, value):
        sp, _w = self._parse(tmp_path, monkeypatch,
                             "color xyline %s\ncolor plotregion_line %s\n"
                             % (value, value))
        assert re.fullmatch(r"#[0-9a-f]{6}", sp.xyline_color), sp.xyline_color
        assert re.fullmatch(r"#[0-9a-f]{6}", sp.plotregion_line_color), (
            sp.plotregion_line_color)

    @pytest.mark.parametrize("value", ["1e308", "-5", "nan", "inf"])
    def test_an_absurd_width_is_bounded(self, tmp_path, monkeypatch, value):
        """Resource exhaustion: a width a figure cannot draw is not drawn."""
        sp, _w = self._parse(tmp_path, monkeypatch,
                             "linewidth xyline %s\nlinewidth plotregion %s\n"
                             % (value, value))
        for width in (sp.xyline_width, sp.plotregion_line_width):
            assert math.isfinite(width) and 0 <= width <= 100, width

    def test_none_is_no_line(self, tmp_path, monkeypatch):
        sp, _w = self._parse(tmp_path, monkeypatch,
                             "color plotregion_line none\n")
        assert sp.plotregion_line_color is None


# ======================================================================
# The lineplot / line distinction, and its fallback chain
# ======================================================================

class TestLinePatternFollowsStatasOwnChain:
    """``p#lineplot`` and ``p#line`` are different stubs, not a preference.

    Stata resolves a plain ``twoway line`` through
    ``linepattern p#lineplot -> plineplot -> p# -> p``
    (``style/seriesstyle-p#line.style`` then ``style/linestyle-p#line.style``,
    documented in ``scheme_line_plots.sthlp``), while ``linepattern p#line``
    belongs to ``style/linestyle-p#.style`` — the connecting line of
    ``twoway connected``.

    The first fix read ``p#line`` for a line plot, which made s2mono's three
    overlaid lines all solid.  The obvious repair — try ``p#lineplot``, fall
    back to ``p#line`` — is wrong in the other direction: s1mono and stmono1
    declare a varied ``p#line`` cycle and no ``lineplot`` key at all, and
    Stata draws their line plots solid.  Measured from Stata's own files:
    only ``scheme-s2mono.scheme`` and ``scheme-s2gmanual.scheme`` declare a
    ``lineplot`` directive; the three in ``scheme-s2color.scheme`` are
    commented-out examples.
    """

    @pytest.mark.parametrize("name", ["s2mono", "sj", "stsj", "stmono2"])
    def test_a_scheme_that_declares_lineplot_varies_the_pattern(self, name):
        sp = SchemeParser(name)
        got = [sp.default_line_pattern(i) for i in range(3)]
        assert got[0] == [], f"{name} p1 should be solid; got {got[0]}"
        assert got[1] and got[2], (
            f"{name} declares linepattern p2lineplot/p3lineplot; got {got}"
        )

    @pytest.mark.parametrize("name", ["s1mono", "stmono1"])
    def test_a_varied_p_hash_line_does_not_leak_into_a_line_plot(self, name):
        """The regression this class exists for."""
        sp = SchemeParser(name)
        assert sp.p_line_patterns[1], (
            f"{name} is expected to declare a varied p#line cycle; the test "
            f"proves nothing otherwise"
        )
        got = [sp.default_line_pattern(i) for i in range(3)]
        assert got == [[], [], []], (
            f"{name} declares no lineplot key, so Stata draws all three "
            f"lines solid; dash drew {got} by falling back to p#line"
        )

    @pytest.mark.parametrize("name", ["s2color", "stcolor", "economist"])
    def test_a_colour_scheme_draws_solid_lines(self, name):
        sp = SchemeParser(name)
        assert [sp.default_line_pattern(i) for i in range(3)] == [[], [], []]

    def test_a_declared_solid_is_not_mistaken_for_an_absent_key(self):
        """A declared ``solid`` is an empty dash list.

        Resolving the chain by truthiness therefore treats it as absent and
        falls through to a dashed entry further down — which is exactly what
        ``scheme-s2gmanual.scheme`` would trigger, declaring
        ``p#lineplot solid`` over a dashed ``p#line``.
        """
        sp = SchemeParser("s2color")
        sp._props = dict(sp._props)
        sp._props["linepattern p2lineplot"] = "solid"
        sp._props["linepattern p2"] = "dash"
        sp._init_properties()
        assert sp.default_line_pattern(1) == [], (
            "a declared solid fell through to the next key in the chain"
        )

    def test_the_chain_continues_past_an_absent_key(self):
        sp = SchemeParser("s2color")
        sp._props = dict(sp._props)
        sp._props.pop("linepattern p2lineplot", None)
        sp._props["linepattern p2"] = "dash"
        sp._init_properties()
        assert sp.default_line_pattern(1), (
            "an absent lineplot key must fall through to `linepattern p#'"
        )

    def test_a_connected_plot_keeps_reading_p_hash_line(self):
        """p#line is not dead — it is the connecting line's stub."""
        sp = SchemeParser("s1mono")
        assert sp.default_connect_pattern(1) == sp.p_line_patterns[1]
        assert sp.default_connect_pattern(1), (
            "s1mono declares linepattern p2line; a connected plot must use it"
        )

    def test_the_rendered_connecting_line_uses_the_connect_pattern(self):
        plots = [
            {"type": "connected", "yvar": "mpg", "xvar": "weight",
             "options": {}},
            {"type": "connected", "yvar": "price", "xvar": "weight",
             "options": {}},
        ]
        _, dr = _render(plots, scheme="s1mono")
        dashes = []
        for fig in dr.figures.values():
            for r in drawn_renderers(fig):
                g = getattr(r, "glyph", None)
                if g is not None and type(g).__name__ == "Line":
                    dashes.append(list(g.line_dash))
        assert len(dashes) >= 2, dashes
        assert dashes[1] == SchemeParser("s1mono").default_connect_pattern(1), (
            f"the connecting line ignored p#line: {dashes}"
        )


# ======================================================================
# Directives only a user's scheme file carries (TR-26.7)
# ======================================================================

class TestDirectivesOnlyAUserSchemeCarries:
    """Four SchemeParser branches that no shipped scheme reaches.

    dash's twenty shipped schemes are flattened translations: every
    #include chain is resolved when scripts/extract_scheme_truth.py writes
    them, and each p#stub cycle carries only the keys Stata's chain declares
    (S3 batch; they used to carry the chain resolved).  So none of them
    carries

      1. `color plineplot', the line-plot colour of every p# (Stata's
         scheme-s2mono.scheme: `color plineplot black');
      2. `linepattern p1' .. `linepattern p15', the third step of the
         line-plot pattern chain p#lineplot -> plineplot -> p# -> p;
      3. a bare `graphsize N' (scheme-s2color.scheme line 31: `graphsize 5');
      4. `#include <scheme>'.

    A user's scheme may carry any of them -- dash reads a .scheme file from
    the working directory, and Stata's own files carry three of the four
    kinds -- so each test here writes a scheme file into a temporary working
    directory and parses it by name, as dash.sthlp tells a user to.

    The expected values are Stata's, measured 24sep2026 in console StataNow
    19.5 (`stata-mp -b', `graph export' to SVG, graph sizes also read with
    gs_graphinfo): the same scheme text saved as scheme-<name>.scheme in
    Stata's working directory and drawn by twoway on eleven points, as line
    plots unless a test names another plot type.
    An `#include s2color' there is Stata's own scheme-s2color.scheme; here it
    is dash's translation of it.  Each test asserts Stata's value; five were
    strict xfails, pinning the BUGS.md entries TR-26.7 drafted, until the S3
    batch (24sep2026) fixed them; they are plain assertions now (controls
    fail through pytest.fail).

    The last two tests are not about the four branches.  The measurements
    for (2) and (4) found them: after an `#include s2color', a user's
    `linepattern p#' or `color p#' reached a line plot in dash, as in
    Stata, but not a marker, a bar or a connected plot's connecting line.
    """

    # The fifteen patterns of scheme-w26lp.scheme, p1 to p15.  None is solid
    # or blank; each has its own linepattern-<name>.style in Stata's style
    # library and its own OptionTranslator._LPATTERN_MAP entry.
    _PATTERNS = ("dash", "dot", "dash_dot", "shortdash", "shortdash_dot",
                 "longdash", "longdash_dot", "vshortdash", "tight_dot",
                 "dash_3dot", "dash_dot_dot", "longdash_3dot",
                 "longdash_dot_dot", "longdash_shortdash",
                 "shortdash_dot_dot")

    # s2color's p1, p2 and p3 as Stata strokes three overlaid lines under
    # scheme-w26inc.scheme, whose only line is `#include s2color'.
    _S2_P123 = ["#1a476f", "#90353b", "#55752f"]

    # y1 .. y15 = x + i on eleven points, as in the do-file.
    _DF = pd.DataFrame(dict(
        [("x", np.arange(11.0))]
        + [("y%d" % i, np.arange(11.0) + i) for i in range(1, 16)]))

    @pytest.fixture
    def wd(self, tmp_path, monkeypatch):
        """A fresh working directory, where dash reads a user's scheme."""
        monkeypatch.chdir(tmp_path)
        return tmp_path

    @staticmethod
    def _parse(wd, name, text):
        """Write *text* as <name>.scheme in *wd* and parse it by name.

        Returns the parser and the messages of the warnings it raised."""
        import warnings
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            sch = SchemeParser(name)
        return sch, [str(w.message) for w in caught]

    def _lines(self, wd, scheme, n, options=None):
        """A saved one-graph dashboard of n line plots, y1 .. yn on x,
        under the build scheme *scheme*: the figure and its Line glyphs in
        plot order.  *options* maps a plot's index to its options."""
        import warnings
        plots = [{"type": "line", "yvar": "y%d" % (i + 1), "xvar": "x",
                  "options": dict((options or {}).get(i, {}))}
                 for i in range(n)]
        spec = make_spec(plots)
        spec["build_options"]["scheme"] = scheme
        out = wd / ("render%d" % len(list(wd.glob("render*"))))
        out.mkdir()
        sp, dp = str(out / "s.json"), str(out / "d.json")
        with open(sp, "w") as f:
            json.dump(spec, f)
        with open(dp, "w") as f:
            json.dump(make_data_json(self._DF), f)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr = DashRenderer(sp, dp)
            render_models(dr)
        # A scheme that failed to resolve falls back to s2color, which is
        # what several of the expected values are.
        if dr.scheme.name != scheme or dr.scheme.is_fallback:
            pytest.fail("the build drew %r, not the scheme %r"
                        % (dr.scheme.name, scheme))
        fig = dr.figures["g1"]
        return fig, [r.glyph for r in drawn_renderers(fig)
                     if type(getattr(r, "glyph", None)).__name__ == "Line"]

    @staticmethod
    def _base_without_graphsize(wd):
        """w26base.scheme: dash's shipped s2color with its graphsize lines
        taken out, as Stata's scheme-s2color.scheme was for the measurement.

        A base is needed because Stata cannot draw under a scheme with no
        #include at all: `graphsize 3' alone, or `color p1 red' alone,
        makes twoway fail with "option seriesid() not allowed", r(198)."""
        with open(os.path.join(_HERE, "..", "dash-s2color.scheme"),
                  encoding="utf-8") as fh:
            kept = [ln for ln in fh.read().splitlines()
                    if ln.split()[:1] != ["graphsize"]]
        (wd / "w26base.scheme").write_text("\n".join(kept) + "\n",
                                           encoding="utf-8")

    # -- 1. color plineplot --------------------------------------------

    def test_color_plineplot_colours_every_line_plot(self, wd):
        """`color plineplot' is the line-plot colour of each p# that has no
        `color p#lineplot' of its own: style/linestyle-p#line.style sets
        the colour from `scheme p#lineplot', which scheme.class resolves
        through p#lineplot -> plineplot -> p# -> p.

        Measured 24sep2026, `twoway (line y1 x) (line y2 x) (line y3 x)':
        under w26plp (`#include s2color', `color plineplot red') the three
        strokes are #FF0000 / #FF0000 / #FF0000; with `color p2lineplot
        blue' added (w26plp2), #FF0000 / #0000FF / #FF0000; under w26inc
        (`#include s2color' alone), #1A476F / #90353B / #55752F.  Stata's
        red and blue are 255 0 0 and 0 0 255, #ff0000 and #0000ff to
        translate_mcolor."""
        plp, _ = self._parse(wd, "w26plp",
                             "#include s2color\ncolor plineplot red\n")
        plp2, _ = self._parse(wd, "w26plp2", "#include s2color\n"
                              "color plineplot red\ncolor p2lineplot blue\n")
        inc, _ = self._parse(wd, "w26inc", "#include s2color\n")
        want = {"w26inc": self._S2_P123,
                "w26plp": ["#ff0000", "#ff0000", "#ff0000"],
                "w26plp2": ["#ff0000", "#0000ff", "#ff0000"]}
        got = {"w26inc": inc.p_lineplot_colors[:3],
               "w26plp": plp.p_lineplot_colors[:3],
               "w26plp2": plp2.p_lineplot_colors[:3]}
        assert got == want
        # ... and what a saved dashboard strokes.
        for name, colours in want.items():
            _fig, lines = self._lines(wd, name, 3)
            assert [str(g.line_color).lower() for g in lines] == colours, (
                name)

    # -- 2. linepattern p1 .. p15 -----------------------------------------

    def test_linepattern_p_hash_patterns_a_line_plot(self, wd):
        """`linepattern p#' is the third step of the line-plot pattern chain
        (linestyle-p#line.style: `set pattern scheme p#lineplot'), and
        s2color declares neither p#lineplot nor plineplot, so p1 .. p15
        decide.

        Measured 24sep2026: under w26lp (`#include s2color', then
        `linepattern p1 dash' .. `linepattern p15 shortdash_dot_dot', the
        fifteen names of _PATTERNS), a twoway of fifteen lines draws each
        line exactly as it draws that line given `lpattern(<its name>)'
        under the same scheme: every dash segment of all fifteen series is
        the same <line> element, coordinate for coordinate, in the two SVGs,
        and the dash and gap lengths, in units of 0.04in (28.8 of the SVG's
        720 per inch), are the linepattern-<name>.style values (dash 2 1,
        dot .1 .7, ...).  The fifteen are pairwise distinct and none is
        solid; under w26inc all fifteen are solid paths.

        So the comparison is by pattern identity: dash must draw line i as
        it draws lpattern(<name i>), translate_lpattern's list.  The lists
        are dash's own renderings of the names (_LPATTERN_MAP: dash [8, 4]
        where Stata's style is 2 1), not Stata's lengths."""
        text = "#include s2color\n" + "".join(
            "linepattern p%d %s\n" % (i + 1, p)
            for i, p in enumerate(self._PATTERNS))
        lp, _ = self._parse(wd, "w26lp", text)
        inc, _ = self._parse(wd, "w26inc", "#include s2color\n")
        named = [dash_render.OptionTranslator.translate_lpattern(p)
                 for p in self._PATTERNS]
        assert all(named) and len({str(d) for d in named}) == 15, named
        assert [inc.default_line_pattern(i) for i in range(15)] == [[]] * 15
        assert [lp.default_line_pattern(i) for i in range(15)] == named
        # The glyphs: the scheme's fifteen lines, the same fifteen given
        # lpattern(<name>) explicitly (the twin of the Stata comparison),
        # and the fifteen under the include alone.
        _f, by_scheme = self._lines(wd, "w26lp", 15)
        _f, by_option = self._lines(
            wd, "w26lp", 15,
            {i: {"lpattern": p} for i, p in enumerate(self._PATTERNS)})
        _f, plain = self._lines(wd, "w26inc", 15)
        assert [list(g.line_dash) for g in by_scheme] == named
        assert [list(g.line_dash) for g in by_option] == named
        assert [list(g.line_dash) for g in plain] == [[]] * 15

    # -- 3. a bare graphsize ------------------------------------------------

    def test_a_bare_graphsize_sizes_nothing(self, wd):
        """Stata reads a bare `graphsize N' for no graph's size.

        setscheme stores a two-token line as the class default,
        `.graphsize._default', and scheme.class's `style' program returns
        `_default' only for an EMPTY id, while every graph family asks for
        `scheme x' and `scheme y' (style/graphstyle-default.style: `set
        declared_xsize scheme x').  Measured 24sep2026 on w26base, Stata's
        scheme-s2color.scheme without its three graphsize lines, which draws
        6 x 3in given `graphsize x 6' and `graphsize y 3':

          + `graphsize 3'                  twoway r(198), nothing drawn
          + `graphsize 3', `graphsize x 6'  r(198)
          + `graphsize 3', `graphsize y 3'  r(198)
          s2color's own `graphsize 5' kept, x and y removed: r(198)

        as does w26base with no graphsize at all, or with x or y alone;
        given xsize(6) ysize(3) as options, each of these schemes draws 6 x
        3in.  Under `set trace on', scheme.class's `style' program finds no
        `graphsize x', and graph_g.drawgraph reads `local xsize = .' and
        `local ysize = .' and runs `gdi init . . 234 242 243 , live', which
        is the r(198).  dash read the bare key as the default of both, so
        it sized the three (3.0, 3.0), (6.0, 3.0) and (3.0, 3.0).  Stata's
        missing declared size is None in dash's terms -- what graphsize_x
        holds when a scheme declares no size, as w26base alone shows below.
        The cases where dash and Stata agree are
        test_a_bare_graphsize_beside_an_explicit_pair_changes_nothing."""
        self._base_without_graphsize(wd)
        base, _ = self._parse(wd, "w26c0", "#include w26base\n")
        if (base.graphsize_x, base.graphsize_y) != (None, None):
            pytest.fail("control: w26base still declares a size, %r"
                        % ((base.graphsize_x, base.graphsize_y),))
        got = {}
        for name, text in (("w26c1", "graphsize 3\n"),
                           ("w26c3", "graphsize 3\ngraphsize x 6\n"),
                           ("w26d3", "graphsize 3\ngraphsize y 3\n")):
            sch, _ = self._parse(wd, name, "#include w26base\n" + text)
            got[name] = (sch.graphsize_x, sch.graphsize_y)
        assert got == {"w26c1": (None, None), "w26c3": (6.0, None),
                       "w26d3": (None, 3.0)}

    def test_a_bare_graphsize_beside_an_explicit_pair_changes_nothing(
            self, wd):
        """Where x and y are both declared, a bare key changes nothing, in
        Stata and in dash.  Measured 24sep2026: `#include s2color' then
        `graphsize 3' (w26gs2) draws 5.5 x 4in, s2color's own size
        (gs_graphinfo xsize 5.5, ysize 4; SVG width="5.500in"
        height="4.000in"); `graphsize 2', `graphsize x 6', `graphsize y 3'
        on w26base (w26d4) draws 6 x 3in.  A saved dashboard takes each
        pair's proportions as its figure's aspect_ratio: 5.5 / 4 and 6 / 3."""
        self._base_without_graphsize(wd)
        s2, _ = self._parse(wd, "w26gs2", "#include s2color\ngraphsize 3\n")
        pair, _ = self._parse(wd, "w26d4", "#include w26base\ngraphsize 2\n"
                              "graphsize x 6\ngraphsize y 3\n")
        assert (s2.graphsize_x, s2.graphsize_y) == (5.5, 4.0)
        assert (pair.graphsize_x, pair.graphsize_y) == (6.0, 3.0)
        fig_s2, _l = self._lines(wd, "w26gs2", 1)
        fig_pair, _l = self._lines(wd, "w26d4", 1)
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x title and
        # colour key labels"): the figure keeps what the graph margin leaves; its
        # graph region box round it keeps the graph's shape.
        assert fig_s2.aspect_ratio == pytest.approx(dash_render._dash_inner_ratio(
            5.5 / 4.0, fig_s2._dash_gmargin))
        assert fig_pair.aspect_ratio == pytest.approx(dash_render._dash_inner_ratio(
            6.0 / 3.0, fig_pair._dash_gmargin))

    # -- 4. #include ---------------------------------------------------------

    def test_an_include_supplies_what_the_file_leaves_unsaid(self, wd):
        """Measured 24sep2026: under w26inc, whose only line is `#include
        s2color', Stata draws s2color as it is -- strokes #1A476F / #90353B
        / #55752F, background #EAF2F3, 5.5 x 4in -- and under a scheme with
        no #include it draws nothing (`color p1 red' alone: "option
        seriesid() not allowed", r(198)).  dash's #include resolves to its
        own translation of s2color, which is generated from Stata's file;
        the control is the same kind of file without the #include."""
        inc, _ = self._parse(wd, "w26inc", "#include s2color\n")
        alone, _ = self._parse(wd, "w26gs0", "color p1 red\n")
        assert inc.p_lineplot_colors[:3] == self._S2_P123
        assert inc.background_color == "#eaf2f3"
        assert (inc.graphsize_x, inc.graphsize_y) == (5.5, 4.0)
        assert alone.background_color != "#eaf2f3"
        assert alone.p_lineplot_colors[1:3] != self._S2_P123[1:3]
        assert (alone.graphsize_x, alone.graphsize_y) == (None, None)
        fig, lines = self._lines(wd, "w26inc", 3)
        assert [str(g.line_color).lower() for g in lines] == self._S2_P123
        assert str(fig.border_fill_color).lower() == "#eaf2f3"
        # Flipped (BUGS.md "A graph's canvas ended before its own x axis, x title and
        # colour key labels"): the figure keeps what the graph margin leaves; its
        # graph region box round it keeps the graph's shape.
        assert fig.aspect_ratio == pytest.approx(dash_render._dash_inner_ratio(
            5.5 / 4.0, fig._dash_gmargin))

    def test_an_include_overwrites_the_directives_above_it(self, wd):
        """Stata splices an #include in where it stands: setscheme reads the
        file line by line, runs `.setscheme , scheme(<name>)' at the
        #include, and a later assignment to a key overwrites an earlier
        one.  So a directive ABOVE the #include loses to the included
        scheme's own.  Measured 24sep2026: `color p1 red' then `#include
        s2color' (w26ord) strokes line 1 #1A476F, s2color's navy, and line
        2 #90353B; the two lines the other way round (w26ord2) stroke
        #FF0000 and #90353B.  _parse_file let the parent fill only the keys
        the child had not set, so dash kept red either way; it now splices
        the #include in at its line.  (Stata's
        scheme_files help tells a user to put the #include "before any
        scheme-file entries".)"""
        after, _ = self._parse(wd, "w26ord2",
                               "#include s2color\ncolor p1 red\n")
        if after.p_lineplot_colors[:2] != ["#ff0000", "#90353b"]:
            pytest.fail("control: `#include s2color' then `color p1 red' "
                        "gives %r" % (after.p_lineplot_colors[:2],))
        before, _ = self._parse(wd, "w26ord",
                                "color p1 red\n#include s2color\n")
        assert before.p_lineplot_colors[:2] == ["#1a476f", "#90353b"]

    def test_an_include_that_resolves_nowhere_stands_s2color_in(self, wd):
        """Stata does not skip an #include it cannot find: setscheme runs
        `.setscheme , scheme(s2color)' in its place and says so.  Measured
        24sep2026 in a session whose c(scheme) is stcolor: `#include
        w26nosuch' then `color p1 red' (w26bad) prints "(note: scheme
        w26nosuch not found, using s2color)", returns rc 0, and draws
        s2color with p1 red -- strokes #FF0000 / #90353B / #55752F,
        background #EAF2F3, 5.5 x 4in.  dash skipped the line in silence,
        as dash.sthlp said it did: p2 and p3 fell to the parser's #000000,
        the background to #d9e8f0, the size to none, and nothing was said.
        It now stands s2color in with Stata's note, and dash.sthlp says so
        (TestWhatAnIncludeResolvesTo in test_help_claims_8.py).  The control is the same file with `#include
        s2color' written out."""
        ref, _ = self._parse(wd, "w26ref",
                             "#include s2color\ncolor p1 red\n")
        want = (["#ff0000", "#90353b", "#55752f"], "#eaf2f3", (5.5, 4.0))
        if (ref.p_lineplot_colors[:3], ref.background_color,
                (ref.graphsize_x, ref.graphsize_y)) != want:
            pytest.fail("control: `#include s2color' then `color p1 red' "
                        "is not s2color with a red p1")
        sch, said = self._parse(wd, "w26bad",
                                "#include w26nosuch\ncolor p1 red\n")
        assert (sch.p_lineplot_colors[:3], sch.background_color,
                (sch.graphsize_x, sch.graphsize_y)) == want
        assert any("w26nosuch" in m and "s2color" in m for m in said), said

    # -- found on the way: what a child's p# reaches through an #include --

    def test_a_connected_line_follows_the_p_hash_line_chain_to_p_hash(
            self, wd):
        """A connected plot's connecting line is styled by
        style/linestyle-p#.style, `set pattern scheme p#line', and
        scheme.class resolves `p#line' through p#line -> pline -> p# -> p as
        it does every p#stub.  Stata's scheme-s2color.scheme declares no
        `linepattern p#line', so under w26lp the chain reaches the child's
        p#.  Measured 24sep2026: `twoway (connected y1 x) (connected y2 x)
        (connected y3 x)' under w26lp draws the three connecting lines
        exactly as `lpattern(dash)', `lpattern(dot)' and `lpattern(dash_dot)'
        draw them (every segment the same), and solid under w26inc.

        dash drew them solid, for two reasons, each fixed in the S3 batch
        (fixing either alone did not change that): the shipped
        schemes/s2color.scheme declares `linepattern p1line solid' ..
        `p15line solid', the extractor's resolution of Stata's chain, so
        the parent's p#line stopped the chain before the child's p#; and
        SchemeParser.p_line_patterns read `linepattern p#line' alone,
        with no chain after it."""
        text = "#include s2color\n" + "".join(
            "linepattern p%d %s\n" % (i + 1, p)
            for i, p in enumerate(self._PATTERNS))
        lp, _ = self._parse(wd, "w26lp", text)
        inc, _ = self._parse(wd, "w26inc", "#include s2color\n")
        if [inc.default_connect_pattern(i) for i in range(3)] != [[]] * 3:
            pytest.fail("control: s2color's connecting lines are not solid")
        assert [lp.default_connect_pattern(i) for i in range(3)] == [
            dash_render.OptionTranslator.translate_lpattern(p)
            for p in self._PATTERNS[:3]]

    def test_a_child_colour_p_hash_reaches_markers_bars_and_connected_lines(
            self, wd):
        """Stata's scheme-s2color.scheme declares `color p1' .. `color p15'
        and no `color p#mark', `color p#bar' or `color p#line', so a child's
        `color p1' reaches every p1 stub through p#stub -> pstub -> p# -> p.
        Measured 24sep2026 under w26ord2 (`#include s2color', then `color p1
        red'), two series each:

          twoway scatter    series 1 markers fill and outline #FF0000
          twoway connected  series 1 connecting line and markers #FF0000
          twoway bar        series 1 outline #FF0000, fill #FF3333
          twoway line       series 1 #FF0000

        and series 2 in s2color's #90353B (bar fill #A65D62).  The bar fill
        is the outline colour at s2color's bar intensity, 80 per cent toward
        white (0.8 * c + 0.2 * 255 per channel: red gives #FF3333, navy
        #486C8C), so default_color's value for a bar is the outline's.
        Under w26inc every series-1 element is #1A476F (bar fill #486C8C).

        dash gave the line plot red, as Stata does, but the markers, the
        connecting line and the bars navy: the shipped schemes/s2color.scheme
        declared `color p#mark', `color p#bar' and `color p#line' outright
        (the extractor's resolution of Stata's chain, #1a476f for p1), and
        an included key the child does not set stands.  The files now carry
        only the keys Stata declares, and the parser follows the chain."""
        red, _ = self._parse(wd, "w26ord2", "#include s2color\ncolor p1 red\n")
        inc, _ = self._parse(wd, "w26inc", "#include s2color\n")
        kinds = ("line", "scatter", "connected", "bar")
        if [inc.default_color(0, k) for k in kinds] != ["#1a476f"] * 4:
            pytest.fail("control: s2color's p1 is not navy for every kind")
        if (red.default_color(0, "line"), red.default_color(1, "scatter")) \
                != ("#ff0000", "#90353b"):
            pytest.fail("control: the child's red did not reach the line "
                        "plot, or reached series 2")
        assert {k: red.default_color(0, k) for k in kinds} == {
            k: "#ff0000" for k in kinds}


# ======================================================================
# A child's p# through every shipped scheme (S3 batch)
# ======================================================================

class TestAChildPHashReachesWhatStatasChainReaches:
    """`#include <scheme>' then `color p1 red' and `linepattern p1 dash',
    for each of the twenty shipped schemes, against what Stata draws.

    Measured 24sep2026 in console StataNow 19.5 (`stata-mp -b'): for each
    scheme S, scheme-w26red_S.scheme (the three lines above) and
    scheme-w26inc_S.scheme (`#include S' alone) in the working directory,
    `twoway scatter|connected|bar|line y1 x, scheme(...) nodraw' on eleven
    points, and the first plot's resolved style read from the graph object:
    `.Graph.plotregion1.plot1.style.marker.fillcolor.setting' and
    `.marker.linestyle.color' (scatter), `.line.color' and `.line.pattern'
    (connected's connecting line, and line), `.area.linestyle.color' and
    `.area.shadestyle.color' (bar).  Under w26red_S:

      * markers (fill and outline) and bars (outline and fill): 255 0 0 in
        all twenty;
      * the connecting line's colour: 255 0 0 except in the nine schemes of
        _CONNECT_COLOUR_KEPT, which keep their own `color pline' (or, in
        s2gmanual, `color p#line'), the value under w26inc_S;
      * the connecting line's pattern: dash except in _CONNECT_PATTERN_KEPT,
        whose declared `linepattern p#line' keeps it solid;
      * a line plot's colour and pattern: 255 0 0 and dash except in
        _LINEPLOT_KEPT, which declare `p#lineplot' or `plineplot' keys.

    So Stata's chain p#stub -> pstub -> p# -> p decides, per scheme; the
    kept values are the scheme's own (#000000, or #606060 in s2gmanual).

    Measured 03oct2026 over StataCorp's six internal schemes (WP-30 S07,
    test_wp30_truth.cscript SX-05): every one follows the not-kept rows:
    red markers, bars, connected and line, dashed; both symbols diamond;
    both sizes 4.8611 (huge).
    """

    _SCHEMES = sorted(SchemeParser._BUILTIN_NAMES)
    _RED = "#ff0000"
    _CONNECT_COLOUR_KEPT = {
        "stmono1": "#000000", "stmono2": "#000000", "stsj": "#000000",
        "s2mono": "#000000", "s1mono": "#000000", "sj": "#000000",
        "s2manual": "#000000", "s1manual": "#000000", "s2gmanual": "#606060"}
    _CONNECT_PATTERN_KEPT = {"stmono1", "s1mono", "s1manual"}
    _LINEPLOT_KEPT = {
        "stmono2": "#000000", "stsj": "#000000", "s2mono": "#000000",
        "sj": "#000000", "s2manual": "#000000", "s2gmanual": "#606060"}

    @pytest.fixture
    def wd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        return tmp_path

    @staticmethod
    def _parse(wd, name, text):
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        return SchemeParser(name)

    def test_the_twenty_are_the_ones_measured(self):
        assert len(self._SCHEMES) == 26  # 20 -> 26: P1.25a ships the six StataCorp schemes
        kept = (set(self._CONNECT_COLOUR_KEPT) | self._CONNECT_PATTERN_KEPT
                | set(self._LINEPLOT_KEPT))
        assert kept <= set(self._SCHEMES)

    @each("scheme", _SCHEMES)
    def test_what_a_child_p1_reaches(self, wd, scheme):
        red = self._parse(wd, "w26red_" + scheme, "#include %s\ncolor p1 red\n"
                          "linepattern p1 dash\n" % scheme)
        inc = self._parse(wd, "w26inc_" + scheme, "#include %s\n" % scheme)
        dash = dash_render.OptionTranslator.translate_lpattern("dash")
        # Markers and bars: always the child's red.
        assert red.default_color(0, "scatter") == self._RED
        assert red.default_color(0, "bar") == self._RED
        # The connecting line.
        want = self._CONNECT_COLOUR_KEPT.get(scheme, self._RED)
        assert red.default_color(0, "connected") == want
        if scheme in self._CONNECT_COLOUR_KEPT:
            assert inc.default_color(0, "connected") == want
        want_pat = ([] if scheme in self._CONNECT_PATTERN_KEPT else dash)
        assert red.default_connect_pattern(0) == want_pat
        # A line plot.
        want = self._LINEPLOT_KEPT.get(scheme, self._RED)
        assert red.default_color(0, "line") == want
        assert red.default_line_pattern(0) == (
            inc.default_line_pattern(0) if scheme in self._LINEPLOT_KEPT
            else dash)
        # Series 2 is the scheme's own, for every kind.
        for kind in ("scatter", "bar", "connected", "line"):
            assert red.default_color(1, kind) == inc.default_color(1, kind)
        assert red.default_connect_pattern(1) == inc.default_connect_pattern(1)

    @each("scheme", _SCHEMES)
    def test_the_shipped_file_draws_what_it_drew(self, scheme):
        """Carrying only the keys Stata declares changes nothing a shipped
        scheme draws: every cycle equals the fixture, which records Stata's
        own resolution of its chain."""
        with open(os.path.join(_HERE, "fixtures", "scheme_truth.json"),
                  encoding="utf-8") as fh:
            truth = json.load(fh)[scheme]
        sp = SchemeParser(scheme)
        for key in ("p_colors", "p_line_colors", "p_bar_colors",
                    "p_mark_colors", "p_markline_colors",
                    "p_label_colors", "p_lineplot_colors"):
            assert [c.lower() for c in getattr(sp, key)] == [
                c.lower() for c in truth[key]], key
            assert getattr(sp, key.replace("colors", "alphas")) == [
                None if p is None else p / 100.0
                for p in truth[key + "_opacity"]], key
        # WP-30 P1.4b: the marker-label sizes, in points at Stata's 4-inch
        # reference.
        assert [dash_render.OptionTranslator.css_to_pt(s)
                for s in sp.p_label_sizes] == [
            d["pt_at_4in"] for d in truth["p_label_sizes"]]
        for key in ("p_line_patterns", "p_lineplot_patterns"):
            assert getattr(sp, key) == [
                dash_render.OptionTranslator.translate_lpattern(p)
                for p in truth[key]], key


# ======================================================================
# #include: order, a name that resolves nowhere, and its bounds (S3 batch)
# ======================================================================

class TestAnIncludeIsSplicedWhereItStands:
    """The #include rules Stata applies, and the bounds that keep a hostile
    file from turning them into an exhaustion or a read outside the
    sandbox.  Stata's note, measured 24sep2026 (`#include w26nosuch'):
    "(note: scheme w26nosuch not found, using s2color)", rc 0."""

    @pytest.fixture
    def wd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        return tmp_path

    @staticmethod
    def _parse(wd, name, text):
        import warnings
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            sch = SchemeParser(name)
        return sch, [str(w.message) for w in caught]

    def test_a_repeated_include_overwrites_again(self, wd):
        """`#include s2color', `color p1 red', `#include s2color': the
        second include puts s2color's navy back, as any later line does."""
        sch, _ = self._parse(wd, "rep", "#include s2color\ncolor p1 red\n"
                             "#include s2color\n")
        assert sch.p_colors[0] == "#1a476f"

    def test_the_note_is_statas(self, wd):
        _sch, said = self._parse(wd, "bad", "#include w26nosuch\n")
        assert any("(note: scheme w26nosuch not found, using s2color)" in m
                   for m in said), said

    def test_an_include_that_escapes_is_not_read_and_s2color_stands_in(
            self, tmp_path, monkeypatch):
        """Adversarial (traversal and symlink): an #include that points
        outside the working directory and dash's schemes folder is refused
        by _resolve_path's containment, and s2color stands in, never the
        file outside."""
        inside, outside = tmp_path / "in", tmp_path / "out"
        inside.mkdir()
        outside.mkdir()
        secret = outside / "secret.scheme"
        secret.write_text("color background #5ec2e7\ncolor p2 #5ec2e7\n")
        (inside / "link.scheme").symlink_to(secret)
        monkeypatch.chdir(inside)
        s2 = SchemeParser("s2color")
        for spelling in ("../out/secret", "../out/secret.scheme", str(secret),
                         "link", "..%s..%sout%ssecret.scheme"
                         % (os.sep, os.sep, os.sep)):
            sch, said = self._parse(inside, "evil",
                                    "#include %s\ncolor p1 red\n" % spelling)
            assert sch.background_color == s2.background_color, spelling
            assert sch.p_colors[1] == s2.p_colors[1], spelling
            assert sch.p_colors[0] == "#ff0000", spelling
            assert any("using s2color" in m for m in said), (spelling, said)

    def test_a_hostile_name_is_printed_bounded_and_printable(self, wd):
        """Adversarial (injection into the log): control characters are
        dropped from the echoed name and it is cut at 80 characters."""
        name = "x\x1b[31m" + "y" * 5000
        _sch, said = self._parse(wd, "inj", "#include %s\n" % name)
        notes = [m for m in said if "not found" in m]
        assert notes and all("\x1b" not in m for m in notes)
        assert all(len(m) < 400 for m in notes), [len(m) for m in notes]

    def test_ten_thousand_unresolvable_includes_are_cheap_and_quiet(self, wd):
        """Adversarial (resource exhaustion): 10,000 distinct #include lines
        that resolve nowhere.  Measured before the bound: 17s, each line a
        path resolution.  Now the first _MAX_SCHEME_INCLUDES are read (each
        splicing s2color, parsed once), the rest are not, and the warnings
        are bounded: _MAX_INCLUDE_NOTES notes, one saying more were not
        noted, one saying the rest were not read."""
        import time
        text = "".join("#include nosuch%d\n" % i for i in range(10000))
        t0 = time.monotonic()
        sch, said = self._parse(wd, "flood", text + "color p1 red\n")
        assert time.monotonic() - t0 < 5
        assert sch.p_colors[:2] == ["#ff0000", "#90353b"]
        assert len(said) == SchemeParser._MAX_INCLUDE_NOTES + 2, said
        assert any(str(dash_render._MAX_SCHEME_INCLUDES) in m
                   and "not read" in m for m in said), said

    def test_the_include_bound_leaves_ordinary_chains_whole(self, wd):
        """_MAX_SCHEME_INCLUDES #include lines are all read; one more is
        not.  Each includes a distinct file that sets its own key."""
        n = dash_render._MAX_SCHEME_INCLUDES
        for i in range(n + 1):
            (wd / ("ib%d.scheme" % i)).write_text("color ib%d #%06x\n"
                                                  % (i, i))
        sch, said = self._parse(wd, "ibtop", "".join(
            "#include ib%d\n" % i for i in range(n + 1)))
        assert all("color ib%d" % i in sch._props for i in range(n))
        assert "color ib%d" % n not in sch._props
        assert len(said) == 1, said

    def test_a_diamond_of_includes_is_parsed_once_per_file(self, wd):
        """Adversarial (resource exhaustion): 30 levels, each file including
        the next one twice, is 2^30 paths; each file is read once."""
        import time
        n = 30
        for i in range(n):
            nxt = ("#include dd%d\n#include dd%d\n" % (i + 1, i + 1)
                   if i < n - 1 else "#include s2color\n")
            (wd / ("dd%d.scheme" % i)).write_text(
                nxt + "color dd%d #%06x\n" % (i, i))
        t0 = time.monotonic()
        sch, _ = self._parse(wd, "diamond", "#include dd0\n")
        assert time.monotonic() - t0 < 10
        assert all("color dd%d" % i in sch._props for i in range(n))
        assert sch.p_colors[0] == "#1a476f"

    def test_a_cycle_and_a_10000_deep_chain_terminate(self, wd):
        import time
        (wd / "cyc_a.scheme").write_text("#include cyc_b\ncolor p1 red\n")
        (wd / "cyc_b.scheme").write_text("#include cyc_a\ncolor p2 blue\n")
        n = 10000
        for i in range(n):
            (wd / ("deep%d.scheme" % i)).write_text(
                ("#include deep%d\n" % (i + 1)) if i < n - 1 else
                "color p1 red\n")
        t0 = time.monotonic()
        a, _ = self._parse(wd, "cyc_top", "#include cyc_a\n")
        d, said = self._parse(wd, "deep_top", "#include deep0\n")
        assert time.monotonic() - t0 < 10
        assert a.p_colors[:2] == ["#ff0000", "#0000ff"]
        assert d.p_colors[0] != "#ff0000"     # past the depth bound
        assert any(str(dash_render._MAX_SCHEME_INCLUDE_DEPTH) in m
                   for m in said)


# A child's `symbol p' / `symbol p#' through every shipped scheme (S3 batch)
# ======================================================================

class TestAChildSymbolReachesWhatStatasChainReaches:
    """`#include <scheme>' then `symbol p diamond', `symbol p1 diamond' or
    `symbol p2 diamond', for each of the twenty shipped schemes, against
    what Stata draws.

    Measured 24sep2026 in console StataNow 19.5 (`stata-mp -b', S3 batch):
    `twoway scatter y1 y2 x, scheme(<child>) nodraw', then
    `.Graph.plotregion1.plot1.style.marker.symbol.setting' and plot2's.
    style/markerstyle-p#.style reads `symbol p#', which scheme.class falls
    back to `symbol p' for.  Under `symbol p diamond' both markers are
    diamonds in the eleven schemes whose chain declares only `symbol p'
    (s2color's `symbol p circle'); the nine of _DECLARE_P_HASH, whose chain
    declares `symbol p1'..`symbol p15' (scheme-s1mono.scheme:135-149,
    scheme-s2mono.scheme:152-166), keep circle / diamond.  `symbol p1
    diamond' makes plot 1 a diamond and leaves plot 2 the scheme's own in
    all twenty; `symbol p2 diamond' the other way round.

    The shipped files wrote the fallback out, `symbol p1 circle' ..
    `symbol p15 circle', keys Stata's s2color does not write, so a bare
    `symbol p diamond' reached no plot in the eleven.

    Measured 03oct2026 over StataCorp's six internal schemes (WP-30 S07,
    test_wp30_truth.cscript SX-05): every one follows the not-kept rows:
    red markers, bars, connected and line, dashed; both symbols diamond;
    both sizes 4.8611 (huge)."""

    _SCHEMES = sorted(SchemeParser._BUILTIN_NAMES)
    _DECLARE_P_HASH = {"stmono1", "stmono2", "stsj", "s2mono", "s1mono",
                       "sj", "s2manual", "s1manual", "s2gmanual"}
    _DIAMOND = dash_render.OptionTranslator.translate_msymbol("diamond")
    _CIRCLE = dash_render.OptionTranslator.translate_msymbol("circle")

    @pytest.fixture
    def wd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        return tmp_path

    @staticmethod
    def _parse(wd, name, text):
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        return SchemeParser(name)

    def test_the_nine_are_a_subset_of_the_twenty(self):
        assert len(self._SCHEMES) == 26  # 20 -> 26: P1.25a ships the six StataCorp schemes
        assert self._DECLARE_P_HASH <= set(self._SCHEMES)

    @each("scheme", _SCHEMES)
    def test_a_bare_symbol_p(self, wd, scheme):
        sp = self._parse(wd, "b2sp_" + scheme,
                         "#include %s\nsymbol p diamond\n" % scheme)
        inc = self._parse(wd, "b2inc_" + scheme, "#include %s\n" % scheme)
        if scheme in self._DECLARE_P_HASH:
            assert sp.p_symbols == inc.p_symbols
            assert sp.p_symbols[:2] == [self._CIRCLE, self._DIAMOND]
        else:
            assert inc.p_symbols == [self._CIRCLE] * 15
            assert sp.p_symbols == [self._DIAMOND] * 15

    @each("scheme", _SCHEMES)
    def test_a_symbol_p_hash(self, wd, scheme):
        inc = self._parse(wd, "b2inc_" + scheme, "#include %s\n" % scheme)
        p1 = self._parse(wd, "b2sp1_" + scheme,
                         "#include %s\nsymbol p1 diamond\n" % scheme)
        p2 = self._parse(wd, "b2sp2_" + scheme,
                         "#include %s\nsymbol p2 diamond\n" % scheme)
        assert p1.p_symbols[0] == self._DIAMOND
        assert p1.p_symbols[1:] == inc.p_symbols[1:]
        assert p2.p_symbols[1] == self._DIAMOND
        assert p2.p_symbols[0] == inc.p_symbols[0]
        assert p2.p_symbols[2:] == inc.p_symbols[2:]

    @each("scheme", _SCHEMES)
    def test_the_shipped_file_draws_the_symbols_it_drew(self, scheme):
        """Carrying only the declared symbol keys changes nothing a shipped
        scheme draws: every symbol equals the fixture's resolution."""
        with open(os.path.join(_HERE, "fixtures", "scheme_truth.json"),
                  encoding="utf-8") as fh:
            truth = json.load(fh)[scheme]
        assert SchemeParser(scheme).p_symbols == [
            dash_render.OptionTranslator.translate_msymbol(s)
            for s in truth["p_symbols"]]

    @each("scheme", _SCHEMES)
    def test_the_shipped_file_declares_only_what_stata_declares(self, scheme):
        """No `symbol p#' line a Stata file in the chain does not write:
        each one the file carries is `transcribed' in its provenance."""
        path = os.path.join(_HERE, "..", "dash-" + scheme + ".scheme")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        keys = re.findall(r"(?m)^symbol\s+(p\d*)\s", text)
        assert keys, scheme
        for key in keys:
            assert re.search(r"(?m)^\* provenance: symbol %s -- transcribed "
                             % key, text), (scheme, key)

    def test_a_hostile_symbol_value_falls_back_quietly(self, wd):
        """Adversarial (injection): a `symbol p' value that is no Stata
        symbol -- markup, a control character, a megabyte -- is not drawn;
        the cycle falls back to circle rather than raising, and nothing of
        the value reaches the parsed cycle."""
        for bad in ("<script>alert(1)</script>", "diamond\x1b[31m",
                    "x" * 1_000_000, "../../etc/passwd"):
            sch = self._parse(wd, "b2bad", "#include s2color\nsymbol p %s\n"
                              % bad)
            assert sch.p_symbols == [self._CIRCLE] * 15, bad[:40]


class TestAChildSymbolsizeReachesWhatStatasChainReaches:
    """`#include <scheme>' then `symbolsize p huge' or `symbolsize p1
    huge', for each of the twenty shipped schemes, against what Stata
    draws.  style/markerstyle-p#.style says `set size scheme p#', so the
    size follows `symbolsize p#' -> `symbolsize p', per plot.

    Measured 24sep2026 (S3 batch), `twoway scatter y1 y2 x' and
    `.Graph.plotregion1.plot<k>.style.marker.size.setting': under
    `symbolsize p huge' both plots are 4.8611 (huge) in twenty-five schemes,
    and in s1manual both stay 2.2 -- scheme-s1manual.scheme:51-59 declares
    `symbolsize p1'..`symbolsize p9' 2.2, which a bare `p' does not reach.
    Under `symbolsize p1 huge' plot 1 is 4.8611 and plot 2 the scheme's
    own in all twenty.  dash read only `symbolsize p', one size for every
    plot: `symbolsize p1 huge' changed nothing, and under s1manual
    `symbolsize p huge' drew huge markers where Stata draws 2.2.

    Measured 03oct2026 over StataCorp's six internal schemes (WP-30 S07,
    test_wp30_truth.cscript SX-05): every one follows the not-kept rows:
    red markers, bars, connected and line, dashed; both symbols diamond;
    both sizes 4.8611 (huge)."""

    _SCHEMES = sorted(SchemeParser._BUILTIN_NAMES)

    @pytest.fixture
    def wd(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        return tmp_path

    @staticmethod
    def _parse(wd, name, text):
        (wd / (name + ".scheme")).write_text(text, encoding="utf-8")
        return SchemeParser(name)

    @each("scheme", _SCHEMES)
    def test_a_bare_symbolsize_p(self, wd, scheme):
        inc = self._parse(wd, "b2inc_" + scheme, "#include %s\n" % scheme)
        zp = self._parse(wd, "b2zp_" + scheme,
                         "#include %s\nsymbolsize p huge\n" % scheme)
        huge = zp._markersize_px("huge")
        got = [zp.default_marker_size(0), zp.default_marker_size(1)]
        if scheme == "s1manual":
            assert got == [zp._markersize_px("2.2")] * 2
            assert got == [inc.default_marker_size(0),
                           inc.default_marker_size(1)]
        else:
            assert got == [huge, huge]

    @each("scheme", _SCHEMES)
    def test_a_symbolsize_p1(self, wd, scheme):
        inc = self._parse(wd, "b2inc_" + scheme, "#include %s\n" % scheme)
        zp1 = self._parse(wd, "b2zp1_" + scheme,
                          "#include %s\nsymbolsize p1 huge\n" % scheme)
        assert zp1.default_marker_size(0) == zp1._markersize_px("huge")
        assert [zp1.default_marker_size(i) for i in range(1, 15)] == [
            inc.default_marker_size(i) for i in range(1, 15)]

    @each("scheme", _SCHEMES)
    def test_the_shipped_file_draws_the_sizes_it_drew(self, scheme):
        """Every shipped scheme's fifteen marker sizes are the one size it
        drew before, and equal the fixture's per-plot resolution."""
        with open(os.path.join(_HERE, "fixtures", "scheme_truth.json"),
                  encoding="utf-8") as fh:
            truth = json.load(fh)[scheme]
        sp = SchemeParser(scheme)
        assert [sp.default_marker_size(i) for i in range(15)] == [
            sp.marker_size] * 15
        assert [sp.default_marker_size(i) for i in range(15)] == [
            sp._markersize_px(str(s["name"])) for s in truth["p_symbolsizes"]]

    def test_the_index_wraps_and_a_hostile_size_is_bounded(self, wd):
        """Adversarial: the plot index cycles through fifteen as the
        symbol cycle does (plot 16 is plot 1), a negative or huge index
        does not raise, and a hostile `symbolsize p1' (markup, NaN, a
        negative, a megabyte) falls back or clamps rather than raising."""
        sch = self._parse(wd, "b2zw", "#include s2color\n"
                          "symbolsize p1 huge\n")
        assert sch.default_marker_size(15) == sch.default_marker_size(0)
        assert sch.default_marker_size(-1) == sch.default_marker_size(14)
        sch.default_marker_size(10 ** 12)
        for bad in ("<b>x</b>", "nan", "-5", "inf", "9" * 1_000_000):
            s = self._parse(wd, "b2zbad", "#include s2color\n"
                            "symbolsize p1 %s\n" % bad)
            v = s.default_marker_size(0)
            assert math.isfinite(v) and v >= 0, bad[:20]


class TestHistogramSchemeOpacity:
    """WP-31 E13 (a guard): a scheme whose `color histogram' carries %NN
    draws the bars at that opacity in both modes, as twoway writes
    fill-opacity 0.40 for "202 194 126%40" (test/fixtures/
    colour_width_edges_truth.json hist.pct)."""

    @pytest.mark.parametrize("mode", ["saved", "served"])
    def test_percent_on_color_histogram(self, tmp_path, monkeypatch, mode):
        from bokeh.models import Quad
        with open(os.path.join(_HERE, "fixtures",
                               "colour_width_edges_truth.json"),
                  encoding="utf-8") as fh:
            rec = json.load(fh)["hist.pct"]
        bars = [e for e in rec["elements"]
                if e[0] == "rect" and e[1] == "#cac27e"]
        assert bars and float(bars[0][5]) == 0.4
        (tmp_path / "u41h.scheme").write_text(
            '#include s2color\ncolor histogram "202 194 126%40"\n',
            encoding="utf-8")
        monkeypatch.chdir(tmp_path)
        fig = _both_modes(tmp_path, [{"type": "histogram", "var": "mpg",
                                      "options": {}}], "u41h")[mode]
        quads = [r.glyph for r in drawn_renderers(fig)
                 if isinstance(getattr(r, "glyph", None), Quad)]
        assert quads
        assert quads[0].fill_color == "#cac27e"
        assert quads[0].fill_alpha == 0.4
