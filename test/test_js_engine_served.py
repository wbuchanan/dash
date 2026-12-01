"""The served application's tests of test_js_engine.py.

Every test here builds or reads the served application, which is
suspended, so this file is not collected unless DASH_SERVED_TESTS=1.  The
engine's own tests are in test_js_engine.py.
"""
import pytest  # noqa: F401

from test_js_engine import dr  # noqa: F401


class TestTheAppsLibrary:
    def test_the_app_reads_its_own_copy(self):
        # BUGS.md "The served app's copy of the engine named a function the
        # app does not carry": the app's reader decompresses its own copy
        # and names nothing the app lacks
        text = "\n".join(dr.ServerAppBuilder._shared_stat_lines())
        start = text.index("def _dash_js_library_text():")
        body = text[start:text.index("\ndef ", start + 10)]
        assert "_dash_js_library_unz(_DASH_JS_LIBRARY_Z)" in body
        assert "_dash_js_library(" not in body
        assert "def _dash_js_library_unz(" in text
