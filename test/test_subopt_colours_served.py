"""The served application's tests of test_subopt_colours.py.

Split from test_subopt_colours.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_subopt_colours.py.
"""
import pytest  # noqa: F401

import test_subopt_colours as _src
from split_helpers import helpers_of


class TestSubOptionCommaColours(helpers_of(_src.TestSubOptionCommaColours)):
    # Parametrized over both formats: written in test_subopt_colours.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_quoted_comma_draws_its_string = _src.TestSubOptionCommaColours.test_quoted_comma_draws_its_string


class TestWidthMultiplierFloor(helpers_of(_src.TestWidthMultiplierFloor)):
    # Parametrized over both formats: written in test_subopt_colours.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_plot_line_under_a_vvthin_scheme = _src.TestWidthMultiplierFloor.test_plot_line_under_a_vvthin_scheme


class TestWidthsUnderTheSchemesReference(helpers_of(_src.TestWidthsUnderTheSchemesReference)):
    # Parametrized over both formats: written in test_subopt_colours.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_relative_widths_are_scheme_independent = _src.TestWidthsUnderTheSchemesReference.test_relative_widths_are_scheme_independent
