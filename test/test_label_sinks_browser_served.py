"""The served application's tests of test_label_sinks_browser.py.

Split from test_label_sinks_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_label_sinks_browser.py.
"""
import pytest  # noqa: F401

import test_label_sinks_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestTheTextSinksInChrome(helpers_of(_src.TestTheTextSinksInChrome)):
    # Parametrized over both formats: written in test_label_sinks_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_label_stays_text = _src.TestTheTextSinksInChrome.test_the_label_stays_text
