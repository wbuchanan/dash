"""The served application's tests of test_noted_options_drawn.py.

Split from test_noted_options_drawn.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_noted_options_drawn.py.
"""
import pytest  # noqa: F401

import test_noted_options_drawn as _src
from split_helpers import helpers_of


class TestBackMarkers(helpers_of(_src.TestBackMarkers)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_colour_is_the_fill = _src.TestBackMarkers.test_colour_is_the_fill
    test_default_style = _src.TestBackMarkers.test_default_style
    test_drawn_under_the_marker = _src.TestBackMarkers.test_drawn_under_the_marker
    test_hollow = _src.TestBackMarkers.test_hollow
    test_not_drawn = _src.TestBackMarkers.test_not_drawn
    test_not_in_hover_or_legend = _src.TestBackMarkers.test_not_in_hover_or_legend
    test_outline = _src.TestBackMarkers.test_outline
    test_size_as_msize = _src.TestBackMarkers.test_size_as_msize


class TestBarSpan(helpers_of(_src.TestBarSpan)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn = _src.TestBarSpan.test_drawn


class TestContour(helpers_of(_src.TestContour)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_first_word_unquoted = _src.TestContour.test_first_word_unquoted
    test_zvarlabel = _src.TestContour.test_zvarlabel


class TestLabelLayout(helpers_of(_src.TestLabelLayout)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alignment = _src.TestLabelLayout.test_alignment
    test_justification = _src.TestLabelLayout.test_justification
    test_middle_is_the_default = _src.TestLabelLayout.test_middle_is_the_default
    test_unknown_word_noted = _src.TestLabelLayout.test_unknown_word_noted


class TestLabelLayoutRows(helpers_of(_src.TestLabelLayoutRows)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_vposition = _src.TestLabelLayoutRows.test_vposition


class TestNumkeys(helpers_of(_src.TestNumkeys)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_none = _src.TestNumkeys.test_none
    test_three_keys_and_the_next = _src.TestNumkeys.test_three_keys_and_the_next


class TestRouted(helpers_of(_src.TestRouted)):
    # Parametrized over both formats: written in test_noted_options_drawn.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_below = _src.TestRouted.test_below
    test_dot_back_marker_over_the_rows = _src.TestRouted.test_dot_back_marker_over_the_rows
    test_kdensity_omitanymiss = _src.TestRouted.test_kdensity_omitanymiss
    test_lpolyci_omitanymiss = _src.TestRouted.test_lpolyci_omitanymiss
