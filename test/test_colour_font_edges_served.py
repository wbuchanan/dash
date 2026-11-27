"""The served application's tests of test_colour_font_edges.py.

Split from test_colour_font_edges.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colour_font_edges.py.
"""
import pytest  # noqa: F401

import test_colour_font_edges as _src
from split_helpers import helpers_of


class TestPlainFace(helpers_of(_src.TestPlainFace)):
    # Parametrized over both formats: written in test_colour_font_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_helvetica_changes_nothing = _src.TestPlainFace.test_helvetica_changes_nothing
    test_models = _src.TestPlainFace.test_models
