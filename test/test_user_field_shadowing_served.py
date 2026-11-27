"""The served application's tests of test_user_field_shadowing.py.

Split from test_user_field_shadowing.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_user_field_shadowing.py.
"""
import pytest  # noqa: F401

import test_user_field_shadowing as _src
from split_helpers import helpers_of


class TestUserFieldShadowing(helpers_of(_src.TestUserFieldShadowing)):
    # Parametrized over both formats: written in test_user_field_shadowing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_hover_x = _src.TestUserFieldShadowing.test_hover_x
    test_mlabel_x = _src.TestUserFieldShadowing.test_mlabel_x
