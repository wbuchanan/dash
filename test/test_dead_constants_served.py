"""The served application's tests of test_dead_constants.py.

Split from test_dead_constants.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dead_constants.py.
"""
import pytest  # noqa: F401

import test_dead_constants as _src
from split_helpers import helpers_of
from test_dead_constants import (  # noqa: F401
    dr)


class TestDeadConstants(helpers_of(_src.TestDeadConstants)):
    def test_app_header_has_no_size_map(self):
        import inspect
        src = inspect.getsource(dr.ServerAppBuilder)
        assert "_SIZE_MAP" not in src
        assert "_SIZE_MAP" not in open(dr.__file__, encoding="utf-8").read()
