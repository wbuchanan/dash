"""The served application's tests of test_taxis_options.py.

Split from test_taxis_options.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_taxis_options.py.
"""
import pytest  # noqa: F401

import test_taxis_options as _src
from split_helpers import helpers_of


class TestAMixedAxis(helpers_of(_src.TestAMixedAxis)):
    # Parametrized over both formats: written in test_taxis_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_layers = _src.TestAMixedAxis.test_layers


class TestAfterAFilterMove(helpers_of(_src.TestAfterAFilterMove)):
    # Parametrized over both formats: written in test_taxis_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestAfterAFilterMove.test_probe


class TestTheFoldedSpecDrawsAsTwoway(helpers_of(_src.TestTheFoldedSpecDrawsAsTwoway)):
    # Parametrized over both formats: written in test_taxis_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_probe = _src.TestTheFoldedSpecDrawsAsTwoway.test_probe


class TestUnderBy(helpers_of(_src.TestUnderBy)):
    # Parametrized over both formats: written in test_taxis_options.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_each_panel = _src.TestUnderBy.test_each_panel
