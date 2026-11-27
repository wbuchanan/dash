"""The served application's tests of test_legend_span_browser.py.

Split from test_legend_span_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_span_browser.py.
"""
import pytest  # noqa: F401

import test_legend_span_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestByColourKey(helpers_of(_src.TestByColourKey)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_key_is_centred_on_the_panels_height = _src.TestByColourKey.test_the_key_is_centred_on_the_panels_height
    test_the_key_is_the_panels_box_less_its_gap = _src.TestByColourKey.test_the_key_is_the_panels_box_less_its_gap


class TestByColourKeyInAHole(helpers_of(_src.TestByColourKeyInAHole)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_key_spans_its_rows_plot_regions = _src.TestByColourKeyInAHole.test_the_key_spans_its_rows_plot_regions


class TestByColourKeyUpright(helpers_of(_src.TestByColourKeyUpright)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_key_is_upright_at_twoways_length = _src.TestByColourKeyUpright.test_the_key_is_upright_at_twoways_length


class TestByDiscreteColourKey(helpers_of(_src.TestByDiscreteColourKey)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_beside_the_panels = _src.TestByDiscreteColourKey.test_beside_the_panels
    test_in_a_hole = _src.TestByDiscreteColourKey.test_in_a_hole
    test_under_the_panels = _src.TestByDiscreteColourKey.test_under_the_panels


class TestByGraphKeepsItsSize(helpers_of(_src.TestByGraphKeepsItsSize)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_grid_keeps_the_graphs_ratio = _src.TestByGraphKeepsItsSize.test_the_grid_keeps_the_graphs_ratio


class TestByHoleReserved(helpers_of(_src.TestByHoleReserved)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid_cells = _src.TestByHoleReserved.test_grid_cells


class TestByLegendInAHole(helpers_of(_src.TestByLegendInAHole)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_legend_sits_at_its_compass_in_the_hole = _src.TestByLegendInAHole.test_the_legend_sits_at_its_compass_in_the_hole


class TestByLegendRing0(helpers_of(_src.TestByLegendRing0)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_5_oclock_ends_at_the_panels_right = _src.TestByLegendRing0.test_5_oclock_ends_at_the_panels_right
    test_6_oclock_is_centred_on_the_panels = _src.TestByLegendRing0.test_6_oclock_is_centred_on_the_panels
    test_9_oclock_is_centred_on_the_panels_height = _src.TestByLegendRing0.test_9_oclock_is_centred_on_the_panels_height


class TestByLegendSpans(helpers_of(_src.TestByLegendSpans)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_3_oclock_is_centred_on_the_graphs_height = _src.TestByLegendSpans.test_3_oclock_is_centred_on_the_graphs_height
    test_6_oclock_is_centred_on_the_graph = _src.TestByLegendSpans.test_6_oclock_is_centred_on_the_graph
    test_7_oclock_is_at_the_graph_regions_edge = _src.TestByLegendSpans.test_7_oclock_is_at_the_graph_regions_edge


class TestByLegendWithoutSpan(helpers_of(_src.TestByLegendWithoutSpan)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_3_oclock_is_centred_on_the_panels_height = _src.TestByLegendWithoutSpan.test_3_oclock_is_centred_on_the_panels_height
    test_6_oclock_is_centred_on_the_panels = _src.TestByLegendWithoutSpan.test_6_oclock_is_centred_on_the_panels
    test_a_corner_is_at_the_panels_end = _src.TestByLegendWithoutSpan.test_a_corner_is_at_the_panels_end


class TestByPanelBoxMargin(helpers_of(_src.TestByPanelBoxMargin)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_note_and_caption_keep_their_margin = _src.TestByPanelBoxMargin.test_the_note_and_caption_keep_their_margin


class TestByPanelBoxUnderOtherSchemes(helpers_of(_src.TestByPanelBoxUnderOtherSchemes)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_box_reaches_bys_panel_margin = _src.TestByPanelBoxUnderOtherSchemes.test_the_box_reaches_bys_panel_margin


class TestByPanelsFillTheirRow(helpers_of(_src.TestByPanelsFillTheirRow)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_y_title_is_centred_on_the_panels = _src.TestByPanelsFillTheirRow.test_the_y_title_is_centred_on_the_panels


class TestByPlegend(helpers_of(_src.TestByPlegend)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_right = _src.TestByPlegend.test_drawn_right


class TestByTitlesAtPosition(helpers_of(_src.TestByTitlesAtPosition)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_corner_clocks = _src.TestByTitlesAtPosition.test_the_corner_clocks


class TestByTitlesSpan(helpers_of(_src.TestByTitlesSpan)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_title_outside_by_is_spanned_on_each_panel = _src.TestByTitlesSpan.test_a_title_outside_by_is_spanned_on_each_panel
    test_bys_own_boxes_are_placed_on_the_graph = _src.TestByTitlesSpan.test_bys_own_boxes_are_placed_on_the_graph


class TestByTitlesWithoutSpan(helpers_of(_src.TestByTitlesWithoutSpan)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_box_is_placed_on_the_panels = _src.TestByTitlesWithoutSpan.test_each_box_is_placed_on_the_panels


class TestTheLegendSpans(helpers_of(_src.TestTheLegendSpans)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_3_oclock_is_centred_on_the_graphs_height = _src.TestTheLegendSpans.test_3_oclock_is_centred_on_the_graphs_height
    test_6_oclock_is_centred_on_the_graph = _src.TestTheLegendSpans.test_6_oclock_is_centred_on_the_graph
    test_7_oclock_is_at_the_graphs_left_end = _src.TestTheLegendSpans.test_7_oclock_is_at_the_graphs_left_end
    test_across_its_side_it_stays_where_it_was = _src.TestTheLegendSpans.test_across_its_side_it_stays_where_it_was
    test_without_span_it_is_centred_on_the_plot_region = _src.TestTheLegendSpans.test_without_span_it_is_centred_on_the_plot_region


class TestTheTitlesSpan(helpers_of(_src.TestTheTitlesSpan)):
    # Parametrized over both formats: written in test_legend_span_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_box_is_placed_on_the_graph = _src.TestTheTitlesSpan.test_each_box_is_placed_on_the_graph
