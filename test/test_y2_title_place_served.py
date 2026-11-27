"""The served application's tests of test_y2_title_place.py.

Split from test_y2_title_place.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_y2_title_place.py.
"""
import pytest  # noqa: F401

import test_y2_title_place as _src
from split_helpers import helpers_of


class TestTheHook(helpers_of(_src.TestTheHook)):
    # Parametrized over both formats: written in test_y2_title_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_hook = _src.TestTheHook.test_the_hook
    test_wired_in_every_page = _src.TestTheHook.test_wired_in_every_page


class TestTheTitleInChrome(helpers_of(_src.TestTheTitleInChrome)):
    # Parametrized over both formats: written in test_y2_title_place.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_title_place = _src.TestTheTitleInChrome.test_the_title_place
