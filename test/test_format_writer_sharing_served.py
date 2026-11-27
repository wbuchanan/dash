"""The served application's tests of test_format_writer_sharing.py.

Split from test_format_writer_sharing.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_format_writer_sharing.py.
"""
import pytest  # noqa: F401

import test_format_writer_sharing as _src
from split_helpers import helpers_of


class TestOneWriterPerQuadruple(helpers_of(_src.TestOneWriterPerQuadruple)):
    # Parametrized over both formats: written in test_format_writer_sharing.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_no_duplicate_models = _src.TestOneWriterPerQuadruple.test_no_duplicate_models
