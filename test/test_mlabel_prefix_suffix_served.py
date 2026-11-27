"""The served application's tests of test_mlabel_prefix_suffix.py.

Split from test_mlabel_prefix_suffix.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mlabel_prefix_suffix.py.
"""
import pytest  # noqa: F401

import test_mlabel_prefix_suffix as _src
from split_helpers import helpers_of


class TestAlignment(helpers_of(_src.TestAlignment)):
    # Parametrized over both formats: written in test_mlabel_prefix_suffix.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_center_is_silent = _src.TestAlignment.test_center_is_silent
    test_inside_is_noted_once = _src.TestAlignment.test_inside_is_noted_once


class TestPrefixSuffix(helpers_of(_src.TestPrefixSuffix)):
    # Parametrized over both formats: written in test_mlabel_prefix_suffix.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_text = _src.TestPrefixSuffix.test_text
    test_the_tooltip_is_unchanged_by_prefix = _src.TestPrefixSuffix.test_the_tooltip_is_unchanged_by_prefix
