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
        import test_served_linked_views as lv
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
        from test_scheme_resolution import _served
        _, mod, _ = _served(tp._spec([plot_for("bar")], {}, {}))
        assert "inten200" in mod.SchemeParser._INTENSITY
        assert "max" in mod.SchemeParser._INTENSITY
        assert hasattr(mod.GlyphMapper, "_fintensity_value")
