"""The served application's tests of test_help_claims_4.py.

Split from test_help_claims_4.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_help_claims_4.py.
"""
import pytest  # noqa: F401

import test_help_claims_4 as _src
from split_helpers import helpers_of
from help_claims_4_helpers import (
    _HERE,
    _SEQ,
    _agrees,
    _auto,
    _cards,
    _kname,
    _kpi_spec,
    _pair_spec,
    _saved,
    _saved_filter_move,
    _served_app,
    _served_brush,
    _served_cards,
    _served_filter_move,
    _served_session,
    _served_widget,
    truth)
from test_help_claims_4 import (
    Div,
    TEST_TOKEN,
    _AGG_CASES,
    _AGG_FILTERS,
    _AGG_MOVE,
    _BIG_FILTERS,
    _BIG_MOVES,
    _DATE_STATS,
    _MOVES,
    _agg_renderers,
    _agg_spec,
    _as_page_date,
    _big_df,
    _big_spec,
    _big_want,
    _date_df,
    _date_spec,
    _free_port,
    _load_app,
    _modes_spec,
    _stata_value,
    _write_inputs,
    dr,
    drawn_renderers,
    exec_app,
    json,
    np,
    os,
    r_fig,
    re,
    subprocess,
    sys,
    time,
    warnings)

pytestmark = pytest.mark.batch


class TestStataPercentileRule(helpers_of(_src.TestStataPercentileRule)):
    def test_the_served_app_carries_the_same_rule(self, tmp_path, truth):
        """The app carries the page's library: run its dash_pctl in the
        app's engine (ARCH-4 option B), on real arrays where n is
        small."""
        spec = _kpi_spec("price", "none", ["p97.5"])
        ns = _served_app(tmp_path, spec, _auto(truth))
        fn = (lambda a, p: ns["_dash_js"]("dash_pctl", a, p))
        small = [c for c in truth["rule_cases"] if c[0] <= 2000][:300]
        assert len(small) >= 100
        bad = [(n, p, w) for n, p, w in small
               if fn(np.arange(1.0, n + 1.0), float(p)) != float(w)]
        assert not bad, bad[:8]


class TestAFractionalPercentileOfTenThousandRows(helpers_of(_src.TestAFractionalPercentileOfTenThousandRows)):
    def test_the_served_app_opens_on_statas_values(self, tmp_path, truth):
        ns = _served_app(tmp_path, _big_spec([]), _big_df(truth))
        got = _served_cards(_served_session(ns))
        self._check(got, _big_want(truth, "all"), "served, as it opens")

    @pytest.mark.parametrize("scope", sorted(_BIG_MOVES))
    def test_the_served_app_after_each_filter_type(self, tmp_path, truth,
                                                   scope):
        i, value = _BIG_MOVES[scope]
        ns = _served_app(tmp_path, _big_spec([_BIG_FILTERS[i]]),
                         _big_df(truth))
        got = _served_filter_move(ns, _BIG_FILTERS[i]["varname"], value)
        self._check(got, _big_want(truth, scope), "served, " + scope)


class TestAPercentileOfADateIsADate(helpers_of(_src.TestAPercentileOfADateIsADate)):
    def test_the_served_app_shows_the_dates_stata_computes(self, tmp_path,
                                                           truth):
        """The served app writes each date statistic as the saved page
        does.  It showed Stata's day number until WP-27 (BUGS.md, "The
        generated server app has no date handling at all"), which the
        help listed as a server-mode limitation."""
        ns = _served_app(tmp_path, _date_spec(_DATE_STATS), _date_df(truth))
        got = _served_cards(_served_session(ns))
        want = {e["stat"]: _as_page_date(e["value"])
                for e in truth["dates"]["values"]}
        bad = ["%s: card %r, Stata %s" % (s, got.get(_kname(s)), want[s])
               for s in _DATE_STATS if got.get(_kname(s)) != want[s]]
        assert not bad, "\n  ".join(bad)


class TestTheUpdateModes(helpers_of(_src.TestTheUpdateModes)):
    def test_the_served_app(self, tmp_path, truth):
        ns = _served_app(tmp_path, _modes_spec(), _auto(truth))
        moved = _served_filter_move(ns, "weight", _MOVES["range"][2])
        brushed = _served_brush(ns, range(30))
        self._check(moved, brushed, self._want(truth))


class TestAHandEditedStatistic(helpers_of(_src.TestAHandEditedStatistic)):
    def test_other_digits_are_no_percentile_in_either_mode(self, tmp_path,
                                                          truth):
        stat = "p٩٧.٥"          # p97.5 in Arabic-Indic digits
        assert dr._dash_kpi_pctile(stat) is None
        with pytest.raises(ValueError):
            dr.DashRenderer._kpi_statistic(_auto(truth)["price"], stat)
        r = _saved(tmp_path, self._spec(stat), _auto(truth))
        opened = _cards(d.text for d in r.kpi_divs.values())["k1"]
        assert opened != "14500"
        moved = _saved_filter_move(r, 0, _MOVES["range"][2])["k1"]
        assert moved == "."
        ns = _served_app(tmp_path, self._spec(stat), _auto(truth))
        assert _served_cards(_served_session(ns))["k1"] == "."

    def test_a_huge_digit_run_is_cheap_in_both_modes(self, tmp_path, truth):
        for stat in ("p" + "9" * 100000, "p1." + "9" * 100000):
            t0 = time.time()
            r = _saved(tmp_path, self._spec(stat), _auto(truth))
            _saved_filter_move(r, 0, _MOVES["range"][2])
            ns = _served_app(tmp_path, self._spec(stat), _auto(truth))
            _served_session(ns)
            assert time.time() - t0 < 60, stat[:12]


class TestTheCardLayout(helpers_of(_src.TestTheCardLayout)):
    def test_the_served_app(self, tmp_path, truth):
        ns = _served_app(tmp_path, self._spec(), _auto(truth))
        doc = _served_session(ns)
        [card] = [d.text for d in doc.select({"type": Div})
                  if 'id="kpi_val_k1"' in d.text]
        self._check(card, "served, as it opens")
        w = _served_widget(doc, "weight")
        old = w.value
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            w.value = _MOVES["range"][2]
            for cb in w._callbacks.get("value_throttled", []):
                cb("value_throttled", old, _MOVES["range"][2])
        [card] = [d.text for d in doc.select({"type": Div})
                  if 'id="kpi_val_k1"' in d.text]
        self._check(card, "served, after a move")


class TestAnyGraphCanBeBrushed(helpers_of(_src.TestAnyGraphCanBeBrushed)):
    def test_the_served_app(self, tmp_path, truth):
        df = _auto(truth)
        ns = _served_app(tmp_path, self._spec(), df)
        doc = _served_session(ns)
        srcs = [s for s in doc.select({"type": dr.ColumnDataSource})
                if "index" in s.data and s.selected._callbacks.get("indices")
                and "rep78" in s.data]
        assert len(srcs) == 1, len(srcs)
        labels = list(srcs[0].data["index"])[:20]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            srcs[0].selected.indices = list(range(20))
        got = _served_cards(doc)["kb"]
        want = dr._dash_js("dash_pctl",
            np.sort(df["price"].to_numpy()[labels]), 97.5)
        assert _agrees(got, want), (got, want)


class TestAStringVariablesCountAndDistinctCount(helpers_of(_src.TestAStringVariablesCountAndDistinctCount)):
    def test_the_served_app(self, tmp_path, truth):
        sp, dp, want = self._inputs(tmp_path, truth)
        op = os.path.join(str(tmp_path), "app_str.py")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dr.ServerAppBuilder(sp, dp).build(op)
        with open(op, encoding="utf-8") as fh:
            ns = _load_app(fh.read(), "hc4_str_%d" % next(_SEQ))
        self._check(_served_cards(_served_session(ns)), want, "all",
                    "served, as it opens")
        self._check(_served_filter_move(ns, "foreign", "1"), want, "f1",
                    "served, foreign = 1")


class TestTheServedAppRedrawsFromTheFilteredRows(helpers_of(_src.TestTheServedAppRedrawsFromTheFilteredRows)):
    @pytest.mark.parametrize("case", sorted(_AGG_CASES))
    def test_after_a_filter_move(self, tmp_path, truth, case):
        df = _auto(truth)
        ns = _served_app(tmp_path, _agg_spec(case), df)
        doc = _served_session(ns)
        w = _served_widget(doc, "weight")
        old = w.value
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            w.value = _AGG_MOVE
            for cb in w._callbacks.get("value_throttled", []):
                cb("value_throttled", old, _AGG_MOVE)
        figs = [f for f in doc.select({"type": type(r_fig())})]
        served = {t: rr.data_source.data for t, rr in _agg_renderers(figs)}
        kept = df[(df.weight >= _AGG_MOVE[0]) & (df.weight <= _AGG_MOVE[1])]
        ref = _saved(tmp_path, _agg_spec(case, filters=False),
                     kept.reset_index(drop=True))
        want = {t: rr.data_source.data
                for t, rr in _agg_renderers(ref.figures.values())}
        assert set(served) == set(want), (sorted(served), sorted(want))
        bad = []
        for t in want:
            for col in ("left", "right", "top", "x", "y"):
                if col in want[t]:
                    a = np.asarray(served[t][col], dtype=float)
                    b = np.asarray(want[t][col], dtype=float)
                    if a.shape != b.shape or not np.allclose(a, b, rtol=1e-9):
                        bad.append("%s %s: served %s, page of the kept rows "
                                   "%s" % (t, col, np.round(a, 4)[:6],
                                           np.round(b, 4)[:6]))
        assert not bad, "\n  ".join(bad)


class TestTheOutputPathRule(helpers_of(_src.TestTheOutputPathRule)):
    def test_the_launch_route_takes_a_fresh_stata_tempfile(self, tmp_path):
        p = str(tmp_path / "S_86564.000002")
        assert dr._validate_output_path(p, "server", launch=True) == p

    def test_the_launch_route_takes_a_py(self, tmp_path):
        p = str(tmp_path / "app.py")
        assert dr._validate_output_path(p, "server", launch=True) == p
        open(p, "w").close()
        assert dr._validate_output_path(p, "server", launch=True) == p

    def test_the_launch_route_never_overwrites_a_file_that_is_not_py(
            self, tmp_path):
        p = tmp_path / "notes.txt"
        p.write_text("keep me")
        with pytest.raises(ValueError, match="already exists"):
            dr._validate_output_path(str(p), "server", launch=True)
        assert p.read_text() == "keep me"

    def test_building_a_server_app_still_needs_a_py(self, tmp_path):
        """dash build, server: a file the user keeps is a .py."""
        with pytest.raises(ValueError, match=r"must end in \.py"):
            dr._validate_output_path(str(tmp_path / "S_1.000001"), "server")

    @pytest.mark.parametrize("bad", ["../S_1.000001", "-S_1.000001",
                                     "S_1\n.000001"])
    def test_the_other_checks_hold_on_the_launch_route(self, tmp_path, bad):
        with pytest.raises(ValueError):
            dr._validate_output_path(os.path.join(str(tmp_path), bad),
                                     "server", launch=True)


class TestTheRealHandoffServes(helpers_of(_src.TestTheRealHandoffServes)):
    def test_it_serves_and_stops(self, tmp_path, truth):
        import signal
        import urllib.request
        spec = _kpi_spec("price", "none", ["p97.5"], filters=[])
        _sp, _dp = _write_inputs(tmp_path, spec, _auto(truth))
        run = dr._dash_run_open(str(tmp_path))
        sp, dp, out = run["spec"], run["data"], run["app"]
        os.replace(_sp, sp)
        os.replace(_dp, dp)
        port = _free_port()
        render = os.path.join(os.path.dirname(_HERE), "dash_render.py")
        argv = ["dash_render.py", "--spec", sp, "--data", dp,
                "--output", out, "--mode", "server", "--launch",
                "--port", str(port), "--timeout", "1", "--no-browser"]
        code = ("import sys, runpy; sys.argv = %r; "
                "runpy.run_path(%r, run_name='__main__')" % (argv, render))
        t0 = time.time()
        proc = subprocess.Popen([sys.executable, "-c", code],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        status, body = None, ""
        try:
            deadline = time.time() + 60
            while time.time() < deadline and status is None:
                if proc.poll() is not None:
                    raise AssertionError(
                        "the launcher exited before serving:\n"
                        + proc.stdout.read()[:3000])
                try:
                    with urllib.request.urlopen(
                            "http://127.0.0.1:%d/health" % port,
                            timeout=5) as r:
                        status, body = r.status, r.read().decode()
                except Exception:
                    time.sleep(0.3)
            up = time.time() - t0
            assert status == 200, "no server answered on port %d" % port
            assert json.loads(body).get("status") == "ok", body
            # Flipped (WP-29 P0.13 F2): the app was required to exist while
            # it served; now no copy of the data may: within 5 s of the
            # first /health 200 the app, the spec and the data are gone.
            left = [out, sp, dp]
            t_gone = time.time() + 5
            while time.time() < t_gone:
                left = [p for p in (out, sp, dp) if os.path.exists(p)]
                if not left:
                    break
                time.sleep(0.1)
            assert not left, "on disk while serving: %s" % left
        finally:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                raise AssertionError("the launcher did not stop on SIGINT")
        # The app the launcher started is gone with it.
        gone = False
        for _ in range(50):
            try:
                urllib.request.urlopen("http://127.0.0.1:%d/health" % port,
                                       timeout=1)
                time.sleep(0.2)
            except Exception:
                gone = True
                break
        assert gone, "the served app outlived its launcher"
        print("\nserved after %.1f s, stopped after %.1f s"
              % (up, time.time() - t0))


class TestAFitLineOnAFilterMove(helpers_of(_src.TestAFitLineOnAFilterMove)):
    def test_the_served_app_draws_it_again_from_the_kept_rows(self, tmp_path,
                                                              truth):
        df = _auto(truth)
        spec = _pair_spec(filters=_AGG_FILTERS, plots2=self._FIT)
        ns = _served_app(tmp_path, spec, df)
        doc = _served_session(ns)
        w = _served_widget(doc, "weight")
        old = w.value
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            w.value = _AGG_MOVE
            for cb in w._callbacks.get("value_throttled", []):
                cb("value_throttled", old, _AGG_MOVE)
        got = self._fit_source(doc.select({"type": type(r_fig())}))
        kept = df[(df.weight >= _AGG_MOVE[0]) & (df.weight <= _AGG_MOVE[1])]
        ref = _saved(tmp_path, _pair_spec(plots2=self._FIT),
                     kept.reset_index(drop=True))
        want = self._fit_source(ref.figures.values())
        for c in ("x", "y"):
            assert np.allclose(np.asarray(got.data[c], dtype=float),
                               np.asarray(want.data[c], dtype=float),
                               rtol=1e-9), c


class TestUnderBokehServe(helpers_of(_src.TestUnderBokehServe)):
    def test_the_session_limits_do_not_hold(self, tmp_path, truth,
                                            monkeypatch):
        """bokeh serve runs the script afresh, in a new module, for every
        session (bokeh.application.handlers.code.CodeHandler), so the
        module-level limiter starts empty each time.  With one session a
        client, the launcher's route refuses the second and later sessions
        from one address; bokeh serve's refuses none."""
        from bokeh.application.handlers.code import CodeHandler
        from adversarial_matrix_helpers import _Req, _SessionDoc, _app_source
        src = _app_source(tmp_path, _pair_spec(), _auto(truth))
        line = [ln for ln in src.split("\n")
                if ln.startswith("_RATE_LIMIT_RPM = ")]
        assert len(line) == 1, "the session limit's constant moved"
        src = src.replace(line[0], "_RATE_LIMIT_RPM = 1")

        def refused(doc):
            return "429 Too Many Requests" in " ".join(
                d.text for d in doc.select({"type": Div}))

        ns = _load_app(src, "hc4_limit_%d" % next(_SEQ))
        launcher = []
        for _ in range(4):
            doc = _SessionDoc(_Req("10.0.0.9"))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ns["make_document"](doc)
            launcher.append(refused(doc))
        assert launcher == [False, True, True, True]

        # Flipped (WP-29 P0.12a): bokeh serve's session gate reads
        # DASH_SERVE_TOKEN; _Req carries the same key.
        monkeypatch.setenv("DASH_SERVE_TOKEN", TEST_TOKEN)
        handler = CodeHandler(source=src,
                              filename=str(tmp_path / "app_bs.py"))
        served = []
        for _ in range(4):
            doc = _SessionDoc(_Req("10.0.0.9"))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                handler.modify_document(doc)
            served.append(refused(doc))
        assert served == [False, False, False, False]

    @pytest.mark.serve
    def test_there_is_no_health_route(self, tmp_path):
        from server_serves_helpers import _Served, _build_app
        app = _build_app(str(tmp_path))
        with _Served(app) as srv:
            assert srv.status("/app") == 200
            assert srv.status("/health") == 404


class TestOneRecomputationAtATime(helpers_of(_src.TestOneRecomputationAtATime)):
    def test_the_launcher_asks_for_one_process(self, tmp_path, truth):
        from adversarial_matrix_helpers import _app_source
        ns = _load_app(_app_source(tmp_path, _pair_spec(), _auto(truth)),
                       "hc4_procs_%d" % next(_SEQ))
        seen = {}

        def fake_server(apps, **kw):
            seen.update(kw)
            return object()

        ns["Server"] = fake_server
        ns["_dash_server_app"](port=_free_port())
        assert seen.get("num_procs") == 1
        assert seen.get("address") == "127.0.0.1"


class TestTheLauncherOpensABrowserOnlyWhenAsked(helpers_of(_src.TestTheLauncherOpensABrowserOnlyWhenAsked)):
    def test_show_and_timeout(self, tmp_path, truth, monkeypatch):
        import bokeh.server.server as bss
        from adversarial_matrix_helpers import _app_source
        seen = {}

        class _Loop:
            def add_callback(self, fn, *a):
                seen.setdefault("callbacks", []).append(
                    getattr(fn, "__name__", ""))

            def call_later(self, delay, fn, *a):
                seen.setdefault("later", []).append(
                    (delay, getattr(fn, "__name__", "")) + a)

            def start(self):
                seen["loop_started"] = True

            def stop(self):
                pass

        class _Server:
            def __init__(self, apps, **kw):
                seen["kw"] = kw
                self.io_loop = _Loop()

            def start(self):
                seen["started"] = True

            def show(self, *a):
                pass

            def stop(self):
                seen["stopped"] = True

        monkeypatch.setattr(bss, "Server", _Server)
        # WP-29 P0.12a: the browser is handed the 127.0.0.1 link through a
        # 0600 page (BROWSER set: the file route on every platform), never
        # _server.show; the key is the test's, so no link file is made.
        import webbrowser
        monkeypatch.setenv("BROWSER", "x")
        monkeypatch.setenv("DASH_SERVE_TOKEN", TEST_TOKEN)
        monkeypatch.setattr(webbrowser, "open",
                            lambda u, *a, **k: seen.setdefault(
                                "opened", []).append(u) or True)
        src = _app_source(tmp_path, _pair_spec(), _auto(truth))
        runs = {}
        for argv in (["app.py"], ["app.py", "--show", "--timeout", "1"]):
            seen.clear()
            monkeypatch.setattr(sys, "argv", argv)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                exec_app(src, "app.py", {"__name__": "__main__"})
            runs[len(argv)] = dict(seen)
        plain, asked = runs[1], runs[4]
        assert plain["started"] and plain["stopped"]
        assert "show" not in plain.get("callbacks", [])
        assert "later" not in plain and "opened" not in plain
        # Flipped (WP-29 P0.12a): no show callback; one browser open of a
        # file:// page; (60, "stop") among the recorded call_laters; Gate A
        # on the Server.
        assert "show" not in asked.get("callbacks", [])
        assert len(asked["opened"]) == 1 and \
            asked["opened"][0].startswith("file://")
        assert (60, "stop") in asked["later"]
        # WP-30 P1.31a: the key's provider inside the open-session cap's.
        assert type(asked["kw"]["auth_provider"]).__name__ == \
            "_DashCapAuth"


class TestTheLauncherServes(helpers_of(_src.TestTheLauncherServes)):
    def test_a_refused_session_gets_the_refusal_page(self, tmp_path):
        from bokeh.client import pull_session
        from server_serves_helpers import _Launched, _build_app
        app = _build_app(str(tmp_path))
        with _Launched(app, ["--sessions-per-client", "1"]) as srv:
            # _Launched spent the one session when it waited for the app.
            # Flipped (WP-29 P0.12a): the page and the pull carry the key,
            # so the refusal is still the limiter's.
            status, page = srv.get("/")
            assert status == 200
            session = pull_session(url=srv.url("/", token=False),
                                   arguments={"token": srv.token})
            try:
                texts = [d.text for d in session.document.select(
                    {"type": Div})]
            finally:
                session.close()
            assert len(texts) == 1 and "429 Too Many Requests" in texts[0]
            assert srv.status("/health") == 200

    def test_a_client_that_sends_no_origin_is_admitted(self, tmp_path):
        """The Origin allow-list "is not an access control: a client that is
        not a browser can omit the header".  Bokeh's own client sends none
        (tornado's websocket_connect sets Upgrade, Connection and the
        Sec-WebSocket headers only), and it is served the dashboard."""
        from bokeh.client import pull_session
        from server_serves_helpers import _Launched, _build_app
        app = _build_app(str(tmp_path))
        with _Launched(app) as srv:
            session = pull_session(url=srv.url("/", token=False),
                                   arguments={"token": srv.token})
            try:
                roots = list(session.document.roots)
                texts = " ".join(d.text for d in session.document.select(
                    {"type": Div}))
            finally:
                session.close()
            # Flipped (WP-29 P0.12a): no Origin plus the key is admitted;
            # no Origin without the key is refused (403).
            with pytest.raises(OSError):
                pull_session(url=srv.url("/", token=False)).close()
        assert roots and "429" not in texts

    def test_the_page_has_a_mobile_viewport(self, tmp_path):
        """WP-28 E14: the served page now declares the same viewport meta
        the saved page declares (test_geometry.py), through the served
        template (dr._dash_served_template)."""
        from server_serves_helpers import _Launched, _build_app
        app = _build_app(str(tmp_path))
        with _Launched(app) as srv:
            status, page = srv.get("/")
        # The presence is read on the dashboard's own page, or it proves
        # nothing.  A 4xx or 5xx raises out of get() (a make_document that
        # raises is a 500, measured 24sep2026), but a 200 page that is not
        # the dashboard declares the viewport too, since the template
        # governs every page the launcher serves: a session the limiter
        # refuses is served, with 200, as a page holding only the refusal
        # (test_a_refused_session_gets_the_refusal_page).  Measured
        # 24sep2026: 200, the session Bokeh embeds (its token) and the
        # title the app sets, a charset, a CSP <meta> and one viewport
        # <meta> after it.
        assert status == 200, status
        assert "Bokeh.embed.embed_items" in page and '"token"' in page, (
            page[:600])
        assert "<title>Served Dashboard</title>" in page, page[:600]
        # The control: the same pattern finds the viewport the saved page
        # declares, in the form dash writes it.
        # Flipped (WP-30 P1.29): the saved head is built per page.
        assert re.search(r'<meta[^>]+name="viewport"',
                         dr._dash_saved_head([]))
        assert page.count(dr._DASH_VIEWPORT_META) == 1
        assert page.index("Content-Security-Policy") < page.index(
            dr._DASH_VIEWPORT_META)


class TestTheModesDifferHere(helpers_of(_src.TestTheModesDifferHere)):
    def test_a_brush_dims_unselected_points_alike_when_served(self,
                                                               tmp_path,
                                                               truth):
        """dr._dash_dim_nonselection, module-level and copied into the
        served app, dims a linked figure's nonselection glyph to
        dr._NONSELECTION_ALPHA in both renderers -- it used to be a
        DashRenderer method the served app could not copy, so a served
        brush always dimmed at Bokeh's own 0.1."""
        spec = _pair_spec(link="g1 g2")
        r = _saved(tmp_path, spec, _auto(truth))
        saved = {round(float(rr.nonselection_glyph.fill_alpha), 4)
                 for fig in r.figures.values() for rr in drawn_renderers(fig)
                 if hasattr(rr, "nonselection_glyph")}
        ns = _served_app(tmp_path, spec, _auto(truth))
        doc = _served_session(ns)
        served = {round(float(rr.nonselection_glyph.fill_alpha), 4)
                  for fig in doc.select({"type": type(r_fig())})
                  for rr in drawn_renderers(fig)
                  if hasattr(rr, "nonselection_glyph")}
        assert saved == served == {0.15}

    def test_a_date_is_a_date_in_both_modes(self, tmp_path, truth):
        """The comparison table's Dates row, Yes in both columns since
        WP-27: a date axis, date tooltips and a date slider saved and
        served.  (The date KPI card is TestAPercentileOfADateIsADate.)"""
        from bokeh.models import DateRangeSlider, DatetimeAxis, HoverTool
        spec = _date_spec(["max"], [{"varname": "date", "type": "range"}])
        r = _saved(tmp_path, spec, _date_df(truth))
        [fig] = list(r.figures.values())
        ns = _served_app(tmp_path, spec, _date_df(truth))
        doc = _served_session(ns)
        [sfig] = list(doc.select({"type": type(r_fig())}))
        [w] = [x for x in doc.select({"type": DateRangeSlider})
               if getattr(x, "_dash_var", None) == "date"]
        first = truth["dates"]["first"]
        ms0 = (first - 3653) * 86400000.0
        ms1 = ms0 + (truth["dates"]["n"] - 1) * 86400000.0
        for f, widget in ((fig, r.filter_widgets[0]), (sfig, w)):
            assert isinstance(f.xaxis[0], DatetimeAxis)
            tips = [t for t in f.tools if isinstance(t, HoverTool)]
            # GAPS2 E3/G6, WP-28 S12: the tooltip writes Stata's %td text
            # through a CustomJSHover (was "@{date}{%F}", ISO text).
            assert ("date", "@{date}{custom}") in tips[0].tooltips
            hov = tips[0].formatters["@{date}"]
            assert type(hov).__name__ == "CustomJSHover"
            assert hov.args["fmt"] == "%td"
            assert type(widget).__name__ == "DateRangeSlider"
            assert (widget.start, widget.end) == (ms0, ms1)

    def test_the_saved_slider_recomputes_when_released(self, tmp_path,
                                                       truth):
        # Flipped (WP-31 H1): change:value was the saved wiring, at every
        # drag step; the served app fires on release, and now so does the
        # page.
        spec = _pair_spec(filters=[{"varname": "mpg", "type": "slider"}])
        r = _saved(tmp_path, spec, _auto(truth))
        assert list((r.filter_widgets[0].js_property_callbacks or {})) \
            == ["change:value_throttled"]
        ns = _served_app(tmp_path, spec, _auto(truth))
        doc = _served_session(ns)
        w = _served_widget(doc, "mpg")
        assert list(w._callbacks) == ["value_throttled"]


class TestExcludeLeavesTheCardAlone(helpers_of(_src.TestExcludeLeavesTheCardAlone)):
    def test_the_served_app(self, tmp_path, truth):
        ns = _served_app(tmp_path, _modes_spec(exclude=["kf", "kfb"]),
                         _auto(truth))
        moved = _served_filter_move(ns, "weight", _MOVES["range"][2])
        want = _stata_value(truth, "price", "all", "p97.5")
        for k in ("kf", "kfb"):
            assert _agrees(moved[k], want), (k, moved)


class TestEveryStatisticIsStatas(helpers_of(_src.TestEveryStatisticIsStatas)):
    # Parametrized over both formats: written in test_help_claims_4.py, whose rows here are
    # the served application's (conftest._served_twin_rows).
    test_every_card = _src.TestEveryStatisticIsStatas.test_every_card
