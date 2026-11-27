"""The served application's tests of test_ciplot_colours.py.

Split from test_ciplot_colours.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_ciplot_colours.py.
"""
import pytest  # noqa: F401

import test_ciplot_colours as _src
from split_helpers import helpers_of


class TestCiplotColours(helpers_of(_src.TestCiplotColours)):
    # Parametrized over both formats: written in test_ciplot_colours.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_colour_option_still_wins = _src.TestCiplotColours.test_a_colour_option_still_wins
    test_fitplot_scatter_is_the_layers_colour = _src.TestCiplotColours.test_fitplot_scatter_is_the_layers_colour
    test_rarea_is_the_default_band = _src.TestCiplotColours.test_rarea_is_the_default_band
    test_rcap_is_the_bands_outline = _src.TestCiplotColours.test_rcap_is_the_bands_outline
    test_rline_limits_are_the_bands_outline = _src.TestCiplotColours.test_rline_limits_are_the_bands_outline


# Parametrized over both formats: written in test_ciplot_colours.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_every_ciplot_type_is_twoways = _src.test_every_ciplot_type_is_twoways
