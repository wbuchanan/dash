"""The served application's tests of test_by_scale_range_weights.py.

Split from test_by_scale_range_weights.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_scale_range_weights.py.
"""
import pytest  # noqa: F401

import test_by_scale_range_weights as _src
from split_helpers import helpers_of


class TestByScale(helpers_of(_src.TestByScale)):
    # Parametrized over both formats: written in test_by_scale_range_weights.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_scale_scales_everything = _src.TestByScale.test_by_scale_scales_everything
    test_by_scale_with_iscale1 = _src.TestByScale.test_by_scale_with_iscale1
    test_outer_scale_changes_nothing = _src.TestByScale.test_outer_scale_changes_nothing


class TestPerPanelRange(helpers_of(_src.TestPerPanelRange)):
    # Parametrized over both formats: written in test_by_scale_range_weights.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_kdensity_spans_each_panel = _src.TestPerPanelRange.test_kdensity_spans_each_panel
