"""The served application's tests of test_mlabel_patterns.py.

Split from test_mlabel_patterns.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mlabel_patterns.py.
"""
import pytest  # noqa: F401

import test_mlabel_patterns as _src
from split_helpers import helpers_of


class TestPatterns(helpers_of(_src.TestPatterns)):
    # Parametrized over both formats: written in test_mlabel_patterns.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestPatterns.test_case


# Parametrized over both formats: written in test_mlabel_patterns.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_two_labelsets = _src.test_two_labelsets
