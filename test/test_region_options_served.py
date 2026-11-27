"""The served application's tests of test_region_options.py.

Split from test_region_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_region_options.py.
"""
import pytest  # noqa: F401

import test_region_options as _src
from split_helpers import helpers_of


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_region_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_regions_survive = _src.TestAfterAFilterMove.test_regions_survive


class TestBothModes(helpers_of(_src.TestBothModes)):
    # Parametrized over both formats: written in test_region_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_note_per_region = _src.TestBothModes.test_one_note_per_region


class TestHostileRegionText(helpers_of(_src.TestHostileRegionText)):
    # Parametrized over both formats: written in test_region_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_inert = _src.TestHostileRegionText.test_inert
