"""The served application's tests of test_natscale.py.

Split from test_natscale.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_natscale.py.
"""
import pytest  # noqa: F401

import test_natscale as _src
from split_helpers import helpers_of


class TestBothModesDrawTwowaysTicks(helpers_of(_src.TestBothModesDrawTwowaysTicks)):
    # Parametrized over both formats: written in test_natscale.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_sub_option_leaves_the_rule_alone = _src.TestBothModesDrawTwowaysTicks.test_a_sub_option_leaves_the_rule_alone
    test_an_explicit_rule_is_untouched = _src.TestBothModesDrawTwowaysTicks.test_an_explicit_rule_is_untouched
    test_every_layer_on_the_axis_counts = _src.TestBothModesDrawTwowaysTicks.test_every_layer_on_the_axis_counts
    test_one_is_the_data_extremes = _src.TestBothModesDrawTwowaysTicks.test_one_is_the_data_extremes
    test_the_reported_case = _src.TestBothModesDrawTwowaysTicks.test_the_reported_case
    test_the_second_axis = _src.TestBothModesDrawTwowaysTicks.test_the_second_axis
    test_xlabel = _src.TestBothModesDrawTwowaysTicks.test_xlabel
    test_xtick_marks = _src.TestBothModesDrawTwowaysTicks.test_xtick_marks
