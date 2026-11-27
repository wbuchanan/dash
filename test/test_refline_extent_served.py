"""The served application's tests of test_refline_extent.py.

Split from test_refline_extent.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_refline_extent.py.
"""
import pytest  # noqa: F401

import test_refline_extent as _src
from split_helpers import helpers_of


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_refline_extent.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_move = _src.TestAfterAFilterMove.test_move


class TestTheExtent(helpers_of(_src.TestTheExtent)):
    # Parametrized over both formats: written in test_refline_extent.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestTheExtent.test_probe
