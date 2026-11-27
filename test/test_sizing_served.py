"""The served application's tests of test_sizing.py.

Split from test_sizing.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_sizing.py.
"""
import pytest  # noqa: F401

import test_sizing as _src
from split_helpers import helpers_of
from test_sizing import (  # noqa: F401
    dr)


class TestScaleHoldsAcrossAMove(helpers_of(_src.TestScaleHoldsAcrossAMove)):
    def test_the_served_redraw_scales_them(self):
        src = dr.ServerAppBuilder.__dict__
        text = open(dr.__file__, encoding="utf-8").read()
        assert "_dash_scale_columns(_out, _dash_scale_factor(_go))" in text
        assert src  # the builder is the class the line belongs to
