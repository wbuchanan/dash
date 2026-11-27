"""The served application's tests of test_legend_place_browser.py.

Split from test_legend_place_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_place_browser.py.
"""
import pytest  # noqa: F401

import test_legend_place_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestHoleInChrome(helpers_of(_src.TestHoleInChrome)):
    # Parametrized over both formats: written in test_legend_place_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_before_and_after = _src.TestHoleInChrome.test_before_and_after
    test_by_cell = _src.TestHoleInChrome.test_by_cell
    test_one_column = _src.TestHoleInChrome.test_one_column
    test_one_row = _src.TestHoleInChrome.test_one_row
