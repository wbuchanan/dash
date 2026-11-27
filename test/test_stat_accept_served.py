"""The served application's tests of test_stat_accept.py.

Split from test_stat_accept.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_stat_accept.py.
"""
import pytest  # noqa: F401

import test_stat_accept as _src
from split_helpers import helpers_of


class TestTheEmptyFit(helpers_of(_src.TestTheEmptyFit)):
    # Parametrized over both formats: written in test_stat_accept.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note_for_n_minus_one = _src.TestTheEmptyFit.test_no_note_for_n_minus_one
