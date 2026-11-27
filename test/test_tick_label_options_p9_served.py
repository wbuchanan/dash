"""The served application's tests of test_tick_label_options_p9.py.

Split from test_tick_label_options_p9.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_tick_label_options_p9.py.
"""
import pytest  # noqa: F401

import test_tick_label_options_p9 as _src
from split_helpers import helpers_of


class TestCustom(helpers_of(_src.TestCustom)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_add_custom_lab = _src.TestCustom.test_add_custom_lab
    test_full_list_styled = _src.TestCustom.test_full_list_styled
    test_grid_edit_ignored = _src.TestCustom.test_grid_edit_ignored


class TestFormats(helpers_of(_src.TestFormats)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_axis = _src.TestFormats.test_axis


class TestLabelWords(helpers_of(_src.TestLabelWords)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestLabelWords.test_each
    test_minlen = _src.TestLabelWords.test_minlen


class TestNogextend(helpers_of(_src.TestNogextend)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bounds = _src.TestNogextend.test_bounds
    test_js_twin = _src.TestNogextend.test_js_twin


class TestStyleNames(helpers_of(_src.TestStyleNames)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each = _src.TestStyleNames.test_each
    test_grid_and_line_styles = _src.TestStyleNames.test_grid_and_line_styles
    test_labstyle = _src.TestStyleNames.test_labstyle
    test_unknown_name_notes = _src.TestStyleNames.test_unknown_name_notes


class TestTickGrid(helpers_of(_src.TestTickGrid)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_major_style = _src.TestTickGrid.test_major_style


class TestTickLengths(helpers_of(_src.TestTickLengths)):
    # Parametrized over both formats: written in test_tick_label_options_p9.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_two_lengths = _src.TestTickLengths.test_two_lengths
