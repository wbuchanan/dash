"""The served application's tests of test_dual_axis.py.

Split from test_dual_axis.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_dual_axis.py.
"""
import pytest  # noqa: F401

import test_dual_axis as _src
from split_helpers import helpers_of
from test_dual_axis import (  # noqa: F401
    _LONE, _LONE_MODES, _axes, _lone_figure)


class TestTheLoneAxisRewrite(helpers_of(_src.TestTheLoneAxisRewrite)):
    def test_an_empty_second_title_is_moved_and_removes_the_title(self):
        """WP-28 B6: ytitle2("") on a lone yaxis(2) graph is moved (a raw
        "" is not blank) and removes the one axis's title, both modes."""
        for mode in _LONE_MODES:
            fig = _lone_figure(mode, _LONE, {"name": "fig1", "ytitle2": '""'})
            assert [a.axis_label or "" for a in _axes(fig.left)] == [""]
