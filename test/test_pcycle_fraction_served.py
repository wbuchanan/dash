"""The served application's tests of test_pcycle_fraction.py.

Split from test_pcycle_fraction.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_pcycle_fraction.py.
"""
import pytest  # noqa: F401

import test_pcycle_fraction as _src
from split_helpers import helpers_of
from colorvar_options_helpers import tmp  # noqa: F401  (the fixture)


class TestTheStyles(helpers_of(_src.TestTheStyles)):
    # Parametrized over both formats: written in test_pcycle_fraction.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestTheStyles.test_drawn
