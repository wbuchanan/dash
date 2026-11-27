"""The served application's tests of test_style_files_more.py.

Split from test_style_files_more.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_style_files_more.py.
"""
import pytest  # noqa: F401

import test_style_files_more as _src
from split_helpers import helpers_of


class TestColourAndTextboxFiles(helpers_of(_src.TestColourAndTextboxFiles)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_class = _src.TestColourAndTextboxFiles.test_class


class TestDirectiveFollowUps(helpers_of(_src.TestDirectiveFollowUps)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_box_side_clock = _src.TestDirectiveFollowUps.test_box_side_clock
    test_grid_column_gap = _src.TestDirectiveFollowUps.test_grid_column_gap


class TestDirectives(helpers_of(_src.TestDirectives)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_directive = _src.TestDirectives.test_directive
    test_plabelboxed_draws_nothing = _src.TestDirectives.test_plabelboxed_draws_nothing


class TestLeafFiles(helpers_of(_src.TestLeafFiles)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_class = _src.TestLeafFiles.test_class
    test_class_linepattern = _src.TestLeafFiles.test_class_linepattern


class TestShippedNameOrder(helpers_of(_src.TestShippedNameOrder)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestShippedNameOrder.test_drawn


class TestTheLeafReader(helpers_of(_src.TestTheLeafReader)):
    # Parametrized over both formats: written in test_style_files_more.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_rows_travel = _src.TestTheLeafReader.test_rows_travel
