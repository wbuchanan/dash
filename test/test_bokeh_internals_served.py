"""The served application's tests of test_bokeh_internals.py.

Split from test_bokeh_internals.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_bokeh_internals.py.
"""
import pytest  # noqa: F401

import test_bokeh_internals as _src
from split_helpers import helpers_of
from test_bokeh_internals import (  # noqa: F401
    AuthProvider, KEY, Markup, PROBE, _WITHOUT, _boot, _without, app,
    bk_token, bk_util, bokeh, curdoc, dr, load_app, os, subprocess, sys,
    warnings)


class TestTheTemplateFailsClosed(helpers_of(_src.TestTheTemplateFailsClosed)):
    def test_a_template_without_the_blocks_is_refused(self, monkeypatch):
        for block in _WITHOUT:
            monkeypatch.setattr(bokeh.core.templates, "FILE",
                                _without(block))
            with pytest.raises(RuntimeError) as err:
                dr._dash_served_template()
            msg = str(err.value)
            for word in (block, "Content-Security-Policy", bokeh.__version__,
                         "dash_setup"):
                assert word in msg, (block, msg)

    def test_the_probe_page_is_counted(self, monkeypatch):
        dr._dash_check_served_template()
        body = '<script nonce="N">var s = "<script>";</script>'
        assert dr._dash_unsigned_scripts(body, "N") == 0
        assert dr._dash_unsigned_scripts(body + "<script>x()</script>",
                                         "N") == 1
        own = dr._dash_nonce_scripts
        for name, patch in (
                ("unsigned", lambda m, nonce: own(m, nonce).replace(
                    ' nonce="%s"' % nonce, "")),
                ("two policies", lambda m, nonce: own(m, nonce) + Markup(
                    '<meta http-equiv="Content-Security-Policy" '
                    'content="x">'))):
            monkeypatch.setattr(dr, "_dash_nonce_scripts", patch)
            with pytest.raises(RuntimeError) as err:
                dr._dash_check_served_template()
            assert "dash_setup" in str(err.value), name
            monkeypatch.setattr(dr, "_dash_nonce_scripts", own)

    def test_bokeh_serve_refuses_the_session(self, app, monkeypatch):
        monkeypatch.setattr(bokeh.core.templates, "FILE",
                            _without("preamble"))
        try:
            with warnings.catch_warnings():
                with pytest.raises(RuntimeError) as err:
                    load_app(app, "bokeh_app_t")
        finally:
            curdoc().clear()
            sys.modules.pop("_dash_app_notes", None)
        assert "preamble" in str(err.value)
        assert curdoc().roots == []


class TestTheOriginCheckFailsClosed(helpers_of(_src.TestTheOriginCheckFailsClosed)):
    def test_a_missing_matcher_is_a_named_error(self, monkeypatch):
        monkeypatch.delattr(bk_util, "match_host")
        with pytest.raises(RuntimeError) as err:
            dr._dash_harden_origin_check()
        assert "match_host" in str(err.value)
        assert "dash_setup" in str(err.value)

    def test_bokeh_serve_hardens_the_origin_check(self, app, monkeypatch):
        """Q-41.1: the bokeh-serve branch hardens too, idempotently."""
        def lenient(host, pattern):
            return host.split(".")[0].split(":")[0] == \
                pattern.split(":")[0]
        monkeypatch.setattr(bk_util, "match_host", lenient)
        assert bk_util.check_allowlist(*PROBE)
        try:
            with warnings.catch_warnings():
                load_app(app, "bokeh_app_o")
                assert not bk_util.check_allowlist(*PROBE)
                load_app(app, "bokeh_app_p")
        finally:
            curdoc().clear()
            sys.modules.pop("_dash_app_notes", None)
        assert not bk_util.check_allowlist(*PROBE)

    def test_a_matcher_the_handler_ignores_is_refused(self, monkeypatch):
        monkeypatch.setattr(bk_util, "match_host", bk_util.match_host)
        monkeypatch.setattr(bk_util, "check_allowlist",
                            lambda host, allow: any(
                                host.startswith(a.split(":")[0])
                                for a in allow))
        with pytest.raises(RuntimeError) as err:
            dr._dash_harden_origin_check()
        assert "dash_setup" in str(err.value)

    def test_the_real_bokeh_passes(self, monkeypatch):
        """Guard: the real Bokeh ends with the probe refused; the return
        value is whether its own matcher was lenient (3.8 True, 3.9
        False)."""
        monkeypatch.setattr(bk_util, "match_host", bk_util.match_host)
        lenient = bk_util.match_host("localhost.dash-origin-check.invalid:1",
                                     "localhost:1")
        assert dr._dash_harden_origin_check() is bool(lenient)
        assert not bk_util.check_allowlist(*PROBE)


class TestTheKeyCheckFailsClosed(helpers_of(_src.TestTheKeyCheckFailsClosed)):
    def test_a_renamed_hook_is_a_named_error(self, monkeypatch):
        monkeypatch.setattr(AuthProvider, "get_user_async",
                            lambda self: None)
        with pytest.raises(RuntimeError) as err:
            dr._dash_token_auth(KEY)
        assert "get_user_async" in str(err.value)
        assert "dash_setup" in str(err.value)

    def test_a_changed_token_layout_is_a_named_error(self, monkeypatch):
        def no_payload(*a, **k):
            raise ImportError("moved")
        for name, value in (("get_token_payload", no_payload),
                            ("generate_jwt_token", lambda *a, **k: "e30.e30.x")):
            with monkeypatch.context() as m:
                m.setattr(bk_token, name, value)
                with pytest.raises(RuntimeError) as err:
                    dr._dash_token_auth(KEY)
            assert "token's layout" in str(err.value), name
        assert dr._dash_check_auth_internals() is None

    @pytest.mark.serve
    def test_the_launcher_stops_with_the_message(self, app, tmp_path):
        """python app.py: a changed template or hook stops the server
        before it listens, exit status 2, one message."""
        from server_serves_helpers import _free_port
        from serve_token_probe import TEST_TOKEN
        patches = {
            "preamble": "bokeh.core.templates.FILE = bokeh.core.templates."
                        "FILE.environment.from_string(%r)"
                        % _WITHOUT["preamble"],
            "get_user_async": "AuthProvider.get_user_async = "
                              "lambda self: None"}
        for word, patch in patches.items():
            p = subprocess.Popen(
                [sys.executable, _boot(tmp_path, app, patch), "--port",
                 str(_free_port())], stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True,
                env=dict(os.environ, DASH_SERVE_TOKEN=TEST_TOKEN))
            try:
                out, err = p.communicate(timeout=60)
            except subprocess.TimeoutExpired:
                p.kill()
                out, err = p.communicate()
            assert p.returncode == 2, (word, p.returncode, err[-2000:])
            assert word in err and "dash_setup" in err, (word, err[-2000:])
            assert "running" not in (out + err).lower(), word


class TestTheInternalsList(helpers_of(_src.TestTheInternalsList)):
    def test_the_app_runs_the_guards(self, app):
        with open(app, encoding="utf-8") as fh:
            src = fh.read()
        launch = src.index("def _dash_server_app(")
        server = src.index("    _dash_srv = Server(", launch)
        assert "    _dash_check_served_template()" in src[launch:server]
        branch = src.index("if __name__ != '__main__':")
        assert src[branch:src.index("make_document(curdoc())", branch)] == (
            "if __name__ != '__main__':\n"
            "    _dash_check_served_template()\n"
            "    _dash_harden_origin_check()\n\n"
            # WP-32 H3: a bokeh serve session locks the library warnings.
            "# A bokeh serve session: the process serves (WP-32).\n"
            "if __name__ != '__main__' and not _DASH_TRIAL and \\\n"
            "        getattr(curdoc(), 'session_context', None) is not None:\n"
            "    _dash_lock_library_warnings()\n"
            "if __name__ != '__main__':\n    ")
        try:
            mod = load_app(app, "dash_bki_app")
        finally:
            curdoc().clear()
        assert mod._DASH_BOKEH_INTERNALS == dr._DASH_BOKEH_INTERNALS
        assert callable(mod._dash_check_auth_internals)
