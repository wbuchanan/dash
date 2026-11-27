"""The served application's tests of test_legend_title_style.py.

Split from test_legend_title_style.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_title_style.py.
"""
import pytest  # noqa: F401

import test_legend_title_style as _src
from split_helpers import helpers_of


class TestByLegend(helpers_of(_src.TestByLegend)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_cell_carries_the_title_block = _src.TestByLegend.test_cell_carries_the_title_block


class TestKnownDifferences(helpers_of(_src.TestKnownDifferences)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_known_difference_is_open = _src.TestKnownDifferences.test_every_known_difference_is_open


class TestSubtitleStyle(helpers_of(_src.TestSubtitleStyle)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_scale_rides_the_title_size = _src.TestSubtitleStyle.test_scale_rides_the_title_size
    test_size_color = _src.TestSubtitleStyle.test_size_color
    test_two_styles = _src.TestSubtitleStyle.test_two_styles


class TestTitlePngHook(helpers_of(_src.TestTitlePngHook)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_hook = _src.TestTitlePngHook.test_the_hook
    test_wired_in_every_page = _src.TestTitlePngHook.test_wired_in_every_page


class TestTitleStyle(helpers_of(_src.TestTitleStyle)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_scheme_style = _src.TestTitleStyle.test_scheme_style
    test_subtitle_alone = _src.TestTitleStyle.test_subtitle_alone
    test_tstyle = _src.TestTitleStyle.test_tstyle
    test_tstyle_unknown_noted = _src.TestTitleStyle.test_tstyle_unknown_noted


class TestTitleSubopts(helpers_of(_src.TestTitleSubopts)):
    # Parametrized over both formats: written in test_legend_title_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box = _src.TestTitleSubopts.test_box
    test_box_options = _src.TestTitleSubopts.test_box_options
    test_centred_by_default = _src.TestTitleSubopts.test_centred_by_default
    test_justification = _src.TestTitleSubopts.test_justification
    test_key_row_clocks_drawn_above = _src.TestTitleSubopts.test_key_row_clocks_drawn_above
    test_named = _src.TestTitleSubopts.test_named
    test_no_user_text_in_the_css = _src.TestTitleSubopts.test_no_user_text_in_the_css
    test_position = _src.TestTitleSubopts.test_position
    test_silent = _src.TestTitleSubopts.test_silent
    test_title_space = _src.TestTitleSubopts.test_title_space
