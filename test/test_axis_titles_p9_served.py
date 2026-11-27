"""The served application's tests of test_axis_titles_p9.py.

Split from test_axis_titles_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_titles_p9.py.
"""
import pytest  # noqa: F401

import test_axis_titles_p9 as _src
from split_helpers import helpers_of
from test_axis_titles_p9 import (  # noqa: F401
    _FIXED)


class TestFixedBoxInChrome(helpers_of(_src.TestFixedBoxInChrome)):
    @pytest.mark.parametrize("key,base,go,bgo,plots,side", [
        r for r in _FIXED if r[0] in ("ax13_box_wh", "ax13_y2box_wh")])
    def test_at_another_width_and_served(self, tmp_path, key, base, go,
                                         bgo, plots, side):
        self._check(tmp_path, key, base, go, bgo, plots, side, width=800)
        self._check(tmp_path, key, base, go, bgo, plots, side,
                    served=True)
