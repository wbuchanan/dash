"""The served application's tests of test_help_claims_8.py.

Split from test_help_claims_8.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_8.py.
"""
import pytest  # noqa: F401

import test_help_claims_8 as _src
from split_helpers import helpers_of
from test_help_claims_8 import (  # noqa: F401
    _one_graph, _pending_names, _served_fingerprint, _served_pair)


class TestAnUnsupportedOptionIsInertWhenServed(helpers_of(_src.TestAnUnsupportedOptionIsInertWhenServed)):
    @pytest.mark.parametrize("opt", sorted(set(_pending_names(
        "_dash_parse_plot_opts"))))
    def test_plot_level(self, tmp_path, opt):
        first, second = _served_pair(tmp_path, opt, "plot")
        assert first == second, "plot-level %s() changes the served app" % opt

    # Flipped (WP-33 D-33-11.b, batch 33.4 gate): parametrised over the
    # graph-level pending list, which is empty today, so it only skipped.
    def test_graph_level(self, tmp_path):
        for opt in sorted(set(_pending_names("_dash_parse_graph_opts"))):
            first, second = _served_pair(tmp_path, opt, "graph")
            assert first == second, (
                "graph-level %s() changes the served app" % opt)

    def test_the_fingerprint_sees_a_live_option(self, tmp_path):
        """Guards the guard: mcolor() must change it."""
        from unsupported_report_is_true_helpers import _DF as UDF
        fps = []
        for col in ("red", "blue"):
            spec = _one_graph([{"type": "scatter", "yvar": "mpg",
                                "xvar": "weight",
                                "options": {"mcolor": col}}])
            fps.append(_served_fingerprint(tmp_path, spec, UDF, "live" + col))
        assert fps[0] != fps[1]


class TestAFunctionTakesItsPlaceInTheCycle(helpers_of(_src.TestAFunctionTakesItsPlaceInTheCycle)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_function_is_drawn_in_its_positions_colour = _src.TestAFunctionTakesItsPlaceInTheCycle.test_the_function_is_drawn_in_its_positions_colour


class TestAGridTheOptionTurnsOnIsTheSchemes(helpers_of(_src.TestAGridTheOptionTurnsOnIsTheSchemes)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ylabel_grid_under_a_scheme_that_draws_none = _src.TestAGridTheOptionTurnsOnIsTheSchemes.test_ylabel_grid_under_a_scheme_that_draws_none


class TestARangeLineIsOneSeries(helpers_of(_src.TestARangeLineIsOneSeries)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_boundaries_take_the_layers_colour = _src.TestARangeLineIsOneSeries.test_both_boundaries_take_the_layers_colour
    test_rconnected_draws_one_symbol = _src.TestARangeLineIsOneSeries.test_rconnected_draws_one_symbol


class TestAWorkingDirectorySchemeWinsOverAShippedOne(helpers_of(_src.TestAWorkingDirectorySchemeWinsOverAShippedOne)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s2color_in_the_working_directory = _src.TestAWorkingDirectorySchemeWinsOverAShippedOne.test_s2color_in_the_working_directory


class TestAnExplicitOptionBeatsTheScheme(helpers_of(_src.TestAnExplicitOptionBeatsTheScheme)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bgcolor_and_plotregion = _src.TestAnExplicitOptionBeatsTheScheme.test_bgcolor_and_plotregion
    test_lwidth = _src.TestAnExplicitOptionBeatsTheScheme.test_lwidth
    test_title_size_and_colour = _src.TestAnExplicitOptionBeatsTheScheme.test_title_size_and_colour


class TestDashDrawsBokehsMinorTicks(helpers_of(_src.TestDashDrawsBokehsMinorTicks)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_default_axis_has_minor_ticks = _src.TestDashDrawsBokehsMinorTicks.test_the_default_axis_has_minor_ticks


class TestTheSchemeOpacityStopsWhereTheHelpSays(helpers_of(_src.TestTheSchemeOpacityStopsWhereTheHelpSays)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_malpha_wins_over_the_declared_opacity = _src.TestTheSchemeOpacityStopsWhereTheHelpSays.test_malpha_wins_over_the_declared_opacity
    test_the_colour_and_the_opacity = _src.TestTheSchemeOpacityStopsWhereTheHelpSays.test_the_colour_and_the_opacity


class TestTheShippedFiles(helpers_of(_src.TestTheShippedFiles)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_some_uncarried_directives_govern_what_dash_draws_its_own_way_in_dash = _src.TestTheShippedFiles.test_some_uncarried_directives_govern_what_dash_draws_its_own_way_in_dash


class TestTheTickMarkCodeCarriesNoUserText(helpers_of(_src.TestTheTickMarkCodeCarriesNoUserText)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_huge_request_is_bounded = _src.TestTheTickMarkCodeCarriesNoUserText.test_a_huge_request_is_bounded


class TestTheUnsupportedProseIsTrue(helpers_of(_src.TestTheUnsupportedProseIsTrue)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_figure_stretches_to_the_width_it_is_given = _src.TestTheUnsupportedProseIsTrue.test_a_figure_stretches_to_the_width_it_is_given
    test_a_markers_outline_is_drawn_solid = _src.TestTheUnsupportedProseIsTrue.test_a_markers_outline_is_drawn_solid
    test_a_missing_observation_is_dropped_so_the_line_joins_across_it = _src.TestTheUnsupportedProseIsTrue.test_a_missing_observation_is_dropped_so_the_line_joins_across_it
    test_a_spike_is_drawn_upright_even_with_horizontal = _src.TestTheUnsupportedProseIsTrue.test_a_spike_is_drawn_upright_even_with_horizontal
    test_bars_are_drawn_vertically_at_the_x_values = _src.TestTheUnsupportedProseIsTrue.test_bars_are_drawn_vertically_at_the_x_values
    test_xscale_alt_is_drawn_and_reverse_honoured = _src.TestTheUnsupportedProseIsTrue.test_xscale_alt_is_drawn_and_reverse_honoured
    test_xtick_widens_the_axis = _src.TestTheUnsupportedProseIsTrue.test_xtick_widens_the_axis


class TestXtickDrawsMarksWithoutLabels(helpers_of(_src.TestXtickDrawsMarksWithoutLabels)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_count_marks_about_that_many = _src.TestXtickDrawsMarksWithoutLabels.test_a_count_marks_about_that_many
    test_a_label_written_in_xtick_is_not_drawn = _src.TestXtickDrawsMarksWithoutLabels.test_a_label_written_in_xtick_is_not_drawn
    test_alone_it_keeps_the_default_labels = _src.TestXtickDrawsMarksWithoutLabels.test_alone_it_keeps_the_default_labels
    test_beside_a_count_the_labels_stay_the_counts = _src.TestXtickDrawsMarksWithoutLabels.test_beside_a_count_the_labels_stay_the_counts
    test_beside_xlabel_both_are_drawn = _src.TestXtickDrawsMarksWithoutLabels.test_beside_xlabel_both_are_drawn
    test_beside_xlabel_none_only_the_marks_are_drawn = _src.TestXtickDrawsMarksWithoutLabels.test_beside_xlabel_none_only_the_marks_are_drawn
    test_minmax_marks_the_extremes = _src.TestXtickDrawsMarksWithoutLabels.test_minmax_marks_the_extremes
    test_no_grid_line_is_drawn_at_a_mark = _src.TestXtickDrawsMarksWithoutLabels.test_no_grid_line_is_drawn_at_a_mark
    test_the_marks_are_drawn_at_the_major_length = _src.TestXtickDrawsMarksWithoutLabels.test_the_marks_are_drawn_at_the_major_length
    test_xtick_none_changes_nothing = _src.TestXtickDrawsMarksWithoutLabels.test_xtick_none_changes_nothing
    test_ytick_alone_keeps_the_default_labels = _src.TestXtickDrawsMarksWithoutLabels.test_ytick_alone_keeps_the_default_labels


class TestXtickSubOptionsAreNamed(helpers_of(_src.TestXtickSubOptionsAreNamed)):
    # Parametrized over both formats: written in test_help_claims_8.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid_on_xtick_draws_gridlines_and_is_not_named = _src.TestXtickSubOptionsAreNamed.test_grid_on_xtick_draws_gridlines_and_is_not_named
