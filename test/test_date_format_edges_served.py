"""The served application's tests of test_date_format_edges.py.

Split from test_date_format_edges.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_date_format_edges.py.
"""
import pytest  # noqa: F401

import test_date_format_edges as _src
from split_helpers import helpers_of


class TestBusinessCalendars(helpers_of(_src.TestBusinessCalendars)):
    # Parametrized over both formats: written in test_date_format_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_tb_ticks = _src.TestBusinessCalendars.test_tb_ticks
