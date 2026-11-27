"""The served application's tests of test_scheme_consumption.py.

Split from test_scheme_consumption.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_consumption.py.
"""
import pytest  # noqa: F401

import test_scheme_consumption as _src
from split_helpers import helpers_of
from test_scheme_consumption import (  # noqa: F401
    DashRenderer, SchemeParser, _HERE, _ONE_SCATTER, _both_modes, _df,
    _labels, _served, _spans, dash_render, drawn_renderers, exec_app,
    json, make_data_json, make_spec, os, re, render_models)

pytestmark = pytest.mark.batch


class TestSchemeCssActuallyApplies(helpers_of(_src.TestSchemeCssActuallyApplies)):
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


class TestNoParsedKeyIsDiscarded(helpers_of(_src.TestNoParsedKeyIsDiscarded)):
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


class TestTheReferenceLineIsTheSchemes(helpers_of(_src.TestTheReferenceLineIsTheSchemes)):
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


class TestThePlotRegionBorderIsTheSchemes(helpers_of(_src.TestThePlotRegionBorderIsTheSchemes)):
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


class TestNoteIsDrawnInItsTextbox(helpers_of(_src.TestNoteIsDrawnInItsTextbox)):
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

    def test_an_explicit_size_and_colour_still_win(self, tmp_path):
        figs = _both_modes(tmp_path, _ONE_SCATTER, "economist",
                           {"note": "A note, size(small) color(red)"})
        for mode, fig in figs.items():
            (lab,) = _labels(fig, "A note")
            assert str(lab.text_color).lower() in ("red", "#ff0000"), mode
            assert lab.text_font_size != "12pt", mode


class TestHistogramSchemeOpacity(helpers_of(_src.TestHistogramSchemeOpacity)):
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
