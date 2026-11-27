"""The served application's tests of test_computed_layer_rows.py.

Split from test_computed_layer_rows.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_computed_layer_rows.py.
"""
import pytest  # noqa: F401

import test_computed_layer_rows as _src
from split_helpers import helpers_of


class TestAQualifiedSpecComputesFromItsRows(helpers_of(_src.TestAQualifiedSpecComputesFromItsRows)):
    # Parametrized over both formats: written in test_computed_layer_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_qualified_spec_draws_what_the_selected_rows_give = _src.TestAQualifiedSpecComputesFromItsRows.test_the_qualified_spec_draws_what_the_selected_rows_give
    test_the_qualified_spec_is_not_the_all_rows_layer = _src.TestAQualifiedSpecComputesFromItsRows.test_the_qualified_spec_is_not_the_all_rows_layer


class TestTheAcceptanceCriteriaAsWritten(helpers_of(_src.TestTheAcceptanceCriteriaAsWritten)):
    # Parametrized over both formats: written in test_computed_layer_rows.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ac_02_1_the_fit_of_y_equals_x_runs_from_1_to_4 = _src.TestTheAcceptanceCriteriaAsWritten.test_ac_02_1_the_fit_of_y_equals_x_runs_from_1_to_4
    test_ac_02_3_linked_by_panels_are_the_unlinked_panels = _src.TestTheAcceptanceCriteriaAsWritten.test_ac_02_3_linked_by_panels_are_the_unlinked_panels
    test_ac_02_4_lfit_if_foreign_is_statas_regression = _src.TestTheAcceptanceCriteriaAsWritten.test_ac_02_4_lfit_if_foreign_is_statas_regression
