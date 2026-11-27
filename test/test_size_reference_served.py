"""The served application's tests of test_size_reference.py.

Split from test_size_reference.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_size_reference.py.
"""
import pytest  # noqa: F401

import test_size_reference as _src
from split_helpers import helpers_of


class TestReference(helpers_of(_src.TestReference)):
    # Parametrized over both formats: written in test_size_reference.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_scale_leaves_the_reference = _src.TestReference.test_scale_leaves_the_reference
    test_sizes_follow_the_reference = _src.TestReference.test_sizes_follow_the_reference
