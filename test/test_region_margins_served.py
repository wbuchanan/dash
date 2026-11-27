"""The served application's tests of test_region_margins.py.

Split from test_region_margins.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_region_margins.py.
"""
import pytest  # noqa: F401

import test_region_margins as _src
from split_helpers import helpers_of


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_margin_holds = _src.TestAfterAFilterMove.test_margin_holds


class TestByPanels(helpers_of(_src.TestByPanels)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestByPanels.test_probe


class TestNoBoxWithoutInnerOptions(helpers_of(_src.TestNoBoxWithoutInnerOptions)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_annotation = _src.TestNoBoxWithoutInnerOptions.test_no_annotation


class TestTheInnerBox(helpers_of(_src.TestTheInnerBox)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_follows_a_move = _src.TestTheInnerBox.test_follows_a_move
    test_probe = _src.TestTheInnerBox.test_probe
    test_shared_by_ranges = _src.TestTheInnerBox.test_shared_by_ranges


class TestTheLayersRoom(helpers_of(_src.TestTheLayersRoom)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestTheLayersRoom.test_probe


class TestTheNotes(helpers_of(_src.TestTheNotes)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_unknown_margin_noted_once = _src.TestTheNotes.test_unknown_margin_noted_once


class TestTheRangesTakeTheMargin(helpers_of(_src.TestTheRangesTakeTheMargin)):
    # Parametrized over both formats: written in test_region_margins.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestTheRangesTakeTheMargin.test_probe
