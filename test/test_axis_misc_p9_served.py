"""The served application's tests of test_axis_misc_p9.py.

Split from test_axis_misc_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_misc_p9.py.
"""
import pytest  # noqa: F401

import test_axis_misc_p9 as _src
from split_helpers import helpers_of


class TestAxisOneDrawnSecond(helpers_of(_src.TestAxisOneDrawnSecond)):
    # Parametrized over both formats: written in test_axis_misc_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_grid_follows_axis_one = _src.TestAxisOneDrawnSecond.test_the_grid_follows_axis_one


class TestLoneAxisGrid(helpers_of(_src.TestLoneAxisGrid)):
    # Parametrized over both formats: written in test_axis_misc_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_one_unchanged = _src.TestLoneAxisGrid.test_axis_one_unchanged
    test_grid_when_asked = _src.TestLoneAxisGrid.test_grid_when_asked
    test_lone_x_axis = _src.TestLoneAxisGrid.test_lone_x_axis
    test_no_grid = _src.TestLoneAxisGrid.test_no_grid
    test_pci_lone_axis = _src.TestLoneAxisGrid.test_pci_lone_axis
    test_served_reads_the_marker = _src.TestLoneAxisGrid.test_served_reads_the_marker
