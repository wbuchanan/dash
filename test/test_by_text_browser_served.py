"""The served application's tests of test_by_text_browser.py.

Split from test_by_text_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_text_browser.py.
"""
import pytest  # noqa: F401

import test_by_text_browser as _src
from test_by_text_browser import (  # noqa: F401  (fixtures of the reused tests)
    drawn)
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestEdgeTitlesInChrome(helpers_of(_src.TestEdgeTitlesInChrome)):
    # Parametrized over both formats: written in test_by_text_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_positions = _src.TestEdgeTitlesInChrome.test_positions


class TestInChrome(helpers_of(_src.TestInChrome)):
    # Parametrized over both formats: written in test_by_text_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_stacked_in_reading_order = _src.TestInChrome.test_stacked_in_reading_order
    test_the_cells_frame_the_panels = _src.TestInChrome.test_the_cells_frame_the_panels


class TestRing0BesideInChrome(helpers_of(_src.TestRing0BesideInChrome)):
    # Parametrized over both formats: written in test_by_text_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_at_the_arrays_side_middle = _src.TestRing0BesideInChrome.test_at_the_arrays_side_middle


class TestRing0InChrome(helpers_of(_src.TestRing0InChrome)):
    # Parametrized over both formats: written in test_by_text_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bp68_note_above_the_x_title = _src.TestRing0InChrome.test_bp68_note_above_the_x_title
    test_positions = _src.TestRing0InChrome.test_positions
