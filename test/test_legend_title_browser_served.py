"""The served application's tests of test_legend_title_browser.py.

Split from test_legend_title_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_title_browser.py.
"""
import pytest  # noqa: F401

import test_legend_title_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestTitleGap(helpers_of(_src.TestTitleGap)):
    # Parametrized over both formats: written in test_legend_title_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_frame_stops_short_of_the_keys = _src.TestTitleGap.test_frame_stops_short_of_the_keys


class TestTitleInChrome(helpers_of(_src.TestTitleInChrome)):
    # Parametrized over both formats: written in test_legend_title_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box = _src.TestTitleInChrome.test_box
    test_position_5 = _src.TestTitleInChrome.test_position_5
    test_title_over_subtitle = _src.TestTitleInChrome.test_title_over_subtitle


class TestTitlePng(helpers_of(_src.TestTitlePng)):
    # Parametrized over both formats: written in test_legend_title_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box = _src.TestTitlePng.test_box
    test_title_over_subtitle = _src.TestTitlePng.test_title_over_subtitle


class TestTitleSpace(helpers_of(_src.TestTitleSpace)):
    # Parametrized over both formats: written in test_legend_title_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box_keeps_the_heights = _src.TestTitleSpace.test_box_keeps_the_heights
    test_margin_moves_the_heights = _src.TestTitleSpace.test_margin_moves_the_heights


class TestTitleSvg(helpers_of(_src.TestTitleSvg)):
    # Parametrized over both formats: written in test_legend_title_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_title_over_subtitle_and_box = _src.TestTitleSvg.test_title_over_subtitle_and_box
