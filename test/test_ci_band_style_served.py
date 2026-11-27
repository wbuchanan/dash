"""The served application's tests of test_ci_band_style.py.

Split from test_ci_band_style.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_ci_band_style.py.
"""
import pytest  # noqa: F401

import test_ci_band_style as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.batch


class TestBothModes(helpers_of(_src.TestBothModes)):
    # Parametrized over both formats: written in test_ci_band_style.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_band_is_drawn_as_stata_draws_it = _src.TestBothModes.test_the_band_is_drawn_as_stata_draws_it
    test_the_legend_key_is_the_band = _src.TestBothModes.test_the_legend_key_is_the_band
    test_the_outline_has_no_tooltip_of_its_own = _src.TestBothModes.test_the_outline_has_no_tooltip_of_its_own
