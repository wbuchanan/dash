"""The served application's tests of test_histogram_scheme_style.py.

Split from test_histogram_scheme_style.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_histogram_scheme_style.py.
"""
import pytest  # noqa: F401

import test_histogram_scheme_style as _src
from split_helpers import helpers_of


class TestTheSchemesHistogramStyle(helpers_of(_src.TestTheSchemesHistogramStyle)):
    # Parametrized over both formats: written in test_histogram_scheme_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_line_width_is_the_schemes = _src.TestTheSchemesHistogramStyle.test_the_line_width_is_the_schemes


class TestTwowaysHistogram(helpers_of(_src.TestTwowaysHistogram)):
    # Parametrized over both formats: written in test_histogram_scheme_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestTwowaysHistogram.test_each_probe
