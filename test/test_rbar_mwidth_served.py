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
