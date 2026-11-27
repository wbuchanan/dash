"""The served application's tests of test_contour_outlines.py.

Split from test_contour_outlines.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_contour_outlines.py.
"""
import pytest  # noqa: F401

import test_contour_outlines as _src
from split_helpers import helpers_of


class TestTheDrawing(helpers_of(_src.TestTheDrawing)):
    # Parametrized over both formats: written in test_contour_outlines.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_outlines_draws_the_plot_as_without_it = _src.TestTheDrawing.test_outlines_draws_the_plot_as_without_it
    test_outlines_outlines_the_keys_boxes = _src.TestTheDrawing.test_outlines_outlines_the_keys_boxes


# Parametrized over both formats: written in test_contour_outlines.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_contourline_draws_the_same_lines = _src.test_contourline_draws_the_same_lines
