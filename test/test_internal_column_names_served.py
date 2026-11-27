"""The served application's tests of test_internal_column_names.py.

Split from test_internal_column_names.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_internal_column_names.py.
"""
import pytest  # noqa: F401

import test_internal_column_names as _src
from split_helpers import helpers_of


class TestTheRenamedColumns(helpers_of(_src.TestTheRenamedColumns)):
    # Parametrized over both formats: written in test_internal_column_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_jitter_columns_in_both_modes = _src.TestTheRenamedColumns.test_the_jitter_columns_in_both_modes
    test_the_jitter_columns_under_link_all = _src.TestTheRenamedColumns.test_the_jitter_columns_under_link_all
    test_the_literal_label_column_in_both_modes = _src.TestTheRenamedColumns.test_the_literal_label_column_in_both_modes
    test_the_marker_label_columns_in_both_modes = _src.TestTheRenamedColumns.test_the_marker_label_columns_in_both_modes
    test_the_pc_and_rscatter_label_columns_in_both_modes = _src.TestTheRenamedColumns.test_the_pc_and_rscatter_label_columns_in_both_modes
