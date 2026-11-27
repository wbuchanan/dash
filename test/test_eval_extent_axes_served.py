"""The served application's tests of test_eval_extent_axes.py.

Split from test_eval_extent_axes.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_eval_extent_axes.py.
"""
import pytest  # noqa: F401

import test_eval_extent_axes as _src
from split_helpers import helpers_of


class TestAfterAMove(helpers_of(_src.TestAfterAMove)):
    # Parametrized over both formats: written in test_eval_extent_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lowess_slider_to_10000 = _src.TestAfterAMove.test_lowess_slider_to_10000
    test_lpoly_slider_to_4500 = _src.TestAfterAMove.test_lpoly_slider_to_4500


class TestTheBuildScalesWhatTheLayerEvaluates(helpers_of(_src.TestTheBuildScalesWhatTheLayerEvaluates)):
    # Parametrized over both formats: written in test_eval_extent_axes.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_drawn_fit_keeps_its_axes = _src.TestTheBuildScalesWhatTheLayerEvaluates.test_a_drawn_fit_keeps_its_axes
    test_lpoly_on_every_row_scales_its_grid = _src.TestTheBuildScalesWhatTheLayerEvaluates.test_lpoly_on_every_row_scales_its_grid
    test_ticks_match_twoway = _src.TestTheBuildScalesWhatTheLayerEvaluates.test_ticks_match_twoway
