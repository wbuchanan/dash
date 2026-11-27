"""The served application's tests of test_scheme_rendered_output.py.

Split from test_scheme_rendered_output.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_rendered_output.py.
"""
import pytest  # noqa: F401

import test_scheme_rendered_output as _src
from split_helpers import helpers_of
from test_scheme_rendered_output import (  # noqa: F401
    SCHEMES, _page, _profile, tp)

pytestmark = pytest.mark.batch


class TestBothModesAgree(helpers_of(_src.TestBothModesAgree)):
    def test_same_profile(self, case, subtests):
        for scheme in SCHEMES:
            with subtests.test(scheme=scheme):
                std = _profile(_page(scheme, case, "standalone"))
                srv = _profile(_page(scheme, case, "served"))
                diffs = tp._diff(std, srv)
                assert not diffs, tp._explain(f"{scheme}/{case}",
                                              "profiles", diffs)


class TestAC161NoGridWhereStataDrawsNone(helpers_of(_src.TestAC161NoGridWhereStataDrawsNone)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_grid_at_all = _src.TestAC161NoGridWhereStataDrawsNone.test_no_grid_at_all


class TestAC162TheEconomistLineIsThickerThanS2colors(helpers_of(_src.TestAC162TheEconomistLineIsThickerThanS2colors)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_6_0_over_1_5 = _src.TestAC162TheEconomistLineIsThickerThanS2colors.test_6_0_over_1_5


class TestAC162TheEconomistTitleIsLargerThanItsSubtitle(helpers_of(_src.TestAC162TheEconomistTitleIsLargerThanItsSubtitle)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_title_17_28pt_over_subtitle_11pt = _src.TestAC162TheEconomistTitleIsLargerThanItsSubtitle.test_title_17_28pt_over_subtitle_11pt


class TestAC163TheEconomistCardIsTheEconomistLegendBox(helpers_of(_src.TestAC163TheEconomistCardIsTheEconomistLegendBox)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_c6d3df = _src.TestAC163TheEconomistCardIsTheEconomistLegendBox.test_c6d3df


class TestNamedLegendPlacements(helpers_of(_src.TestNamedLegendPlacements)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_economist_above_in_three_columns = _src.TestNamedLegendPlacements.test_economist_above_in_three_columns
    test_s2color_below_in_two_columns = _src.TestNamedLegendPlacements.test_s2color_below_in_two_columns
    test_stcolor_right_vertical = _src.TestNamedLegendPlacements.test_stcolor_right_vertical


class TestNamedMarkerSizes(helpers_of(_src.TestNamedMarkerSizes)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_size = _src.TestNamedMarkerSizes.test_the_size


class TestS1rcolorTextIsWhite(helpers_of(_src.TestS1rcolorTextIsWhite)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_text_colour_is_white = _src.TestS1rcolorTextIsWhite.test_every_text_colour_is_white


class TestTheGlyphSizes(helpers_of(_src.TestTheGlyphSizes)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_line_width_is_the_schemes_on_statas_scale = _src.TestTheGlyphSizes.test_the_line_width_is_the_schemes_on_statas_scale
    test_the_marker_size_follows_the_symbolsize_ladder = _src.TestTheGlyphSizes.test_the_marker_size_follows_the_symbolsize_ladder


class TestTheGrids(helpers_of(_src.TestTheGrids)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_major_grid_is_the_schemes_per_axis = _src.TestTheGrids.test_the_major_grid_is_the_schemes_per_axis
    test_the_major_grid_width_is_the_schemes = _src.TestTheGrids.test_the_major_grid_width_is_the_schemes
    test_the_minor_grid_is_drawn_only_where_the_scheme_says = _src.TestTheGrids.test_the_minor_grid_is_drawn_only_where_the_scheme_says


class TestTheKpiCard(helpers_of(_src.TestTheKpiCard)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_explicit_bgcolor_is_still_inline = _src.TestTheKpiCard.test_an_explicit_bgcolor_is_still_inline
    test_no_inline_background_without_bgcolor = _src.TestTheKpiCard.test_no_inline_background_without_bgcolor
    test_the_stylesheet_carries_the_legend_colours = _src.TestTheKpiCard.test_the_stylesheet_carries_the_legend_colours
    test_the_value_is_the_schemes_text_colour = _src.TestTheKpiCard.test_the_value_is_the_schemes_text_colour


class TestTheLegend(helpers_of(_src.TestTheLegend)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_explicit_position_and_cols_still_win = _src.TestTheLegend.test_an_explicit_position_and_cols_still_win
    test_the_box_is_the_schemes_legend_colours = _src.TestTheLegend.test_the_box_is_the_schemes_legend_colours
    test_the_default_placement_is_the_schemes_clock = _src.TestTheLegend.test_the_default_placement_is_the_schemes_clock
    test_the_labels_are_the_key_label_textbox = _src.TestTheLegend.test_the_labels_are_the_key_label_textbox
    test_the_scheme_placed_legend_is_centred_in_its_panel = _src.TestTheLegend.test_the_scheme_placed_legend_is_centred_in_its_panel
    test_the_scheme_placed_legend_sits_nearest_the_plot = _src.TestTheLegend.test_the_scheme_placed_legend_sits_nearest_the_plot


class TestTheText(helpers_of(_src.TestTheText)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_title_and_tick_label_sizes_are_the_schemes = _src.TestTheText.test_axis_title_and_tick_label_sizes_are_the_schemes
    test_axis_titles_and_tick_labels_take_the_schemes_colours = _src.TestTheText.test_axis_titles_and_tick_labels_take_the_schemes_colours
    test_the_caption_has_the_body_size_and_colour = _src.TestTheText.test_the_caption_has_the_body_size_and_colour
    test_the_header_css_carries_the_heading_and_subheading = _src.TestTheText.test_the_header_css_carries_the_heading_and_subheading
    test_the_note_has_its_textboxs_size_colour_and_fill = _src.TestTheText.test_the_note_has_its_textboxs_size_colour_and_fill
    test_the_subtitle_has_the_subheading_size_and_colour = _src.TestTheText.test_the_subtitle_has_the_subheading_size_and_colour
    test_the_title_has_the_heading_colour_and_size = _src.TestTheText.test_the_title_has_the_heading_colour_and_size


class TestXlabelGridUsesTheSchemesGridColour(helpers_of(_src.TestXlabelGridUsesTheSchemesGridColour)):
    # Parametrized over both formats: written in test_scheme_rendered_output.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_grid_the_option_turns_on_is_the_schemes = _src.TestXlabelGridUsesTheSchemesGridColour.test_the_grid_the_option_turns_on_is_the_schemes
