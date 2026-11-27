"""The served application's tests of test_range_ticks.py.

Split from test_range_ticks.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_range_ticks.py.
"""
import pytest  # noqa: F401

import test_range_ticks as _src
from split_helpers import helpers_of
from test_range_ticks import (  # noqa: F401
    _SC, da)


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    def test_saved_equals_served(self):
        filt, kind, value = da._RANGE
        for go in ({"yscale": "range(0)"}, {"yscale": "range(100)"},
                   {"ylabel": "#5", "yscale": "range(100)"},
                   {"by": "foreign", "yscale": "range(0)"}):
            spec = da._spec(_SC, go, filt=filt)
            a = da._axes_of(da._after("saved", spec, kind, value))
            b = da._axes_of(da._after("served", spec, kind, value))
            assert da._same_axes(a, b), (go, a, b)

    # Parametrized over both formats: written in test_range_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_after_a_range_move = _src.TestAfterAMove.test_after_a_range_move


class TestAgainstStata(helpers_of(_src.TestAgainstStata)):
    # Parametrized over both formats: written in test_range_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probes = _src.TestAgainstStata.test_probes


class TestTheAxisTruthRows(helpers_of(_src.TestTheAxisTruthRows)):
    # Parametrized over both formats: written in test_range_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_b2_rows = _src.TestTheAxisTruthRows.test_b2_rows


class TestTheStamp(helpers_of(_src.TestTheStamp)):
    # Parametrized over both formats: written in test_range_ticks.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_both_modes = _src.TestTheStamp.test_both_modes
