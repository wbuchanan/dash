"""The served application's tests of test_older_spellings.py.

Split from test_older_spellings.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_older_spellings.py.
"""
import pytest  # noqa: F401

import test_older_spellings as _src


# Parametrized over both formats: written in test_older_spellings.py, whose rows here are
# the served application's (conftest._served_twin_rows).
test_alias_draws_its_target = _src.test_alias_draws_its_target
