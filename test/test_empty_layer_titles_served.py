"""The served application's tests of test_empty_layer_titles.py.

Split from test_empty_layer_titles.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_empty_layer_titles.py.
"""
import pytest  # noqa: F401

import test_empty_layer_titles as _src
from split_helpers import helpers_of


class TestEmptiedLayers(helpers_of(_src.TestEmptiedLayers)):
    # Parametrized over both formats: written in test_empty_layer_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestEmptiedLayers.test_case


class TestNofitTitles(helpers_of(_src.TestNofitTitles)):
    # Parametrized over both formats: written in test_empty_layer_titles.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestNofitTitles.test_case
