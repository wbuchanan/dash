"""The served application's tests of test_axis_suboptions.py.

Split from test_axis_suboptions.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_suboptions.py.
"""
import pytest  # noqa: F401

import test_axis_suboptions as _src
from split_helpers import helpers_of


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_look_holds = _src.TestAfterAFilterMove.test_the_look_holds


class TestAngleStyles(helpers_of(_src.TestAngleStyles)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_wrong_case_or_unknown_name_is_noted_and_level = _src.TestAngleStyles.test_a_wrong_case_or_unknown_name_is_noted_and_level
    test_an_unknown_name_overrides_the_scheme_angle = _src.TestAngleStyles.test_an_unknown_name_overrides_the_scheme_angle
    test_each_anglestyle_name = _src.TestAngleStyles.test_each_anglestyle_name
    test_twoways_axis_abbreviations = _src.TestAngleStyles.test_twoways_axis_abbreviations
    test_x_and_second_axes = _src.TestAngleStyles.test_x_and_second_axes


class TestLabelColourAndTicks(helpers_of(_src.TestLabelColourAndTicks)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labcolor = _src.TestLabelColourAndTicks.test_labcolor
    test_tlength_in_stata_units = _src.TestLabelColourAndTicks.test_tlength_in_stata_units
    test_tposition = _src.TestLabelColourAndTicks.test_tposition


class TestLabelVisibility(helpers_of(_src.TestLabelVisibility)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_nolabels_and_the_positive_word = _src.TestLabelVisibility.test_nolabels_and_the_positive_word
    test_noticks_and_the_positive_word = _src.TestLabelVisibility.test_noticks_and_the_positive_word


class TestOtherParsersStillName(helpers_of(_src.TestOtherParsersStillName)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named = _src.TestOtherParsersStillName.test_named
    test_quoted_label_text_is_text = _src.TestOtherParsersStillName.test_quoted_label_text_is_text
    test_zlabel_names_each_as_typed = _src.TestOtherParsersStillName.test_zlabel_names_each_as_typed


class TestScaleLook(helpers_of(_src.TestScaleLook)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bad_range_is_noted_once = _src.TestScaleLook.test_a_bad_range_is_noted_once
    test_alt_moves_the_axis = _src.TestScaleLook.test_alt_moves_the_axis
    test_an_axis_the_scheme_draws_bare = _src.TestScaleLook.test_an_axis_the_scheme_draws_bare
    test_line_style = _src.TestScaleLook.test_line_style
    test_noline_and_lcolor = _src.TestScaleLook.test_noline_and_lcolor
    test_off = _src.TestScaleLook.test_off
    test_titlegap = _src.TestScaleLook.test_titlegap
    test_unknown_line_values_are_noted = _src.TestScaleLook.test_unknown_line_values_are_noted


class TestSecondAxis(helpers_of(_src.TestSecondAxis)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alt_with_a_second_axis = _src.TestSecondAxis.test_alt_with_a_second_axis
    test_second_axis_look = _src.TestSecondAxis.test_second_axis_look


class TestTickOnlyStyleIsSeparate(helpers_of(_src.TestTickOnlyStyleIsSeparate)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_tick_option_has_its_own_look = _src.TestTickOnlyStyleIsSeparate.test_a_tick_option_has_its_own_look
    test_the_label_look_does_not_reach_the_tick_positions = _src.TestTickOnlyStyleIsSeparate.test_the_label_look_does_not_reach_the_tick_positions


class TestUnderBy(helpers_of(_src.TestUnderBy)):
    # Parametrized over both formats: written in test_axis_suboptions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bad_value_is_still_noted = _src.TestUnderBy.test_a_bad_value_is_still_noted
    test_twoways_subset = _src.TestUnderBy.test_twoways_subset
