"""The served application's tests of test_dot_base_recast.py.

Split from test_dot_base_recast.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dot_base_recast.py.
"""
import pytest  # noqa: F401

import test_dot_base_recast as _src
from split_helpers import helpers_of


class TestDotBase(helpers_of(_src.TestDotBase)):
    # Parametrized over both formats: written in test_dot_base_recast.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_modes = _src.TestDotBase.test_both_modes
