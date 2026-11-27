"""The served application's tests of test_legend_geometry.py.

Split from test_legend_geometry.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_geometry.py.
"""
import pytest  # noqa: F401

import test_legend_geometry as _src
from split_helpers import helpers_of


class TestBoxAndText(helpers_of(_src.TestBoxAndText)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bad_region_value_is_noted = _src.TestBoxAndText.test_a_bad_region_value_is_noted
    test_bmargin_and_region_margin = _src.TestBoxAndText.test_bmargin_and_region_margin
    test_color = _src.TestBoxAndText.test_color
    test_no_least_label_width = _src.TestBoxAndText.test_no_least_label_width
    test_nobox = _src.TestBoxAndText.test_nobox
    test_region = _src.TestBoxAndText.test_region
    test_region_lcolor_none = _src.TestBoxAndText.test_region_lcolor_none
    test_textwidth = _src.TestBoxAndText.test_textwidth
    test_title = _src.TestBoxAndText.test_title


class TestByCellLegend(helpers_of(_src.TestByCellLegend)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_props_copied = _src.TestByCellLegend.test_props_copied


class TestClockTable(helpers_of(_src.TestClockTable)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bplacement = _src.TestClockTable.test_bplacement
    test_corners_and_sides = _src.TestClockTable.test_corners_and_sides
    test_ring0_takes_the_scheme_clock = _src.TestClockTable.test_ring0_takes_the_scheme_clock
    test_scheme_cols_survive_position = _src.TestClockTable.test_scheme_cols_survive_position
    test_zero_is_the_centre = _src.TestClockTable.test_zero_is_the_centre


class TestColourKeyUntouched(helpers_of(_src.TestColourKeyUntouched)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_unchanged = _src.TestColourKeyUntouched.test_unchanged


class TestDefaultGeometry(helpers_of(_src.TestDefaultGeometry)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_large_marker_does_not_grow_the_key = _src.TestDefaultGeometry.test_a_large_marker_does_not_grow_the_key
    test_a_marker_key_takes_twoways_key_size = _src.TestDefaultGeometry.test_a_marker_key_takes_twoways_key_size
    test_forcesize_forces_the_key_box = _src.TestDefaultGeometry.test_forcesize_forces_the_key_box
    test_s2color_matches_twoways_drawing = _src.TestDefaultGeometry.test_s2color_matches_twoways_drawing
    test_scheme_sizes = _src.TestDefaultGeometry.test_scheme_sizes


class TestHolesAndGrid(helpers_of(_src.TestHolesAndGrid)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_hole_past_the_end_is_ignored = _src.TestHolesAndGrid.test_a_hole_past_the_end_is_ignored
    test_colfirst_permutes = _src.TestHolesAndGrid.test_colfirst_permutes
    test_holes = _src.TestHolesAndGrid.test_holes
    test_row_first_by_default = _src.TestHolesAndGrid.test_row_first_by_default
    test_rows_cols_arithmetic = _src.TestHolesAndGrid.test_rows_cols_arithmetic


class TestLabelBlank(helpers_of(_src.TestLabelBlank)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_blank_or_refused = _src.TestLabelBlank.test_blank_or_refused


class TestNamedAndSilent(helpers_of(_src.TestNamedAndSilent)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named = _src.TestNamedAndSilent.test_named
    test_silent = _src.TestNamedAndSilent.test_silent


class TestSizeOptions(helpers_of(_src.TestSizeOptions)):
    # Parametrized over both formats: written in test_legend_geometry.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bad_value_noted = _src.TestSizeOptions.test_bad_value_noted
    test_each = _src.TestSizeOptions.test_each
    test_multiplier = _src.TestSizeOptions.test_multiplier
    test_the_measured_sizes = _src.TestSizeOptions.test_the_measured_sizes
