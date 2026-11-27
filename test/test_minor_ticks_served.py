"""The served application's tests of test_minor_ticks.py.

Split from test_minor_ticks.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_minor_ticks.py.
"""
import pytest  # noqa: F401

import test_minor_ticks as _src
from split_helpers import helpers_of


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_between_follows_the_majors = _src.TestAfterAMove.test_between_follows_the_majors
    test_explicit_hold = _src.TestAfterAMove.test_explicit_hold
    test_labels_follow_the_majors = _src.TestAfterAMove.test_labels_follow_the_majors


class TestAxisTwo(helpers_of(_src.TestAxisTwo)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_labels_use_frame_nodes = _src.TestAxisTwo.test_labels_use_frame_nodes
    test_ticks_on_the_second_axis = _src.TestAxisTwo.test_ticks_on_the_second_axis


class TestBetweenRule(helpers_of(_src.TestBetweenRule)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_date_axis_with_uneven_majors_draws_none = _src.TestBetweenRule.test_a_date_axis_with_uneven_majors_draws_none
    test_an_even_list_is_read_as_its_rule = _src.TestBetweenRule.test_an_even_list_is_read_as_its_rule
    test_between_matches_twoway = _src.TestBetweenRule.test_between_matches_twoway
    test_uneven_majors_draw_nothing = _src.TestBetweenRule.test_uneven_majors_draw_nothing


class TestMinorGrid(helpers_of(_src.TestMinorGrid)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_grid_word = _src.TestMinorGrid.test_grid_word


class TestMinorLabels(helpers_of(_src.TestMinorLabels)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_date_axis_text = _src.TestMinorLabels.test_date_axis_text
    test_texts_and_units = _src.TestMinorLabels.test_texts_and_units
    test_y_axis_geometry = _src.TestMinorLabels.test_y_axis_geometry


class TestMinorLength(helpers_of(_src.TestMinorLength)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_half_tiny_alone = _src.TestMinorLength.test_half_tiny_alone
    test_shared_slot_takes_the_major_length = _src.TestMinorLength.test_shared_slot_takes_the_major_length


class TestMinorTicksAreDrawn(helpers_of(_src.TestMinorTicksAreDrawn)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_explicit_positions = _src.TestMinorTicksAreDrawn.test_explicit_positions
    test_rule_forms = _src.TestMinorTicksAreDrawn.test_rule_forms
    test_widens_the_scale = _src.TestMinorTicksAreDrawn.test_widens_the_scale


class TestNoMinorByDefault(helpers_of(_src.TestNoMinorByDefault)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_none_drawn = _src.TestNoMinorByDefault.test_none_drawn


class TestXtickIsUnchanged(helpers_of(_src.TestXtickIsUnchanged)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_args_and_length = _src.TestXtickIsUnchanged.test_args_and_length


class TestZoom(helpers_of(_src.TestZoom)):
    # Parametrized over both formats: written in test_minor_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_between_follows_a_zoom = _src.TestZoom.test_between_follows_a_zoom
