"""The served application's tests of test_axis_add.py.

Split from test_axis_add.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_add.py.
"""
import pytest  # noqa: F401

import test_axis_add as _src
from split_helpers import helpers_of

from test_axis_add import (  # noqa: F401
    _SC, dr, json, tda)


class TestTheRefinishKeepsIt:
    def test_both_modes_agree(self):
        """The saved plan carries the added value as ``extra``; the node
        re-finish of the saved page and the served ``_dash_refinish_axes``
        write the same ticks and ranges after one move."""
        spec = tda._spec(_SC, {"ylabel": "25, add"}, filt=tda._RANGE[0])
        r = tda._saved(spec)
        plan, _models = dr._dash_axis_plan(r.figures, r._facet_map,
                                           zoom=False)
        ys = [a for g in json.loads(plan) for p in g["panels"]
              for a in p["axes"] if a["letter"] == "y"]
        assert ys and all(a["extra"] == [25.0] for a in ys), ys
        saved = tda._axes_of(tda._move_saved(r, *tda._RANGE[1:]))
        served = tda._axes_of(tda._move_served(tda._served(spec),
                                               *tda._RANGE[1:]))
        assert tda._same_axes(saved, served), (saved, served)
        assert 25.0 in saved[0][2]


class TestAddUnionsWithTheDefault(helpers_of(_src.TestAddUnionsWithTheDefault)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAddUnionsWithTheDefault.test_probe


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAfterAFilterMove.test_probe


class TestOnADateAxis(helpers_of(_src.TestOnADateAxis)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_date_is_added = _src.TestOnADateAxis.test_one_date_is_added


class TestTheColourKeyNamesIt(helpers_of(_src.TestTheColourKeyNamesIt)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_named_once = _src.TestTheColourKeyNamesIt.test_named_once


class TestTheLookApplies(helpers_of(_src.TestTheLookApplies)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_nolabels_and_noticks = _src.TestTheLookApplies.test_nolabels_and_noticks


class TestTheSecondAxis(helpers_of(_src.TestTheSecondAxis)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_add_is_drawn = _src.TestTheSecondAxis.test_add_is_drawn


class TestTheTickOptionIgnoresIt(helpers_of(_src.TestTheTickOptionIgnoresIt)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_silent = _src.TestTheTickOptionIgnoresIt.test_silent


class TestUnderBy(helpers_of(_src.TestUnderBy)):
    # Parametrized over both formats: written in test_axis_add.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_panel = _src.TestUnderBy.test_each_panel
