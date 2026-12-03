"""The served application's tests of test_display_format_writer.py.

Split from test_display_format_writer.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_display_format_writer.py.
"""
import pytest  # noqa: F401

import test_display_format_writer as _src
from split_helpers import helpers_of
from test_display_format_writer import (  # noqa: F401
    dr)


class TestJavaScriptTwin(helpers_of(_src.TestJavaScriptTwin)):
    def test_every_shipped_script_defines_dash_fmt_once(self):
        for code in (dr._FILTER_JS, dr._DASH_CSV_SAVED_JS,
                     dr._DASH_CSV_SERVED_JS):
            assert code.count("function dash_fmt(") == 1
        import inspect
        brush = dr._dash_source_of(dr.DashRenderer)
        assert "_DASH_FMT_JS + _helpers + _pctl + _BRUSH_JS" in brush
        served = dr._dash_source_of(dr.ServerAppBuilder)
        assert '"_DASH_FMT_JS"' in served
