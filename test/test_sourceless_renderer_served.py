"""The served application's tests of test_sourceless_renderer.py.

Split from test_sourceless_renderer.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_sourceless_renderer.py.
"""
import pytest  # noqa: F401

import test_sourceless_renderer as _src
from split_helpers import helpers_of
from test_sourceless_renderer import (  # noqa: F401
    _app, _digest, _document, dr, exec_app, sourceless, sys)


class TestASourcelessRendererWritesTheApp(helpers_of(_src.TestASourcelessRendererWritesTheApp)):
    def test_the_app_draws_the_same_document(self, sourceless, tmp_path):
        stub = _app(sourceless, tmp_path, "stub")
        text = _app(dr, tmp_path, "text")
        assert "_dash_stub_fn(" in stub.read_text(encoding="utf-8")
        a = _document(stub, "stub")
        b = _document(text, "text")
        assert len(a.roots) == len(b.roots) == 1
        assert _digest(a.roots[0]) == _digest(b.roots[0])

    def test_it_runs_only_under_the_python_that_wrote_it(self, sourceless,
                                                          tmp_path):
        src = _app(sourceless, tmp_path, "ver").read_text(encoding="utf-8")
        assert ("_DASH_STUB_PYTHON = %r" % (tuple(sys.version_info[:2]),)
                in src)
        other = src.replace("_DASH_STUB_PYTHON = %r" % (
            tuple(sys.version_info[:2]),), "_DASH_STUB_PYTHON = (3, 1)", 1)
        with pytest.raises(SystemExit, match="Python 3.1"):
            exec_app(other, "<app>", {"__name__": "_ver_probe"})

    def test_a_renderer_with_its_source_writes_text(self, tmp_path):
        src = _app(dr, tmp_path, "plain").read_text(encoding="utf-8")
        assert "_dash_stub_" not in src
        assert "def _fit_grid(" in src

    def test_a_stub_names_the_globals_its_code_reads(self, sourceless):
        sink = {}
        tok = sourceless._DASH_STUB_SINK.set(sink)
        try:
            line = sourceless._dash_source_of(sourceless._fit_grid)
        finally:
            sourceless._DASH_STUB_SINK.reset(tok)
        assert line.startswith("_fit_grid = _dash_stub_fn(")
        assert "_FIT_GRID" in line  # the scan for constants reads it
