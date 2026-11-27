"""The served application's tests of test_colorlist_quoted.py.

Split from test_colorlist_quoted.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorlist_quoted.py.
"""
import pytest  # noqa: F401

import test_colorlist_quoted as _src
from split_helpers import helpers_of


class TestColorlist(helpers_of(_src.TestColorlist)):
    # Parametrized over both formats: written in test_colorlist_quoted.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named_and_quoted = _src.TestColorlist.test_named_and_quoted
    test_the_corpus_example = _src.TestColorlist.test_the_corpus_example


class TestShortList(helpers_of(_src.TestShortList)):
    # Parametrized over both formats: written in test_colorlist_quoted.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_continuous_bins = _src.TestShortList.test_continuous_bins
    test_five_levels = _src.TestShortList.test_five_levels
    test_seven_levels = _src.TestShortList.test_seven_levels


# Parametrized over both formats: written in test_colorlist_quoted.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_ccolors = _src.test_ccolors
test_contour_draws_the_extended_list = _src.test_contour_draws_the_extended_list
