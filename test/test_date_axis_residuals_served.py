"""The served application's tests of test_date_axis_residuals.py.

Split from test_date_axis_residuals.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_axis_residuals.py.
"""
import pytest  # noqa: F401

import test_date_axis_residuals as _src
from split_helpers import helpers_of
from test_date_axis_residuals import (  # noqa: F401
    ColumnDataSource, _DA, _DA_FMT, _L, _ms, _si, _spec, _write, dr,
    figure, np, os, warnings)

pytestmark = pytest.mark.batch


class TestOffDateLiterals(helpers_of(_src.TestOffDateLiterals)):
    def test_the_served_build_names_the_literal_past_the_browser(
            self, tmp_path):
        spec = _spec([_L("line", "close", "date"), _si((1300, 1e9))],
                     formats=_DA_FMT)
        sp, dp = _write(tmp_path, spec, _DA)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(sp, dp).build(
                os.path.join(str(tmp_path), "app.py"), trial=True)
        got = [str(c.message) for c in caught
               if "past the dates a browser" in str(c.message)]
        assert len(got) == 1, got


class TestADateBesideANumber(helpers_of(_src.TestADateBesideANumber)):
    def test_the_refinish_budget_holds(self):
        import time
        from bokeh.models import ColumnDataSource
        rnd = np.random.default_rng(1)
        n = 500_000
        fig = figure()
        dr._dash_mark_date_axes(fig, None, None)
        days = rnd.integers(14977, 15340, size=n).astype(float)
        fig.scatter(x={"field": "date", "transform":
                       dr._dash_date_transform("td")}, y="y",
                    source=ColumnDataSource({"date": _ms(days),
                                             "y": rnd.normal(size=n)}))
        fig.scatter("obs", "y", source=ColumnDataSource(
            {"obs": rnd.uniform(1, 12, n), "y": rnd.normal(size=n)}))
        fig._dash_margin = {"x": 0.0132, "y": 0.022}
        for ax in (fig.xaxis[0], fig.yaxis[0]):
            ax.ticker = dr._dash_default_ticker(5)
        dr._dash_finish_count_ticks(fig)
        best = 1e9
        for _ in range(3):
            t0 = time.perf_counter()
            dr._dash_refinish_axes({"g": fig}, {})
            best = min(best, time.perf_counter() - t0)
        assert dr._dash_range_hull(fig.x_range)[1] < 20000
        assert best <= 0.2, best
