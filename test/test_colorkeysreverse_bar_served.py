"""The served application's tests of test_colorkeysreverse_bar.py.

Split from test_colorkeysreverse_bar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorkeysreverse_bar.py.
"""
import pytest  # noqa: F401

import test_colorkeysreverse_bar as _src
from split_helpers import helpers_of
from colorvar_options_helpers import tmp  # noqa: F401  (the fixture)


class TestDashDrawsItSilently(helpers_of(_src.TestDashDrawsItSilently)):
    # Parametrized over both formats: written in test_colorkeysreverse_bar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_bar_is_unchanged_and_nothing_is_named = _src.TestDashDrawsItSilently.test_the_bar_is_unchanged_and_nothing_is_named
