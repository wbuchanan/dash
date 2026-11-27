"""The served application's tests of test_lfit_xtrans.py.

Split from test_lfit_xtrans.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_lfit_xtrans.py.
"""
import pytest  # noqa: F401

import test_lfit_xtrans as _src
from split_helpers import helpers_of


class TestTheDrawing(helpers_of(_src.TestTheDrawing)):
    # Parametrized over both formats: written in test_lfit_xtrans.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_note_for_lfit = _src.TestTheDrawing.test_no_note_for_lfit
    test_points_are_drawn = _src.TestTheDrawing.test_points_are_drawn


class TestThePanels(helpers_of(_src.TestThePanels)):
    # Parametrized over both formats: written in test_lfit_xtrans.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_ci_band_per_panel = _src.TestThePanels.test_a_ci_band_per_panel
    test_a_missing_key = _src.TestThePanels.test_a_missing_key
    test_each_panel_takes_its_own_points = _src.TestThePanels.test_each_panel_takes_its_own_points
    test_the_total_panel = _src.TestThePanels.test_the_total_panel
