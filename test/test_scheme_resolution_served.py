"""The served application's tests of test_scheme_resolution.py.

Split from test_scheme_resolution.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_resolution.py.
"""
import pytest  # noqa: F401

import test_scheme_resolution as _src
from split_helpers import helpers_of
from scheme_resolution_helpers import _draw, _served
from test_scheme_resolution import (
    ALPHA_LISTS,
    STTRANS_ALPHA,
    _alphas_by_glyph,
    _spec,
    custom_cwd,
    plot_for,
    tp)

pytestmark = pytest.mark.batch


class TestBothModesAgreeOnTheCustomScheme(helpers_of(_src.TestBothModesAgreeOnTheCustomScheme)):
    def test_same_chrome_and_same_figure(self, custom_cwd, entry, bo, go):
        a = _draw(_spec(bo, go), "standalone")
        b = _draw(_spec(bo, go), "served")
        assert a.css == b.css, (
            f"[{entry}] the two modes' css blocks differ:\n{a.css}\n--\n"
            f"{b.css}")
        assert (a.fig.border_fill_color, a.fig.background_fill_color) == \
            (b.fig.border_fill_color, b.fig.background_fill_color)
        assert a.scheme.name == b.scheme.name == (
            "s2color" if entry.startswith("graph") else "mytheme")


class TestBothModesAgreeOnTheOpacity(helpers_of(_src.TestBothModesAgreeOnTheOpacity)):
    def test_sttrans(self):
        assert _alphas_by_glyph("sttrans", "standalone") == \
            _alphas_by_glyph("sttrans", "served")

    def test_the_served_scheme_carries_the_lists(self):
        _, mod, msgs = _served(tp._spec([plot_for("scatter")],
                                        {"scheme": "sttrans"}, {}, kpis=None))
        assert msgs == []
        for attr in ALPHA_LISTS:
            assert getattr(mod._DASH_SCHEME, attr) == pytest.approx(
                [STTRANS_ALPHA] * 15), attr


class TestACustomSchemeInTheWorkingDirectory(helpers_of(_src.TestACustomSchemeInTheWorkingDirectory)):
    # Parametrized over both formats: written in test_scheme_resolution.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_it_is_applied_without_a_warning = _src.TestACustomSchemeInTheWorkingDirectory.test_it_is_applied_without_a_warning
    test_the_figure_is_drawn_with_it = _src.TestACustomSchemeInTheWorkingDirectory.test_the_figure_is_drawn_with_it
    test_the_page_chrome_is_drawn_with_it = _src.TestACustomSchemeInTheWorkingDirectory.test_the_page_chrome_is_drawn_with_it


class TestAnUnresolvableNameIsReportedOnce(helpers_of(_src.TestAnUnresolvableNameIsReportedOnce)):
    # Parametrized over both formats: written in test_scheme_resolution.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_build_level_unknown_name_warns_once_through_a_render = _src.TestAnUnresolvableNameIsReportedOnce.test_a_build_level_unknown_name_warns_once_through_a_render


class TestEveryOtherSchemeIsUnchanged(helpers_of(_src.TestEveryOtherSchemeIsUnchanged)):
    # Parametrized over both formats: written in test_scheme_resolution.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_alphas_are_what_they_were = _src.TestEveryOtherSchemeIsUnchanged.test_the_alphas_are_what_they_were


class TestEveryShippedSchemeResolves(helpers_of(_src.TestEveryShippedSchemeResolves)):
    # Parametrized over both formats: written in test_scheme_resolution.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_as_the_session_scheme = _src.TestEveryShippedSchemeResolves.test_as_the_session_scheme
    test_by_name = _src.TestEveryShippedSchemeResolves.test_by_name


class TestSttransIsDrawnTranslucent(helpers_of(_src.TestSttransIsDrawnTranslucent)):
    # Parametrized over both formats: written in test_scheme_resolution.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_user_fcolor_with_its_own_alpha_wins_on_a_bar = _src.TestSttransIsDrawnTranslucent.test_a_user_fcolor_with_its_own_alpha_wins_on_a_bar
    test_a_user_lcolor_with_its_own_alpha_wins_on_a_line = _src.TestSttransIsDrawnTranslucent.test_a_user_lcolor_with_its_own_alpha_wins_on_a_line
    test_a_user_mcolor_with_its_own_alpha_wins = _src.TestSttransIsDrawnTranslucent.test_a_user_mcolor_with_its_own_alpha_wins
    test_a_user_mcolor_without_alpha_keeps_the_scheme_opacity = _src.TestSttransIsDrawnTranslucent.test_a_user_mcolor_without_alpha_keeps_the_scheme_opacity
    test_connected_draws_both_its_line_and_its_markers_at_it = _src.TestSttransIsDrawnTranslucent.test_connected_draws_both_its_line_and_its_markers_at_it
    test_every_scheme_alpha_site_draws_the_declared_opacity = _src.TestSttransIsDrawnTranslucent.test_every_scheme_alpha_site_draws_the_declared_opacity
