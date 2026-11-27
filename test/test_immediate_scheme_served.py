"""The served application's tests of test_immediate_scheme.py.

Split from test_immediate_scheme.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_immediate_scheme.py.
"""
import pytest  # noqa: F401

import test_immediate_scheme as _src
from split_helpers import helpers_of
from test_immediate_scheme import (  # noqa: F401
    IMMEDIATE, dr)


class TestAnIncludeNoteIsPrintedOncePerBuild(helpers_of(_src.TestAnIncludeNoteIsPrintedOncePerBuild)):
    def test_the_served_builder_notes_each_include_once(self, wd):
        import warnings
        spec, data = self._write(wd, dict(IMMEDIATE, scheme="b2inc"),
                                 {"scheme": "b2inc"})
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            dr.ServerAppBuilder(spec, data).build(str(wd / "app.py"))
        said = [str(w.message) for w in caught]
        assert self._count(said) == (1, 1), said
