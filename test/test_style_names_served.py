"""The served application's tests of test_style_names.py.

Split from test_style_names.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_style_names.py.
"""
import pytest  # noqa: F401

import test_style_names as _src
from split_helpers import helpers_of


class TestAGraphsOwnScheme(helpers_of(_src.TestAGraphsOwnScheme)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_a_graphs_own_scheme_reaches_the_style = _src.TestAGraphsOwnScheme.test_a_graphs_own_scheme_reaches_the_style


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_served_style_survives_a_move = _src.TestAfterAFilterMove.test_served_style_survives_a_move


class TestMarkerForms(helpers_of(_src.TestMarkerForms)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_stcolor_mstyle_histogram = _src.TestMarkerForms.test_stcolor_mstyle_histogram


class TestNone(helpers_of(_src.TestNone)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_none_draws_nothing = _src.TestNone.test_none_draws_nothing


class TestPstyleCi(helpers_of(_src.TestPstyleCi)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_stcolor_scatter = _src.TestPstyleCi.test_stcolor_scatter


class TestQuotes(helpers_of(_src.TestQuotes)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_one_pair_of_quotes_is_unwrapped = _src.TestQuotes.test_one_pair_of_quotes_is_unwrapped


class TestSeriesForms(helpers_of(_src.TestSeriesForms)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_stcolor_area_astyle_p3bar = _src.TestSeriesForms.test_stcolor_area_astyle_p3bar


class TestTheNote(helpers_of(_src.TestTheNote)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_known_not_drawn_is_named = _src.TestTheNote.test_known_not_drawn_is_named
    test_twoways_words_once = _src.TestTheNote.test_twoways_words_once


class TestTheTableNames(helpers_of(_src.TestTheTableNames)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s2color_lstyle_refline = _src.TestTheTableNames.test_s2color_lstyle_refline


class TestUnknown(helpers_of(_src.TestUnknown)):
    # Parametrized over both formats: written in test_style_names.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_s1rcolor_lstyle_bogus_is_white = _src.TestUnknown.test_s1rcolor_lstyle_bogus_is_white
    test_the_class_defaults = _src.TestUnknown.test_the_class_defaults
