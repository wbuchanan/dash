"""The served application's tests of test_mlabtextstyle.py.

Split from test_mlabtextstyle.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mlabtextstyle.py.
"""
import pytest  # noqa: F401

import test_mlabtextstyle as _src
from split_helpers import helpers_of


class TestTheLabels(helpers_of(_src.TestTheLabels)):
    # Parametrized over both formats: written in test_mlabtextstyle.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_name_is_noted_and_drawn_body = _src.TestTheLabels.test_an_unknown_name_is_noted_and_drawn_body
    test_style = _src.TestTheLabels.test_style
