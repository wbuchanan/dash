"""The served application's tests of test_by_axes_keys_browser.py.

Split from test_by_axes_keys_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_by_axes_keys_browser.py.
"""
import pytest  # noqa: F401

import test_by_axes_keys_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestInChrome(helpers_of(_src.TestInChrome)):
    # Parametrized over both formats: written in test_by_axes_keys_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_label_box = _src.TestInChrome.test_label_box
    test_save_button = _src.TestInChrome.test_save_button
    test_stacking = _src.TestInChrome.test_stacking


# Parametrized over both formats: written in test_by_axes_keys_browser.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_a_lone_graphs_png_holds_its_outline = _src.test_a_lone_graphs_png_holds_its_outline
test_the_png_holds_the_pages_ink = _src.test_the_png_holds_the_pages_ink
