"""The served application's tests of test_scheme_layer_alpha.py.

Split from test_scheme_layer_alpha.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_layer_alpha.py.
"""
import pytest  # noqa: F401

from test_scheme_layer_alpha import (  # noqa: F401
    Select, _alphas, plot_for, tp)


class TestAfterAFilterMove:
    def test_the_served_glyphs_keep_their_opacity(self):
        spec = tp._spec([plot_for("lfit"), plot_for("rspike"),
                         plot_for("pcarrow")],
                        {"scheme": "sttrans",
                         "filter": "foreign, type(dropdown)"})
        doc, _ = tp._served(spec)
        sel = [w for w in tp._widgets_of(doc) if isinstance(w, Select)][0]
        tp._fire(sel, [v for v, lab in sel.options if lab == "Foreign"][0])
        figs = [m for m in tp._walk_models(doc)
                if type(m).__name__ in ("figure", "Figure")]
        assert figs
        assert _alphas(figs[0]) == {0.2}
