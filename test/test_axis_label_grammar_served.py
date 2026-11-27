"""The served application's tests of test_axis_label_grammar.py.

Split from test_axis_label_grammar.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_label_grammar.py.
"""
import pytest  # noqa: F401

import test_axis_label_grammar as _src
from test_axis_label_grammar import (  # noqa: F401  (fixtures of the reused tests)
    numlist_truth)
from split_helpers import helpers_of


class TestHostileLabels(helpers_of(_src.TestHostileLabels)):
    # Parametrized over both formats: written in test_axis_label_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_label_text_stays_data_in_both_modes = _src.TestHostileLabels.test_label_text_stays_data_in_both_modes


class TestLabelledTicks(helpers_of(_src.TestLabelledTicks)):
    # Parametrized over both formats: written in test_axis_label_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_single_quotes_are_characters = _src.TestLabelledTicks.test_single_quotes_are_characters
    test_value_text_pairs_draw_three_labelled_ticks = _src.TestLabelledTicks.test_value_text_pairs_draw_three_labelled_ticks


class TestNumlistForms(helpers_of(_src.TestNumlistForms)):
    # Parametrized over both formats: written in test_axis_label_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_rule_then_a_labelled_list = _src.TestNumlistForms.test_a_rule_then_a_labelled_list
    test_each_form_draws_statas_values = _src.TestNumlistForms.test_each_form_draws_statas_values
    test_xlabel2_ytick_and_a_date_axis_share_the_grammar = _src.TestNumlistForms.test_xlabel2_ytick_and_a_date_axis_share_the_grammar


class TestTheBound(helpers_of(_src.TestTheBound)):
    # Parametrized over both formats: written in test_axis_label_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_between_numlists_cap_and_the_bound_the_renderer_expands = _src.TestTheBound.test_between_numlists_cap_and_the_bound_the_renderer_expands
    test_every_form_is_held_to_the_limit = _src.TestTheBound.test_every_form_is_held_to_the_limit


class TestZeroLabel(helpers_of(_src.TestZeroLabel)):
    # Parametrized over both formats: written in test_axis_label_grammar.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ticks_are_twoways = _src.TestZeroLabel.test_ticks_are_twoways
