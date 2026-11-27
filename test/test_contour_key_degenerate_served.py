"""The served application's tests of test_contour_key_degenerate.py.

Split from test_contour_key_degenerate.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_key_degenerate.py.
"""
import pytest  # noqa: F401

import test_contour_key_degenerate as _src
from split_helpers import helpers_of


class TestTheKey(helpers_of(_src.TestTheKey)):
    # Parametrized over both formats: written in test_contour_key_degenerate.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_constant_z_unchanged = _src.TestTheKey.test_constant_z_unchanged
    test_contourline_draws_no_key = _src.TestTheKey.test_contourline_draws_no_key
    test_points_on_one_line_draw_a_key = _src.TestTheKey.test_points_on_one_line_draw_a_key
    test_two_points_draw_a_key = _src.TestTheKey.test_two_points_draw_a_key
