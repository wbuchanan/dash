"""The served application's tests of test_filter_exclusion_sets.py.

Split from test_filter_exclusion_sets.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_filter_exclusion_sets.py.
"""
import pytest  # noqa: F401

import test_filter_exclusion_sets as _src
from split_helpers import helpers_of
from test_filter_exclusion_sets import (  # noqa: F401
    dr)


class TestTheHelpers(helpers_of(_src.TestTheHelpers)):
    def test_filter_applies_and_widgets_for(self):
        owner = {"g1__by__0": "g1"}
        assert dr._dash_filter_applies("g2", ["g1"], owner)
        assert not dr._dash_filter_applies("g1", ["g1"], owner)
        assert not dr._dash_filter_applies("g1__by__0", ["g1"], owner)
        assert dr._dash_filter_applies(None, ["g1"], owner, ["g1", "g2"])
        assert not dr._dash_filter_applies(None, ["g1", "g2"], owner,
                                           ["g1", "g2"])

        class W:
            def __init__(self, excl):
                self._dash_exclude = excl
        a, b = W(["g1"]), W([])
        assert dr._dash_widgets_for("g1", [a, b], owner) == [b]
        assert dr._dash_widgets_for("g2", [a, b], owner) == [a, b]


class TestAByPanelFollowsItsOwner(helpers_of(_src.TestAByPanelFollowsItsOwner)):
    # Parametrized over both formats: written in test_filter_exclusion_sets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_by_panel_follows_its_owner_across_moves = _src.TestAByPanelFollowsItsOwner.test_a_by_panel_follows_its_owner_across_moves


class TestALinkGroupIsOneTarget(helpers_of(_src.TestALinkGroupIsOneTarget)):
    # Parametrized over both formats: written in test_filter_exclusion_sets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_link_group_is_one_target = _src.TestALinkGroupIsOneTarget.test_a_link_group_is_one_target


class TestAnExcludedKpi(helpers_of(_src.TestAnExcludedKpi)):
    # Parametrized over both formats: written in test_filter_exclusion_sets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_excluded_kpi_is_recomputed_by_the_filters_that_apply_to_it = _src.TestAnExcludedKpi.test_an_excluded_kpi_is_recomputed_by_the_filters_that_apply_to_it


class TestAutoAgainstStata(helpers_of(_src.TestAutoAgainstStata)):
    # Parametrized over both formats: written in test_filter_exclusion_sets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_auto_matches_stata = _src.TestAutoAgainstStata.test_auto_matches_stata


class TestTheOrderOfMoves(helpers_of(_src.TestTheOrderOfMoves)):
    # Parametrized over both formats: written in test_filter_exclusion_sets.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_order_of_moves_does_not_matter = _src.TestTheOrderOfMoves.test_the_order_of_moves_does_not_matter
