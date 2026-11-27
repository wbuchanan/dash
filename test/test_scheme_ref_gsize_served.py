"""The served application's tests of test_scheme_ref_gsize.py.

Split from test_scheme_ref_gsize.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_scheme_ref_gsize.py.
"""
import pytest  # noqa: F401

import test_scheme_ref_gsize as _src
from split_helpers import helpers_of


class TestHeadingAtTheSchemesReference(helpers_of(_src.TestHeadingAtTheSchemesReference)):
    # Parametrized over both formats: written in test_scheme_ref_gsize.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_in_both_modes = _src.TestHeadingAtTheSchemesReference.test_drawn_in_both_modes
