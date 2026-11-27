"""The served application's tests of test_colorvar_key_browser.py.

Split from test_colorvar_key_browser.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_key_browser.py.
"""
import pytest  # noqa: F401

import test_colorvar_key_browser as _src
from test_colorvar_key_browser import (  # noqa: F401  (fixtures of the reused tests)
    _auto)
from split_helpers import helpers_of

pytestmark = pytest.mark.release


class TestTheKeyAsDrawn(helpers_of(_src.TestTheKeyAsDrawn)):
    # Parametrized over both formats: written in test_colorvar_key_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_frame_line_and_swatches = _src.TestTheKeyAsDrawn.test_frame_line_and_swatches
    test_texts = _src.TestTheKeyAsDrawn.test_texts


class TestTheKeysRingBesideTheLegend(helpers_of(_src.TestTheKeysRingBesideTheLegend)):
    # Parametrized over both formats: written in test_colorvar_key_browser.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_ring_2_is_between_the_plot_and_the_legend = _src.TestTheKeysRingBesideTheLegend.test_ring_2_is_between_the_plot_and_the_legend
    test_the_default_ring_is_outside_the_legend = _src.TestTheKeysRingBesideTheLegend.test_the_default_ring_is_outside_the_legend


# Parametrized over both formats: written in test_colorvar_key_browser.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_one_plot_region_at_every_window = _src.test_one_plot_region_at_every_window
test_the_plot_region_beside_a_key_below_or_at_the_left = _src.test_the_plot_region_beside_a_key_below_or_at_the_left
test_the_title_box = _src.test_the_title_box
