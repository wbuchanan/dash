"""The served application's tests of test_colorvar_line_levels.py.

Split from test_colorvar_line_levels.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_line_levels.py.
"""
import pytest  # noqa: F401

import test_colorvar_line_levels as _src
from split_helpers import helpers_of


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served(self):
        self._check("served")
