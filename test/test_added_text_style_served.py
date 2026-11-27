"""The served application's tests of test_added_text_style.py.

Split from test_added_text_style.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_added_text_style.py.
"""
import pytest  # noqa: F401

import test_added_text_style as _src
from split_helpers import helpers_of


class TestAddedTextTstyle(helpers_of(_src.TestAddedTextTstyle)):
    # Parametrized over both formats: written in test_added_text_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestAddedTextTstyle.test_drawn
    test_size_wins = _src.TestAddedTextTstyle.test_size_wins
