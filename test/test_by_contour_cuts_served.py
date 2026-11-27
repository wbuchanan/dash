"""The served application's tests of test_by_contour_cuts.py.

Split from test_by_contour_cuts.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_contour_cuts.py.
"""
import pytest  # noqa: F401

import test_by_contour_cuts as _src
from split_helpers import helpers_of
from test_by_contour_cuts import (  # noqa: F401
    dr)


class TestTheRule(helpers_of(_src.TestTheRule)):
    def test_first_zranges(self):
        """The served move's rule: per zshare, the lowest zpanel with a
        kept range; an agg with no zshare is not asked."""
        def agg(share, panel, r):
            def redraw(frame, zrange=None):
                return []
            redraw.zrange = lambda frame: r
            return {"zshare": share, "zpanel": panel, "redraw": redraw}
        asked = []
        aggs = {"a": agg("g|0", 1, [1.0, 2.0]), "b": agg("g|0", 0, None),
                "c": agg("g|0", 2, [5.0, 6.0]), "d": agg("h|1", 3, [7.0, 8.0]),
                "e": agg(None, 0, [0.0, 0.0])}
        got = dr._dash_by_first_zranges(
            aggs, lambda k: asked.append(k) or k)
        assert got == {"g|0": [1.0, 2.0], "h|1": [7.0, 8.0]}
        assert "e" not in asked
        assert dr._dash_by_first_zranges({}, lambda k: k) == {}
