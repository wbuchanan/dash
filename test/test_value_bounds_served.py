"""The served application's tests of test_value_bounds.py.

Split from test_value_bounds.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_value_bounds.py.
"""
import pytest  # noqa: F401

import test_value_bounds as _src
from split_helpers import helpers_of
from test_value_bounds import (  # noqa: F401
    dr, os, plot_for, tempfile, tp, warnings)


class TestRangeBounds(helpers_of(_src.TestRangeBounds)):
    def test_served_copy(self):
        spec = tp._spec([plot_for("lfit", {"range": ". 4000"})])
        _tag, sp, dp = tp._write(spec)
        with tempfile.TemporaryDirectory() as d:
            ap = os.path.join(d, "app.py")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dr.ServerAppBuilder(sp, dp).build(ap)
            with open(ap, encoding="utf-8") as fh:
                assert "def _dash_range_bounds(" in fh.read()


class TestKdensityZero(helpers_of(_src.TestKdensityZero)):
    # Parametrized over both formats: written in test_value_bounds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_zero_is_the_rule = _src.TestKdensityZero.test_zero_is_the_rule


class TestLevel(helpers_of(_src.TestLevel)):
    # Parametrized over both formats: written in test_value_bounds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_any_level_draws_as_twoway = _src.TestLevel.test_any_level_draws_as_twoway


class TestLowessReset(helpers_of(_src.TestLowessReset)):
    # Parametrized over both formats: written in test_value_bounds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_silent = _src.TestLowessReset.test_silent


class TestRangeVar(helpers_of(_src.TestRangeVar)):
    # Parametrized over both formats: written in test_value_bounds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_modes = _src.TestRangeVar.test_both_modes


class TestRangeVarEmpty(helpers_of(_src.TestRangeVarEmpty)):
    # Parametrized over both formats: written in test_value_bounds.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_empty_curve = _src.TestRangeVarEmpty.test_empty_curve
