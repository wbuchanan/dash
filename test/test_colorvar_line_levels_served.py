"""The served application's tests of test_colorvar_line_levels.py.

Split from test_colorvar_line_levels.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_line_levels.py.
"""
import pytest  # noqa: F401

import test_colorvar_line_levels as _src
from split_helpers import helpers_of


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_served(self):
        self._check("served")


class TestOneLinePerLevel(helpers_of(_src.TestOneLinePerLevel)):
    # Parametrized over both formats: written in test_colorvar_line_levels.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_continuous_colorvar_too = _src.TestOneLinePerLevel.test_a_continuous_colorvar_too
    test_each_bound_is_one_line_a_level = _src.TestOneLinePerLevel.test_each_bound_is_one_line_a_level
    test_missing_levels_are_one_grey_line = _src.TestOneLinePerLevel.test_missing_levels_are_one_grey_line
    test_one_key = _src.TestOneLinePerLevel.test_one_key
    test_stairstep_steps_within_a_level = _src.TestOneLinePerLevel.test_stairstep_steps_within_a_level
    test_the_measured_paths = _src.TestOneLinePerLevel.test_the_measured_paths


# Parametrized over both formats: written in test_colorvar_line_levels.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_continuous_colorvar_is_split_at_twoways_levels = _src.test_a_continuous_colorvar_is_split_at_twoways_levels
test_the_key_has_twoways_levels = _src.test_the_key_has_twoways_levels
test_zscale_log_keeps_twoways_levels = _src.test_zscale_log_keeps_twoways_levels
test_zscale_log_key_is_stepped_on_a_log_bar = _src.test_zscale_log_key_is_stepped_on_a_log_bar
