"""The served application's tests of test_marker_fidelity.py.

Split from test_marker_fidelity.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_marker_fidelity.py.
"""
import pytest  # noqa: F401

import test_marker_fidelity as _src
from split_helpers import helpers_of


class TestDotFloor(helpers_of(_src.TestDotFloor)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_at_least_one_pixel = _src.TestDotFloor.test_at_least_one_pixel
    test_outer_diameter = _src.TestDotFloor.test_outer_diameter


class TestDotRows(helpers_of(_src.TestDotRows)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_count_matches_twoway = _src.TestDotRows.test_count_matches_twoway
    test_extend_no_keeps_twoways_count = _src.TestDotRows.test_extend_no_keeps_twoways_count
    test_missing_y_keeps_its_row = _src.TestDotRows.test_missing_y_keeps_its_row


class TestEmptyBins(helpers_of(_src.TestEmptyBins)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_move = _src.TestEmptyBins.test_after_a_move
    test_the_key_keeps_its_stroke = _src.TestEmptyBins.test_the_key_keeps_its_stroke
    test_zero_bins_are_unstroked = _src.TestEmptyBins.test_zero_bins_are_unstroked


class TestPT15(helpers_of(_src.TestPT15)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_date_mlabel_value_label = _src.TestPT15.test_date_mlabel_value_label
    test_pc_half_missing = _src.TestPT15.test_pc_half_missing
    test_pcarrow_mlabangle_out_of_range = _src.TestPT15.test_pcarrow_mlabangle_out_of_range


class TestShapes(helpers_of(_src.TestShapes)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_brushed_copies_share_defs = _src.TestShapes.test_brushed_copies_share_defs
    test_custom_marker = _src.TestShapes.test_custom_marker
    test_hollow_chevron_never_fills = _src.TestShapes.test_hollow_chevron_never_fills
    test_invisible_is_noted = _src.TestShapes.test_invisible_is_noted
    test_plus_is_two_lines = _src.TestShapes.test_plus_is_two_lines
    test_width_and_height = _src.TestShapes.test_width_and_height


class TestZeroWeights(helpers_of(_src.TestZeroWeights)):
    # Parametrized over both formats: written in test_marker_fidelity.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_minimal_dot = _src.TestZeroWeights.test_minimal_dot
    test_negative_still_draws_nothing = _src.TestZeroWeights.test_negative_still_draws_nothing
