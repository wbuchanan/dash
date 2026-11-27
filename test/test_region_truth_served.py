"""The served application's tests of test_region_truth.py.

Split from test_region_truth.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_region_truth.py.
"""
import pytest  # noqa: F401

import test_region_truth as _src
from split_helpers import helpers_of


class TestAgainstTwoway(helpers_of(_src.TestAgainstTwoway)):
    # Parametrized over both formats: written in test_region_truth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAgainstTwoway.test_probe
