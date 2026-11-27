"""The served application's tests of test_colour_grammar.py.

Split from test_colour_grammar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colour_grammar.py.
"""
import pytest  # noqa: F401

import test_colour_grammar as _src
from split_helpers import helpers_of
from test_colour_grammar import (  # noqa: F401
    GlyphRenderer, _noted, _scheme_file, dr, plot_for)


class TestModuleReaders(helpers_of(_src.TestModuleReaders)):
    def test_graph_colour(self):
        out, msgs = _noted(dr._dash_graph_color, "graphregion(color)", "bogus")
        assert out == "#000000" and len(msgs) == 1, msgs
        assert _noted(dr._dash_graph_color, "bgcolor", "#F00") == ("", [])


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_the_served_app_redraws_the_same_colours(self, tmp_path,
                                                     monkeypatch):
        import test_served_linked_views as lv
        name = _scheme_file(tmp_path, monkeypatch, "cgmove",
                            ["color p1 navy*.5"])
        graphs = [lv._graph("g1", [plot_for("scatter",
                                            {"mcolor": "navy*.5%50"})]),
                  lv._graph("g2", [plot_for("scatter")])]
        spec = lv._spec(graphs, [lv._filter("dropdown")], link="")
        spec["build_options"]["scheme"] = name
        doc = lv._served_doc(tmp_path, spec)

        def fills():
            return sorted({(str(r.glyph.fill_color).lower(),
                            r.glyph.fill_alpha)
                           for r in doc.select({"type": GlyphRenderer})
                           if type(r.glyph).__name__ == "Scatter"})

        before = fills()
        assert before == [("#8da3b7", 0.5), ("#8da3b7", 1.0)], before
        lv._fire(doc, "foreign", "1")
        assert fills() == before
