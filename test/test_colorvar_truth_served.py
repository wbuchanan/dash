"""The served application's tests of test_colorvar_truth.py.

Split from test_colorvar_truth.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_colorvar_truth.py.
"""
import pytest  # noqa: F401

import test_colorvar_truth as _src
from split_helpers import helpers_of
from test_colorvar_truth import (  # noqa: F401
    COLORVAR_DELIBERATE, _KEY, _colour_results, _drawn_params,
    _key_results, _rows_of, known_problems)


class TestTheKeyAgainstTwoway(helpers_of(_src.TestTheKeyAgainstTwoway)):
    @pytest.mark.batch
    @pytest.mark.parametrize("pid", _drawn_params())
    def test_served(self, pid):
        assert known_problems(_key_results("served", pid), _rows_of(pid, _KEY),
                              "colorvar",
                              deliberate=COLORVAR_DELIBERATE) == []


class TestEveryTypeColours(helpers_of(_src.TestEveryTypeColours)):
    @pytest.mark.batch
    @pytest.mark.parametrize("pid", _drawn_params())
    def test_served(self, pid):
        assert known_problems(_colour_results("served", pid),
                              _rows_of(pid, ("colours",)), "colorvar",
                              deliberate=COLORVAR_DELIBERATE) == []
