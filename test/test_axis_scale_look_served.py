"""The served application's tests of test_axis_scale_look.py.

Split from test_axis_scale_look.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_scale_look.py.
"""
import pytest  # noqa: F401

import test_axis_scale_look as _src
from split_helpers import helpers_of


class TestExtend(helpers_of(_src.TestExtend)):
    # Parametrized over both formats: written in test_axis_scale_look.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_extend_words = _src.TestExtend.test_extend_words
    test_noextend = _src.TestExtend.test_noextend


class TestLstyle(helpers_of(_src.TestLstyle)):
    # Parametrized over both formats: written in test_axis_scale_look.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid = _src.TestLstyle.test_grid
    test_lcolor_wins = _src.TestLstyle.test_lcolor_wins


class TestOutergap(helpers_of(_src.TestOutergap)):
    # Parametrized over both formats: written in test_axis_scale_look.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestOutergap.test_each


class TestTitleGap(helpers_of(_src.TestTitleGap)):
    # Parametrized over both formats: written in test_axis_scale_look.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_second_axis = _src.TestTitleGap.test_a_second_axis
    test_default = _src.TestTitleGap.test_default


class TestZLook(helpers_of(_src.TestZLook)):
    # Parametrized over both formats: written in test_axis_scale_look.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestZLook.test_each
