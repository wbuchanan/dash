"""The served application's tests of test_served_env.py.

Split from test_served_env.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_env.py.
"""
import pytest  # noqa: F401

import test_served_env as _src
from split_helpers import helpers_of
from test_served_env import (  # noqa: F401
    Document, _FIELDS, _Proc, _REFUSAL, _app_cmd, _dash_ado_version,
    _env, _free_port, _status, app_ns, app_path, health, re, subprocess,
    warnings)


# ===========================================================================
class TestBokehResources:
    def test_cdn_is_refused_with_exit_2(self, app_path):
        r = subprocess.run(_app_cmd(app_path, _free_port()),
                           env=_env(BOKEH_RESOURCES="cdn"),
                           stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=60)
        out = r.stdout + r.stderr
        assert r.returncode == 2, out
        assert _REFUSAL in out
        assert "preparing the dashboard" not in out

    def test_the_value_is_shown_printable_and_bounded(self, app_path):
        r = subprocess.run(_app_cmd(app_path, _free_port()),
                           env=_env(BOKEH_RESOURCES="x\ty" + "z" * 80),
                           stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=60)
        out = r.stdout + r.stderr
        assert r.returncode == 2
        shown = re.search(r"is set to '([^']*)'", out).group(1)
        assert len(shown) == 40 and "\t" not in shown

    @pytest.mark.parametrize("mode", ["server", "inline"])
    def test_server_and_inline_pass(self, app_path, mode):
        port = _free_port()
        with _Proc(_app_cmd(app_path, port), env=_env(BOKEH_RESOURCES=mode),
                   port=port) as app:
            assert _status("http://127.0.0.1:%d/health" % port)[0] == 200
        assert "BOKEH_RESOURCES" not in app.said()


class TestBundleNote(helpers_of(_src.TestBundleNote)):
    def test_dev_prints_once_served(self, app_ns, monkeypatch):
        monkeypatch.setenv("BOKEH_DEV", "yes")
        app_ns["_DASH_STATE"].bundle_noted = False
        with warnings.catch_warnings(record=True) as got:
            warnings.simplefilter("always")
            for _ in range(2):
                app_ns["make_document"](Document())
        said = [str(w.message) for w in got
                if "BOKEH_DEV is set" in str(w.message)]
        assert len(said) == 1


class TestHealth(helpers_of(_src.TestHealth)):
    def test_fields(self, health):
        import bokeh
        got, headers = health
        assert got["status"] == "ok"
        assert re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", got["timestamp"])
        assert got["sessions"] == 0
        assert got["max_sessions"] == 7
        assert got["bokeh"] == bokeh.__version__
        assert got["dash"] == _dash_ado_version()
        assert isinstance(got["uptime_s"], int) and got["uptime_s"] >= 0
        assert headers["Content-Type"].startswith("application/json")

    def test_no_extra_fields(self, health):
        assert set(health[0]) == _FIELDS
