"""The served application's tests of test_axis_extents.py.

Split from test_axis_extents.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_extents.py.
"""
import pytest  # noqa: F401

import test_axis_extents as _src
from split_helpers import helpers_of
from test_axis_extents import (  # noqa: F401
    _MODES, _one, _sc, hull)


class TestPrimaryRenderersInBothModes(helpers_of(_src.TestPrimaryRenderersInBothModes)):
    def test_the_served_datarange_is_limited_like_the_saved_one(self,
                                                                 tmp_path):
        plots = [_sc(), {"type": "lfit", "yvar": "mpg", "xvar": "weight",
                         "options": {}}]
        got = {}
        for mode in _MODES:
            fig = _one(mode, tmp_path, {}, plots=plots)
            # WP-30 P1.3a: a renderer list was wrong because the axis is
            # now a Range1d over every drawn layer, the same in both modes.
            got[mode] = (type(fig.x_range).__name__,
                         tuple(round(v, 9) for v in hull(fig.x_range)))
        assert got["saved"] == got["served"], got
        assert got["saved"][0] == "Range1d"
