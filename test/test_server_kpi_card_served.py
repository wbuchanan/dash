"""The served application's tests of test_server_kpi_card.py.

Split from test_server_kpi_card.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_server_kpi_card.py.
"""
import pytest  # noqa: F401

import test_server_kpi_card as _src
from split_helpers import helpers_of
from test_server_kpi_card import (  # noqa: F401
    _DF, _paths, _server_divs, _server_doc, _spec, _standalone_html, dr,
    drawn_renderers)


class TestTheServerSanitisesAKpiColour(helpers_of(_src.TestTheServerSanitisesAKpiColour)):
    @pytest.mark.parametrize("payload", [
        "red; background:url(http://evil/x)",
        "red;background-image:url(//evil)",
        "blue) ; x:url(http://evil/y",
        "expression(alert(1))",
    ])
    def test_a_css_property_injection_does_not_reach_the_document(
            self, tmp_path, payload):
        srv = _server_divs(tmp_path, _spec(color=payload))
        assert "evil" not in srv
        assert "url(" not in srv
        assert "expression(" not in srv

    def test_a_bgcolor_payload_is_blocked_too(self, tmp_path):
        srv = _server_divs(
            tmp_path, _spec(bgcolor="white; background:url(http://evil/z)"))
        assert "evil" not in srv


class TestAStataColourNameMeansStatasColour:
    def test_navy_is_statas_navy_not_css_navy(self, tmp_path):
        srv = _server_divs(tmp_path, _spec(color="navy"))
        expected = dr.OptionTranslator.translate_mcolor("navy")
        assert expected.lower() in srv.lower()
        assert expected.lower() != "#000080"

    def test_a_greyscale_name_resolves(self, tmp_path):
        srv = _server_divs(tmp_path, _spec(color="gs10"))
        expected = dr.OptionTranslator.translate_mcolor("gs10")
        assert expected.lower() in srv.lower()


class TestTheCardLooksTheSameInBothModes(helpers_of(_src.TestTheCardLooksTheSameInBothModes)):
    def test_the_value_font_size_matches(self, tmp_path):
        spec = _spec()
        html = _standalone_html(tmp_path, spec)
        srv = _server_divs(tmp_path, spec)
        assert "font-size:36px" in html.replace(" ", "")
        assert "font-size:36px" in srv.replace(" ", ""), (
            "the KPI value is a different size in server mode"
        )

    def test_the_title_and_subtitle_are_present(self, tmp_path):
        srv = _server_divs(tmp_path, _spec())
        assert "Avg" in srv and "n=4" in srv

    def test_the_card_class_is_the_same(self, tmp_path):
        assert "db-kpi-card" in _server_divs(tmp_path, _spec())

    def test_html_in_a_title_is_still_escaped(self, tmp_path):
        spec = _spec()
        spec["kpis"][0]["title"] = "<script>alert(1)</script>"
        srv = _server_divs(tmp_path, spec)
        assert "<script>" not in srv


class TestAPlotOfAVariableAgainstItself:
    def test_scatter_y_y_does_not_crash_the_server_app(self, tmp_path):
        """`twoway scatter mpg mpg' is legal; the app raised DuplicateError.

        The plot source is built as g_df[[xvar, yvar]], which pandas rejects
        when the two names are the same. Standalone renders it.
        """
        spec = _spec()
        spec["graphs"][0]["plots"] = [{"type": "scatter", "yvar": "mpg",
                                       "xvar": "mpg", "options": {}}]
        from bokeh.models import GlyphRenderer
        want = list(_DF["mpg"])
        _t, sp, dp = _paths(tmp_path, spec)
        std = dr.DashRenderer(sp, dp)
        std.render()                                   # must not raise
        drawn = {}
        for mode, renderers in (
                ("saved", drawn_renderers(std.figures["g1"])),
                ("served", [m for m in drawn_renderers(
                                _server_doc(tmp_path, spec).models)
                            if isinstance(m, GlyphRenderer)])):
            # Both modes draw the four points on the diagonal: x and y are
            # the one column.
            assert [type(r.glyph).__name__ for r in renderers] == \
                ["Scatter"], mode
            glyph, data = renderers[0].glyph, renderers[0].data_source.data
            drawn[mode] = ([float(v) for v in data[glyph.x]],
                           [float(v) for v in data[glyph.y]])
        assert drawn["saved"] == drawn["served"] == (want, want), drawn
