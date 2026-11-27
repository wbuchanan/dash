"""The served application's tests of test_arrowhead_schemes.py.

Split from test_arrowhead_schemes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_arrowhead_schemes.py.
"""
import pytest  # noqa: F401

import test_arrowhead_schemes as _src
from split_helpers import helpers_of


class TestTheNamedStyles(helpers_of(_src.TestTheNamedStyles)):
    # Parametrized over both formats: written in test_arrowhead_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_page_draws_no_ink_for_ci = _src.TestTheNamedStyles.test_the_page_draws_no_ink_for_ci


class TestTheStyleBarb(helpers_of(_src.TestTheStyleBarb)):
    # Parametrized over both formats: written in test_arrowhead_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_page_draws_economists_filled_head = _src.TestTheStyleBarb.test_the_page_draws_economists_filled_head


class TestTheStyleSize(helpers_of(_src.TestTheStyleSize)):
    # Parametrized over both formats: written in test_arrowhead_schemes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_page_draws_p1s_size = _src.TestTheStyleSize.test_the_page_draws_p1s_size


# Parametrized over both formats: written in test_arrowhead_schemes.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_the_page_draws_twoways_filled_head = _src.test_the_page_draws_twoways_filled_head
