"""The served application's tests of test_by_array.py.

Split from test_by_array.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_array.py.
"""
import pytest  # noqa: F401

import test_by_array as _src
from split_helpers import helpers_of


class TestAltleg(helpers_of(_src.TestAltleg)):
    # Parametrized over both formats: written in test_by_array.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_silent = _src.TestAltleg.test_silent


class TestArrayInset(helpers_of(_src.TestArrayInset)):
    # Parametrized over both formats: written in test_by_array.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_graph_margin = _src.TestArrayInset.test_graph_margin
    test_not_named = _src.TestArrayInset.test_not_named
    test_plot_margin = _src.TestArrayInset.test_plot_margin
    test_terms_add = _src.TestArrayInset.test_terms_add


class TestOutlineOnce(helpers_of(_src.TestOutlineOnce)):
    # Parametrized over both formats: written in test_by_array.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_once = _src.TestOutlineOnce.test_once


class TestShrinkFactor(helpers_of(_src.TestShrinkFactor)):
    # Parametrized over both formats: written in test_by_array.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_silently = _src.TestShrinkFactor.test_drawn_silently
