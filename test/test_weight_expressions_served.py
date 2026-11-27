"""The served application's tests of test_weight_expressions.py.

Split from test_weight_expressions.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_weight_expressions.py.
"""
import pytest  # noqa: F401

import test_weight_expressions as _src
from split_helpers import helpers_of


class TestAnAllZeroWeight(helpers_of(_src.TestAnAllZeroWeight)):
    # Parametrized over both formats: written in test_weight_expressions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_twoways_note_only = _src.TestAnAllZeroWeight.test_twoways_note_only


class TestMsplineAndMbandSayNothing(helpers_of(_src.TestMsplineAndMbandSayNothing)):
    # Parametrized over both formats: written in test_weight_expressions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note = _src.TestMsplineAndMbandSayNothing.test_no_note


class TestTheNotesNameTheExpression(helpers_of(_src.TestTheNotesNameTheExpression)):
    # Parametrized over both formats: written in test_weight_expressions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_partly_zero_expression_is_named_as_typed = _src.TestTheNotesNameTheExpression.test_a_partly_zero_expression_is_named_as_typed


class TestTheRendererReadsTheColumn(helpers_of(_src.TestTheRendererReadsTheColumn)):
    # Parametrized over both formats: written in test_weight_expressions.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_type = _src.TestTheRendererReadsTheColumn.test_each_type
    test_the_lfit_is_twoways = _src.TestTheRendererReadsTheColumn.test_the_lfit_is_twoways
