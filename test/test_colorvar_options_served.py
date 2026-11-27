"""The served application's tests of test_colorvar_options.py.

Split from test_colorvar_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_options.py.
"""
import pytest  # noqa: F401

import test_colorvar_options as _src
from test_colorvar_options import (  # noqa: F401  (fixtures of the reused tests)
    tmp)
from split_helpers import helpers_of


class TestClegend(helpers_of(_src.TestClegend)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_off = _src.TestClegend.test_off
    test_position_width = _src.TestClegend.test_position_width


class TestColorlist(helpers_of(_src.TestColorlist)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_in_order = _src.TestColorlist.test_in_order
    test_short_list = _src.TestColorlist.test_short_list


class TestDefault(helpers_of(_src.TestDefault)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colour_bar_takes_the_rule = _src.TestDefault.test_a_colour_bar_takes_the_rule
    test_bins_in_twoways_hue = _src.TestDefault.test_bins_in_twoways_hue
    test_discrete_levels_in_twoways_hue = _src.TestDefault.test_discrete_levels_in_twoways_hue
    test_opacity_and_intensity = _src.TestDefault.test_opacity_and_intensity
    test_rule_start_end = _src.TestDefault.test_rule_start_end


class TestFillonly(helpers_of(_src.TestFillonly)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_outline_kept = _src.TestFillonly.test_outline_kept


class TestKeys(helpers_of(_src.TestKeys)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_range = _src.TestKeys.test_range
    test_reverse = _src.TestKeys.test_reverse


class TestOtherlabel(helpers_of(_src.TestOtherlabel)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_label = _src.TestOtherlabel.test_label


class TestPcycle(helpers_of(_src.TestPcycle)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_recycles = _src.TestPcycle.test_recycles


class TestPlegend(helpers_of(_src.TestPlegend)):
    # Parametrized over both formats: written in test_colorvar_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_off = _src.TestPlegend.test_off
