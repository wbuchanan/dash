"""The served application's tests of test_by_row_frames_browser.py.

Split from test_by_row_frames_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_row_frames_browser.py.
"""
import pytest  # noqa: F401

import test_by_row_frames_browser as _src

pytestmark = pytest.mark.release


# Parametrized over both formats: written in test_by_row_frames_browser.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_rows_plot_regions_are_equal = _src.test_a_rows_plot_regions_are_equal
