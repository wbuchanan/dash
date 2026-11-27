"""The served application's tests of test_axis_rows_p9.py.

Split from test_axis_rows_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_rows_p9.py.
"""
import pytest  # noqa: F401

import test_axis_rows_p9 as _src
from split_helpers import helpers_of
from test_axis_rows_p9 import (  # noqa: F401
    dr, pd)


class TestTheHelpers(helpers_of(_src.TestTheHelpers)):
    def test_rows_source(self):
        """The served rows source: the layer's variables over every row
        of the frame, with its labels; none for whole rows."""
        df = pd.DataFrame({"x": [1.0, 2.0], "y": [1.0, float("nan")],
                           "z": [0.0, 0.0]}, index=[7, 9])
        s = dr._dash_rows_source(df, self._PLOT)
        assert sorted(s.data) == ["index", "x", "y"]
        assert list(s.data["index"]) == [7, 9]
        assert dr._dash_rows_source(df.dropna(), self._PLOT) is None
