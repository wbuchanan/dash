"""The served application's tests of test_histogram_edge_rule.py.

Split from test_histogram_edge_rule.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_histogram_edge_rule.py.
"""
import pytest  # noqa: F401

import test_histogram_edge_rule as _src
from split_helpers import helpers_of
from test_histogram_edge_rule import (  # noqa: F401
    _NLSW88, _hist, _one_histogram_spec, _saved_histogram_bars,
    _served_histogram_bars, np, pd)


class TestNlsw88AndCensusRegressions(helpers_of(_src.TestNlsw88AndCensusRegressions)):
    def test_a_missing_value_row_is_dropped_before_counting(self, tmp_path):
        # F-13's guarantee: _layer_weights -> _masked drops a NaN row before
        # the count ever sees it.  This holds today (the mapper's masking is
        # untouched by this section); it is a guard, not a regression.
        tops, left, right, _ = _hist([1.0, float("nan"), 2.0, 3.0],
                                     {"bin": "3", "frequency": "frequency"})
        assert tops.sum() == 3
        assert len(tops) == 3

        # And in the served build over the same four rows.
        df = pd.DataFrame({"v": [1.0, float("nan"), 2.0, 3.0]})
        spec = _one_histogram_spec("v", {"bin": "3", "frequency": "frequency"})
        served_top = _served_histogram_bars(spec, df, tmp_path)
        assert served_top is not None
        assert float(np.sum(served_top)) == 3


class TestBothModes:
    def test_the_served_app_draws_the_same_2246_bars(self, tmp_path):
        df = _NLSW88[["ttl_exp"]].dropna()
        spec = _one_histogram_spec("ttl_exp", {"bin": "27",
                                               "frequency": "frequency"})
        saved_top = _saved_histogram_bars(spec, df, tmp_path)
        served_top = _served_histogram_bars(spec, df, tmp_path)
        assert saved_top is not None and served_top is not None
        assert float(saved_top.sum()) == 2246, (
            f"saved page drew {saved_top.sum()} of 2246 bars")
        assert float(served_top.sum()) == 2246, (
            f"served app drew {served_top.sum()} of 2246 bars")
        np.testing.assert_array_equal(saved_top, served_top)
