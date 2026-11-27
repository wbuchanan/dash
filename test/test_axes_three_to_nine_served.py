"""The served application's tests of test_axes_three_to_nine.py.

Split from test_axes_three_to_nine.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axes_three_to_nine.py.
"""
import pytest  # noqa: F401

from test_axes_three_to_nine import (  # noqa: F401
    _three, dr, os, tempfile, tp, warnings)


class TestCopyLists:
    def test_names(self):
        spec = tp._spec(_three())
        _tag, sp, dp = tp._write(spec)
        with tempfile.TemporaryDirectory() as d:
            ap = os.path.join(d, "app.py")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(ap)
            with open(ap, encoding="utf-8") as fh:
                src = fh.read()
        for name in ("_dash_axis_nos", "_dash_axis_no", "_dash_axis_groups",
                     "_dash_axisn_value", "_dash_axis_side_default",
                     "_dash_range_canonical"):
            assert "def %s(" % name in src, name
