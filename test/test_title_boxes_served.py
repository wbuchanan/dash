"""The served application's tests of test_title_boxes.py.

Split from test_title_boxes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_title_boxes.py.
"""
import pytest  # noqa: F401

import test_title_boxes as _src
from split_helpers import helpers_of


class TestAlignmentOnALabel(helpers_of(_src.TestAlignmentOnALabel)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_it_is_drawn = _src.TestAlignmentOnALabel.test_it_is_drawn


class TestBoxDefaults(helpers_of(_src.TestBoxDefaults)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_fill_and_line = _src.TestBoxDefaults.test_fill_and_line
    test_text_keeps_its_own_box = _src.TestBoxDefaults.test_text_keeps_its_own_box


class TestEdgeTitleBox(helpers_of(_src.TestEdgeTitleBox)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box = _src.TestEdgeTitleBox.test_box
    test_by_cells_read_upward = _src.TestEdgeTitleBox.test_by_cells_read_upward
    test_margin = _src.TestEdgeTitleBox.test_margin
    test_placement = _src.TestEdgeTitleBox.test_placement
    test_right_box = _src.TestEdgeTitleBox.test_right_box
    test_right_justification = _src.TestEdgeTitleBox.test_right_justification
    test_right_reads_upward = _src.TestEdgeTitleBox.test_right_reads_upward
    test_tstyle = _src.TestEdgeTitleBox.test_tstyle


class TestEdgeTitleInChrome(helpers_of(_src.TestEdgeTitleInChrome)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_right_reads_upward = _src.TestEdgeTitleInChrome.test_right_reads_upward


class TestHeightWithNoAlignment(helpers_of(_src.TestHeightWithNoAlignment)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_text_keeps_the_foot = _src.TestHeightWithNoAlignment.test_the_text_keeps_the_foot


class TestPlacementInside(helpers_of(_src.TestPlacementInside)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_compass = _src.TestPlacementInside.test_compass
    test_outside_aligns = _src.TestPlacementInside.test_outside_aligns
    test_outside_north_unchanged = _src.TestPlacementInside.test_outside_north_unchanged
    test_placement_beats_clock = _src.TestPlacementInside.test_placement_beats_clock


class TestRings(helpers_of(_src.TestRings)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_edge_title_fraction = _src.TestRings.test_edge_title_fraction
    test_fractional_order = _src.TestRings.test_fractional_order
    test_legend_fraction = _src.TestRings.test_legend_fraction
    test_legend_words = _src.TestRings.test_legend_words
    test_point_five_stays_inside = _src.TestRings.test_point_five_stays_inside


class TestScaledBoxPadding(helpers_of(_src.TestScaledBoxPadding)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_scale_pads_the_box = _src.TestScaledBoxPadding.test_scale_pads_the_box
    test_the_width_scale_pads_the_box = _src.TestScaledBoxPadding.test_the_width_scale_pads_the_box


class TestScaledBoxPaddingInChrome(helpers_of(_src.TestScaledBoxPaddingInChrome)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_padding_follows_the_text = _src.TestScaledBoxPaddingInChrome.test_the_padding_follows_the_text


class TestTitleSubopts(helpers_of(_src.TestTitleSubopts)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_angle_with_box_stays_level = _src.TestTitleSubopts.test_angle_with_box_stays_level
    test_angle_without_box_changes_nothing = _src.TestTitleSubopts.test_angle_without_box_changes_nothing
    test_fixed_box = _src.TestTitleSubopts.test_fixed_box
    test_frame_line = _src.TestTitleSubopts.test_frame_line
    test_line_alignment = _src.TestTitleSubopts.test_line_alignment
    test_orientation = _src.TestTitleSubopts.test_orientation
    test_orientation_on_subtitle = _src.TestTitleSubopts.test_orientation_on_subtitle
    test_orientation_without_box = _src.TestTitleSubopts.test_orientation_without_box
    test_patterned_frame_not_drawn = _src.TestTitleSubopts.test_patterned_frame_not_drawn
    test_scale = _src.TestTitleSubopts.test_scale
    test_side_clock = _src.TestTitleSubopts.test_side_clock
    test_side_clock_turned = _src.TestTitleSubopts.test_side_clock_turned
    test_style_is_tstyle = _src.TestTitleSubopts.test_style_is_tstyle


class TestTitleSuboptsInChrome(helpers_of(_src.TestTitleSuboptsInChrome)):
    # Parametrized over both formats: written in test_title_boxes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_side_clock = _src.TestTitleSuboptsInChrome.test_side_clock
    test_turned_title = _src.TestTitleSuboptsInChrome.test_turned_title
