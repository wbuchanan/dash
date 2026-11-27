"""The served application's tests of test_ax15_residual.py.

Split from test_ax15_residual.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_ax15_residual.py.
"""
import pytest  # noqa: F401

import test_ax15_residual as _src
from split_helpers import helpers_of


class TestKeyFormats(helpers_of(_src.TestKeyFormats)):
    # Parametrized over both formats: written in test_ax15_residual.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_variables_format_is_not_the_keys = _src.TestKeyFormats.test_the_variables_format_is_not_the_keys
    test_zlabel_dump_format = _src.TestKeyFormats.test_zlabel_dump_format


class TestPastDates(helpers_of(_src.TestPastDates)):
    # Parametrized over both formats: written in test_ax15_residual.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_period_unit = _src.TestPastDates.test_a_period_unit
    test_stata_ticks = _src.TestPastDates.test_stata_ticks


# Parametrized over both formats: written in test_ax15_residual.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_axis_dump_formats = _src.test_axis_dump_formats
