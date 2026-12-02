"""The served application's tests of test_bokeh_window.py.

Split from test_bokeh_window.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bokeh_window.py.
"""
import pytest  # noqa: F401

import test_bokeh_window as _src
from split_helpers import helpers_of

from test_bokeh_window import (  # noqa: F401
    _boot, _notes, app, bokeh, curdoc, dr, load_app, os, subprocess,
    sys, warnings)


class TestTheServedAppChecksAtStart:

    def test_the_app_carries_the_window(self, app):
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        check = src.index("_dash_bk_refuse, _dash_bk_note = _dash_bokeh_check()")
        assert check < src.index("if __name__ != '__main__':")
        try:
            mod = load_app(app, "dash_bkw_app")
        finally:
            curdoc().clear()
        for name in ("_DASH_BOKEH_FLOOR", "_DASH_BOKEH_CEIL",
                     "_DASH_BOKEH_VERIFIED"):
            assert getattr(mod, name) == getattr(dr, name), name
        for v in ("3.7.3", "3.9.1", "3.10.0", "x"):
            assert mod._dash_bokeh_check(v) == dr._dash_bokeh_check(v), v

    @pytest.mark.serve
    def test_python_app_py_below_the_floor_stops(self, app, tmp_path):
        from server_serves_helpers import _free_port
        from serve_token_probe import TEST_TOKEN
        p = subprocess.Popen(
            [sys.executable, _boot(tmp_path, app, "3.7.3"), "--port",
             str(_free_port())], stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
            env=dict(os.environ, DASH_SERVE_TOKEN=TEST_TOKEN))
        try:
            out, err = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
        assert p.returncode == 1, (p.returncode, err[-2000:])
        assert dr._dash_bokeh_check("3.7.3")[0] in err
        assert "running" not in (out + err).lower()

    @pytest.mark.serve
    def test_python_app_py_above_the_window_notes_once_and_serves(
            self, app, tmp_path):
        from server_serves_helpers import _Launched
        srv = _Launched(_boot(tmp_path, app, "3.10.0"))
        with srv:
            assert srv.get("/health")[0] == 200
        out = srv.proc.stdout.read()
        assert len(_notes(out, "3.10.0")) == 1, out[-3000:]

    def test_bokeh_serve_notes_once_and_refuses_below_the_floor(
            self, app, monkeypatch, capsys):
        monkeypatch.delitem(sys.modules, "_dash_app_notes", raising=False)
        monkeypatch.setattr(bokeh, "__version__", "3.10.0")
        try:
            with warnings.catch_warnings():
                load_app(app, "bokeh_app_a")
                curdoc().clear()
                load_app(app, "bokeh_app_b")
        finally:
            curdoc().clear()
            sys.modules.pop("_dash_app_notes", None)
        assert len(_notes(capsys.readouterr().err, "3.10.0")) == 1
        monkeypatch.setattr(bokeh, "__version__", "3.7.3")
        try:
            with warnings.catch_warnings():
                with pytest.raises(RuntimeError) as err:
                    load_app(app, "bokeh_app_c")
            assert str(err.value) == dr._dash_bokeh_check("3.7.3")[0]
            assert curdoc().roots == []
        finally:
            curdoc().clear()
            sys.modules.pop("_dash_app_notes", None)

    def test_dash_serve_prints_the_note_once(self):
        """dash serve's scope records main()'s note in said=, and the
        relay skips the child's line only if it reads back the same text."""
        note = dr._dash_bokeh_check("3.10.0")[1]
        assert dr._dash_relay_kind("(note:  " + note + ")") == (
            "note", note, False)


class TestTheRuntimeCheck(helpers_of(_src.TestTheRuntimeCheck)):
    # Parametrized over both formats: written in test_bokeh_window.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_above_the_window_is_one_note_and_the_page_is_written = _src.TestTheRuntimeCheck.test_above_the_window_is_one_note_and_the_page_is_written
