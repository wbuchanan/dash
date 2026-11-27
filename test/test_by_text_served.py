"""The served application's tests of test_by_text.py.

Split from test_by_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_text.py.
"""
import pytest  # noqa: F401

import test_by_text as _src
from split_helpers import helpers_of
from test_by_text import (  # noqa: F401
    _spec, _write, dr, warnings)

pytestmark = pytest.mark.batch


class TestAStringMissingPanel(helpers_of(_src.TestAStringMissingPanel)):
    def test_the_build_time_count_leaves_it_out(self):
        """The served build counts by(s) as 2 groups (D, F): the "" group
        is not a panel, so a limit of 2 says nothing."""
        spec = _spec({"by": "s"})
        _tag, sp, dp = _write(spec)
        dr._dash_reset_notes()
        b = dr.ServerAppBuilder(sp, dp)
        b.limits = dict(b.limits, by_groups=2)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            b._plan_by_groups()
        assert not [w for w in caught if "groups" in str(w.message)], \
            [str(w.message) for w in caught]
