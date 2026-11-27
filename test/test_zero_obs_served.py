"""The served application's tests of test_zero_obs.py.

Split from test_zero_obs.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_zero_obs.py.
"""
import pytest  # noqa: F401

import test_zero_obs as _src
from split_helpers import helpers_of


class TestAnEmptyContour(helpers_of(_src.TestAnEmptyContour)):
    # Parametrized over both formats: written in test_zero_obs.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_contourline_no_rows_draws = _src.TestAnEmptyContour.test_contourline_no_rows_draws
    test_no_rows_draws = _src.TestAnEmptyContour.test_no_rows_draws
    test_the_key_is_titled_and_empty = _src.TestAnEmptyContour.test_the_key_is_titled_and_empty
