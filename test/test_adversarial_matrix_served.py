"""The served application's tests of test_adversarial_matrix.py.

Split from test_adversarial_matrix.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_adversarial_matrix.py.
"""
import pytest  # noqa: F401

import test_adversarial_matrix as _src
from split_helpers import helpers_of
from adversarial_matrix_helpers import (
    _DF,
    _LiveApp,
    _Req,
    _SCATTER,
    _app_source,
    _health,
    _launcher_said,
    _load_app,
    _session,
    _texts,
    _unthrottled,
    _write_inputs)
from test_adversarial_matrix import (
    ColumnDataSource,
    GridPlot,
    RangeSlider,
    Select,
    _ServerRecorder,
    _grid_cells,
    _holding,
    _page_document,
    _render,
    _three_graph_spec,
    _two_graph_spec,
    _widget,
    argparse,
    ast,
    dr,
    fresh_limiters,
    io,
    json,
    lenient_live_app,
    live_app,
    make_spec,
    os,
    re,
    render_models,
    served_app,
    time,
    tokenize,
    warnings)


class TestIfQualifierExhaustion(helpers_of(_src.TestIfQualifierExhaustion)):
    def test_the_served_app_has_the_same_bound(self, served_app):
        out, msgs, took = self._apply(served_app["_dash_qualified_frame"],
                                      "!" * 600 + "(mpg > 1)")
        assert len(out) == len(_DF)
        assert any("if_expr filter skipped" in m for m in msgs), msgs
        assert served_app["_validate_if_expr"]("~" * 50000 + "mpg",
                                               ["mpg"]) is False


class TestSchemeIncludes(helpers_of(_src.TestSchemeIncludes)):
    def test_scheme_values_reach_the_served_app_only_as_data(self, tmp_path,
                                                            monkeypatch):
        """The scheme travels into the generated app as ``repr`` of its
        property dict: a value carrying Python, JavaScript or a quote must
        come out as a string literal and nothing else -- in the source, and
        when the app runs.

        The source is read token by token, as before.  The app is now also
        RUN -- imported and a session opened -- in the directory the payload
        writes its marker to.  Measured 24sep2026: this test asserted the
        marker absent without ever running the app, and its payload called
        ``os.system('touch_pwned')``, a command that does not exist, so it
        could leave no marker even when executed; an app that spliced the
        carried value into code it runs at import (exec of
        ``['<value>']``) passed it.  The payload now writes the marker from
        Python, and the first assertion shows that it does whenever it is
        executed in the context it is written to break out of.
        """
        monkeypatch.chdir(tmp_path)
        marker = tmp_path / "pwned_marker"
        payload = "x'];open('pwned_marker','w').close()#"
        heading = '"</script><script>alert(1)</script>'
        # The check can see an execution: closed into the list literal it
        # breaks out of, the payload leaves the marker.
        exec("_dash_probe = ['" + payload + "']", {})
        assert marker.exists()
        marker.unlink()
        (tmp_path / "hostile.scheme").write_text(
            "#include s2color\n"
            "color background %s\n"
            "color heading %s\n"
            "color plotregion #abcdef\n" % (payload, heading))
        spec = make_spec([dict(_SCATTER)])
        spec["build_options"]["scheme"] = "hostile"
        src = _app_source(tmp_path, spec)
        ast.parse(src)
        code_only = []
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type not in (tokenize.STRING, tokenize.COMMENT):
                code_only.append(tok.string)
        code = " ".join(code_only)
        assert "_SCHEME_PROPS" in code   # the reader sees the code tokens
        assert "pwned_marker" not in code
        assert "alert(1)" not in code
        assert payload in src  # carried, as a literal
        # Run: the app imported and a session opened, here.
        ns = _load_app(src, "hostile_scheme")
        doc = _session(ns)
        assert not marker.exists(), "a scheme value was executed"
        # The values reached the running app, as the text written ...
        props = ns["_DASH_SCHEME"]._props
        assert props["color background"] == payload
        # WP-28 GAPS2 D1: SchemeParser._scheme_tokens now reads a directive's
        # value as Stata's own scheme.class does -- a leading `"' opens a
        # quoted token, and one left unclosed (as `heading' is here) reads
        # to the end of the line with the opening quote stripped.  The old
        # reader never interpreted quotes at all, so it kept the leading
        # `"' as ordinary text; that was the bug this gap closes, not a
        # security property, so the value is still data either way (the
        # assertions above and below, that nothing executes and nothing
        # reaches the document unescaped, are unchanged and still hold).
        assert props["color heading"] == heading[1:]
        # ... and no model of the served document holds either, where a
        # colour from the same file does reach it (the reader can see it).
        assert _holding(doc, "#abcdef") == [("figure",
                                             "background_fill_color")]
        assert _holding(doc, "pwned_marker") == []
        assert _holding(doc, "alert(1)") == []


class TestAxisLabelBounds(helpers_of(_src.TestAxisLabelBounds)):
    def test_both_modes_share_the_bound(self, served_app):
        spec = served_app["_dash_parse_axis_spec"]("0(0.000001)1000000")
        assert spec["mode"] == "default" and spec["ticks"] == []
        assert served_app["_MAX_AXIS_TICKS"] == dr._MAX_AXIS_TICKS


class TestLayoutGridBound(helpers_of(_src.TestLayoutGridBound)):
    def test_both_modes_are_bounded(self, tmp_path):
        spec = _two_graph_spec("99999 99999")
        sp, dp = _write_inputs(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            saved = dr.DashRenderer(sp, dp)
            served = dr.ServerAppBuilder(sp, dp)
            t0 = time.monotonic()
            html = saved.render()
        assert time.monotonic() - t0 < 30
        assert "<html" in html.lower()
        assert saved.master_spec["build_options"]["layout"] == "auto"
        assert served.spec["build_options"]["layout"] == "auto"
        assert json.loads(served._spec_str)["build_options"]["layout"] == "auto"


class TestALayoutThatCannotBeReadIsReported(helpers_of(_src.TestALayoutThatCannotBeReadIsReported)):
    @pytest.mark.parametrize("layout,spec_of,cells", [
        ("2 0", _two_graph_spec, [(0, 0, "mpg"), (1, 0, "price")]),
        ("0 3", _three_graph_spec,
         [(0, 0, "mpg"), (0, 1, "price"), (0, 2, "foreign")]),
    ])
    def test_a_zero_in_a_grid_is_one_in_both_modes(self, layout, spec_of,
                                                   cells, tmp_path):
        """layout(R C) with a zero in it, read the same way by both modes.

        dash.ado refuses both (its grid form wants each number at least 1),
        so they reach the renderer only in a spec that did not come through
        it.  ``_dash_grid_dims`` reads each 0 as 1: layout(2 0) is 2 x 1 and
        layout(0 3) is 1 x 3.  The served template once read the grid with
        ``int()``, and a check that its source held the text
        ``_dash_grid_dims(layout_opt)`` was all that guarded it -- a reading
        that ignored that call's result passed.  Measured 24sep2026 on such a
        reading: layout(2 0) served an empty grid, no figure placed, and
        layout(0 3) fell through to the automatic 2 x 2 (the third figure at
        row 1, column 0).  layout(0 2) could not tell them apart: the
        automatic grid of two graphs is 1 x 2.  Each mode's own document is
        read: the saved page's embedded one, and a served session's."""
        spec = spec_of(layout)
        page, _msgs = _render(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            served = _session(_load_app(_app_source(tmp_path, spec),
                                        "zero_grid"))
        assert _grid_cells(_page_document(page)) == cells
        assert _grid_cells(served) == cells

    @pytest.mark.parametrize("layout", ["nosuch:1,1", "g1:1,1 nosuch:2,2",
                                        "g1:1,1 junk"])
    def test_both_modes_draw_the_same_grid(self, layout, tmp_path):
        spec = _two_graph_spec(layout)
        sp, dp = _write_inputs(tmp_path, spec)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            saved = dr.DashRenderer(sp, dp)
            render_models(saved)
            src = _app_source(tmp_path, spec)
        rows, cols = saved._compute_grid(
            ["g1", "g2"], saved.master_spec["build_options"]["layout"])
        placed = dr._dash_placement_map(
            saved.master_spec["build_options"]["layout"], {"g1", "g2"})
        doc = _session(_load_app(src, "layout_parity"))
        from bokeh.models import GridPlot
        grids = list(doc.select({"type": GridPlot}))
        assert grids, "the served app drew no grid"
        served_cells = sorted((r, c) for _m, r, c in grids[0].children)
        # The saved page fills its grid in reading order after placing any
        # named item: the served app must put the two figures in the same
        # cells.
        free = [(r, c) for r in range(rows) for c in range(cols)
                if (r, c) not in placed.values()]
        saved_cells = sorted(list(placed.values())
                             + free[:2 - len(placed)])
        assert served_cells == saved_cells, (served_cells, saved_cells,
                                             (rows, cols))


class TestARepeatedLayoutNameIsPlacedOnce(helpers_of(_src.TestARepeatedLayoutNameIsPlacedOnce)):
    def test_the_served_grid_places_it_once(self, tmp_path):
        from bokeh.models import GridBox
        src = _app_source(tmp_path, _two_graph_spec("bs: g1=6 g1=6 g2=6"))
        doc = _session(_load_app(src, "bs_repeat"))
        cells = [c for gb in doc.select({"type": GridBox}) for c in gb.children]
        assert len(cells) == 2


class TestHealthEndpoint(helpers_of(_src.TestHealthEndpoint)):
    def test_the_response_reflects_nothing_from_the_request(self,
                                                            fresh_limiters):
        ns = fresh_limiters.ns
        hostile = "<script>alert(1)</script>\r\nX-Injected: 1"
        status, body = _health(ns, _Req(
            "10.9.9.9", **{"X-Forwarded-For": hostile, "User-Agent": hostile,
                           "Host": hostile, "Referer": hostile}))
        assert status == 200
        doc = json.loads(body)
        # Flipped: {"status", "timestamp"} was the whole answer until WP-31
        # H4 (D-55c) added the load and version fields; none of them comes
        # from the request, which is what this test holds.
        assert set(doc) == {"status", "timestamp", "sessions",
                            "max_sessions", "bokeh", "dash", "uptime_s"}
        assert doc["status"] == "ok"
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ",
                            doc["timestamp"])
        assert "script" not in body and "Injected" not in body

    def test_a_rotating_forged_header_does_not_escape_the_limit(
            self, fresh_limiters):
        """Untrusted, the header is not the key: 700 requests from one peer,
        each with a new forged address, are one client held to 600."""
        ns = fresh_limiters.ns
        statuses = [_health(ns, _Req("10.7.7.7", **{
            "X-Forwarded-For": "198.18.%d.%d" % (i // 256, i % 256)}))[0]
            for i in range(700)]
        assert statuses.count(200) == ns["_HEALTH_LIMIT_RPM"]
        assert statuses[-1] == 429

    def test_trusted_rotating_keys_share_the_first_contact_budget(
            self, fresh_limiters, monkeypatch):
        """Trusted, each forged address is a new key -- and every new key
        is charged to ONE first-contact window, so the cycle gets one
        client's 600: the first 600 answered, the other 900 refused, on a
        clock that stands still.  This asked only for at most 600 answered
        and at least 900 refused, so a first-contact window of 300 -- or of
        none, every trusted client refused -- passed it (24sep2026)."""
        ns = fresh_limiters.ns
        monkeypatch.setitem(ns, "_TRUST_FORWARDED_FOR", True)
        statuses = [_health(ns, _Req("10.7.7.8", **{
            "X-Forwarded-For": "198.18.%d.%d" % (i // 256, i % 256)}))[0]
            for i in range(1500)]
        assert ns["_HEALTH_LIMIT_RPM"] == 600
        assert statuses == [200] * 600 + [429] * 900


class TestSessionOrigin(helpers_of(_src.TestSessionOrigin)):
    def test_the_default_allowlist_is_loopback_on_the_port(self, allowlist):
        assert sorted(allowlist) == ["127.0.0.1:5006", "localhost:5006"]

    # {P} is the live app's port, {Q} the port after it.
    @pytest.mark.serve
    @pytest.mark.parametrize("origin", [
        "http://evil.example:{P}",
        "http://localhost:{P}.evil.example",
        "http://localhost.evil.example:{P}",
        "http://127.0.0.1.nip.io:{P}",
        "http://localhost:{Q}",
        "http://localhost",
        "http://0.0.0.0:{P}",
        "http://[::1]:{P}",
        "null",
        "http://localhost:{P}@evil.example",
        "http://evil.example/#localhost:{P}",
        "http://\u217cocalhost:{P}",          # Roman numeral fifty: a homoglyph
    ])
    def test_a_foreign_origin_is_refused(self, live_app, origin):
        sent = origin.format(P=live_app.port, Q=live_app.port + 1)
        assert live_app.session(sent) == (403, None), sent
        # The same handshake from loopback opens a session: the refusal is
        # the origin check's, not an app that opens none.
        assert live_app.session(
            "http://localhost:%d" % live_app.port) == (101, "ACK")

    @pytest.mark.serve
    @pytest.mark.parametrize("origin", ["http://localhost:{P}",
                                        "http://127.0.0.1:{P}",
                                        "http://LOCALHOST:{P}"])
    def test_loopback_is_accepted(self, live_app, origin):
        sent = origin.format(P=live_app.port)
        assert live_app.session(sent) == (101, "ACK"), sent

    def test_an_operator_origin_is_added_literally(self, served_app,
                                                   monkeypatch):
        _ServerRecorder.calls = []
        monkeypatch.setitem(served_app, "Server", _ServerRecorder)
        served_app["_dash_server_app"](port=5006,
                                       origins=["dash.example.org:5006"])
        (kw,) = _ServerRecorder.calls
        assert "dash.example.org:5006" in kw["allow_websocket_origin"]
        assert "*" not in kw["allow_websocket_origin"]

    @pytest.mark.serve
    def test_bokeh_lets_the_environment_replace_it(self, live_app, tmp_path,
                                                   monkeypatch):
        """Pinned third-party behaviour (BR-20.3): Bokeh's websocket handler
        uses BOKEH_ALLOW_WS_ORIGIN, when it is set, INSTEAD of the app's
        allowlist.  An operator who sets it owns the origin policy.

        What the code promises, read 24sep2026 in bokeh 3.9's
        ``WSHandler.check_origin``: when the setting is non-empty,
        ``allowed_hosts = set(settings.allowed_ws_origin())`` replaces
        ``self.application.websocket_origins`` -- the list the app passed --
        where Bokeh's own ``bokeh serve`` documentation (the docstring of
        bokeh/command/subcommands/serve.py) speaks of "additional hosts".
        So the app is run with the variable naming one origin: that origin
        opens a session, and loopback -- the app's own allowlist -- is
        refused.
        This used to read the setting in the test process and find the
        word ``allowed_ws_origin`` in Bokeh's source; a Bokeh that extended
        the allowlist instead, and a launcher that dropped the variable,
        both passed it (24sep2026)."""
        from bokeh.settings import settings
        monkeypatch.setenv("BOKEH_ALLOW_WS_ORIGIN", "a.example:1,b.example:2")
        assert settings.allowed_ws_origin() == ["a.example:1", "b.example:2"]
        # Without the variable (the class's app): loopback opens a session
        # and the origin about to be allowed is refused -- both answers can
        # be told apart, and the variable is what changes them.
        assert live_app.session(
            "http://evil.example:%d" % live_app.port) == (403, None)
        assert live_app.session(
            "http://localhost:%d" % live_app.port) == (101, "ACK")
        _app_source(tmp_path, make_spec([dict(_SCATTER)]))
        with _LiveApp(os.path.join(str(tmp_path), "app.py"),
                      {"BOKEH_ALLOW_WS_ORIGIN": "evil.example:{port}"}) as app:
            p = app.port
            assert app.session("http://evil.example:%d" % p) == (101, "ACK")
            assert app.session("http://localhost:%d" % p) == (403, None)
            # Tornado 6.6 admits a same-origin handshake (its Origin the
            # Host it was sent to, 127.0.0.1 here) without asking the
            # handler's check_origin, so no Bokeh list is read for it
            # (tornado 6.6.0's release notes; GitHub's runner, 15nov2026).
            # Before 6.6 it is refused like any other origin.
            import tornado
            assert app.session("http://127.0.0.1:%d" % p) == (
                (101, "ACK") if tornado.version_info >= (6, 6)
                else (403, None))
            assert app.session("http://evil.example:%d" % (p + 1)) == (
                403, None)
            said = _launcher_said(app)
        # The launcher verifies the variable at start (CLAUDE.md rule 15)
        # and says what it does, naming what it admits; it used to say
        # nothing, and the page at the address it printed stayed blank
        # (24sep2026).  Looked for by its own "dash: " opening: Bokeh's
        # refusals name the variable and the origin too.  The app without
        # the variable says nothing of it.
        note = [ln for ln in said.splitlines()
                if ln.startswith("dash: BOKEH_ALLOW_WS_ORIGIN")]
        assert len(note) == 1, said
        assert "instead of" in note[0], note
        assert ("evil.example:%d" % p) in note[0], note
        # Under tornado 6.6 it adds that the link's page still opens, which
        # the 127.0.0.1 session above shows.
        same = [ln for ln in said.splitlines()
                if ln.startswith("dash: tornado ")]
        assert same == ([dr._DASH_SAME_ORIGIN_NOTE % tornado.version]
                        if tornado.version_info >= (6, 6) else []), said
        assert "any web site" not in said, said
        assert "dash: BOKEH_ALLOW_WS_ORIGIN" not in _launcher_said(live_app)

    @pytest.mark.serve
    def test_a_star_in_the_environment_is_warned_of(self, tmp_path):
        """BOKEH_ALLOW_WS_ORIGIN=* admits every origin -- Bokeh's rule, the
        operator's to choose (above) -- so any web site the user visits
        while the dashboard runs can open a session with it and read what
        it draws.  The launcher says so, prominently, at start; it said
        nothing (measured 24sep2026)."""
        _app_source(tmp_path, make_spec([dict(_SCATTER)]))
        with _LiveApp(os.path.join(str(tmp_path), "app.py"),
                      {"BOKEH_ALLOW_WS_ORIGIN": "*"}) as app:
            assert app.session("http://attacker.example") == (101, "ACK")
            said = _launcher_said(app)
        assert "dash: BOKEH_ALLOW_WS_ORIGIN" in said, said
        # Flipped (WP-29 P0.12a): the origin check admits every site, but
        # the dashboard's key still keeps their pages out.
        assert "the websocket origin check admits every web site" in said, \
            said

    def test_the_refusal_page_carries_no_request_data(self, fresh_limiters,
                                                      monkeypatch):
        ns = fresh_limiters.ns
        monkeypatch.setitem(ns, "_SESSION_LIMITER", ns["_RateLimiter"](0))
        marker = "<script>alert('xff')</script>"
        doc = _session(ns, _Req("10.66.66.66", **{
            "X-Forwarded-For": marker, "User-Agent": marker}))
        text = _texts(doc)
        assert "429" in text
        assert "10.66.66.66" not in text
        assert "xff" not in text and "<script" not in text


class TestSessionOriginUnderALenientBokeh(helpers_of(_src.TestSessionOriginUnderALenientBokeh)):
    @pytest.mark.serve
    @pytest.mark.parametrize("origin", [
        "http://localhost.evil.example:{P}",
        "http://127.0.0.1.nip.io:{P}",
        "http://127.0.0.1.evil.example:{P}",
        "http://localhost.localhost:{P}",
    ])
    def test_a_host_that_begins_with_an_allowed_one_is_refused(
            self, lenient_live_app, origin):
        sent = origin.format(P=lenient_live_app.port)
        assert lenient_live_app.session(sent) == (403, None), sent
        assert lenient_live_app.session(
            "http://localhost:%d" % lenient_live_app.port) == (101, "ACK")

    @pytest.mark.serve
    def test_the_launcher_says_it_checks_origins_itself(self,
                                                        lenient_live_app):
        said = _launcher_said(lenient_live_app)
        assert "checks each websocket origin label for label" in said, said


class TestTheStrictHostMatcher(helpers_of(_src.TestTheStrictHostMatcher)):
    @pytest.mark.parametrize("host, pattern, want", [
        # Bokeh 3.9's own documented examples.
        ("192.168.0.1:80", "192.168.0.1:80", True),
        ("192.168.0.1:80", "192.168.0.1", True),
        ("192.168.0.1:80", "192.168.0.1:8080", False),
        ("192.168.0.1", "192.168.0.2", False),
        ("192.168.0.1", "192.168.*.*", True),
        ("alice", "alice", True),
        ("alice:80", "alice", True),
        ("alice", "bob", False),
        ("example.com", "example.com.net", False),
        ("example.com.bad.com", "example.com", False),
        ("alice", "*", True),
        ("alice", "*:*", True),
        ("alice:80", "*", True),
        ("alice:80", "*:80", True),
        ("alice:8080", "*:80", False),
        # The hosts Bokeh 3.8 admitted.
        ("localhost.evil.example:5006", "localhost:5006", False),
        ("127.0.0.1.nip.io:5006", "127.0.0.1:5006", False),
        ("localhost.:5006", "localhost:5006", False),
        # Loopback and an IPv6 literal, exactly.
        ("localhost:5006", "localhost:5006", True),
        ("127.0.0.1:5006", "127.0.0.1:5006", True),
        ("[::1]:5006", "[::1]:5006", True),
        ("[::1]:5007", "[::1]:5006", False),
    ])
    def test_a_host_matches_label_for_label(self, host, pattern, want):
        assert dr._dash_strict_match_host(host, pattern) is want

    def test_a_lenient_matcher_is_replaced(self, monkeypatch):
        import bokeh.server.util as bokeh_util

        def lenient(host, pattern):
            return host.split(":")[0].startswith(pattern.split(":")[0])

        monkeypatch.setattr(bokeh_util, "match_host", lenient)
        assert dr._dash_harden_origin_check() is True
        assert bokeh_util.match_host is dr._dash_strict_match_host
        assert not bokeh_util.check_allowlist(
            "localhost.evil.example:5006", ["localhost:5006"])
        assert bokeh_util.check_allowlist("localhost:5006",
                                          ["localhost:5006"])

    def test_a_strict_matcher_is_left_alone(self, monkeypatch):
        import bokeh.server.util as bokeh_util

        def strict(host, pattern):
            return dr._dash_strict_match_host(host, pattern)

        monkeypatch.setattr(bokeh_util, "match_host", strict)
        assert dr._dash_harden_origin_check() is False
        assert bokeh_util.match_host is strict


class TestWidgetValuesFromTheClient(helpers_of(_src.TestWidgetValuesFromTheClient)):
    def test_a_select_value_outside_its_options_raises_nothing(self,
                                                               served_app):
        doc = _session(served_app)
        sel = _widget(doc, Select)
        cb = _unthrottled(sel, "value")
        for v in ("not-an-option", "", "\x00", "9" * 100000, "__all__x"):
            sel.value = v
            cb("value", None, v)
        assert "Mean mpg" in _texts(doc)

    def test_a_range_of_nan_or_inf_raises_nothing(self, served_app):
        doc = _session(served_app)
        rs = _widget(doc, RangeSlider)
        cb = _unthrottled(rs, "value_throttled")
        for v in ((float("nan"), float("nan")), (float("inf"), float("-inf")),
                  (float("-inf"), float("inf")), (1e308, -1e308)):
            rs.value = v
            cb("value_throttled", None, v)
        assert "Mean mpg" in _texts(doc)

    def test_out_of_range_selection_indices_are_dropped(self, served_app):
        doc = _session(served_app)
        src = next(m.data_source for m in doc.select({"type": object})
                   if isinstance(getattr(m, "data_source", None),
                                 ColumnDataSource)
                   and m.data_source.selected._callbacks.get("indices"))
        cb = _unthrottled(src.selected, "indices")
        n = len(src.data["index"])
        cb("indices", [], [-1, -10 ** 12, 10 ** 12, n, 3])
        ids = [src.data["index"][3]]
        want = f"{_DF.loc[ids, 'mpg'].mean():.2f}"
        assert want in _texts(doc), _texts(doc)

    def test_a_value_is_never_evaluated_or_reflected(self, served_app,
                                                     tmp_path):
        doc = _session(served_app)
        sel = _widget(doc, Select)
        cb = _unthrottled(sel, "value")
        mark = tmp_path / "evaluated"
        for v in ("__import__('os').system('touch %s')" % mark,
                  "<img src=x onerror=alert(1)>",
                  "\"; alert(1); //", "{bf:INJ}", "${7*7}"):
            sel.value = v
            cb("value", None, v)
            page = _texts(doc)
            assert "onerror" not in page and "alert(" not in page
            assert "{bf:INJ}" not in page and "${7*7}" not in page
        assert not mark.exists()


class TestServedCliFlags(helpers_of(_src.TestServedCliFlags)):
    @pytest.mark.parametrize("text", [
        "\u0666\u0660",        # Arabic-Indic 60
        "\uff16\uff10",        # full-width 60
        "60\n", "6_0", "0x3c", "+60", "60.0", "1e2", " 60", "",
    ])
    def test_a_limit_that_is_not_ascii_digits_is_refused(self, served_app,
                                                         text):
        with pytest.raises(argparse.ArgumentTypeError):
            served_app["_dash_limit_value"](text)

    def test_a_five_thousand_digit_limit_is_refused_quickly(self, served_app):
        t0 = time.monotonic()
        with pytest.raises(argparse.ArgumentTypeError) as exc:
            served_app["_dash_limit_value"]("9" * 5000)
        assert time.monotonic() - t0 < 1
        assert len(str(exc.value)) < 200

    def test_flag_values_are_carried_as_data(self, served_app, monkeypatch,
                                             tmp_path):
        """--allow-websocket-origin and --address go to Bokeh as data; no
        flag value is evaluated or handed to a shell."""
        mark = tmp_path / "flag_evaluated"
        hostile = "evil.example;touch %s" % mark
        args = served_app["_dash_arg_parser"]().parse_args(
            ["--allow-websocket-origin", hostile,
             "--allow-websocket-origin", "$(touch %s)" % mark,
             "--address", "127.0.0.1"])
        _ServerRecorder.calls = []
        monkeypatch.setitem(served_app, "Server", _ServerRecorder)
        served_app["_dash_server_app"](port=5006, address=args.address,
                                       origins=args.origins)
        (kw,) = _ServerRecorder.calls
        assert hostile in kw["allow_websocket_origin"]
        assert kw["address"] == "127.0.0.1"
        assert not mark.exists()


class TestRendererOutputPath(helpers_of(_src.TestRendererOutputPath)):
    def test_server_mode_wants_a_py_path(self):
        with pytest.raises(ValueError):
            dr._validate_output_path("app.html", "server")
        assert dr._validate_output_path("app.py", "server") == "app.py"

    def test_the_launch_route_keeps_refusing_a_parent_segment(self):
        """dash serve's private app path (--launch) still refuses `..`."""
        with pytest.raises(ValueError):
            dr._validate_output_path("a/../app.py", "server", launch=True)
        assert dr._validate_output_path("a/../app.py", "server",
                                        launch=False) == "a/../app.py"
