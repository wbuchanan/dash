"""The served application's tests of test_colorvar_parts.py.

Split from test_colorvar_parts.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_parts.py.
"""
import pytest  # noqa: F401

import test_colorvar_parts as _src
from test_colorvar_parts import (  # noqa: F401  (fixtures of the reused tests)
    tmp)
from split_helpers import helpers_of


class TestFillonlyLines(helpers_of(_src.TestFillonlyLines)):
    # Parametrized over both formats: written in test_colorvar_parts.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_line_is_split = _src.TestFillonlyLines.test_line_is_split
    test_silent = _src.TestFillonlyLines.test_silent
    test_type = _src.TestFillonlyLines.test_type


class TestOneKeyForTheGraph(helpers_of(_src.TestOneKeyForTheGraph)):
    # Parametrized over both formats: written in test_colorvar_parts.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_contour_beside_colorvar = _src.TestOneKeyForTheGraph.test_contour_beside_colorvar
    test_last_layers_key = _src.TestOneKeyForTheGraph.test_last_layers_key
    test_lone_layer_has_no_legend = _src.TestOneKeyForTheGraph.test_lone_layer_has_no_legend
    test_plot_legend = _src.TestOneKeyForTheGraph.test_plot_legend


class TestTheProxySwatch(helpers_of(_src.TestTheProxySwatch)):
    # Parametrized over both formats: written in test_colorvar_parts.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_matches_every_panel = _src.TestTheProxySwatch.test_by_matches_every_panel
    test_emptied_layer_has_no_key = _src.TestTheProxySwatch.test_emptied_layer_has_no_key
    test_invisible = _src.TestTheProxySwatch.test_invisible
    test_pstyle_colour = _src.TestTheProxySwatch.test_pstyle_colour
