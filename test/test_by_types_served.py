"""The served application's tests of test_by_types.py.

Split from test_by_types.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_types.py.
"""
import pytest  # noqa: F401

import test_by_types as _src
from split_helpers import helpers_of
from test_by_types import (  # noqa: F401
    _problems)

pytestmark = pytest.mark.batch


class TestPanelsMatchTwoway(helpers_of(_src.TestPanelsMatchTwoway)):
    @pytest.mark.batch
    def test_served(self, pid):
        """The served app's panels against twoway's sersets."""
        assert _problems("served", pid) == []
