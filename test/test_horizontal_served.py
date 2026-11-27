"""The served application's tests of test_horizontal.py.

Split from test_horizontal.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_horizontal.py.
"""
import pytest  # noqa: F401

import test_horizontal as _src
from split_helpers import helpers_of

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestDerivedOrientation(helpers_of(_src.TestDerivedOrientation)):
    # Parametrized over both formats: written in test_horizontal.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_scatteri_bar_turned = _src.TestDerivedOrientation.test_scatteri_bar_turned


class TestGenericStyle(helpers_of(_src.TestGenericStyle)):
    # Parametrized over both formats: written in test_horizontal.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_recast_b_outline = _src.TestGenericStyle.test_recast_b_outline


class TestHorizontalIsTheTranspose(helpers_of(_src.TestHorizontalIsTheTranspose)):
    # Parametrized over both formats: written in test_horizontal.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_type = _src.TestHorizontalIsTheTranspose.test_type


class TestRangeRecastOrientation(helpers_of(_src.TestRangeRecastOrientation)):
    # Parametrized over both formats: written in test_horizontal.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bar_targets_upright = _src.TestRangeRecastOrientation.test_bar_targets_upright
    test_line_targets_turned = _src.TestRangeRecastOrientation.test_line_targets_turned


class TestTheAxesFollowTheLayer(helpers_of(_src.TestTheAxesFollowTheLayer)):
    # Parametrized over both formats: written in test_horizontal.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bar_on_y2 = _src.TestTheAxesFollowTheLayer.test_bar_on_y2
    test_mixed_order = _src.TestTheAxesFollowTheLayer.test_mixed_order
    test_titles_and_date_axes = _src.TestTheAxesFollowTheLayer.test_titles_and_date_axes
