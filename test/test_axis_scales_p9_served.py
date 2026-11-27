"""The served application's tests of test_axis_scales_p9.py.

Split from test_axis_scales_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_scales_p9.py.
"""
import pytest  # noqa: F401

import test_axis_scales_p9 as _src
from split_helpers import helpers_of


class TestEmptyMinmax(helpers_of(_src.TestEmptyMinmax)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_move = _src.TestEmptyMinmax.test_after_a_move
    test_labels = _src.TestEmptyMinmax.test_labels
    test_log_empty = _src.TestEmptyMinmax.test_log_empty


class TestLogRange(helpers_of(_src.TestLogRange)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_end_tick = _src.TestLogRange.test_no_end_tick


class TestLogTicks(helpers_of(_src.TestLogTicks)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_move = _src.TestLogTicks.test_after_a_move
    test_nonpositive = _src.TestLogTicks.test_nonpositive
    test_positive_data_unchanged = _src.TestLogTicks.test_positive_data_unchanged


class TestOffFill(helpers_of(_src.TestOffFill)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_fill_alone_is_the_plain_axis = _src.TestOffFill.test_fill_alone_is_the_plain_axis
    test_later_label_colours_stay_clear = _src.TestOffFill.test_later_label_colours_stay_clear
    test_off_alone_unchanged = _src.TestOffFill.test_off_alone_unchanged
    test_space_kept = _src.TestOffFill.test_space_kept


class TestScaleStyle(helpers_of(_src.TestScaleStyle)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_explicit_wins = _src.TestScaleStyle.test_explicit_wins
    test_horizontal_noline = _src.TestScaleStyle.test_horizontal_noline
    test_unknown_notes = _src.TestScaleStyle.test_unknown_notes
    test_vertical_nogrid = _src.TestScaleStyle.test_vertical_nogrid


class TestTransformWords(helpers_of(_src.TestTransformWords)):
    # Parametrized over both formats: written in test_axis_scales_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_forms_silent = _src.TestTransformWords.test_no_forms_silent
