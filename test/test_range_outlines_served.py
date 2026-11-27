"""The served application's tests of test_range_outlines.py.

Split from test_range_outlines.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_range_outlines.py.
"""
import pytest  # noqa: F401

import test_range_outlines as _src
from split_helpers import helpers_of


class TestRareaOutline(helpers_of(_src.TestRareaOutline)):
    # Parametrized over both formats: written in test_range_outlines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alcolor_wins = _src.TestRareaOutline.test_alcolor_wins
    test_lcolor_and_color_reach_it = _src.TestRareaOutline.test_lcolor_and_color_reach_it
    test_two_outlines = _src.TestRareaOutline.test_two_outlines


class TestRbarOutline(helpers_of(_src.TestRbarOutline)):
    # Parametrized over both formats: written in test_range_outlines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_blcolor_wins = _src.TestRbarOutline.test_blcolor_wins
    test_default_outline = _src.TestRbarOutline.test_default_outline
