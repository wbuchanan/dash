"""The served application's tests of test_function_panels.py.

Split from test_function_panels.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_function_panels.py.
"""
import pytest  # noqa: F401

import test_function_panels as _src
from split_helpers import helpers_of


class TestFunctionPerPanel(helpers_of(_src.TestFunctionPerPanel)):
    # Parametrized over both formats: written in test_function_panels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_flat_form_when_one_range = _src.TestFunctionPerPanel.test_flat_form_when_one_range
    test_points_per_panel = _src.TestFunctionPerPanel.test_points_per_panel
