"""The served application's tests of test_msangle_mlabstyle.py.

Split from test_msangle_mlabstyle.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_msangle_mlabstyle.py.
"""
import pytest  # noqa: F401

import test_msangle_mlabstyle as _src
from split_helpers import helpers_of


class TestLabelStyle(helpers_of(_src.TestLabelStyle)):
    # Parametrized over both formats: written in test_msangle_mlabstyle.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bogus = _src.TestLabelStyle.test_bogus
    test_drawn = _src.TestLabelStyle.test_drawn


class TestMlalign(helpers_of(_src.TestMlalign)):
    # Parametrized over both formats: written in test_msangle_mlabstyle.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_notes = _src.TestMlalign.test_notes


class TestMsangle(helpers_of(_src.TestMsangle)):
    # Parametrized over both formats: written in test_msangle_mlabstyle.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_bogus_follows_the_fixture = _src.TestMsangle.test_bogus_follows_the_fixture
    test_forty_five_is_45 = _src.TestMsangle.test_forty_five_is_45
