"""The served application's tests of test_by_label_position.py.

Split from test_by_label_position.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_label_position.py.
"""
import pytest  # noqa: F401

import test_by_label_position as _src
from split_helpers import helpers_of


#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


class TestThePlace(helpers_of(_src.TestThePlace)):
    # Parametrized over both formats: written in test_by_label_position.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_subtitle_leaves_the_labels = _src.TestThePlace.test_by_subtitle_leaves_the_labels
    test_ring0 = _src.TestThePlace.test_ring0
    test_sides = _src.TestThePlace.test_sides
    test_silent = _src.TestThePlace.test_silent
