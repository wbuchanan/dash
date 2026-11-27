"""The served application's tests of test_style_files.py.

Split from test_style_files.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_style_files.py.
"""
import pytest  # noqa: F401

import test_style_files as _src
from split_helpers import helpers_of


class TestBothModesReadTheSameFile(helpers_of(_src.TestBothModesReadTheSameFile)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_paths = _src.TestBothModesReadTheSameFile.test_paths
    test_served_without_files_draws_embedded_rows = _src.TestBothModesReadTheSameFile.test_served_without_files_draws_embedded_rows


class TestDefaultSeriesDirectives(helpers_of(_src.TestDefaultSeriesDirectives)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_nosuch_is_noted = _src.TestDefaultSeriesDirectives.test_nosuch_is_noted
    test_p1_reaches_the_connecting_line_only = _src.TestDefaultSeriesDirectives.test_p1_reaches_the_connecting_line_only
    test_p1area_shade = _src.TestDefaultSeriesDirectives.test_p1area_shade
    test_p1line = _src.TestDefaultSeriesDirectives.test_p1line


class TestDirectives(helpers_of(_src.TestDirectives)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_missing_notes_as_twoway = _src.TestDirectives.test_missing_notes_as_twoway
    test_redefines = _src.TestDirectives.test_redefines
    test_shadestyle = _src.TestDirectives.test_shadestyle


class TestEveryKnownNameDraws(helpers_of(_src.TestEveryKnownNameDraws)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_drawn_in_both_modes = _src.TestEveryKnownNameDraws.test_drawn_in_both_modes


class TestStatasOwnKeysTravel(helpers_of(_src.TestStatasOwnKeysTravel)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_line_plot_keeps_its_line = _src.TestStatasOwnKeysTravel.test_a_line_plot_keeps_its_line
    test_the_connecting_line_is_redrawn = _src.TestStatasOwnKeysTravel.test_the_connecting_line_is_redrawn


class TestUserFiles(helpers_of(_src.TestUserFiles)):
    # Parametrized over both formats: written in test_style_files.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_user_seriesstyle = _src.TestUserFiles.test_a_user_seriesstyle
    test_drawn = _src.TestUserFiles.test_drawn
