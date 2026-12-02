"""The served application's tests of test_date_axis_residuals.py.

Split from test_date_axis_residuals.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_axis_residuals.py.
"""
import pytest  # noqa: F401

import test_date_axis_residuals as _src
from split_helpers import helpers_of
from date_axis_residuals_helpers import _DA, _DA_FMT, _L, _si
from test_date_axis_residuals import (
    ColumnDataSource,
    _ms,
    _spec,
    _write,
    dr,
    figure,
    np,
    os,
    warnings)

pytestmark = pytest.mark.batch


class TestOffDateLiterals(helpers_of(_src.TestOffDateLiterals)):
    def test_the_served_build_names_the_literal_past_the_browser(
            self, tmp_path):
        spec = _spec([_L("line", "close", "date"), _si((1300, 1e9))],
                     formats=_DA_FMT)
        sp, dp = _write(tmp_path, spec, _DA)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(
                os.path.join(str(tmp_path), "app.py"), trial=True)
        got = [str(c.message) for c in caught
               if "past the dates a browser" in str(c.message)]
        assert len(got) == 1, got

    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_literal_past_the_browser_is_left_out_with_one_note = _src.TestOffDateLiterals.test_a_literal_past_the_browser_is_left_out_with_one_note
    test_drawn_after_a_filter_move = _src.TestOffDateLiterals.test_drawn_after_a_filter_move
    test_drawn_in_both_modes = _src.TestOffDateLiterals.test_drawn_in_both_modes
    test_the_off_date_axis_is_ticked_in_stata_numbers = _src.TestOffDateLiterals.test_the_off_date_axis_is_ticked_in_stata_numbers


class TestADateBesideANumber(helpers_of(_src.TestADateBesideANumber)):
    def test_the_refinish_budget_holds(self):
        import time
        from bokeh.models import ColumnDataSource
        rnd = np.random.default_rng(1)
        n = 500_000
        fig = figure()
        dr._dash_mark_date_axes(fig, None, None)
        days = rnd.integers(14977, 15340, size=n).astype(float)
        fig.scatter(x={"field": "date", "transform":
                       dr._dash_date_transform("td")}, y="y",
                    source=ColumnDataSource({"date": _ms(days),
                                             "y": rnd.normal(size=n)}))
        fig.scatter("obs", "y", source=ColumnDataSource(
            {"obs": rnd.uniform(1, 12, n), "y": rnd.normal(size=n)}))
        fig._dash_margin = {"x": 0.0132, "y": 0.022}
        for ax in (fig.xaxis[0], fig.yaxis[0]):
            ax.ticker = dr._dash_default_ticker(5)
        dr._dash_finish_count_ticks(fig)
        best = 1e9
        for _ in range(3):
            t0 = time.perf_counter()
            dr._dash_refinish_axes({"g": fig}, {})
            best = min(best, time.perf_counter() - t0)
        assert dr._dash_range_hull(fig.x_range)[1] < 20000
        assert best <= 0.2, best

    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_bar_beside_a_number = _src.TestADateBesideANumber.test_a_date_bar_beside_a_number
    test_a_period_bar_on_a_mixed_axis_is_one_unit_wide = _src.TestADateBesideANumber.test_a_period_bar_on_a_mixed_axis_is_one_unit_wide
    test_after_a_filter_move = _src.TestADateBesideANumber.test_after_a_filter_move
    test_by_panels_share_one_scale_in_stata_units = _src.TestADateBesideANumber.test_by_panels_share_one_scale_in_stata_units
    test_explicit_labels_count_and_range = _src.TestADateBesideANumber.test_explicit_labels_count_and_range
    test_labels_and_jitter_follow = _src.TestADateBesideANumber.test_labels_and_jitter_follow
    test_minmax_reads_stata_units = _src.TestADateBesideANumber.test_minmax_reads_stata_units
    test_the_labels_are_the_first_layers_format = _src.TestADateBesideANumber.test_the_labels_are_the_first_layers_format
    test_the_raw_date_is_drawn_in_stata_units = _src.TestADateBesideANumber.test_the_raw_date_is_drawn_in_stata_units
    test_xline_on_a_mixed_axis_is_a_stata_value = _src.TestADateBesideANumber.test_xline_on_a_mixed_axis_is_a_stata_value


class TestABaseOnADateAxis(helpers_of(_src.TestABaseOnADateAxis)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_base_past_the_browser_is_the_default_with_a_note = _src.TestABaseOnADateAxis.test_a_base_past_the_browser_is_the_default_with_a_note
    test_after_a_filter_move = _src.TestABaseOnADateAxis.test_after_a_filter_move
    test_an_explicit_base_is_a_date = _src.TestABaseOnADateAxis.test_an_explicit_base_is_a_date


class TestADateColourKeyIsInStataUnits(helpers_of(_src.TestADateColourKeyIsInStataUnits)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_period_key_is_in_its_own_units = _src.TestADateColourKeyIsInStataUnits.test_a_period_key_is_in_its_own_units
    test_a_tc_key_is_in_statas_milliseconds = _src.TestADateColourKeyIsInStataUnits.test_a_tc_key_is_in_statas_milliseconds
    test_colorcuts_are_read_in_stata_units = _src.TestADateColourKeyIsInStataUnits.test_colorcuts_are_read_in_stata_units
    test_colordiscrete_levels_are_stata_numbers = _src.TestADateColourKeyIsInStataUnits.test_colordiscrete_levels_are_stata_numbers
    test_colorlevels_bins_and_labels_in_stata_units = _src.TestADateColourKeyIsInStataUnits.test_colorlevels_bins_and_labels_in_stata_units
    test_colorvarminmax_ticks_the_first_and_last_date = _src.TestADateColourKeyIsInStataUnits.test_colorvarminmax_ticks_the_first_and_last_date
    test_the_bar_ticks_a_date_at_twoways_numbers = _src.TestADateColourKeyIsInStataUnits.test_the_bar_ticks_a_date_at_twoways_numbers
    test_the_key_is_ticked_over_the_kept_days = _src.TestADateColourKeyIsInStataUnits.test_the_key_is_ticked_over_the_kept_days


class TestANonKeyFigureIsUnchanged(helpers_of(_src.TestANonKeyFigureIsUnchanged)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_plain_scatter_builds_the_same_models = _src.TestANonKeyFigureIsUnchanged.test_a_plain_scatter_builds_the_same_models


class TestANumberKeyIsInTwowaysCommaFormat(helpers_of(_src.TestANumberKeyIsInTwowaysCommaFormat)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_discrete_number_key_uses_commas = _src.TestANumberKeyIsInTwowaysCommaFormat.test_a_discrete_number_key_uses_commas
    test_a_g_formatted_variable_keys_with_commas = _src.TestANumberKeyIsInTwowaysCommaFormat.test_a_g_formatted_variable_keys_with_commas
    test_the_bar_ticks_a_number_at_twoways_numbers = _src.TestANumberKeyIsInTwowaysCommaFormat.test_the_bar_ticks_a_number_at_twoways_numbers


class TestASecondAxisLeavesThePrimaryDate(helpers_of(_src.TestASecondAxisLeavesThePrimaryDate)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_numeric_second_axis_keeps_the_date_axis = _src.TestASecondAxisLeavesThePrimaryDate.test_a_numeric_second_axis_keeps_the_date_axis


class TestASecondDateAxis(helpers_of(_src.TestASecondDateAxis)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_second_axis_is_a_date_axis = _src.TestASecondDateAxis.test_a_date_second_axis_is_a_date_axis
    test_a_fit_on_a_date_y2_is_in_ms = _src.TestASecondDateAxis.test_a_fit_on_a_date_y2_is_in_ms
    test_count_ticks_on_a_date_y2 = _src.TestASecondDateAxis.test_count_ticks_on_a_date_y2
    test_line_range_and_labels_on_a_date_y2_are_dates = _src.TestASecondDateAxis.test_line_range_and_labels_on_a_date_y2_are_dates
    test_yscale2_log_on_a_date_axis_draws_dates = _src.TestASecondDateAxis.test_yscale2_log_on_a_date_axis_draws_dates


class TestFallbackTooltipsUseDisplayFormats(helpers_of(_src.TestFallbackTooltipsUseDisplayFormats)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_histograms_bins_are_dates = _src.TestFallbackTooltipsUseDisplayFormats.test_a_date_histograms_bins_are_dates
    test_a_fit_on_a_date_axis_writes_dates = _src.TestFallbackTooltipsUseDisplayFormats.test_a_fit_on_a_date_axis_writes_dates
    test_a_formatted_histograms_bins_have_commas = _src.TestFallbackTooltipsUseDisplayFormats.test_a_formatted_histograms_bins_have_commas
    test_a_kdensity_names_its_variable_and_density = _src.TestFallbackTooltipsUseDisplayFormats.test_a_kdensity_names_its_variable_and_density
    test_the_tooltips_survive_a_filter_move = _src.TestFallbackTooltipsUseDisplayFormats.test_the_tooltips_survive_a_filter_move


class TestHistogramTooltipNamesItsMeasure(helpers_of(_src.TestHistogramTooltipNamesItsMeasure)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_emptied_histogram_is_tagged_too = _src.TestHistogramTooltipNamesItsMeasure.test_an_emptied_histogram_is_tagged_too
    test_the_height_row_is_the_y_titles_word = _src.TestHistogramTooltipNamesItsMeasure.test_the_height_row_is_the_y_titles_word


class TestLiteralLayersOnADateAxis(helpers_of(_src.TestLiteralLayersOnADateAxis)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_literal_on_a_numeric_axis_is_unchanged = _src.TestLiteralLayersOnADateAxis.test_a_literal_on_a_numeric_axis_is_unchanged
    test_literals_are_placed_at_their_dates = _src.TestLiteralLayersOnADateAxis.test_literals_are_placed_at_their_dates
    test_the_literal_is_in_the_hull = _src.TestLiteralLayersOnADateAxis.test_the_literal_is_in_the_hull
    test_the_positions_hold_after_a_filter_move = _src.TestLiteralLayersOnADateAxis.test_the_positions_hold_after_a_filter_move


class TestNonDateFiguresAreUnchanged(helpers_of(_src.TestNonDateFiguresAreUnchanged)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_axis_layer_carries_no_transform = _src.TestNonDateFiguresAreUnchanged.test_a_date_axis_layer_carries_no_transform
    test_no_transform_and_the_same_axes = _src.TestNonDateFiguresAreUnchanged.test_no_transform_and_the_same_axes


class TestRangeAndPcLayersGetADateAxis(helpers_of(_src.TestRangeAndPcLayersGetADateAxis)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_pc_with_one_date_end_is_mixed = _src.TestRangeAndPcLayersGetADateAxis.test_a_pc_with_one_date_end_is_mixed
    test_after_a_filter_move = _src.TestRangeAndPcLayersGetADateAxis.test_after_a_filter_move
    test_range_and_pc_types_get_a_date_axis = _src.TestRangeAndPcLayersGetADateAxis.test_range_and_pc_types_get_a_date_axis
    test_the_axis_reads_the_first_bounds_format = _src.TestRangeAndPcLayersGetADateAxis.test_the_axis_reads_the_first_bounds_format


class TestTheKeyTextTruth(helpers_of(_src.TestTheKeyTextTruth)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_probe_keys_as_twoway = _src.TestTheKeyTextTruth.test_every_probe_keys_as_twoway


class TestZlabelOnAColourKey(helpers_of(_src.TestZlabelOnAColourKey)):
    # Parametrized over both formats: written in test_date_axis_residuals.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_hex_format_is_written = _src.TestZlabelOnAColourKey.test_a_hex_format_is_written
    test_a_numeric_format_writes_the_stored_value = _src.TestZlabelOnAColourKey.test_a_numeric_format_writes_the_stored_value
    test_count_ticks_are_twoways = _src.TestZlabelOnAColourKey.test_count_ticks_are_twoways
    test_explicit_ticks_and_labels_are_stata_values = _src.TestZlabelOnAColourKey.test_explicit_ticks_and_labels_are_stata_values
    test_format_reaches_a_discrete_key_silently = _src.TestZlabelOnAColourKey.test_format_reaches_a_discrete_key_silently
    test_format_reaches_the_binned_labels = _src.TestZlabelOnAColourKey.test_format_reaches_the_binned_labels
    test_format_td_writes_dates = _src.TestZlabelOnAColourKey.test_format_td_writes_dates
    test_minmax_ticks_the_first_and_last = _src.TestZlabelOnAColourKey.test_minmax_ticks_the_first_and_last
    test_zscale_range_is_read_in_stata_units = _src.TestZlabelOnAColourKey.test_zscale_range_is_read_in_stata_units
