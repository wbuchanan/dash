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

    # Parametrized over both formats: written in test_colour_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_refline_colour = _src.TestModuleReaders.test_refline_colour


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    def test_the_served_app_redraws_the_same_colours(self, tmp_path,
                                                     monkeypatch):
        import served_linked_views_helpers as lv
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


class TestBothModes(helpers_of(_src.TestBothModes)):
    # Parametrized over both formats: written in test_colour_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_comma_colour_twoway_draws_is_its_blank_form = _src.TestBothModes.test_a_comma_colour_twoway_draws_is_its_blank_form
    test_a_quoted_sub_option_colour_is_its_text = _src.TestBothModes.test_a_quoted_sub_option_colour_is_its_text
    test_a_user_scheme = _src.TestBothModes.test_a_user_scheme
    test_an_unknown_colour_is_noted_in_twoways_words = _src.TestBothModes.test_an_unknown_colour_is_noted_in_twoways_words
    test_s1rcolor = _src.TestBothModes.test_s1rcolor
    test_scatter_forms = _src.TestBothModes.test_scatter_forms
    test_the_note_names_what_twoway_names = _src.TestBothModes.test_the_note_names_what_twoway_names
    test_the_site_probes = _src.TestBothModes.test_the_site_probes
