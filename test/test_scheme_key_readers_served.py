"""The served application's tests of test_scheme_key_readers.py.

Split from test_scheme_key_readers.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_key_readers.py.
"""
import pytest  # noqa: F401

import test_scheme_key_readers as _src
from split_helpers import helpers_of


class TestTextVerticalAlignment(helpers_of(_src.TestTextVerticalAlignment)):
    # Parametrized over both formats: written in test_scheme_key_readers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_vertical_text_shifts_across = _src.TestTextVerticalAlignment.test_a_vertical_text_shifts_across
    test_alignment_shifts_the_text = _src.TestTextVerticalAlignment.test_alignment_shifts_the_text
    test_the_schemes_alignment_is_the_default = _src.TestTextVerticalAlignment.test_the_schemes_alignment_is_the_default


class TestTheColourKeysRing(helpers_of(_src.TestTheColourKeysRing)):
    # Parametrized over both formats: written in test_scheme_key_readers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_clegend_ring_0_draws_it_inside = _src.TestTheColourKeysRing.test_clegend_ring_0_draws_it_inside
    test_s2color_draws_it_outside = _src.TestTheColourKeysRing.test_s2color_draws_it_outside
    test_the_schemes_ring_is_the_default = _src.TestTheColourKeysRing.test_the_schemes_ring_is_the_default


class TestTheLegendSpans(helpers_of(_src.TestTheLegendSpans)):
    # Parametrized over both formats: written in test_scheme_key_readers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_is_unchanged_by_the_schemes_span = _src.TestTheLegendSpans.test_by_is_unchanged_by_the_schemes_span
    test_no_span_and_ring_0_place_nothing = _src.TestTheLegendSpans.test_no_span_and_ring_0_place_nothing
    test_span_beside_nospan_spans = _src.TestTheLegendSpans.test_span_beside_nospan_spans
    test_span_places_the_legend_on_the_graph = _src.TestTheLegendSpans.test_span_places_the_legend_on_the_graph
    test_the_hook_holds_the_graph_regions_margins = _src.TestTheLegendSpans.test_the_hook_holds_the_graph_regions_margins
    test_the_schemes_span_is_the_default = _src.TestTheLegendSpans.test_the_schemes_span_is_the_default


class TestTheSchemesMinorTickset(helpers_of(_src.TestTheSchemesMinorTickset)):
    # Parametrized over both formats: written in test_scheme_key_readers.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_schemes_count_is_the_mlabel_rule = _src.TestTheSchemesMinorTickset.test_the_schemes_count_is_the_mlabel_rule


# Parametrized over both formats: written in test_scheme_key_readers.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_by_legend_span_places_the_cells_legend_on_the_grid = _src.test_by_legend_span_places_the_cells_legend_on_the_grid
test_metas_legend_and_kpi_cards_have_no_outline = _src.test_metas_legend_and_kpi_cards_have_no_outline
test_the_ring_orders_the_key_beside_the_legend = _src.test_the_ring_orders_the_key_beside_the_legend
