"""The served application's tests of test_edge_titles.py.

Split from test_edge_titles.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_edge_titles.py.
"""
import pytest  # noqa: F401

import test_edge_titles as _src
from split_helpers import helpers_of


class TestEdgeTitlesAreDrawn(helpers_of(_src.TestEdgeTitlesAreDrawn)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_all_eight_at_once = _src.TestEdgeTitlesAreDrawn.test_all_eight_at_once
    test_each_side_and_ring = _src.TestEdgeTitlesAreDrawn.test_each_side_and_ring


class TestNamedSubOptions(helpers_of(_src.TestNamedSubOptions)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named_once = _src.TestNamedSubOptions.test_named_once


class TestOnAByGraph(helpers_of(_src.TestOnAByGraph)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_on_every_panel = _src.TestOnAByGraph.test_on_every_panel


class TestRingOrder(helpers_of(_src.TestRingOrder)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_legend_at_twelve_is_outside_t1_t2 = _src.TestRingOrder.test_a_legend_at_twelve_is_outside_t1_t2
    test_legend_and_note_stay_outside = _src.TestRingOrder.test_legend_and_note_stay_outside
    test_one_inside_two = _src.TestRingOrder.test_one_inside_two
    test_outside_every_axis_on_the_side = _src.TestRingOrder.test_outside_every_axis_on_the_side


class TestStyles(helpers_of(_src.TestStyles)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_b2title_is_b1titles_box_as_in_twoway = _src.TestStyles.test_b2title_is_b1titles_box_as_in_twoway
    test_ring_one_is_subheading = _src.TestStyles.test_ring_one_is_subheading
    test_ring_two_is_body = _src.TestStyles.test_ring_two_is_body
    test_size_color_prefix_suffix = _src.TestStyles.test_size_color_prefix_suffix


class TestTextIsACanvasSink(helpers_of(_src.TestTextIsACanvasSink)):
    # Parametrized over both formats: written in test_edge_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_raw_title_text = _src.TestTextIsACanvasSink.test_raw_title_text
