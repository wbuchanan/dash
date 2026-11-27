"""The served application's tests of test_axisn_minor.py.

Split from test_axisn_minor.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axisn_minor.py.
"""
import pytest  # noqa: F401

import test_axisn_minor as _src
from split_helpers import helpers_of
from test_axisn_minor import (  # noqa: F401
    _TWO)


class TestTheFarSideAfterAMove(helpers_of(_src.TestTheFarSideAfterAMove)):
    def test_served_y2(self):
        self._check("served", _TWO, {"ymlabel2": "##2"}, "y", 2)

    # Parametrized over both formats: written in test_axisn_minor.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_three = _src.TestTheFarSideAfterAMove.test_axis_three


class TestAxesThreeToNine(helpers_of(_src.TestAxesThreeToNine)):
    # Parametrized over both formats: written in test_axisn_minor.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labels_sit_on_their_axis = _src.TestAxesThreeToNine.test_labels_sit_on_their_axis
    test_mlabel_between = _src.TestAxesThreeToNine.test_mlabel_between
    test_mlabel_list = _src.TestAxesThreeToNine.test_mlabel_list
    test_mtick_between = _src.TestAxesThreeToNine.test_mtick_between
    test_x3 = _src.TestAxesThreeToNine.test_x3
