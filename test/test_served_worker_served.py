"""The served application's tests of test_served_worker.py.

Split from test_served_worker.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_worker.py.
"""
import pytest  # noqa: F401

import test_served_worker as _src
from split_helpers import helpers_of
from served_worker_helpers import _SEQ, _fresh, app_src, live, ns
from test_served_worker import (
    Document,
    TEST_TOKEN,
    _Stall,
    _WORKER_AUDIT,
    _build,
    _closure,
    _kpi_text,
    _move,
    _move_cb,
    _select,
    _slot_of,
    _sources,
    _sync_after,
    ast,
    sys,
    threading,
    time,
    types)


class TestTheQueue(helpers_of(_src.TestTheQueue)):
    def test_latest_per_session_fifo_across_sessions(self, ns):
        w = self._worker(ns)
        gate, ran = threading.Event(), []
        w.submit("hold", lambda: gate.wait(10))
        for slot, tag in (("a", "a1"), ("b", "b1"), ("a", "a2"), ("c", "c1")):
            w.submit(slot, lambda tag=tag: ran.append(tag))
        gate.set()
        self._drain(w)
        assert ran == ["a2", "b1", "c1"]

    def test_the_ceiling_refuses(self, ns):
        w = self._worker(ns, ceiling=2)
        gate = threading.Event()
        assert w.submit("hold", lambda: gate.wait(10))
        while w._pending:
            time.sleep(0.01)
        assert w.submit("a", lambda: None) and w.submit("b", lambda: None)
        assert w.submit("a", lambda: None)
        assert w.submit("c", lambda: None) is False
        gate.set()
        self._drain(w)

    def test_forget(self, ns):
        w = self._worker(ns)
        gate, ran = threading.Event(), []
        w.submit("hold", lambda: gate.wait(10))
        w.submit("a", lambda: ran.append("a"))
        w.forget("a")
        gate.set()
        self._drain(w)
        assert ran == []

    def test_a_failing_job_does_not_stop_the_worker(self, ns):
        w = self._worker(ns)
        ran = []

        def bad():
            raise RuntimeError("a redraw that fails")
        w.submit("a", bad)
        w.submit("b", lambda: ran.append("b"))
        self._drain(w)
        assert ran == ["b"]

    def test_no_lock_is_held_while_a_job_runs(self, ns):
        w = self._worker(ns)
        done = threading.Event()
        w.submit("a", lambda: w.submit("b", done.set))
        assert done.wait(10)


class TestOneWorkerPerProcess(helpers_of(_src.TestOneWorkerPerProcess)):
    def test_bokeh_serve_reexecution(self, app_src):
        a, b = _fresh(app_src), _fresh(app_src)
        wa, wb = a["_dash_recompute_worker"](), b["_dash_recompute_worker"]()
        assert wa is wb is a["_DASH_STATE"].recompute
        before = {t for t in threading.enumerate()
                  if t.name == "dash-recompute"}
        done = threading.Event()
        wa.submit("x", lambda: None)
        wb.submit("y", done.set)
        assert done.wait(10)
        new = {t for t in threading.enumerate()
               if t.name == "dash-recompute"} - before
        assert new <= {wa._thread} and wa._thread.is_alive()


class TestTheSharedObjectsOutliveTheirModule(helpers_of(_src.TestTheSharedObjectsOutliveTheirModule)):
    def test_the_worker(self, app_src):
        ns = _fresh(app_src)
        w = ns["_DashRecomputeWorker"](4)
        ns.clear()
        ran = []

        def bad():
            raise RuntimeError("a redraw that fails")
        w.submit("a", bad)
        w.submit("b", lambda: ran.append("b"))
        TestTheQueue._drain(w)
        assert ran == ["b"] and w._thread.is_alive()

    def test_the_library_lock(self, app_src):
        import warnings as real
        orig = real.catch_warnings
        ns = _fresh(app_src)
        try:
            ns["_dash_lock_library_warnings"]()
            assert real.catch_warnings is not orig
            ns.clear()
            with real.catch_warnings():
                real.simplefilter("ignore")
        finally:
            real.catch_warnings = orig

    def test_the_note_hook(self, app_src, capfd):
        import warnings as real
        ns = _fresh(app_src)
        orig, filters = real.showwarning, list(real.filters)
        text = "dash: a note after its module was cleared %d" % next(_SEQ)
        try:
            real.showwarning = lambda *a, **k: None
            ns["_dash_app_note_hook"]()
            ns.clear()
            real.warn(text, UserWarning)
        finally:
            real.showwarning = orig
            real.filters[:] = filters
        assert text in capfd.readouterr().err

    def test_the_access_log_filter(self, app_src):
        import logging
        names = ("tornado.access", "tornado.general", "tornado.application")
        kept = {n: list(logging.getLogger(n).filters) for n in names}
        ns = _fresh(app_src)
        try:
            for n in names:
                for f in kept[n]:
                    logging.getLogger(n).removeFilter(f)
            assert ns["_dash_install_access_log_redaction"]() == 3
            ns.clear()
            rec = logging.LogRecord("tornado.access", logging.WARNING,
                                    __file__, 1, "403 GET %s", (
                                        "/app?token=%s" % TEST_TOKEN,), None)
            assert logging.getLogger("tornado.access").filter(rec)
            assert TEST_TOKEN not in rec.getMessage(), rec.getMessage()
        finally:
            for n in names:
                lg = logging.getLogger(n)
                for f in list(lg.filters):
                    lg.removeFilter(f)
                for f in kept[n]:
                    lg.addFilter(f)

    def test_the_slot_release(self, app_src):
        ns = _fresh(app_src)
        st = types.SimpleNamespace(open={}, cap=5)
        cbs = []

        class _Doc:
            session_context = types.SimpleNamespace(id="s-%d" % next(_SEQ))

            def on_session_destroyed(self, cb):
                cbs.append(cb)
        assert ns["_dash_session_open"](st, _Doc())
        assert st.open and len(cbs) == 1
        ns.clear()
        cbs[0](None)
        assert st.open == {}

    def test_rehome(self):
        """_dash_rehome: the copy and every function of its module it
        reaches read a namespace of their own; other values are shared,
        and closures, defaults and attributes are kept."""
        import dash_render as dr
        g = {"__builtins__": __builtins__, "SHARED": []}
        exec("def inner(x):\n    SHARED.append(x)\n    return x + 1\n"
             "def outer(x, k=2):\n    return inner(x) * k\n", g)
        outer = g["outer"]
        outer.tag = "kept"
        shared = g["SHARED"]
        c = dr._dash_rehome(outer)
        g.clear()
        assert c(1) == 4 and c(1, k=3) == 6 and shared == [1, 1]
        assert c.tag == "kept" and c.__name__ == "outer"
        assert c.__globals__["inner"] is not None
        assert c.__globals__["SHARED"] is shared

    def test_the_worker_forget_reads_no_module_name(self, app_src):
        """make_document's on_session_destroyed callback runs after the
        clear, so it reads only its own closure and defaults."""
        tree = ast.parse(app_src)
        (fn,) = [n for n in ast.walk(tree)
                 if isinstance(n, ast.FunctionDef)
                 and n.name == "_dash_worker_forget"]
        bound = {a.arg for a in fn.args.args}
        body = [x for b in fn.body for x in ast.walk(b)]
        loads = {n.id for n in body if isinstance(n, ast.Name)
                 and isinstance(n.ctx, ast.Load)}
        stores = {n.id for n in body if isinstance(n, ast.Name)
                  and isinstance(n.ctx, ast.Store)}
        import builtins
        assert loads - bound - stores - set(dir(builtins)) <= {"_slot"}, \
            loads


class TestWhoUsesTheWorker(helpers_of(_src.TestWhoUsesTheWorker)):
    def test_the_rule(self, ns, monkeypatch):
        from bokeh.server.contexts import BokehSessionContext
        wanted = ns["_dash_worker_wanted"]
        served = Document()
        ctx = BokehSessionContext("s57", None, served)
        monkeypatch.setattr(type(served), "session_context",
                            property(lambda d: getattr(d, "_wk_ctx", None)),
                            raising=False)
        served._wk_ctx = ctx
        assert wanted(served)
        assert not wanted(Document())
        # A stand-in context (the suite's served documents) has no
        # server session to apply on: inline.
        fake = Document()
        fake._wk_ctx = types.SimpleNamespace(id="x", request=None)
        assert not wanted(fake)
        monkeypatch.setitem(ns, "_DASH_TRIAL", True)
        assert not wanted(served)
        monkeypatch.setitem(ns, "_DASH_TRIAL", False)
        monkeypatch.setattr(sys, "_is_gil_enabled", lambda: False,
                            raising=False)
        assert not wanted(served)

    def test_in_process_stays_inline(self, ns):
        doc = _build(ns)
        before = _kpi_text(doc)
        _select(doc).value = "1"
        assert _kpi_text(doc) != before
        assert not list(doc.select({"name": "dash_updating"}))
        w = getattr(ns["_DASH_STATE"], "recompute", None)
        assert w is None or not w._pending


@pytest.mark.serve
class TestTheLoopAnswersDuringARecompute:

    def test_health_and_a_new_session(self, ns, live):
        ss = live.session()
        stall = _Stall(ns)
        try:
            _move(live, ss, "1")
            assert stall.entered.wait(10)
            took = live.health_seconds()
            assert took < 1.0, "/health took %.2f s during a recompute" % took
            other = live.session()
            assert other.document.roots
        finally:
            stall.release.set()
        slot = _slot_of(live, ss)
        live.wait_for(lambda: slot.applied == slot.gen)


class TestBokehThreadRules(helpers_of(_src.TestBokehThreadRules)):
    def test_the_thread_rules(self, ns, live, monkeypatch):
        from bokeh.core.has_props import HasProps
        ss = live.session()
        slot = _slot_of(live, ss)
        seen, writes = [], []
        real_card = ns["_dash_kpi_card"]

        def card(*a, **k):
            seen.append((threading.current_thread().name,
                         ss._pending_writes is not None))
            return real_card(*a, **k)
        ns["_dash_kpi_card"] = card
        real_set = HasProps.__setattr__

        def recorder(self, name, value):
            if threading.current_thread().name == "dash-recompute" and \
                    getattr(self, "document", None) is not None:
                writes.append((type(self).__name__, name))
            return real_set(self, name, value)
        monkeypatch.setattr(HasProps, "__setattr__", recorder)
        stall = _Stall(ns)
        stall.release.set()
        _move(live, ss, "1", wait=True)
        live.wait_for(lambda: slot.applied == slot.gen == 1)
        loop_name = live.on_loop(lambda: threading.current_thread().name)
        assert set(stall.threads) == {"dash-recompute"}
        assert seen and all(t == loop_name and lk for t, lk in seen), seen
        assert writes == []


class TestStaleResultsAreDropped(helpers_of(_src.TestStaleResultsAreDropped)):
    def test_two_moves(self, ns, live):
        ss = live.session()
        slot = _slot_of(live, ss)
        stall = _Stall(ns)
        applied = []
        real_card = ns["_dash_kpi_card"]
        ns["_dash_kpi_card"] = lambda *a, **k: (
            applied.append(slot.gen), real_card(*a, **k))[1]
        g0 = live.on_loop(lambda: slot.gen)
        _move(live, ss, "1")
        assert stall.entered.wait(10)
        _move(live, ss, "0", wait=True)
        stall.release.set()
        live.wait_for(lambda: slot.applied == g0 + 2)
        assert applied == [g0 + 2]
        want = _kpi_text(_sync_after(ns, "0"))
        assert live.on_loop(lambda: _kpi_text(ss.document)) == want


class TestAsyncEqualsSync(helpers_of(_src.TestAsyncEqualsSync)):
    def test_corpus(self, ns, live):
        ss = live.session()
        slot = _slot_of(live, ss)
        for value in ("1", "0", ""):
            _move(live, ss, value, wait=True)
            live.wait_for(lambda: slot.applied == slot.gen)
            got = live.on_loop(lambda: (_sources(ss.document),
                                        _kpi_text(ss.document)))
            want = _sync_after(ns, value)
            assert got == (_sources(want), _kpi_text(want)), value


class TestTheCue(helpers_of(_src.TestTheCue)):
    def test_shown_then_hidden(self, ns, live):
        ss = live.session()
        slot = _slot_of(live, ss)
        stall = _Stall(ns)
        cue = live.on_loop(lambda: next(iter(
            ss.document.select({"name": "dash_updating"}))))
        assert live.on_loop(lambda: cue.visible) is False
        _move(live, ss, "1")
        assert stall.entered.wait(10)
        assert live.on_loop(lambda: cue.visible) is True
        assert cue.text == "Updating..."
        stall.release.set()
        live.wait_for(lambda: slot.applied == slot.gen)
        assert live.on_loop(lambda: cue.visible) is False

    def test_a_failed_recompute_clears_it(self, ns, live):
        ss = live.session()
        slot = _slot_of(live, ss)
        before = live.on_loop(lambda: _sources(ss.document))
        real_fig = ns["bokeh_figure"]

        def broken(*a, **k):
            raise RuntimeError("a redraw that fails")
        ns["bokeh_figure"] = broken
        g = live.on_loop(lambda: slot.gen) + 1
        _move(live, ss, "1")
        cue = live.on_loop(lambda: next(iter(
            ss.document.select({"name": "dash_updating"}))))
        live.wait_for(lambda: slot.failed == g)
        assert live.on_loop(lambda: cue.visible) is False
        assert live.on_loop(lambda: _sources(ss.document)) == before
        from bokeh.io import doc as _bdoc
        # Bokeh never undoes its curdoc patch for a callback that raises.
        assert live.on_loop(lambda: len(_bdoc._PATCHED_CURDOCS)) == 0
        ns["bokeh_figure"] = real_fig
        _move(live, ss, "0")
        live.wait_for(lambda: slot.applied == g + 1)


class TestAClosedSessionDropsItsResult(helpers_of(_src.TestAClosedSessionDropsItsResult)):
    def test_closed(self, ns, live):
        ss = live.session()
        slot = _slot_of(live, ss)
        stall = _Stall(ns)
        _move(live, ss, "1")
        assert stall.entered.wait(10)
        # As Bokeh's lifecycle handler does once it discards a session.
        live.on_loop(lambda: [cb(ss.document.session_context) for cb in
                              list(ss.document.session_destroyed_callbacks)])
        assert slot.alive is False
        stall.release.set()
        other = live.session()
        oslot = _slot_of(live, other)
        _move(live, other, "1")
        live.wait_for(lambda: oslot.applied == oslot.gen)
        assert slot.applied != slot.gen


class TestTheTripwires(helpers_of(_src.TestTheTripwires)):
    def test_the_worker_draws_with_its_own_mapper_and_scheme(self, ns):
        doc = _build(ns)
        cb = _move_cb(doc)
        plan_of, compute = (_closure(cb, "_dash_move_plan"),
                            _closure(cb, "_dash_move_compute"))
        gm = ns["_DASH_MAPPER"]
        dicts = {k: (id(v), dict(v)) for k, v in vars(gm).items()
                 if isinstance(v, dict)}
        plan = plan_of(True)
        assert plan["mapper"] is not gm and plan["scheme"] is ns["_DASH_SCHEME"]
        entered, swapped, seen = (threading.Event(), threading.Event(), [])
        real_add = ns["_dash_add_glyph"]

        def add(mapper, *a, **k):
            entered.set()
            swapped.wait(10)
            seen.append((mapper is plan["mapper"],
                         mapper.scheme is plan["scheme"],
                         mapper.tr._scheme_of() is plan["scheme"]))
            return real_add(mapper, *a, **k)
        ns["_dash_add_glyph"] = add
        out = []
        t = threading.Thread(target=lambda: out.append(compute(plan)))
        t.start()
        assert entered.wait(10)
        # Another session's build swaps the module's scheme on the loop.
        other = ns["SchemeParser"].resolve_or_fallback("s1mono", "test")
        saved = ns["_DASH_SCHEME"]
        ns["_DASH_SCHEME"], gm.scheme = other, other
        swapped.set()
        t.join(30)
        ns["_DASH_SCHEME"], gm.scheme = saved, saved
        assert out and seen and all(all(s) for s in seen), seen
        assert {k: (id(v), dict(v)) for k, v in vars(gm).items()
                if isinstance(v, dict)} == dicts


class TestTheWarningFilters(helpers_of(_src.TestTheWarningFilters)):
    def test_blocks_serialise(self, ns):
        w = ns["warnings"]
        assert type(w).__name__ == "_DashWarnings"
        inside, release, order = threading.Event(), threading.Event(), []

        def holder():
            with w.catch_warnings():
                inside.set()
                release.wait(10)
                order.append("first out")

        def second():
            with w.catch_warnings():
                order.append("second in")
        t1 = threading.Thread(target=holder)
        t1.start()
        assert inside.wait(10)
        t2 = threading.Thread(target=second)
        t2.start()
        t2.join(0.3)
        assert order == []
        release.set()
        t1.join(10)
        t2.join(10)
        assert order == ["first out", "second in"]

    def test_library_blocks_serialise_with_dash_own(self, ns):
        """WP-32 (BUGS.md "Served build on the event loop"): in a serving
        process every catch_warnings block -- pandas', numpy's, Bokeh's,
        through the real warnings module -- is held under the same lock
        as dash's own, so a library block on one thread cannot interleave
        with a block on another and leave a filter swapped."""
        import warnings as real
        orig = real.catch_warnings
        try:
            ns["_dash_lock_library_warnings"]()
            assert real.catch_warnings is not orig
            assert issubclass(real.catch_warnings, orig)
            ns["_dash_lock_library_warnings"]()  # once per process
            again = real.catch_warnings
            inside, release, order = (threading.Event(), threading.Event(),
                                      [])

            def holder():
                with ns["warnings"].catch_warnings():
                    inside.set()
                    release.wait(10)
                    order.append("dash out")

            def library():
                with real.catch_warnings():
                    order.append("library in")
            t1 = threading.Thread(target=holder)
            t1.start()
            assert inside.wait(10)
            t2 = threading.Thread(target=library)
            t2.start()
            t2.join(0.3)
            assert order == []
            release.set()
            t1.join(10)
            t2.join(10)
            assert order == ["dash out", "library in"]
            assert again is real.catch_warnings
        finally:
            real.catch_warnings = orig

    def test_only_a_serving_process_locks_the_library(self, app_src):
        """The lock is taken by the launcher (python app.py) and by a
        bokeh serve session, never by loading the app or _dash_server_app
        (a test, Stata's process, a trial)."""
        main = app_src[app_src.index("if __name__ == '__main__':"):]
        assert "_dash_lock_library_warnings()" in main
        srv = app_src[app_src.index("def _dash_server_app("):
                      app_src.index("if __name__ == '__main__':")]
        assert "_dash_lock_library_warnings()" not in srv
        assert ("if __name__ != '__main__' and not _DASH_TRIAL and \\\n"
                "        getattr(curdoc(), 'session_context', None) is not "
                "None:\n    _dash_lock_library_warnings()") in app_src

    def test_filters_survive(self, ns):
        w = ns["warnings"]
        assert type(w).__name__ == "_DashWarnings"
        before = list(w.filters)

        def blocks():
            for _ in range(100):
                with w.catch_warnings():
                    w.simplefilter("ignore")
        ts = [threading.Thread(target=blocks) for _ in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join(30)
        assert list(w.filters) == before

    def test_no_local_warnings_import(self, app_src):
        """No function opens a catch_warnings block on a warnings module it
        imported itself, which the app's proxy would not serialise (S23's
        note hook imports it locally only to set showwarning)."""
        bad = []
        for node in ast.walk(ast.parse(app_src)):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            subs = list(ast.walk(node))
            local = any((isinstance(s, ast.Import) and any(
                a.name == "warnings" for a in s.names)) or (
                isinstance(s, ast.ImportFrom) and s.module == "warnings")
                for s in subs)
            blocks = any(isinstance(s, ast.Attribute)
                         and s.attr == "catch_warnings" for s in subs) or \
                any(isinstance(s, ast.Name) and s.id == "catch_warnings"
                    for s in subs)
            if local and blocks:
                bad.append(node.name)
        assert bad == []


# ===========================================================================
class TestTheWorkerTouchesOnlyAuditedNames:

    def test_the_walk(self, ns):
        doc = _build(ns)
        cb = _move_cb(doc)
        start = _closure(cb, "_dash_move_compute")
        unaudited, seen = set(), set()

        import re as _re
        frozen = (int, float, str, bytes, bool, type(None), tuple,
                  frozenset, _re.Pattern)

        def data(v):
            return not (callable(v) or isinstance(v, types.ModuleType))

        def shared(v):
            return data(v) and not isinstance(v, frozen)

        def walk(fn, path):
            if id(fn) in seen or not hasattr(fn, "__code__"):
                return
            seen.add(id(fn))
            if getattr(fn, "__globals__", None) is not ns:
                return
            codes = [fn.__code__]
            names = set()
            while codes:
                c = codes.pop()
                names.update(c.co_names)
                codes.extend(k for k in c.co_consts if hasattr(k, "co_names"))
            for n in sorted(names):
                if n in ns:
                    v = ns[n]
                    if shared(v):
                        if n not in _WORKER_AUDIT:
                            unaudited.add("%s via %s" % (n, path))
                    elif not data(v):
                        walk(v, path + " > " + n)
            for n, c in zip(fn.__code__.co_freevars, fn.__closure__ or ()):
                try:
                    v = c.cell_contents
                except ValueError:
                    continue
                if shared(v):
                    if n not in _WORKER_AUDIT:
                        unaudited.add("%s via %s" % (n, path))
                elif not data(v):
                    walk(v, path + " > " + n)
        walk(start, "_dash_move_compute")
        # The layer redraws the compute calls through _agg_srcs.
        for key, agg in _closure(cb, "_dash_move_compute").__closure__[
                start.__code__.co_freevars.index("_agg_srcs")
        ].cell_contents.items():
            walk(agg["redraw"], "redraw %r" % (key,))
        assert not unaudited, "\n".join(sorted(unaudited))
