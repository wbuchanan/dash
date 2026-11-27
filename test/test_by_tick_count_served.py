"""The served application's tests of test_by_tick_count.py.

Split from test_by_tick_count.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_tick_count.py.
"""
import pytest  # noqa: F401

import test_by_tick_count as _src
from split_helpers import helpers_of


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served(self):
        """The served refit ticks x at #4 over the kept rows."""
        self._check("served")


class TestAgainstStata(helpers_of(_src.TestAgainstStata)):
    # Parametrized over both formats: written in test_by_tick_count.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rows = _src.TestAgainstStata.test_rows
