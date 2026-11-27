"""The served application's tests of test_distribution_odds.py.

Split from test_distribution_odds.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_distribution_odds.py.
"""
import pytest  # noqa: F401

import test_distribution_odds as _src
from split_helpers import helpers_of


class TestBaroffset(helpers_of(_src.TestBaroffset)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_offset_is_unchanged = _src.TestBaroffset.test_no_offset_is_unchanged
    test_numeric = _src.TestBaroffset.test_numeric
    test_period_axis = _src.TestBaroffset.test_period_axis


class TestDroplines(helpers_of(_src.TestDroplines)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_hand_written_spec_evaluates = _src.TestDroplines.test_a_hand_written_spec_evaluates
    test_default_base_is_tagged = _src.TestDroplines.test_default_base_is_tagged
    test_no_droplines_no_segment = _src.TestDroplines.test_no_droplines_no_segment
    test_older_points_are_interpolated = _src.TestDroplines.test_older_points_are_interpolated
    test_segments_drawn_before_the_curve = _src.TestDroplines.test_segments_drawn_before_the_curve
    test_stored_drops_win = _src.TestDroplines.test_stored_drops_win


class TestHistogramGap(helpers_of(_src.TestHistogramGap)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_baroffset_shifts = _src.TestHistogramGap.test_baroffset_shifts
    test_bars_are_shrunk_about_their_centre = _src.TestHistogramGap.test_bars_are_shrunk_about_their_centre
    test_gap_zero_is_unchanged = _src.TestHistogramGap.test_gap_zero_is_unchanged


class TestKdensityArea(helpers_of(_src.TestKdensityArea)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_density_times_area = _src.TestKdensityArea.test_density_times_area


class TestKdensityBoundary(helpers_of(_src.TestKdensityBoundary)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid_extends_one_bandwidth = _src.TestKdensityBoundary.test_grid_extends_one_bandwidth
    test_matches_twoway = _src.TestKdensityBoundary.test_matches_twoway


class TestNodropbase(helpers_of(_src.TestNodropbase)):
    # Parametrized over both formats: written in test_distribution_odds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_is_varea = _src.TestNodropbase.test_default_is_varea
    test_patch_closes_on_the_chord = _src.TestNodropbase.test_patch_closes_on_the_chord
