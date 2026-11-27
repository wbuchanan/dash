"""The served application's tests of test_stroke_align.py.

Split from test_stroke_align.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_stroke_align.py.
"""
import pytest  # noqa: F401

import test_stroke_align as _src
from split_helpers import helpers_of


class TestDots(helpers_of(_src.TestDots)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dlalign_sizes = _src.TestDots.test_dlalign_sizes


class TestLalignSilence(helpers_of(_src.TestLalignSilence)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note = _src.TestLalignSilence.test_no_note


class TestMarkers(helpers_of(_src.TestMarkers)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_below_the_smallest_ring_paints = _src.TestMarkers.test_below_the_smallest_ring_paints
    test_outer_diameter = _src.TestMarkers.test_outer_diameter
    test_weighted_field_size_is_transformed = _src.TestMarkers.test_weighted_field_size_is_transformed


class TestPolygons(helpers_of(_src.TestPolygons)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_inset_specs = _src.TestPolygons.test_inset_specs


class TestRcap(helpers_of(_src.TestRcap)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_round_caps = _src.TestRcap.test_round_caps


class TestRects(helpers_of(_src.TestRects)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_outline_renderer = _src.TestRects.test_outline_renderer


class TestSilence(helpers_of(_src.TestSilence)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note = _src.TestSilence.test_no_note
    test_unknown_dlalign_word = _src.TestSilence.test_unknown_dlalign_word
    test_unknown_mlalign_word = _src.TestSilence.test_unknown_mlalign_word


class TestStyleAlign(helpers_of(_src.TestStyleAlign)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_area = _src.TestStyleAlign.test_area
    test_dots = _src.TestStyleAlign.test_dots
    test_markers = _src.TestStyleAlign.test_markers
    test_rects = _src.TestStyleAlign.test_rects


class TestTheHelpers(helpers_of(_src.TestTheHelpers)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_finished_ranges_redraw_the_outline = _src.TestTheHelpers.test_the_finished_ranges_redraw_the_outline


class TestTheRuleDates(helpers_of(_src.TestTheRuleDates)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_units_reach_the_expression = _src.TestTheRuleDates.test_axis_units_reach_the_expression


class TestTurnedAndRecast(helpers_of(_src.TestTurnedAndRecast)):
    # Parametrized over both formats: written in test_stroke_align.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ciplot_bar_keys_its_outline_with_the_band = _src.TestTurnedAndRecast.test_ciplot_bar_keys_its_outline_with_the_band
    test_recast_histogram_bars = _src.TestTurnedAndRecast.test_recast_histogram_bars
    test_turned_outline = _src.TestTurnedAndRecast.test_turned_outline
