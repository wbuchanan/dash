"""The served application's tests of test_embedded_cells.py.

Split from test_embedded_cells.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_embedded_cells.py.
"""
import pytest  # noqa: F401

import test_embedded_cells as _src
from split_helpers import helpers_of
from test_embedded_cells import (  # noqa: F401
    _plot, tp)


class TestBothModes(helpers_of(_src.TestBothModes)):
    def test_both_modes_build_the_histogram_and_the_scatter(
            self, monkeypatch):
        # Flipped: test_the_saved_page_builds_the_histogram_the_served_app_
        # still_refuses -> test_both_modes_build_the_histogram_and_the_
        # scatter -- the refusals were wrong because the maintainer removed
        # the size caps (P4-3).
        import pandas as pd
        df = pd.DataFrame({
            "mpg": [float(i % 7 + 10) for i in range(self._N)],
            "weight": [float(2000 + 10 * i) for i in range(self._N)],
        })
        monkeypatch.setattr(tp, "_DF", df)
        bo = {"limits": self._LIM}

        hist_spec = tp._spec(
            plots=[_plot("histogram", var="mpg")], build_options=bo)
        r, _w = tp._standalone(hist_spec)
        assert "g1" in r.figures

        scatter_spec = tp._spec(
            plots=[_plot("scatter", yvar="mpg", xvar="weight")],
            build_options=bo)
        r2, _w2 = tp._standalone(scatter_spec)
        assert "g1" in r2.figures

        assert tp._served(hist_spec) is not None
