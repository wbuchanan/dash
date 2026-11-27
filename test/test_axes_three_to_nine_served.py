"""The served application's tests of test_axes_three_to_nine.py.

Split from test_axes_three_to_nine.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axes_three_to_nine.py.
"""
import pytest  # noqa: F401

import test_axes_three_to_nine as _src
from test_axes_three_to_nine import (  # noqa: F401  (fixtures of the reused tests)
    truth)
from split_helpers import helpers_of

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


class TestEachRangeSpansItsLayer(helpers_of(_src.TestEachRangeSpansItsLayer)):
    # Parametrized over both formats: written in test_axes_three_to_nine.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_hull = _src.TestEachRangeSpansItsLayer.test_hull


class TestLone(helpers_of(_src.TestLone)):
    # Parametrized over both formats: written in test_axes_three_to_nine.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lone_three = _src.TestLone.test_lone_three


class TestRoutedOptions(helpers_of(_src.TestRoutedOptions)):
    # Parametrized over both formats: written in test_axes_three_to_nine.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_family = _src.TestRoutedOptions.test_each_family


class TestThreeAxes(helpers_of(_src.TestThreeAxes)):
    # Parametrized over both formats: written in test_axes_three_to_nine.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axes_one_and_three = _src.TestThreeAxes.test_axes_one_and_three
    test_both_axes_layer_stays_tied = _src.TestThreeAxes.test_both_axes_layer_stays_tied
    test_four_y_axes = _src.TestThreeAxes.test_four_y_axes
    test_ranges_axes_and_sides = _src.TestThreeAxes.test_ranges_axes_and_sides
    test_three_x_axes = _src.TestThreeAxes.test_three_x_axes
    test_ties = _src.TestThreeAxes.test_ties
