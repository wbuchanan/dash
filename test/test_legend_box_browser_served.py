"""The served application's tests of test_legend_box_browser.py.

Split from test_legend_box_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_box_browser.py.
"""
import pytest  # noqa: F401

import test_legend_box_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestBmarginInChrome(helpers_of(_src.TestBmarginInChrome)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_sides = _src.TestBmarginInChrome.test_sides


class TestKeyRowInChrome(helpers_of(_src.TestKeyRowInChrome)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_line_or_area_beside_a_large_marker = _src.TestKeyRowInChrome.test_line_or_area_beside_a_large_marker
    test_linegap = _src.TestKeyRowInChrome.test_linegap
    test_row_is_its_text = _src.TestKeyRowInChrome.test_row_is_its_text
    test_symysize = _src.TestKeyRowInChrome.test_symysize


class TestKeyTextInChrome(helpers_of(_src.TestKeyTextInChrome)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_cell = _src.TestKeyTextInChrome.test_by_cell
    test_frames = _src.TestKeyTextInChrome.test_frames
    test_margin_and_alignment = _src.TestKeyTextInChrome.test_margin_and_alignment
    test_short_texts = _src.TestKeyTextInChrome.test_short_texts


class TestKeyTextPng(helpers_of(_src.TestKeyTextPng)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_frames_margins_and_moves = _src.TestKeyTextPng.test_frames_margins_and_moves


class TestLayoutInChrome(helpers_of(_src.TestLayoutInChrome)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_offset = _src.TestLayoutInChrome.test_offset
    test_style_zyx2 = _src.TestLayoutInChrome.test_style_zyx2
    test_width_height = _src.TestLayoutInChrome.test_width_height


class TestMarginsInChrome(helpers_of(_src.TestMarginsInChrome)):
    # Parametrized over both formats: written in test_legend_box_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_legend_four_sides = _src.TestMarginsInChrome.test_legend_four_sides
