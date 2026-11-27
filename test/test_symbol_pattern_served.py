"""The served application's tests of test_symbol_pattern.py.

Split from test_symbol_pattern.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_symbol_pattern.py.
"""
import pytest  # noqa: F401

import test_symbol_pattern as _src
from split_helpers import helpers_of


class TestSymbols(helpers_of(_src.TestSymbols)):
    # Parametrized over both formats: written in test_symbol_pattern.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_V_is_the_open_chevron = _src.TestSymbols.test_V_is_the_open_chevron
    test_a_schemes_point_and_pipe = _src.TestSymbols.test_a_schemes_point_and_pipe
    test_every_symbol_is_twoways_height = _src.TestSymbols.test_every_symbol_is_twoways_height
    test_non_stata_names_note = _src.TestSymbols.test_non_stata_names_note
    test_pipe_is_vertical = _src.TestSymbols.test_pipe_is_vertical
    test_pipe_keeps_msangle = _src.TestSymbols.test_pipe_keeps_msangle
    test_point_is_one_pixel = _src.TestSymbols.test_point_is_one_pixel
    test_shorthands_are_small = _src.TestSymbols.test_shorthands_are_small
