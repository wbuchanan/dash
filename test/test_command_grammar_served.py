"""The served application's tests of test_command_grammar.py.

Split from test_command_grammar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_command_grammar.py.
"""
import pytest  # noqa: F401

import test_command_grammar as _src
from split_helpers import helpers_of


class TestEmpty(helpers_of(_src.TestEmpty)):
    # Parametrized over both formats: written in test_command_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_axis_visible = _src.TestEmpty.test_no_axis_visible
