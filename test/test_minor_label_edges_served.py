"""The served application's tests of test_minor_label_edges.py.

Split from test_minor_label_edges.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_minor_label_edges.py.
"""
import pytest  # noqa: F401

import test_minor_label_edges as _src
from split_helpers import helpers_of


class TestATypedList(helpers_of(_src.TestATypedList)):
    # Parametrized over both formats: written in test_minor_label_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_rule_as_typed_is_a_rule = _src.TestATypedList.test_a_rule_as_typed_is_a_rule
    test_an_even_typed_list_draws_the_tick_at_0 = _src.TestATypedList.test_an_even_typed_list_draws_the_tick_at_0
