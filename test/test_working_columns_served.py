"""The served application's tests of test_working_columns.py.

Split from test_working_columns.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_working_columns.py.
"""
import pytest  # noqa: F401

import test_working_columns as _src
from split_helpers import helpers_of


class TestTheRenderer(helpers_of(_src.TestTheRenderer)):
    # Parametrized over both formats: written in test_working_columns.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_modes_draw_a_user_dash_column = _src.TestTheRenderer.test_both_modes_draw_a_user_dash_column


class TestTheRendererNames(helpers_of(_src.TestTheRendererNames)):
    # Parametrized over both formats: written in test_working_columns.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_user_column_named_like_a_renderer_column = _src.TestTheRendererNames.test_a_user_column_named_like_a_renderer_column
