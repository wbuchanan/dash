"""The served application's tests of test_style_words.py.

Split from test_style_words.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_style_words.py.
"""
import pytest  # noqa: F401

import test_style_words as _src
from split_helpers import helpers_of


class TestTheSites(helpers_of(_src.TestTheSites)):
    # Parametrized over both formats: written in test_style_words.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestTheSites.test_case
    test_plot_case = _src.TestTheSites.test_plot_case
