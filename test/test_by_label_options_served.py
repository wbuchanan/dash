"""The served application's tests of test_by_label_options.py.

Split from test_by_label_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_label_options.py.
"""
import pytest  # noqa: F401

import test_by_label_options as _src
from split_helpers import helpers_of


class TestLabelLinesInChrome(helpers_of(_src.TestLabelLinesInChrome)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lines_one_size_apart_and_centred = _src.TestLabelLinesInChrome.test_lines_one_size_apart_and_centred


class TestLabelOptions(helpers_of(_src.TestLabelOptions)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alignment = _src.TestLabelOptions.test_alignment
    test_bmargin = _src.TestLabelOptions.test_bmargin
    test_default_unchanged = _src.TestLabelOptions.test_default_unchanged
    test_justification = _src.TestLabelOptions.test_justification
    test_linegap = _src.TestLabelOptions.test_linegap
    test_no_note = _src.TestLabelOptions.test_no_note
    test_nobexpand_draws_the_title_box = _src.TestLabelOptions.test_nobexpand_draws_the_title_box
    test_orientation_stays_named = _src.TestLabelOptions.test_orientation_stays_named
    test_outline_width_and_pattern = _src.TestLabelOptions.test_outline_width_and_pattern
    test_span_item = _src.TestLabelOptions.test_span_item


class TestLabelOptionsInChrome(helpers_of(_src.TestLabelOptionsInChrome)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_positions_match_twoway = _src.TestLabelOptionsInChrome.test_positions_match_twoway


class TestLabelRowHeight(helpers_of(_src.TestLabelRowHeight)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_height_a_row = _src.TestLabelRowHeight.test_one_height_a_row


class TestLabelRowHeightInChrome(helpers_of(_src.TestLabelRowHeightInChrome)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_plot_regions_line_up = _src.TestLabelRowHeightInChrome.test_plot_regions_line_up


class TestPanelValues(helpers_of(_src.TestPanelValues)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_date_is_the_number = _src.TestPanelValues.test_date_is_the_number
    test_quoted_parts_are_lines = _src.TestPanelValues.test_quoted_parts_are_lines
    test_subtitleformat_var_keeps_dates = _src.TestPanelValues.test_subtitleformat_var_keeps_dates


class TestPlotRegionsOneHeightInChrome(helpers_of(_src.TestPlotRegionsOneHeightInChrome)):
    # Parametrized over both formats: written in test_by_label_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_plot_region_one_height = _src.TestPlotRegionsOneHeightInChrome.test_every_plot_region_one_height
