"""The served application's tests of test_mlabel_unclipped.py.

Split from test_mlabel_unclipped.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_mlabel_unclipped.py.
"""
import pytest  # noqa: F401

import test_mlabel_unclipped as _src
from split_helpers import helpers_of


class TestDashDrawsPastTheRegion(helpers_of(_src.TestDashDrawsPastTheRegion)):
    # Parametrized over both formats: written in test_mlabel_unclipped.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_selection_does_not_dim_the_labels = _src.TestDashDrawsPastTheRegion.test_a_selection_does_not_dim_the_labels
    test_no_label_is_clipped_to_the_frame = _src.TestDashDrawsPastTheRegion.test_no_label_is_clipped_to_the_frame
