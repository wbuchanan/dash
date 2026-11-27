"""The served application's tests of test_textbox_placement.py.

Split from test_textbox_placement.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_textbox_placement.py.
"""
import pytest  # noqa: F401

import test_textbox_placement as _src
from split_helpers import helpers_of


class TestBox(helpers_of(_src.TestBox)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unspanned_box_is_its_text_and_margin = _src.TestBox.test_an_unspanned_box_is_its_text_and_margin
    test_box_props = _src.TestBox.test_box_props
    test_no_box_keeps_no_padding = _src.TestBox.test_no_box_keeps_no_padding
    test_nobox = _src.TestBox.test_nobox


class TestEconomistBandUnchanged(helpers_of(_src.TestEconomistBandUnchanged)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_band = _src.TestEconomistBandUnchanged.test_band


class TestInside(helpers_of(_src.TestInside)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_position0_is_centre = _src.TestInside.test_position0_is_centre
    test_ring0_anchor = _src.TestInside.test_ring0_anchor
    test_span_at_zero_notes = _src.TestInside.test_span_at_zero_notes


class TestOnAByGraph(helpers_of(_src.TestOnAByGraph)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_once = _src.TestOnAByGraph.test_once


class TestPlacement(helpers_of(_src.TestPlacement)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clock_table = _src.TestPlacement.test_clock_table
    test_note_below_moves_above = _src.TestPlacement.test_note_below_moves_above


class TestRingOrder(helpers_of(_src.TestRingOrder)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rings_on_one_side = _src.TestRingOrder.test_rings_on_one_side
    test_user_ring_moves_inside = _src.TestRingOrder.test_user_ring_moves_inside


class TestSpan(helpers_of(_src.TestSpan)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_panels_end_boxes_keep_their_margin_at_bys_size = _src.TestSpan.test_a_panels_end_boxes_keep_their_margin_at_bys_size
    test_a_placed_title_too = _src.TestSpan.test_a_placed_title_too
    test_a_title_moved_outside_a_larger_ring_keeps_its_span = _src.TestSpan.test_a_title_moved_outside_a_larger_ring_keeps_its_span
    test_by_spans_each_panels_box_on_its_panel = _src.TestSpan.test_by_spans_each_panels_box_on_its_panel
    test_bys_end_boxes_keep_their_text_box_margin = _src.TestSpan.test_bys_end_boxes_keep_their_text_box_margin
    test_bys_own_boxes_are_placed_on_the_by_grid = _src.TestSpan.test_bys_own_boxes_are_placed_on_the_by_grid
    test_bys_own_boxes_without_span_are_placed_on_the_panels = _src.TestSpan.test_bys_own_boxes_without_span_are_placed_on_the_panels
    test_each_box_is_placed_on_the_graph = _src.TestSpan.test_each_box_is_placed_on_the_graph
    test_no_span_nospan_and_inside_place_nothing = _src.TestSpan.test_no_span_nospan_and_inside_place_nothing
    test_span_beside_nospan_spans = _src.TestSpan.test_span_beside_nospan_spans


class TestStillNamed(helpers_of(_src.TestStillNamed)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named_once = _src.TestStillNamed.test_named_once


class TestTextProps(helpers_of(_src.TestTextProps)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestTextProps.test_each


class TestTstyle(helpers_of(_src.TestTstyle)):
    # Parametrized over both formats: written in test_textbox_placement.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_base_style = _src.TestTstyle.test_base_style
    test_size_wins = _src.TestTstyle.test_size_wins
    test_unknown_named_once = _src.TestTstyle.test_unknown_named_once
