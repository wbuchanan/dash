"""The served application's tests of test_legend_edges.py.

Split from test_legend_edges.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_legend_edges.py.
"""
import pytest  # noqa: F401

import test_legend_edges as _src
from split_helpers import helpers_of


class TestLabelBlank(helpers_of(_src.TestLabelBlank)):
    # Parametrized over both formats: written in test_legend_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_blank = _src.TestLabelBlank.test_blank
    test_text = _src.TestLabelBlank.test_text


class TestLegendTitleStyle(helpers_of(_src.TestLegendTitleStyle)):
    # Parametrized over both formats: written in test_legend_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestLegendTitleStyle.test_drawn


class TestPrefixSuffix(helpers_of(_src.TestPrefixSuffix)):
    # Parametrized over both formats: written in test_legend_edges.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_winner = _src.TestPrefixSuffix.test_winner
