"""The served application's tests of test_scale_frame.py.

Split from test_scale_frame.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scale_frame.py.
"""
import pytest  # noqa: F401

import test_scale_frame as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestDashAgainstTwoway(helpers_of(_src.TestDashAgainstTwoway)):
    @pytest.mark.parametrize("command", ("A", "B"))
    def test_the_insets_served(self, command):
        self._check("served", command)
