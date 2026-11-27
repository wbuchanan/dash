"""The served application's tests of test_axis_look_options.py.

Split from test_axis_look_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_axis_look_options.py.
"""
import pytest  # noqa: F401

import test_axis_look_options as _src
from split_helpers import helpers_of


class TestAlternate(helpers_of(_src.TestAlternate)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_altgap = _src.TestAlternate.test_altgap
    test_the_twin_is_not_finished = _src.TestAlternate.test_the_twin_is_not_finished
    test_twin = _src.TestAlternate.test_twin


class TestDoubleHash(helpers_of(_src.TestDoubleHash)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_label = _src.TestDoubleHash.test_label


class TestGridLook(helpers_of(_src.TestGridLook)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_custom_is_silent = _src.TestGridLook.test_custom_is_silent
    test_each = _src.TestGridLook.test_each
    test_end_lines = _src.TestGridLook.test_end_lines
    test_glcolor_leaves_the_grid_off = _src.TestGridLook.test_glcolor_leaves_the_grid_off
    test_nogextend_is_drawn = _src.TestGridLook.test_nogextend_is_drawn


class TestLabelLook(helpers_of(_src.TestLabelLook)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_alignment = _src.TestLabelLook.test_alignment
    test_justification = _src.TestLabelLook.test_justification
    test_labgap = _src.TestLabelLook.test_labgap


class TestMinmax(helpers_of(_src.TestMinmax)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_layer = _src.TestMinmax.test_every_layer


class TestSilentWhenHonoured(helpers_of(_src.TestSilentWhenHonoured)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_warning = _src.TestSilentWhenHonoured.test_no_warning


class TestTickLook(helpers_of(_src.TestTickLook)):
    # Parametrized over both formats: written in test_axis_look_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_major = _src.TestTickLook.test_major
    test_minor_via_xtick = _src.TestTickLook.test_minor_via_xtick
