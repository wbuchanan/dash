"""The served application's tests of test_legend_remainder.py.

Split from test_legend_remainder.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_remainder.py.
"""
import pytest  # noqa: F401

import test_legend_remainder as _src
from split_helpers import helpers_of


class TestColgap(helpers_of(_src.TestColgap)):
    # Parametrized over both formats: written in test_legend_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colgap_zero = _src.TestColgap.test_colgap_zero
    test_default_row_takes_the_column_gap = _src.TestColgap.test_default_row_takes_the_column_gap
    test_one_column_keeps_the_row_gap = _src.TestColgap.test_one_column_keeps_the_row_gap


class TestSubtitle(helpers_of(_src.TestSubtitle)):
    # Parametrized over both formats: written in test_legend_remainder.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alone = _src.TestSubtitle.test_alone
    test_under_the_title = _src.TestSubtitle.test_under_the_title
