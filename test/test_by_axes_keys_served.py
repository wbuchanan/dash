"""The served application's tests of test_by_axes_keys.py.

Split from test_by_axes_keys.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_axes_keys.py.
"""
import pytest  # noqa: F401

import test_by_axes_keys as _src
from split_helpers import helpers_of

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_chrome_holds = _src.TestAfterAFilterMove.test_chrome_holds


class TestAxisTitlesOnce(helpers_of(_src.TestAxisTitlesOnce)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAxisTitlesOnce.test_probe


class TestColorUsePlegendUnderBy(helpers_of(_src.TestColorUsePlegendUnderBy)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clegend_on_draws_a_colour_bar = _src.TestColorUsePlegendUnderBy.test_clegend_on_draws_a_colour_bar
    test_plegend_on_draws_the_plot_legend = _src.TestColorUsePlegendUnderBy.test_plegend_on_draws_the_plot_legend
    test_plegloc = _src.TestColorUsePlegendUnderBy.test_plegloc


class TestColourKeyUnderBy(helpers_of(_src.TestColourKeyUnderBy)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_key = _src.TestColourKeyUnderBy.test_key


class TestHoleLegendScale(helpers_of(_src.TestHoleLegendScale)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colour_key_in_a_hole = _src.TestHoleLegendScale.test_colour_key_in_a_hole
    test_labels_at_the_multiplier = _src.TestHoleLegendScale.test_labels_at_the_multiplier


class TestHoles(helpers_of(_src.TestHoles)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_colour_key_no_hole = _src.TestHoles.test_no_colour_key_no_hole
    test_undrawn_key_hole_is_reserved = _src.TestHoles.test_undrawn_key_hole_is_reserved


class TestLocWords(helpers_of(_src.TestLocWords)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clegloc = _src.TestLocWords.test_clegloc
    test_legloc_equals_legend_pos = _src.TestLocWords.test_legloc_equals_legend_pos
    test_not_named = _src.TestLocWords.test_not_named


class TestOneLegend(helpers_of(_src.TestOneLegend)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_hole_counts_in_the_grid = _src.TestOneLegend.test_a_hole_counts_in_the_grid
    test_probe = _src.TestOneLegend.test_probe


class TestOuterAxes(helpers_of(_src.TestOuterAxes)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestOuterAxes.test_probe


class TestTheChromeIsNotData(helpers_of(_src.TestTheChromeIsNotData)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clones_are_not_data = _src.TestTheChromeIsNotData.test_clones_are_not_data


class TestTheLabelBox(helpers_of(_src.TestTheLabelBox)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_filter_move = _src.TestTheLabelBox.test_after_a_filter_move
    test_height_follows_the_text_and_margins = _src.TestTheLabelBox.test_height_follows_the_text_and_margins
    test_scheme_colours = _src.TestTheLabelBox.test_scheme_colours
    test_the_label_is_drawn_in_the_box = _src.TestTheLabelBox.test_the_label_is_drawn_in_the_box
    test_which_panels_have_a_box = _src.TestTheLabelBox.test_which_panels_have_a_box


class TestTheNotes(helpers_of(_src.TestTheNotes)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_silent_and_named = _src.TestTheNotes.test_silent_and_named


class TestTheStackHook(helpers_of(_src.TestTheStackHook)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_attached = _src.TestTheStackHook.test_attached


class TestTheToolbar(helpers_of(_src.TestTheToolbar)):
    # Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_save_tool = _src.TestTheToolbar.test_one_save_tool


# Parametrized over both formats: written in test_by_axes_keys.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_legend_in_a_hole_sits_at_its_compass = _src.test_a_legend_in_a_hole_sits_at_its_compass
test_the_colour_key_beside_the_panels_is_their_box_less_a_gap = _src.test_the_colour_key_beside_the_panels_is_their_box_less_a_gap
test_the_colour_key_in_a_hole_is_placed_by_its_row = _src.test_the_colour_key_in_a_hole_is_placed_by_its_row
test_the_colour_key_is_not_aligned_with_the_frames = _src.test_the_colour_key_is_not_aligned_with_the_frames
test_the_colour_key_is_upright_below_the_panels = _src.test_the_colour_key_is_upright_below_the_panels
test_the_discrete_colour_key_is_placed_as_twoways_key = _src.test_the_discrete_colour_key_is_placed_as_twoways_key
test_the_discrete_key_holds_panel_ones_levels_as_twoways_does = _src.test_the_discrete_key_holds_panel_ones_levels_as_twoways_does
test_the_graph_keeps_its_size = _src.test_the_graph_keeps_its_size
test_the_panels_fill_their_row = _src.test_the_panels_fill_their_row
