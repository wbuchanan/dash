"""The served application's tests of test_intensity_blend.py.

Split from test_intensity_blend.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_intensity_blend.py.
"""
import pytest  # noqa: F401

import test_intensity_blend as _src
from split_helpers import helpers_of
from test_intensity_blend import (  # noqa: F401
    GlyphRenderer, plot_for, tp)

pytestmark = pytest.mark.batch


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_the_served_app_redraws_the_same_colours(self, tmp_path):
        import served_linked_views_helpers as lv
        graphs = [
            lv._graph("g1", [plot_for("scatter")]),
            lv._graph("g2", [{"type": "bar", "yvar": "mpg",
                              "xvar": "weight", "options": {}}]),
            lv._graph("g3", [{"type": "area", "yvar": "mpg",
                              "xvar": "weight",
                              "options": {"fcolor": "navy",
                                          "fintensity": "50"}}]),
        ]
        spec = lv._spec(graphs, [lv._filter("dropdown")], link="")
        doc = lv._served_doc(tmp_path, spec)
        want = {"Scatter": ("#1a476f", 1.0, 1.0), "VBar": ("#486c8c", 1.0),
                "VArea": ("#8da3b7", 1.0)}

        def styles():
            out = {}
            for r in doc.select({"type": GlyphRenderer}):
                g = r.glyph
                k = type(g).__name__
                if k in want:
                    v = (str(g.fill_color).lower(), g.fill_alpha)
                    if k == "Scatter":
                        v += (g.line_alpha,)
                    out.setdefault(k, set()).add(v)
            return out

        before = styles()
        assert before == {k: {v} for k, v in want.items()}, before
        lv._fire(doc, "foreign", "1")
        assert styles() == before


class TestBothModesShareTheCode(helpers_of(_src.TestBothModesShareTheCode)):
    def test_the_served_mapper_has_the_reader(self):
        from scheme_resolution_helpers import _served
        _, mod, _ = _served(tp._spec([plot_for("bar")], {}, {}))
        assert "inten200" in mod.SchemeParser._INTENSITY
        assert "max" in mod.SchemeParser._INTENSITY
        assert hasattr(mod.GlyphMapper, "_fintensity_value")


class TestBrushedFillsKeepTheBlend(helpers_of(_src.TestBrushedFillsKeepTheBlend)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_nonselection_copy_has_the_drawn_colour = _src.TestBrushedFillsKeepTheBlend.test_the_nonselection_copy_has_the_drawn_colour


class TestCiBandIntensity(helpers_of(_src.TestCiBandIntensity)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_default_band_and_negative_intensity = _src.TestCiBandIntensity.test_the_default_band_and_negative_intensity
    test_the_measured_bands = _src.TestCiBandIntensity.test_the_measured_bands


class TestFillsAreAnOpaqueBlend(helpers_of(_src.TestFillsAreAnOpaqueBlend)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_opacity_is_kept_beside_the_blend = _src.TestFillsAreAnOpaqueBlend.test_an_opacity_is_kept_beside_the_blend
    test_default_fills = _src.TestFillsAreAnOpaqueBlend.test_default_fills
    test_user_colours_take_the_intensity = _src.TestFillsAreAnOpaqueBlend.test_user_colours_take_the_intensity


class TestFintensityIsABlend(helpers_of(_src.TestFintensityIsABlend)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_intensity_is_full_with_the_note = _src.TestFintensityIsABlend.test_an_unknown_intensity_is_full_with_the_note
    test_every_fill_type = _src.TestFintensityIsABlend.test_every_fill_type
    test_naturally_white_0 = _src.TestFintensityIsABlend.test_naturally_white_0
    test_the_measured_values = _src.TestFintensityIsABlend.test_the_measured_values


class TestGraphBarKeysAreNotRead(helpers_of(_src.TestGraphBarKeysAreNotRead)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_intensity_bar_and_area_are_ignored = _src.TestGraphBarKeysAreNotRead.test_intensity_bar_and_area_are_ignored


class TestMarkersAreOpaque(helpers_of(_src.TestMarkersAreOpaque)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_declared_or_asked_opacity_still_wins = _src.TestMarkersAreOpaque.test_a_declared_or_asked_opacity_still_wins
    test_default_markers = _src.TestMarkersAreOpaque.test_default_markers


class TestStataFills(helpers_of(_src.TestStataFills)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestStataFills.test_each_probe


class TestTheHistogramUntilS24(helpers_of(_src.TestTheHistogramUntilS24)):
    # Parametrized over both formats: written in test_intensity_blend.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s1rcolor_is_opaque = _src.TestTheHistogramUntilS24.test_s1rcolor_is_opaque
    test_s2color_keeps_the_full_colour = _src.TestTheHistogramUntilS24.test_s2color_keeps_the_full_colour
