"""The served application's tests of test_twenty_six_schemes.py.

Split from test_twenty_six_schemes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_twenty_six_schemes.py.
"""
import pytest  # noqa: F401

import test_twenty_six_schemes as _src
from split_helpers import helpers_of
from test_twenty_six_schemes import (  # noqa: F401
    Plot, SIX, Span, _draw, _fire, _scheme_spec, _served, _summary, each)

pytestmark = pytest.mark.batch


class TestTheSixResolveInBothModes(helpers_of(_src.TestTheSixResolveInBothModes)):
    @each("name", SIX)
    def test_unchanged_after_a_filter_move(self, name):
        spec = _scheme_spec({"scheme": name}, filt="foreign, type(dropdown)")
        saved = _draw(spec, "standalone")
        doc, mod, msgs = _served(spec)
        assert mod._DASH_SCHEME.name == name
        [fig] = [f for f in doc.select({"type": Plot})
                 if f.select({"type": Span})]
        before = _summary(fig)
        _fire(doc, "foreign", "Foreign")
        assert _summary(fig) == before
        assert _summary(saved.fig) == before

    # Parametrized over both formats: written in test_twenty_six_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_build_scheme = _src.TestTheSixResolveInBothModes.test_by_build_scheme
    test_by_graph_scheme = _src.TestTheSixResolveInBothModes.test_by_graph_scheme


class TestMetasMinorGridIsHandedOn(helpers_of(_src.TestMetasMinorGridIsHandedOn)):
    # Parametrized over both formats: written in test_twenty_six_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dash_still_draws_metas_minor_grid = _src.TestMetasMinorGridIsHandedOn.test_dash_still_draws_metas_minor_grid


class TestStcoloraliasIsDrawnAsStcolor(helpers_of(_src.TestStcoloraliasIsDrawnAsStcolor)):
    # Parametrized over both formats: written in test_twenty_six_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colorvar_scatter_matches_stcolor = _src.TestStcoloraliasIsDrawnAsStcolor.test_a_colorvar_scatter_matches_stcolor


class TestTheSixDrawWhatTwowayDraws(helpers_of(_src.TestTheSixDrawWhatTwowayDraws)):
    # Parametrized over both formats: written in test_twenty_six_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_metas_legend_sits_at_4_oclock = _src.TestTheSixDrawWhatTwowayDraws.test_metas_legend_sits_at_4_oclock
    test_metas_tick_labels_are_twoways_ratio = _src.TestTheSixDrawWhatTwowayDraws.test_metas_tick_labels_are_twoways_ratio
    test_the_background_and_first_series = _src.TestTheSixDrawWhatTwowayDraws.test_the_background_and_first_series
    test_the_proportions_are_the_graphsize = _src.TestTheSixDrawWhatTwowayDraws.test_the_proportions_are_the_graphsize
    test_the_yline_is_the_schemes = _src.TestTheSixDrawWhatTwowayDraws.test_the_yline_is_the_schemes
