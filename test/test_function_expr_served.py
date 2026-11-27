"""The served application's tests of test_function_expr.py.

Split from test_function_expr.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_function_expr.py.
"""
import pytest  # noqa: F401

import test_function_expr as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.batch


class TestAgainstTheFixture(helpers_of(_src.TestAgainstTheFixture)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_fallback_probe = _src.TestAgainstTheFixture.test_every_fallback_probe
    test_every_stored_probe = _src.TestAgainstTheFixture.test_every_stored_probe


class TestHostilePoints(helpers_of(_src.TestHostilePoints)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bad_points_draw_nothing = _src.TestHostilePoints.test_bad_points_draw_nothing


class TestStataGrammarFallback(helpers_of(_src.TestStataGrammarFallback)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_sign_after_caret_takes_one_operand = _src.TestStataGrammarFallback.test_a_sign_after_caret_takes_one_operand
    test_caret_is_left_associative = _src.TestStataGrammarFallback.test_caret_is_left_associative
    test_division_binds_tighter_than_multiplication = _src.TestStataGrammarFallback.test_division_binds_tighter_than_multiplication
    test_missing_propagates_as_in_stata = _src.TestStataGrammarFallback.test_missing_propagates_as_in_stata
    test_subtraction_binds_tighter_than_addition = _src.TestStataGrammarFallback.test_subtraction_binds_tighter_than_addition
    test_unary_minus_binds_looser_than_caret = _src.TestStataGrammarFallback.test_unary_minus_binds_looser_than_caret
    test_underscore_pi_is_statas_pi = _src.TestStataGrammarFallback.test_underscore_pi_is_statas_pi
    test_what_twoway_refuses_draws_nothing = _src.TestStataGrammarFallback.test_what_twoway_refuses_draws_nothing


class TestStoredPoints(helpers_of(_src.TestStoredPoints)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_an_unevaluable_expression_beside_points_is_never_parsed = _src.TestStoredPoints.test_an_unevaluable_expression_beside_points_is_never_parsed
    test_null_points_draw_silently = _src.TestStoredPoints.test_null_points_draw_silently
    test_points_travel_beside_the_graphs = _src.TestStoredPoints.test_points_travel_beside_the_graphs
    test_the_points_are_drawn_not_the_expression = _src.TestStoredPoints.test_the_points_are_drawn_not_the_expression
    test_the_points_survive_a_filter_move = _src.TestStoredPoints.test_the_points_survive_a_filter_move


class TestTheFallbackSaysWhatItNeeds(helpers_of(_src.TestTheFallbackSaysWhatItNeeds)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_refusal_names_what_it_met = _src.TestTheFallbackSaysWhatItNeeds.test_each_refusal_names_what_it_met
    test_points_that_cannot_be_read_say_so = _src.TestTheFallbackSaysWhatItNeeds.test_points_that_cannot_be_read_say_so


class TestTheNeedsPointsMark(helpers_of(_src.TestTheNeedsPointsMark)):
    # Parametrized over both formats: written in test_function_expr.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_mark_is_never_serialised = _src.TestTheNeedsPointsMark.test_the_mark_is_never_serialised
