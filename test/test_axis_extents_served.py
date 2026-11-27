"""The served application's tests of test_axis_extents.py.

Split from test_axis_extents.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_extents.py.
"""
import pytest  # noqa: F401

import test_axis_extents as _src
from test_axis_extents import (  # noqa: F401  (fixtures of the reused tests)
    truth)
from split_helpers import helpers_of
from test_axis_extents import (  # noqa: F401
    _MODES, _one, _sc, hull)


class TestPrimaryRenderersInBothModes(helpers_of(_src.TestPrimaryRenderersInBothModes)):
    def test_the_served_datarange_is_limited_like_the_saved_one(self,
                                                                 tmp_path):
        plots = [_sc(), {"type": "lfit", "yvar": "mpg", "xvar": "weight",
                         "options": {}}]
        got = {}
        for mode in _MODES:
            fig = _one(mode, tmp_path, {}, plots=plots)
            # WP-30 P1.3a: a renderer list was wrong because the axis is
            # now a Range1d over every drawn layer, the same in both modes.
            got[mode] = (type(fig.x_range).__name__,
                         tuple(round(v, 9) for v in hull(fig.x_range)))
        assert got["saved"] == got["served"], got
        assert got["saved"][0] == "Range1d"


class TestAgainstTwoway(helpers_of(_src.TestAgainstTwoway)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_dashs_hull_is_statas_inner_hull_where_ticks_stay_inside = _src.TestAgainstTwoway.test_dashs_hull_is_statas_inner_hull_where_ticks_stay_inside
    test_dashs_hull_is_the_requested_hull = _src.TestAgainstTwoway.test_dashs_hull_is_the_requested_hull


class TestBars(helpers_of(_src.TestBars)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_bar_keeps_its_outer_half_width = _src.TestBars.test_a_bar_keeps_its_outer_half_width


class TestByPanels(helpers_of(_src.TestByPanels)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_with_range_0_gives_every_panel_one_hull = _src.TestByPanels.test_by_with_range_0_gives_every_panel_one_hull


class TestComputedLayers(helpers_of(_src.TestComputedLayers)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_fit_beside_a_scatter_with_range_0 = _src.TestComputedLayers.test_a_fit_beside_a_scatter_with_range_0


class TestCountTicksOverTheHull(helpers_of(_src.TestCountTicksOverTheHull)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_hash5_with_range_100_ticks_over_the_widened_scale = _src.TestCountTicksOverTheHull.test_hash5_with_range_100_ticks_over_the_widened_scale


class TestLabelValuesWidenTheAxis(helpers_of(_src.TestLabelValuesWidenTheAxis)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_labelled_pair_widens = _src.TestLabelValuesWidenTheAxis.test_a_labelled_pair_widens
    test_a_lone_rule_drops_norescale_as_twoway_does = _src.TestLabelValuesWidenTheAxis.test_a_lone_rule_drops_norescale_as_twoway_does
    test_norescale_draws_the_labels_and_keeps_the_extent = _src.TestLabelValuesWidenTheAxis.test_norescale_draws_the_labels_and_keeps_the_extent
    test_xlabel_widens_x = _src.TestLabelValuesWidenTheAxis.test_xlabel_widens_x
    test_ylabel_0_20_100_reaches_100 = _src.TestLabelValuesWidenTheAxis.test_ylabel_0_20_100_reaches_100
    test_ytick_50_widens_and_norescale_does_not = _src.TestLabelValuesWidenTheAxis.test_ytick_50_widens_and_norescale_does_not


class TestLogAndDateAxes(helpers_of(_src.TestLogAndDateAxes)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_degenerate_hull_is_widened_by_one_unit = _src.TestLogAndDateAxes.test_a_degenerate_hull_is_widened_by_one_unit
    test_a_log_hull_is_padded_in_log_space = _src.TestLogAndDateAxes.test_a_log_hull_is_padded_in_log_space
    test_a_td_range_is_in_milliseconds = _src.TestLogAndDateAxes.test_a_td_range_is_in_milliseconds


class TestRangeOnlyWidens(helpers_of(_src.TestRangeOnlyWidens)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_non_number_is_named_once_and_the_axis_left_alone = _src.TestRangeOnlyWidens.test_a_non_number_is_named_once_and_the_axis_left_alone
    test_any_count_in_any_order = _src.TestRangeOnlyWidens.test_any_count_in_any_order
    test_missing_values_are_ignored = _src.TestRangeOnlyWidens.test_missing_values_are_ignored
    test_r_is_range = _src.TestRangeOnlyWidens.test_r_is_range
    test_range_0_reaches_0_and_keeps_the_top = _src.TestRangeOnlyWidens.test_range_0_reaches_0_and_keeps_the_top
    test_range_100_widens_up_and_never_inverts = _src.TestRangeOnlyWidens.test_range_100_widens_up_and_never_inverts
    test_range_20_30_never_narrows = _src.TestRangeOnlyWidens.test_range_20_30_never_narrows
    test_rev_is_reverse = _src.TestRangeOnlyWidens.test_rev_is_reverse


class TestReverse(helpers_of(_src.TestReverse)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_reverse_alone_keeps_the_flipped_datarange = _src.TestReverse.test_reverse_alone_keeps_the_flipped_datarange
    test_reverse_with_a_range_is_start_above_end = _src.TestReverse.test_reverse_with_a_range_is_start_above_end


class TestSecondAxes(helpers_of(_src.TestSecondAxes)):
    # Parametrized over both formats: written in test_axis_extents.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_norescale_on_ylabel2 = _src.TestSecondAxes.test_norescale_on_ylabel2
    test_ylabel2_positions_widen_y2 = _src.TestSecondAxes.test_ylabel2_positions_widen_y2
    test_yscale2_range_widens_only = _src.TestSecondAxes.test_yscale2_range_widens_only
    test_yscale2_reverse_swaps = _src.TestSecondAxes.test_yscale2_reverse_swaps
