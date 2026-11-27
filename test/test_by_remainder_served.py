"""The served application's tests of test_by_remainder.py.

Split from test_by_remainder.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_remainder.py.
"""
import pytest  # noqa: F401

import test_by_remainder as _src
from split_helpers import helpers_of
from test_by_remainder import (  # noqa: F401
    dr)

pytestmark = pytest.mark.batch


class TestEmptiedPanels(helpers_of(_src.TestEmptiedPanels)):
    def test_served_hidden(self):
        tp, w, panels = self._served()
        tp._fire(w, 11000.0)
        assert [f.visible for f in panels] == [False, True]

    def test_served_restored(self):
        tp, w, panels = self._served()
        tp._fire(w, 11000.0)
        tp._fire(w, 3000.0)
        assert [f.visible for f in panels] == [True, True]


class TestTheWiring(helpers_of(_src.TestTheWiring)):
    def test_template_call(self):
        # WP-32: the template is _generate_app_source_body's; the method
        # of the old name wraps it (the sourceless renderer's stubs).
        src = "\n".join(l for l in dr.__dict__["ServerAppBuilder"]
                        ._generate_app_source_body.__code__.co_consts
                        if isinstance(l, str))
        assert "_dash_panel_visibility(_axis_figs, _axis_fmap)" in src


def test_panel_visibility_unit():
    from bokeh.models import ColumnDataSource
    from bokeh.plotting import figure
    f = figure()
    src = ColumnDataSource({"x": [1.0], "y": [2.0]})
    f.scatter("x", "y", source=src)
    f._dash_by_panel = True
    dr._dash_panel_visibility({"a": f}, {"g": [("a", "A")]})
    assert f.visible is True
    src.data = {"x": [], "y": []}
    dr._dash_panel_visibility({"a": f}, {"g": [("a", "A")]})
    assert f.visible is False
    assert dr._dash_panel_source_rows(figure()) is None


class TestLabelBox(helpers_of(_src.TestLabelBox)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box_colours = _src.TestLabelBox.test_box_colours
    test_by_subtitle_leaves_the_box = _src.TestLabelBox.test_by_subtitle_leaves_the_box
    test_nobox = _src.TestLabelBox.test_nobox


class TestLegend(helpers_of(_src.TestLegend)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_full_grid = _src.TestLegend.test_full_grid
    test_hole = _src.TestLegend.test_hole
    test_items_span_panels = _src.TestLegend.test_items_span_panels
    test_no_warning = _src.TestLegend.test_no_warning


class TestMargin(helpers_of(_src.TestMargin)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_count = _src.TestMargin.test_count
    test_iscale = _src.TestMargin.test_iscale


class TestOnePanel(helpers_of(_src.TestOnePanel)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_chrome = _src.TestOnePanel.test_chrome


class TestRegions(helpers_of(_src.TestRegions)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_copy_wins = _src.TestRegions.test_by_copy_wins
    test_each_panel = _src.TestRegions.test_each_panel
    test_margin_named = _src.TestRegions.test_margin_named
    test_silent = _src.TestRegions.test_silent


class TestShrink(helpers_of(_src.TestShrink)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_word = _src.TestShrink.test_word


class TestSubtitleFormat(helpers_of(_src.TestSubtitleFormat)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_subtitleformat = _src.TestSubtitleFormat.test_subtitleformat


class TestTheFollowUp(helpers_of(_src.TestTheFollowUp)):
    # Parametrized over both formats: written in test_by_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_corner_aligned_without_ring0 = _src.TestTheFollowUp.test_corner_aligned_without_ring0
    test_outer_graphregion_draws_nothing = _src.TestTheFollowUp.test_outer_graphregion_draws_nothing
    test_ring0_sits_inside_the_titles = _src.TestTheFollowUp.test_ring0_sits_inside_the_titles
