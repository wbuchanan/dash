"""The served application's tests of test_sizing_browser.py.

Split from test_sizing_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_sizing_browser.py.
"""
import pytest  # noqa: F401

import test_sizing_browser as _src
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestEveryLabelInsideInChrome(helpers_of(_src.TestEveryLabelInsideInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_inside_the_canvas = _src.TestEveryLabelInsideInChrome.test_inside_the_canvas


class TestFixedFrameInChrome(helpers_of(_src.TestFixedFrameInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_frame = _src.TestFixedFrameInChrome.test_frame
    test_placement_e = _src.TestFixedFrameInChrome.test_placement_e


class TestFxFyInChrome(helpers_of(_src.TestFxFyInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_by_array = _src.TestFxFyInChrome.test_by_array
    test_lone = _src.TestFxFyInChrome.test_lone


class TestGraphOutlineInChrome(helpers_of(_src.TestGraphOutlineInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_box_margin = _src.TestGraphOutlineInChrome.test_the_box_margin
    test_the_inner_line = _src.TestGraphOutlineInChrome.test_the_inner_line
    test_the_outline = _src.TestGraphOutlineInChrome.test_the_outline


class TestOnePictureInChrome(helpers_of(_src.TestOnePictureInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_tick_labels_and_top = _src.TestOnePictureInChrome.test_tick_labels_and_top


class TestPlotLineAlignInChrome(helpers_of(_src.TestPlotLineAlignInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_line = _src.TestPlotLineAlignInChrome.test_the_line


class TestPlotMarginInChrome(helpers_of(_src.TestPlotMarginInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_the_margin = _src.TestPlotMarginInChrome.test_the_margin


class TestTheGraphMarginInChrome(helpers_of(_src.TestTheGraphMarginInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_top_and_height = _src.TestTheGraphMarginInChrome.test_top_and_height


class TestTheThreeCasesInChrome(helpers_of(_src.TestTheThreeCasesInChrome)):
    # Parametrized over both formats: written in test_sizing_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_aspectratio_alone = _src.TestTheThreeCasesInChrome.test_aspectratio_alone
    test_by_box = _src.TestTheThreeCasesInChrome.test_by_box
    test_shape = _src.TestTheThreeCasesInChrome.test_shape
