"""The served application's tests of test_area_outline.py.

Split from test_area_outline.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_area_outline.py.
"""
import pytest  # noqa: F401

import test_area_outline as _src
from split_helpers import helpers_of


class TestNodropbaseOnAuto(helpers_of(_src.TestNodropbaseOnAuto)):
    # Parametrized over both formats: written in test_area_outline.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_fill_ends_at_the_tops = _src.TestNodropbaseOnAuto.test_the_fill_ends_at_the_tops
    test_the_outline_is_twoways = _src.TestNodropbaseOnAuto.test_the_outline_is_twoways


class TestTheBaseOnUnsortedRows(helpers_of(_src.TestTheBaseOnUnsortedRows)):
    # Parametrized over both formats: written in test_area_outline.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_by_panel_is_twoways = _src.TestTheBaseOnUnsortedRows.test_each_by_panel_is_twoways
    test_the_ring_is_twoways = _src.TestTheBaseOnUnsortedRows.test_the_ring_is_twoways


class TestTheKey(helpers_of(_src.TestTheKey)):
    # Parametrized over both formats: written in test_area_outline.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ci_fitplot_area = _src.TestTheKey.test_ci_fitplot_area
    test_click_hides_the_area = _src.TestTheKey.test_click_hides_the_area
    test_colorvar_swatch = _src.TestTheKey.test_colorvar_swatch
    test_key_is_outlined = _src.TestTheKey.test_key_is_outlined
    test_order_and_by = _src.TestTheKey.test_order_and_by


class TestTheOutline(helpers_of(_src.TestTheOutline)):
    # Parametrized over both formats: written in test_area_outline.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_outline = _src.TestTheOutline.test_default_outline
    test_gap_and_move = _src.TestTheOutline.test_gap_and_move
    test_horizontal = _src.TestTheOutline.test_horizontal
    test_no_hover_on_the_ring = _src.TestTheOutline.test_no_hover_on_the_ring
    test_no_tick_input = _src.TestTheOutline.test_no_tick_input
    test_nodropbase = _src.TestTheOutline.test_nodropbase
    test_recast_area = _src.TestTheOutline.test_recast_area
    test_recast_area_after_a_move = _src.TestTheOutline.test_recast_area_after_a_move
    test_restyle = _src.TestTheOutline.test_restyle
    test_ring_matches_twoway = _src.TestTheOutline.test_ring_matches_twoway
