"""The served application's tests of test_bare_dash.py.

Split from test_bare_dash.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bare_dash.py.
"""
import pytest  # noqa: F401

import test_bare_dash as _src
from split_helpers import helpers_of


class TestTheEmptyGraph(helpers_of(_src.TestTheEmptyGraph)):
    # Parametrized over both formats: written in test_bare_dash.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axes_and_no_layer = _src.TestTheEmptyGraph.test_axes_and_no_layer
    test_bokeh_logs_no_missing_renderers = _src.TestTheEmptyGraph.test_bokeh_logs_no_missing_renderers
    test_the_title_is_drawn = _src.TestTheEmptyGraph.test_the_title_is_drawn
