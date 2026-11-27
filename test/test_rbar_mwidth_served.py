"""The served application's tests of test_rbar_mwidth.py.

Split from test_rbar_mwidth.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_rbar_mwidth.py.
"""
import pytest  # noqa: F401

import test_rbar_mwidth as _src
from split_helpers import helpers_of
from test_rbar_mwidth import (  # noqa: F401
    _MW, bg, plot_for, tp, tsfl)


class TestTheWidthHoldsAcrossAMove(helpers_of(_src.TestTheWidthHoldsAcrossAMove)):
    def test_served(self):
        spec = tp._spec([plot_for("rbar", dict(_MW, msize="large"))],
                        {"filter": bg._DROPDOWN})
        r = tsfl._render(tp._spec([plot_for("rbar", dict(_MW,
                                                         msize="large"))]))
        [rect] = bg._glyphs(r.figures.values(), "Rect")
        want = bg._width_value(rect)
        figs, _ = tp._served_after_move(spec, ("Select", "Foreign"))
        widths = [g["coords"].get("width") for f in figs
                  for g in f["glyphs"] if g["type"] == "Rect"]
        # The profile rounds a value (_num).
        assert len(widths) == 1 and widths[0][0] == "value", widths
        assert widths[0][1] == pytest.approx(want, abs=1e-4), widths


class TestMwidth(helpers_of(_src.TestMwidth)):
    # Parametrized over both formats: written in test_rbar_mwidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_barwidth_with_mwidth = _src.TestMwidth.test_barwidth_with_mwidth
    test_msize_scales_the_width = _src.TestMwidth.test_msize_scales_the_width
    test_the_tag = _src.TestMwidth.test_the_tag
    test_the_vertical_extent_is_y1_y2 = _src.TestMwidth.test_the_vertical_extent_is_y1_y2
    test_the_width_does_not_follow_the_spacing = _src.TestMwidth.test_the_width_does_not_follow_the_spacing
    test_the_width_is_the_marker_size = _src.TestMwidth.test_the_width_is_the_marker_size


class TestOnADateAxis(helpers_of(_src.TestOnADateAxis)):
    # Parametrized over both formats: written in test_rbar_mwidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_bar_spans_y1_y2 = _src.TestOnADateAxis.test_the_bar_spans_y1_y2


class TestTheExtent(helpers_of(_src.TestTheExtent)):
    # Parametrized over both formats: written in test_rbar_mwidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_modes_range_over_y1_y2 = _src.TestTheExtent.test_both_modes_range_over_y1_y2


class TestWithoutMwidth(helpers_of(_src.TestWithoutMwidth)):
    # Parametrized over both formats: written in test_rbar_mwidth.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_msize_is_named = _src.TestWithoutMwidth.test_msize_is_named
