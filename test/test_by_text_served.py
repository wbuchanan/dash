"""The served application's tests of test_by_text.py.

Split from test_by_text.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_text.py.
"""
import pytest  # noqa: F401

import test_by_text as _src
from split_helpers import helpers_of
from by_text_helpers import _spec, _write
from test_by_text import dr, warnings

#: The groups its twin's tests run in (conftest reads this name).
xdist_group_of = _src.xdist_group_of


pytestmark = pytest.mark.batch


class TestAStringMissingPanel(helpers_of(_src.TestAStringMissingPanel)):
    def test_the_build_time_count_leaves_it_out(self):
        """The served build counts by(s) as 2 groups (D, F): the "" group
        is not a panel, so a limit of 2 says nothing."""
        spec = _spec({"by": "s"})
        _tag, sp, dp = _write(spec)
        dr._dash_reset_notes()
        b = dr.ServerAppBuilder(sp, dp)
        b.limits = dict(b.limits, by_groups=2)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            b._plan_by_groups()
        assert not [w for w in caught if "groups" in str(w.message)], \
            [str(w.message) for w in caught]


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_text_is_unchanged = _src.TestAfterAFilterMove.test_the_text_is_unchanged


class TestByLegendClock(helpers_of(_src.TestByLegendClock)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bgcolor_silent_and_set = _src.TestByLegendClock.test_bgcolor_silent_and_set
    test_leading_zero_per_fixture = _src.TestByLegendClock.test_leading_zero_per_fixture
    test_unreadable_is_above = _src.TestByLegendClock.test_unreadable_is_above


class TestEdgeTitles(helpers_of(_src.TestEdgeTitles)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_l1_b1_replace_the_shared_titles = _src.TestEdgeTitles.test_l1_b1_replace_the_shared_titles
    test_not_named = _src.TestEdgeTitles.test_not_named
    test_rows_and_columns = _src.TestEdgeTitles.test_rows_and_columns


class TestOverallTextMatchesTwoway(helpers_of(_src.TestOverallTextMatchesTwoway)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_texts = _src.TestOverallTextMatchesTwoway.test_texts


class TestPanelsMatchTwoway(helpers_of(_src.TestPanelsMatchTwoway)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_panels = _src.TestPanelsMatchTwoway.test_panels


class TestPlacementMatchesTwoway(helpers_of(_src.TestPlacementMatchesTwoway)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_sides_and_alignment = _src.TestPlacementMatchesTwoway.test_sides_and_alignment


class TestRing0Chrome(helpers_of(_src.TestRing0Chrome)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_on_the_edge_row = _src.TestRing0Chrome.test_drawn_on_the_edge_row
    test_every_clock = _src.TestRing0Chrome.test_every_clock
    test_ring0_note_replaces_graphs_by = _src.TestRing0Chrome.test_ring0_note_replaces_graphs_by
    test_ring0_row_between_the_panels_and_the_x_title = _src.TestRing0Chrome.test_ring0_row_between_the_panels_and_the_x_title


class TestTheChromeCells(helpers_of(_src.TestTheChromeCells)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_pass_sees_the_cells = _src.TestTheChromeCells.test_the_pass_sees_the_cells


class TestTheGrid(helpers_of(_src.TestTheGrid)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_cells_and_the_save_tool = _src.TestTheGrid.test_cells_and_the_save_tool
    test_no_missing_renderers_warning = _src.TestTheGrid.test_no_missing_renderers_warning


class TestTheOverallText(helpers_of(_src.TestTheOverallText)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_subtitle_sub_option_is_named_once = _src.TestTheOverallText.test_a_subtitle_sub_option_is_named_once
    test_text_sub_options_are_not_named_but_capitals_are = _src.TestTheOverallText.test_text_sub_options_are_not_named_but_capitals_are


class TestThePanelLabelIsItsOwnRow(helpers_of(_src.TestThePanelLabelIsItsOwnRow)):
    # Parametrized over both formats: written in test_by_text.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_label_row_is_centred_and_not_bold = _src.TestThePanelLabelIsItsOwnRow.test_the_label_row_is_centred_and_not_bold
