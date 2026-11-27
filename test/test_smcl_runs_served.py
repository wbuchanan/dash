"""The served application's tests of test_smcl_runs.py.

Split from test_smcl_runs.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_smcl_runs.py.
"""
import pytest  # noqa: F401

import test_smcl_runs as _src
from split_helpers import helpers_of


class TestHelp(helpers_of(_src.TestHelp)):
    # Parametrized over both formats: written in test_smcl_runs.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_quoted_note_is_dashs = _src.TestHelp.test_quoted_note_is_dashs


class TestRunsDrawn(helpers_of(_src.TestRunsDrawn)):
    # Parametrized over both formats: written in test_smcl_runs.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_marker_label_note = _src.TestRunsDrawn.test_marker_label_note
    test_one_style_with_a_note = _src.TestRunsDrawn.test_one_style_with_a_note
    test_unicode_raised_stays = _src.TestRunsDrawn.test_unicode_raised_stays
