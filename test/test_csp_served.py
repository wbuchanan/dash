"""The served application's tests of test_csp.py.

Split from test_csp.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_csp.py.
"""
import pytest  # noqa: F401

import test_csp as _src
from split_helpers import helpers_of
from csp_helpers import (
    _assert_headers,
    _assert_no_other_origin,
    _assert_policy,
    _directives,
    _file_context,
    _page_for,
    _script_elements,
    _the_meta_policy)
from test_csp import (
    Document,
    SERVED_META,
    SERVED_META_TEXT,
    SERVED_TEXT,
    STANDALONE_TEXT,
    _assert_first,
    _assert_scripts_carry,
    _assert_served_policy,
    _fetch,
    _free_port,
    _in_own_loop,
    _script_srcs,
    _the_page_nonce,
    app,
    ast,
    bokeh_served,
    dr,
    inspect,
    json,
    launched,
    mimetypes,
    os,
    pages,
    re,
    subprocess,
    sys,
    textwrap)


class TestThePolicyConstants(helpers_of(_src.TestThePolicyConstants)):
    # Flipped (WP-30 P1.29): a hashed and a nonce'd policy, each source in
    # its exact form, admit no other origin either.
    @pytest.mark.parametrize("policy", [
        STANDALONE_TEXT, SERVED_TEXT, SERVED_META_TEXT,
        SERVED_TEXT + "; frame-ancestors 'none'",
        dr._dash_csp_standalone(["A" * 43 + "=", "b+/" * 14 + "c="]),
        dr._dash_csp_served("Nonce_-" * 4)])
    def test_no_policy_admits_another_origin(self, policy):
        _assert_no_other_origin(policy)


class TestTheMetaWriter(helpers_of(_src.TestTheMetaWriter)):
    @pytest.mark.parametrize("policy", [
        STANDALONE_TEXT, SERVED_TEXT, SERVED_META_TEXT,
        dr._DASH_CSP_NO_SCRIPTS,
        dr._dash_csp_standalone(["A" * 43 + "=", "b+/" * 14 + "c="]),
        dr._dash_csp_served("Nonce_-" * 4)])
    def test_every_policy_dash_writes_is_accepted(self, policy):
        assert _the_meta_policy(dr._dash_csp_meta(policy)) == policy


class TestTheEmptyAndRedirectPages(helpers_of(_src.TestTheEmptyAndRedirectPages)):
    def test_the_redirect_page_runs_nothing(self):
        url = 'http://127.0.0.1:5006/?token=a&b="<x>'
        page = dr._dash_redirect_page(url)
        _assert_policy(_the_meta_policy(page), {"default-src": {"'none'"}})
        assert ('<meta charset="utf-8"><meta http-equiv='
                '"Content-Security-Policy" content="default-src \'none\'">'
                in page)
        assert '<meta name="referrer" content="no-referrer">' in page
        assert "<x>" not in page and "&lt;x&gt;" in page
        assert _script_elements(page) == []


class TestTheNonce(helpers_of(_src.TestTheNonce)):
    def test_a_nonce_is_fresh_and_urlsafe(self):
        a, b = dr._dash_new_nonce(), dr._dash_new_nonce()
        assert a != b
        for n in (a, b):
            assert re.fullmatch(r"[A-Za-z0-9_-]{24}", n), n

    def test_the_served_policy_names_the_nonce_and_no_unsafe_inline(self):
        n = "Ab0_-" * 4 + "Zz9_"
        policy = dr._dash_csp_served(n)
        src = _directives(policy)["script-src"]
        assert src == ["'nonce-%s'" % n, "'unsafe-eval'"]
        assert "'unsafe-inline'" not in src
        _assert_policy(policy, dict(SERVED_META, **{"script-src": {
            "'nonce-%s'" % n, "'unsafe-eval'"}}))
        _assert_no_other_origin(policy)
        assert _the_meta_policy(dr._dash_csp_meta(policy)) == policy
        for bad in ("abc", "a" * 65, 'x"y' * 8, "{{x}}" * 5, "a b" * 8,
                    "é" * 24):
            with pytest.raises(ValueError):
                dr._dash_csp_served(bad)
        with pytest.raises(TypeError):
            dr._dash_csp_served(None)


class TestTheServedTemplate(helpers_of(_src.TestTheServedTemplate)):
    def test_only_script_elements_get_the_nonce(self):
        """Each script element's opening tag gains the nonce; a script's
        body is never edited, even where it holds the text of a tag (an
        INLINE bundle does: bokeh-tables.min.js twice, measured), and
        escaped text that only spells a tag gets nothing."""
        n = "Nonce_" * 4
        ctx = _file_context()
        ctx["title"] = "</title><script>alert(1)</script>"
        ctx["plot_script"] = (
            '<script>var s = "<script>";</script>\n'
            '<script type="application/json" id="d">'
            '{"t": "&lt;script&gt;"}</script>')
        page = dr._dash_served_template(n).render(ctx)
        _assert_scripts_carry(page, n)
        assert len(_script_elements(page)) == 3
        assert 'var s = "<script>";' in page
        assert "&lt;/title&gt;&lt;script&gt;alert(1)" in page
        assert page.count('nonce="%s"' % n) == 3
        assert _the_page_nonce(page) == n

        from bokeh.embed import file_html
        from bokeh.plotting import figure
        from bokeh.resources import INLINE
        fig = figure()
        fig.scatter([1, 2], [3, 4])
        page = file_html(fig, INLINE, "t", template=dr._dash_served_template(n))
        _assert_scripts_carry(page, n)
        assert len(_script_elements(page)) >= 3
        assert _the_page_nonce(page) == n

    def test_a_bad_nonce_is_refused(self):
        with pytest.raises(ValueError):
            dr._dash_served_template("bad")

    def test_it_is_bokehs_page_plus_the_two_metas(self):
        """WP-28 E14: the preamble carries the viewport meta too, after the
        CSP meta.  Rewritten (WP-30 P1.29): the template also gives every
        script element the page's nonce; stripping the two metas and every
        ` nonce="N"` leaves Bokeh's own page, byte for byte."""
        from bokeh.core.templates import FILE
        n = "Nonce_-" * 4
        ctx = _file_context()
        ours = dr._dash_served_template(n).render(ctx)
        theirs = FILE.render(ctx)
        meta = dr._dash_csp_meta(dr._dash_csp_served(n))
        viewport = dr._DASH_VIEWPORT_META
        assert ours.count(meta) == 1
        assert ours.count(viewport) == 1
        assert ours.count(' nonce="%s"' % n) == len(_script_elements(ours))
        stripped = re.sub(r"[ \t]*" + re.escape(meta) + r"\n?", "", ours,
                          count=1)
        stripped = re.sub(r"[ \t]*" + re.escape(viewport) + r"\n?", "",
                          stripped, count=1)
        stripped = stripped.replace(' nonce="%s"' % n, "")
        assert stripped == theirs, (
            "the template changed more of Bokeh's page than its preamble "
            "and its scripts' nonce")

    def test_the_policy_is_in_the_head_ahead_of_everything(self):
        page = dr._dash_served_template().render(_file_context())
        assert page.index("Content-Security-Policy") < page.index("</head>")
        _assert_first(page, "served template")
        # Flipped (WP-30 P1.29): the meta's policy names the page's nonce.
        _assert_served_policy(page)

    def test_it_names_its_base_itself(self):
        """Bokeh passes ``base`` today; the template does not depend on it."""
        ctx = _file_context()
        del ctx["base"]
        page = dr._dash_served_template().render(ctx)
        # Flipped (WP-30 P1.29): the meta's policy names the page's nonce.
        _assert_served_policy(page)


class TestTheServedApp(helpers_of(_src.TestTheServedApp)):
    def test_the_source_defines_the_policy_constants(self, app):
        """Copied through ServerAppBuilder's constant list: a name missing
        from it would be a NameError in the served app."""
        assigned = {}
        for node in ast.parse(app.src).body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)):
                assigned.setdefault(node.targets[0].id, []).append(node.value)
        for name in ("_DASH_CSP_SERVED", "_DASH_SECURITY_HEADERS",
                     "_DASH_CSP_SERVED_META", "_DASH_CSP_NO_SCRIPTS"):
            values = assigned.get(name, [])
            assert len(values) == 1, f"{name} is assigned {len(values)} times"
            assert ast.literal_eval(values[0]) == getattr(dr, name), name
            assert app.ns[name] == getattr(dr, name), name

    @pytest.mark.parametrize("name", ["_dash_csp_meta",
                                      "_dash_served_template",
                                      "_dash_server_transforms",
                                      "_dash_new_nonce", "_dash_csp_served",
                                      "_dash_nonce_scripts"])
    def test_the_helpers_are_the_renderers_own_text(self, app, name):
        """A structural guard, deliberately: the app carries each helper
        once, as the renderer's own text -- which is what lets the tests
        that run the renderer's copies certify the app's."""
        defs = [n for n in ast.parse(app.src).body
                if isinstance(n, ast.FunctionDef) and n.name == name]
        assert len(defs) == 1, f"{name} is defined {len(defs)} times"
        own = textwrap.dedent(inspect.getsource(getattr(dr, name))).strip()
        assert own in app.src, f"{name} in the app is not the renderer's text"

    def test_make_document_sets_the_template(self, app):
        doc = Document()
        app.ns["make_document"](doc)
        assert doc.roots, "make_document built nothing"
        page = _page_for(doc)
        # Flipped (WP-30 P1.29): the meta's policy names the page's nonce.
        _assert_served_policy(page)
        _assert_first(page, "served page")
        assert "<title>CSP Dashboard</title>" in page

    def test_a_refused_session_is_served_under_the_policy_too(self, app,
                                                              monkeypatch):
        """The template is set before the rate limit is checked, so the
        429 page is no exception."""
        class _Refuse:
            def is_allowed(self, key):
                return False

        monkeypatch.setitem(app.ns, "_SESSION_LIMITER", _Refuse())
        doc = Document()
        app.ns["make_document"](doc)
        assert any("429" in (getattr(r, "text", "") or "")
                   for r in doc.roots), doc.roots
        # Flipped (WP-30 P1.29): the refused page is nonce'd too.
        _assert_served_policy(_page_for(doc))

    def test_each_document_gets_its_own_nonce(self, app):
        """One make_document call per session, one page per session: each
        page's scripts carry the nonce its own policy names."""
        pages = []
        for _ in range(2):
            doc = Document()
            app.ns["make_document"](doc)
            pages.append(_page_for(doc))
        nonces = [_the_page_nonce(p) for p in pages]
        assert nonces[0] != nonces[1]
        for page, n in zip(pages, nonces):
            _assert_scripts_carry(page, n)
            assert "'unsafe-inline'" not in _directives(
                _the_meta_policy(page))["script-src"]


class TestTheHeaderTransform(helpers_of(_src.TestTheHeaderTransform)):
    def test_it_sets_the_four_headers(self):
        from tornado.httputil import HTTPHeaders
        h = HTTPHeaders({"Content-Type": "text/html; charset=UTF-8"})
        status, out, chunk = self._transform()(None).transform_first_chunk(
            200, h, b"<html></html>", True)
        assert (status, chunk) == (200, b"<html></html>")
        assert out["Content-Type"] == "text/html; charset=UTF-8"
        for name, value in dr._DASH_SECURITY_HEADERS:
            assert out.get_list(name) == [value], name

    def test_it_replaces_a_value_a_handler_set(self):
        from tornado.httputil import HTTPHeaders
        h = HTTPHeaders()
        h.add("X-Frame-Options", "SAMEORIGIN")
        h.add("Content-Security-Policy", "default-src *")
        _, out, _ = self._transform()(None).transform_first_chunk(
            200, h, b"", True)
        assert out.get_list("X-Frame-Options") == ["DENY"]
        assert out.get_list("Content-Security-Policy") == [
            dict(dr._DASH_SECURITY_HEADERS)["Content-Security-Policy"]]

    def test_it_leaves_the_status_and_later_chunks_alone(self):
        from tornado.httputil import HTTPHeaders
        t = self._transform()(None)
        assert t.transform_first_chunk(404, HTTPHeaders(), b"x", False)[0] \
            == 404
        assert t.transform_chunk(b"more", False) == b"more"

    @pytest.mark.parametrize("settings", [
        {}, {"compress_response": True}, {"gzip": True},
        {"compress_response": False}, None])
    def test_tornados_own_transforms_are_kept(self, settings):
        """Given ``transforms=``, Tornado adds none of its own; left alone it
        adds GZipContentEncoding when compress_response (or gzip) is set.
        The list keeps exactly what Tornado would have had, then adds one."""
        from tornado.web import Application, OutputTransform
        got = dr._dash_server_transforms(settings)
        assert got[:-1] == Application(**(settings or {})).transforms
        assert issubclass(got[-1], OutputTransform)


class TestTheLauncherServer(helpers_of(_src.TestTheLauncherServer)):
    def test_the_transforms_reach_tornado(self, app):
        """``Server`` hands ``transforms=`` through ``BokehTornado`` to
        ``tornado.web.Application``, whose list is what every response
        passes through."""
        def build():
            srv = app.ns["_dash_server_app"](port=_free_port())
            try:
                return list(srv._tornado.transforms), dict(srv._tornado.settings)
            finally:
                srv.stop()

        transforms, settings = _in_own_loop(build)
        assert not settings.get("compress_response")
        assert not settings.get("gzip")
        assert [t.__name__ for t in transforms] == [
            t.__name__ for t in app.ns["_dash_server_transforms"](settings)]
        assert len(transforms) == 1

    def test_it_pins_the_script_and_style_types(self, app):
        """nosniff makes a browser refuse a script or stylesheet served under
        any other type, and Tornado types /static with ``mimetypes`` --
        which on Windows reads the registry, where ``.js`` is sometimes
        ``text/plain``.  That registry is simulated here."""
        try:
            mimetypes.add_type("text/plain", ".js")
            mimetypes.add_type("text/plain", ".css")
            assert mimetypes.guess_type("bokeh.min.js")[0] == "text/plain"
            _in_own_loop(
                lambda: app.ns["_dash_server_app"](port=_free_port()).stop())
            assert mimetypes.guess_type("bokeh.min.js")[0] == \
                "text/javascript"
            assert mimetypes.guess_type("bokeh.css")[0] == "text/css"
        finally:
            mimetypes.init()

    def test_help_still_works(self, app):
        r = subprocess.run([sys.executable, app.path, "--help"],
                           capture_output=True, text=True, timeout=180,
                           cwd=os.path.dirname(app.path))
        assert r.returncode == 0, r.stderr[-2000:]
        assert "usage:" in r.stdout and "--port" in r.stdout


# One worker for the class, so the module's launched server starts
# once, not once per worker its tests land on (WP-30 test
# performance A4; measured 07oct2026: 0.95 s on six).
@pytest.mark.xdist_group(name="csp-launched")
@pytest.mark.serve
class TestThePythonLauncherServes:

    def test_the_page_carries_the_meta(self, launched):
        status, _, page = _fetch(launched, "/")
        assert status == 200
        assert "CSP Launcher" in page
        # Flipped (WP-30 P1.29): the meta's policy names the page's nonce.
        _assert_served_policy(page)
        _assert_first(page, "launcher page")

    def test_the_page_carries_the_headers(self, launched):
        _, headers, _ = _fetch(launched, "/")
        _assert_headers(headers, "/")

    def test_every_script_carries_the_pages_nonce(self, launched):
        """Two GETs, two sessions, two nonces; the header policy, which
        cannot know them, is unchanged (A99)."""
        _, headers, first = _fetch(launched, "/")
        _, _, second = _fetch(launched, "/")
        n1, n2 = _the_page_nonce(first), _the_page_nonce(second)
        assert n1 != n2
        _assert_scripts_carry(first, n1)
        _assert_scripts_carry(second, n2)
        _assert_headers(headers, "/")

    def test_health_carries_the_headers(self, launched):
        status, headers, body = _fetch(launched, "/health")
        assert status == 200 and json.loads(body)["status"] == "ok"
        _assert_headers(headers, "/health")

    def test_a_missing_page_carries_the_headers(self, launched):
        status, headers, _ = _fetch(launched, "/no-such-page")
        assert status == 404
        _assert_headers(headers, "404")

    def test_the_websocket_still_opens(self, launched):
        """The transform runs on the websocket handshake's response as well;
        a session must still open and deliver the whole document."""
        from bokeh.client import pull_session
        # Flipped (WP-29 P0.12a): the session carries the dashboard's key.
        session = pull_session(url=launched.url("/", token=False),
                               arguments={"token": launched.token})
        try:
            assert list(session.document.roots), "the session is empty"
            assert session.document.title == "CSP Launcher"
        finally:
            session.close()

    def test_bokehjs_is_same_origin_and_typed_as_script(self, launched):
        """'self' covers BokehJS only if the page asks for it by a path on
        this server; nosniff lets it run only if it is typed as script."""
        _, _, page = _fetch(launched, "/")
        srcs = _script_srcs(page)
        assert srcs, "the page loads no script from the server"
        for src in srcs:
            assert src.startswith("/") and not src.startswith("//"), (
                f"{src!r} is not a path on this server; 'self' may not "
                f"cover it")
        status, headers, _ = _fetch(launched, srcs[0])
        assert status == 200
        assert headers.get_content_type() in (
            "text/javascript", "application/javascript"), (
            headers.get_content_type())
        _assert_headers(headers, srcs[0])


# One worker for the class, so the module's bokeh serve process
# starts once, not once per worker its tests land on (WP-30 test
# performance A4; measured 07oct2026: 1.1 s on four).
@pytest.mark.xdist_group(name="csp-bokeh-served")
@pytest.mark.serve
class TestBokehServeServes:

    def test_the_page_carries_the_meta(self, bokeh_served):
        status, _, page = _fetch(bokeh_served, "/app")
        assert status == 200
        # Flipped (WP-30 P1.29): the meta's policy names the page's nonce.
        _assert_served_policy(page)
        _assert_first(page, "bokeh serve page")

    def test_its_scripts_are_same_origin(self, bokeh_served):
        _, _, page = _fetch(bokeh_served, "/app")
        srcs = _script_srcs(page)
        assert srcs
        assert all(s.startswith("/") and not s.startswith("//")
                   for s in srcs), srcs

    def test_every_script_carries_the_pages_nonce(self, bokeh_served):
        _, _, first = _fetch(bokeh_served, "/app")
        _, _, second = _fetch(bokeh_served, "/app")
        n1, n2 = _the_page_nonce(first), _the_page_nonce(second)
        assert n1 != n2
        _assert_scripts_carry(first, n1)
        _assert_scripts_carry(second, n2)

    def test_it_sends_no_security_header(self, bokeh_served):
        """What dash.sthlp says: ``bokeh serve`` owns its responses, so only
        the <meta> applies there.  If Bokeh ever sends a policy of its own,
        this fails and the help is due for a change."""
        _, headers, _ = _fetch(bokeh_served, "/app")
        assert headers.get("Content-Security-Policy") is None
        assert headers.get("X-Frame-Options") is None
