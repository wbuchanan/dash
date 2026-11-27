"""The served application's tests of test_added_text_box.py.

Split from test_added_text_box.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_added_text_box.py.
"""
import pytest  # noqa: F401

import test_added_text_box as _src
from split_helpers import helpers_of


class TestAlignmentRoute(helpers_of(_src.TestAlignmentRoute)):
    # Parametrized over both formats: written in test_added_text_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_unknown_name_is_drawn_as_bottom = _src.TestAlignmentRoute.test_unknown_name_is_drawn_as_bottom


class TestFixedBox(helpers_of(_src.TestFixedBox)):
    # Parametrized over both formats: written in test_added_text_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_height_keeps_the_box_in_place = _src.TestFixedBox.test_height_keeps_the_box_in_place
    test_hook_items = _src.TestFixedBox.test_hook_items
    test_scale = _src.TestFixedBox.test_scale
    test_ttext = _src.TestFixedBox.test_ttext


class TestLineOptions(helpers_of(_src.TestLineOptions)):
    # Parametrized over both formats: written in test_added_text_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_lalign = _src.TestLineOptions.test_lalign
    test_linegap = _src.TestLineOptions.test_linegap
    test_lpattern = _src.TestLineOptions.test_lpattern
    test_lstyle = _src.TestLineOptions.test_lstyle


class TestLineStepAndFrame(helpers_of(_src.TestLineStepAndFrame)):
    # Parametrized over both formats: written in test_added_text_box.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_default_frame_is_inside = _src.TestLineStepAndFrame.test_default_frame_is_inside
    test_line_step_is_the_size = _src.TestLineStepAndFrame.test_line_step_is_the_size
