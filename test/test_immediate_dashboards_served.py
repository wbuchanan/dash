"""The served application's tests of test_immediate_dashboards.py.

Split from test_immediate_dashboards.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_immediate_dashboards.py.
"""
import pytest  # noqa: F401

import test_immediate_dashboards as _src
from split_helpers import helpers_of


class TestADashboardOfImmediateGraphsAloneIsDrawn(helpers_of(_src.TestADashboardOfImmediateGraphsAloneIsDrawn)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_qualifier_is_ignored_as_twoway_ignores_it = _src.TestADashboardOfImmediateGraphsAloneIsDrawn.test_a_qualifier_is_ignored_as_twoway_ignores_it
    test_each_type_is_drawn = _src.TestADashboardOfImmediateGraphsAloneIsDrawn.test_each_type_is_drawn
    test_four_graphs_are_drawn_as_the_saved_page_draws_them = _src.TestADashboardOfImmediateGraphsAloneIsDrawn.test_four_graphs_are_drawn_as_the_saved_page_draws_them
    test_the_csv_download_is_offered_on_it = _src.TestADashboardOfImmediateGraphsAloneIsDrawn.test_the_csv_download_is_offered_on_it
    test_the_one_line_form_is_drawn = _src.TestADashboardOfImmediateGraphsAloneIsDrawn.test_the_one_line_form_is_drawn


class TestAFunctionIsDrawnWhereItIsDefined(helpers_of(_src.TestAFunctionIsDrawnWhereItIsDefined)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_infinite_value_is_missing_as_in_stata = _src.TestAFunctionIsDrawnWhereItIsDefined.test_an_infinite_value_is_missing_as_in_stata
    test_the_defined_part_is_drawn = _src.TestAFunctionIsDrawnWhereItIsDefined.test_the_defined_part_is_drawn


class TestALayerThatDrewNothingIsNamedByWhatItHas(helpers_of(_src.TestALayerThatDrewNothingIsNamedByWhatItHas)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_graph_with_no_name_is_named_by_its_place = _src.TestALayerThatDrewNothingIsNamedByWhatItHas.test_a_graph_with_no_name_is_named_by_its_place
    test_a_named_graph_is_named = _src.TestALayerThatDrewNothingIsNamedByWhatItHas.test_a_named_graph_is_named


class TestARejectedExpressionIsStillReported(helpers_of(_src.TestARejectedExpressionIsStillReported)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_with_data_or_none = _src.TestARejectedExpressionIsStillReported.test_with_data_or_none


class TestAnImmediateLayerMissingEverywhereSaysNothing(helpers_of(_src.TestAnImmediateLayerMissingEverywhereSaysNothing)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_function_missing_everywhere_is_not_reported = _src.TestAnImmediateLayerMissingEverywhereSaysNothing.test_a_function_missing_everywhere_is_not_reported
    test_it_is_not_reported = _src.TestAnImmediateLayerMissingEverywhereSaysNothing.test_it_is_not_reported


class TestPciIsDrawnAsPcspike(helpers_of(_src.TestPciIsDrawnAsPcspike)):
    # Parametrized over both formats: written in test_immediate_dashboards.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_in_pcspikes_colour_and_width = _src.TestPciIsDrawnAsPcspike.test_in_pcspikes_colour_and_width
    test_it_has_a_legend_key_as_twoway_gives_it = _src.TestPciIsDrawnAsPcspike.test_it_has_a_legend_key_as_twoway_gives_it
    test_its_colour_options_style_it = _src.TestPciIsDrawnAsPcspike.test_its_colour_options_style_it
    test_s2mono_draws_the_second_plot_as_twoway_does = _src.TestPciIsDrawnAsPcspike.test_s2mono_draws_the_second_plot_as_twoway_does
