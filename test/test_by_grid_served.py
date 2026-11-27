"""The served application's tests of test_by_grid.py.

Split from test_by_grid.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_grid.py.
"""
import pytest  # noqa: F401

import test_by_grid as _src
from split_helpers import helpers_of


class TestSpacing(helpers_of(_src.TestSpacing)):
    # Parametrized over both formats: written in test_by_grid.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_grid_is_spaced = _src.TestSpacing.test_the_grid_is_spaced


class TestTheArrayRatio(helpers_of(_src.TestTheArrayRatio)):
    # Parametrized over both formats: written in test_by_grid.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_xsize12_ysize3 = _src.TestTheArrayRatio.test_xsize12_ysize3


class TestTheGridIsDrawn(helpers_of(_src.TestTheGridIsDrawn)):
    # Parametrized over both formats: written in test_by_grid.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_probe = _src.TestTheGridIsDrawn.test_every_probe


class TestTheSizes(helpers_of(_src.TestTheSizes)):
    # Parametrized over both formats: written in test_by_grid.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_panels_are_scaled = _src.TestTheSizes.test_panels_are_scaled
