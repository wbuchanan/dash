"""The served application's tests of test_scheme_symbol_traits.py.

Split from test_scheme_symbol_traits.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_symbol_traits.py.
"""
import pytest  # noqa: F401

import test_scheme_symbol_traits as _src
from split_helpers import helpers_of


class TestDrawnTraits(helpers_of(_src.TestDrawnTraits)):
    # Parametrized over both formats: written in test_scheme_symbol_traits.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_user_small_symbol = _src.TestDrawnTraits.test_a_user_small_symbol
    test_a_user_symbol_replaces_the_scheme_s = _src.TestDrawnTraits.test_a_user_symbol_replaces_the_scheme_s


class TestHollowStaysHollow(helpers_of(_src.TestHollowStaysHollow)):
    # Parametrized over both formats: written in test_scheme_symbol_traits.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_malpha = _src.TestHollowStaysHollow.test_malpha


class TestTwowaysSymbols(helpers_of(_src.TestTwowaysSymbols)):
    # Parametrized over both formats: written in test_scheme_symbol_traits.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_probe = _src.TestTwowaysSymbols.test_each_probe
