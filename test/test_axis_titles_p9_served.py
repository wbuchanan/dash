"""The served application's tests of test_axis_titles_p9.py.

Split from test_axis_titles_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_titles_p9.py.
"""
import pytest  # noqa: F401

import test_axis_titles_p9 as _src
from split_helpers import helpers_of
from test_axis_titles_p9 import (  # noqa: F401
    _FIXED)


class TestFixedBoxInChrome(helpers_of(_src.TestFixedBoxInChrome)):
    @pytest.mark.parametrize("key,base,go,bgo,plots,side", [
        r for r in _FIXED if r[0] in ("ax13_box_wh", "ax13_y2box_wh")])
    def test_at_another_width_and_served(self, tmp_path, key, base, go,
                                         bgo, plots, side):
        self._check(tmp_path, key, base, go, bgo, plots, side, width=800)
        self._check(tmp_path, key, base, go, bgo, plots, side,
                    served=True)


class TestAlignmentOnALabel(helpers_of(_src.TestAlignmentOnALabel)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_it_is_drawn = _src.TestAlignmentOnALabel.test_it_is_drawn


class TestBox(helpers_of(_src.TestBox)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bexpand_stays_named = _src.TestBox.test_bexpand_stays_named
    test_left_box = _src.TestBox.test_left_box
    test_plain_box_takes_the_text_box_fill = _src.TestBox.test_plain_box_takes_the_text_box_fill
    test_right_box = _src.TestBox.test_right_box
    test_width_and_height_fix_the_box = _src.TestBox.test_width_and_height_fix_the_box
    test_x_box = _src.TestBox.test_x_box


class TestBoxMarginRoom(helpers_of(_src.TestBoxMarginRoom)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_room_is_twoways_move = _src.TestBoxMarginRoom.test_the_room_is_twoways_move


class TestFixedBox(helpers_of(_src.TestFixedBox)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_fit_item = _src.TestFixedBox.test_the_fit_item


class TestMarginSlot(helpers_of(_src.TestMarginSlot)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_slot_is_twoways_move = _src.TestMarginSlot.test_the_slot_is_twoways_move
    test_the_text_moves_along_as_twoways = _src.TestMarginSlot.test_the_text_moves_along_as_twoways


class TestOrientation(helpers_of(_src.TestOrientation)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unknown_word_draws_upright_with_twoways_note = _src.TestOrientation.test_an_unknown_word_draws_upright_with_twoways_note
    test_an_x_title_turns = _src.TestOrientation.test_an_x_title_turns
    test_each_word = _src.TestOrientation.test_each_word


class TestPlacement(helpers_of(_src.TestPlacement)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_value = _src.TestPlacement.test_each_value
    test_linegap = _src.TestPlacement.test_linegap
    test_margin = _src.TestPlacement.test_margin


class TestRightTitles(helpers_of(_src.TestRightTitles)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_explicit_orientation_wins = _src.TestRightTitles.test_explicit_orientation_wins
    test_left_is_unchanged = _src.TestRightTitles.test_left_is_unchanged
    test_upward = _src.TestRightTitles.test_upward


class TestTheRegionRule(helpers_of(_src.TestTheRegionRule)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestTheRegionRule.test_drawn


class TestTitleRoom(helpers_of(_src.TestTitleRoom)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_panels_keep_no_title = _src.TestTitleRoom.test_by_panels_keep_no_title
    test_the_axis_keeps_its_title_room = _src.TestTitleRoom.test_the_axis_keeps_its_title_room


class TestTstyle(helpers_of(_src.TestTstyle)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_heading = _src.TestTstyle.test_heading


class TestTwoLines(helpers_of(_src.TestTwoLines)):
    # Parametrized over both formats: written in test_axis_titles_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_merged_form_draws_two_lines = _src.TestTwoLines.test_the_merged_form_draws_two_lines
