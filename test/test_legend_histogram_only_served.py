"""The served application's tests of test_legend_histogram_only.py.

Split from test_legend_histogram_only.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_histogram_only.py.
"""
import pytest  # noqa: F401

import test_legend_histogram_only as _src
from split_helpers import helpers_of


class TestHistogramOnly(helpers_of(_src.TestHistogramOnly)):
    # Parametrized over both formats: written in test_legend_histogram_only.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_mixed_draws = _src.TestHistogramOnly.test_mixed_draws
    test_no_legend = _src.TestHistogramOnly.test_no_legend
    test_on_forces = _src.TestHistogramOnly.test_on_forces
    test_two_colours_draw = _src.TestHistogramOnly.test_two_colours_draw
    test_two_scales_are_one_key = _src.TestHistogramOnly.test_two_scales_are_one_key


class TestMerge(helpers_of(_src.TestMerge)):
    # Parametrized over both formats: written in test_legend_histogram_only.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_style_option_keeps_a_key_apart = _src.TestMerge.test_a_style_option_keeps_a_key_apart
    test_different_style_keeps_two = _src.TestMerge.test_different_style_keeps_two
    test_same_text_and_style_is_one_key = _src.TestMerge.test_same_text_and_style_is_one_key
    test_texts_join_with_a_slash = _src.TestMerge.test_texts_join_with_a_slash


class TestMergeKeepsNumbers(helpers_of(_src.TestMergeKeepsNumbers)):
    # Parametrized over both formats: written in test_legend_histogram_only.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_order_and_label = _src.TestMergeKeepsNumbers.test_order_and_label
