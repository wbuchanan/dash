"""The served application's tests of test_economist_scheme.py.

Split from test_economist_scheme.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_economist_scheme.py.
"""
import pytest  # noqa: F401

import test_economist_scheme as _src
from test_economist_scheme import (  # noqa: F401  (fixtures of the reused tests)
    wd)
from split_helpers import helpers_of


class TestEconomistWidths(helpers_of(_src.TestEconomistWidths)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_heads_and_markers = _src.TestEconomistWidths.test_heads_and_markers
    test_type = _src.TestEconomistWidths.test_type


class TestTheBandHoldsBoth(helpers_of(_src.TestTheBandHoldsBoth)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheBandHoldsBoth.test_model
    test_pixels = _src.TestTheBandHoldsBoth.test_pixels


class TestTheBandWithoutATitle(helpers_of(_src.TestTheBandWithoutATitle)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheBandWithoutATitle.test_model
    test_pixels = _src.TestTheBandWithoutATitle.test_pixels


class TestTheBandsInset(helpers_of(_src.TestTheBandsInset)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheBandsInset.test_model
    test_pixels = _src.TestTheBandsInset.test_pixels


class TestTheNoteIsPainted(helpers_of(_src.TestTheNoteIsPainted)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheNoteIsPainted.test_model
    test_pixels = _src.TestTheNoteIsPainted.test_pixels


class TestTheSchemesSpan(helpers_of(_src.TestTheSchemesSpan)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheSchemesSpan.test_model
    test_pixels = _src.TestTheSchemesSpan.test_pixels


class TestTheSubtitleRow(helpers_of(_src.TestTheSubtitleRow)):
    # Parametrized over both formats: written in test_economist_scheme.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_model = _src.TestTheSubtitleRow.test_model
    test_pixels = _src.TestTheSubtitleRow.test_pixels
