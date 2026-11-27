"""The served application's tests of test_filter_exclusion_sets.py.

Split from test_filter_exclusion_sets.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_exclusion_sets.py.
"""
import pytest  # noqa: F401

import test_filter_exclusion_sets as _src
from split_helpers import helpers_of
from test_filter_exclusion_sets import (  # noqa: F401
    dr)


class TestTheHelpers(helpers_of(_src.TestTheHelpers)):
    def test_filter_applies_and_widgets_for(self):
        owner = {"g1__by__0": "g1"}
        assert dr._dash_filter_applies("g2", ["g1"], owner)
        assert not dr._dash_filter_applies("g1", ["g1"], owner)
        assert not dr._dash_filter_applies("g1__by__0", ["g1"], owner)
        assert dr._dash_filter_applies(None, ["g1"], owner, ["g1", "g2"])
        assert not dr._dash_filter_applies(None, ["g1", "g2"], owner,
                                           ["g1", "g2"])

        class W:
            def __init__(self, excl):
                self._dash_exclude = excl
        a, b = W(["g1"]), W([])
        assert dr._dash_widgets_for("g1", [a, b], owner) == [b]
        assert dr._dash_widgets_for("g2", [a, b], owner) == [a, b]
