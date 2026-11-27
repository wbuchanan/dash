"""The served application's tests of test_locale.py.

Split from test_locale.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_locale.py.
"""
import pytest  # noqa: F401

import test_locale as _src
from split_helpers import helpers_of


class TestDpComma(helpers_of(_src.TestDpComma)):
    # Parametrized over both formats: written in test_locale.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_ticks_both_modes = _src.TestDpComma.test_axis_ticks_both_modes
    test_default_formats_take_the_mark = _src.TestDpComma.test_default_formats_take_the_mark


class TestGraphSetFonts(helpers_of(_src.TestGraphSetFonts)):
    # Parametrized over both formats: written in test_locale.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_face_reaches_the_families = _src.TestGraphSetFonts.test_face_reaches_the_families


class TestGraphSetFontsDrawn(helpers_of(_src.TestGraphSetFontsDrawn)):
    # Parametrized over both formats: written in test_locale.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_mlabel_font = _src.TestGraphSetFontsDrawn.test_mlabel_font
    test_mlabel_font_is_a_value = _src.TestGraphSetFontsDrawn.test_mlabel_font_is_a_value
    test_title_run = _src.TestGraphSetFontsDrawn.test_title_run


class TestLeapSeconds(helpers_of(_src.TestLeapSeconds)):
    # Parametrized over both formats: written in test_locale.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_tooltip_is_statas = _src.TestLeapSeconds.test_tooltip_is_statas
