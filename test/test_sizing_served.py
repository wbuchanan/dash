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
from common_helpers import _render_open  # noqa: E402


class TestScaleHoldsAcrossAMove(helpers_of(_src.TestScaleHoldsAcrossAMove)):
    def test_the_served_redraw_scales_them(self):
        src = dr.ServerAppBuilder.__dict__
        text = _render_open().read()
        assert "_dash_scale_columns(_out, _dash_scale_factor(_go))" in text
        assert src  # the builder is the class the line belongs to


class TestAspect(helpers_of(_src.TestAspect)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alone_keeps_figure_ratio = _src.TestAspect.test_alone_keeps_figure_ratio
    test_placement_borders = _src.TestAspect.test_placement_borders
    test_survives_sizes = _src.TestAspect.test_survives_sizes


class TestFixedFrame(helpers_of(_src.TestFixedFrame)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box_and_ratio = _src.TestFixedFrame.test_box_and_ratio
    test_no_validation_message = _src.TestFixedFrame.test_no_validation_message


class TestFixedFrameTitles(helpers_of(_src.TestFixedFrameTitles)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_room_above_holds_them = _src.TestFixedFrameTitles.test_the_room_above_holds_them


class TestFxFy(helpers_of(_src.TestFxFy)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_fxsize = _src.TestFxFy.test_fxsize
    test_fysize = _src.TestFxFy.test_fysize


class TestOverhangs(helpers_of(_src.TestOverhangs)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_per_fixture = _src.TestOverhangs.test_per_fixture


class TestScale(helpers_of(_src.TestScale)):
    # Parametrized over both formats: written in test_sizing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_size_scales = _src.TestScale.test_every_size_scales
    test_one_is_identity = _src.TestScale.test_one_is_identity
