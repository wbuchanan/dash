"""The served application's tests of test_varlabel_options.py.

Split from test_varlabel_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_varlabel_options.py.
"""
import pytest  # noqa: F401

import test_varlabel_options as _src
from split_helpers import helpers_of


class TestEmptyMeansTheName(helpers_of(_src.TestEmptyMeansTheName)):
    # Parametrized over both formats: written in test_varlabel_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestEmptyMeansTheName.test_case


class TestEveryTypeTakesThem(helpers_of(_src.TestEveryTypeTakesThem)):
    # Parametrized over both formats: written in test_varlabel_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_keys = _src.TestEveryTypeTakesThem.test_drawn_keys
    test_titles = _src.TestEveryTypeTakesThem.test_titles


class TestGraphWide(helpers_of(_src.TestGraphWide)):
    # Parametrized over both formats: written in test_varlabel_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_case = _src.TestGraphWide.test_case


class TestVarlabels(helpers_of(_src.TestVarlabels)):
    # Parametrized over both formats: written in test_varlabel_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis_titles = _src.TestVarlabels.test_axis_titles
    test_legend_keys = _src.TestVarlabels.test_legend_keys
