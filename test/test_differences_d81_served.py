"""The served application's tests of test_differences_d81.py.

Split from test_differences_d81.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_differences_d81.py.
"""
import pytest  # noqa: F401

import test_differences_d81 as _src


# Parametrized over both formats: written in test_differences_d81.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_by_legend_pos0_is_drawn_as_without = _src.test_by_legend_pos0_is_drawn_as_without
