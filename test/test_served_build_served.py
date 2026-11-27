"""The served application's tests of test_served_build.py.

Split from test_served_build.py on 27nov2026: every test here builds or reads the
served application, which is suspended, so this file is not collected
unless DASH_SERVED_TESTS=1.  The saved page's tests, and the helpers both
kinds share, are in test_served_build.py.
"""
import pytest  # noqa: F401

import test_served_build as _src
from split_helpers import helpers_of
from test_served_build import (  # noqa: F401
    Document, _FirstBuildStall, _digest, _pull, app_src, live, ns,
    threading, tw, warnings)


class TestTheLoopAnswersWhileASessionBuilds(helpers_of(_src.TestTheLoopAnswersWhileASessionBuilds)):
    def test_health_and_a_second_session(self, ns, live):
        stall = _FirstBuildStall(ns)
        first = []
        t = threading.Thread(target=_pull, args=(live, first), daemon=True)
        t.start()
        try:
            assert stall.entered.wait(20), "the first build never started"
            assert stall.threads[0].startswith("dash-build"), stall.threads
            took = live.health_seconds()
            assert took < 1.0, "/health took %.2f s during a build" % took
            second = []
            _pull(live, second)
            assert not isinstance(second[0], BaseException), second
            assert live.on_loop(lambda: bool(second[0].document.roots))
            assert first == [], "the first session finished while stalled"
        finally:
            stall.release.set()
        t.join(30)
        assert first and not isinstance(first[0], BaseException), first
        assert live.on_loop(lambda: bool(first[0].document.roots))


class TestTheBuildOffTheLoopDrawsTheSameDocument(helpers_of(_src.TestTheBuildOffTheLoopDrawsTheSameDocument)):
    def test_threaded_equals_inline(self, ns):
        inline = Document()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ns["make_document"](inline)
        threaded = Document()
        done = []

        def go():
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                done.append(ns["_dash_build_off_loop"](threaded))
        t = threading.Thread(target=go, name="dash-build-probe")
        t.start()
        t.join(60)
        assert done == [True], done
        assert ns["_DASH_CTX"].__dict__.get("mapper") is None
        assert len(threaded.roots) == len(inline.roots) == 1
        assert _digest(threaded.roots[0]) == _digest(inline.roots[0])

    def test_a_failed_build_is_reported_not_raised(self, ns, monkeypatch):
        def boom(*a, **k):
            raise RuntimeError("probe")
        monkeypatch.setitem(ns, "make_document", boom)
        got = ns["_dash_build_off_loop"](Document())
        assert isinstance(got, RuntimeError)


def test_the_launcher_serves_through_the_build_handler(app_src):
    assert "Application(_DashBuildHandler(make_document))" in app_src
    assert "Application(FunctionHandler(make_document))" not in app_src


class TestTheSelectionHelpers(helpers_of(_src.TestTheSelectionHelpers)):
    def test_an_unchanged_selection_is_not_held(self):
        import dash_render as dr
        a = self._src([10, 11, 12])
        a.selected.indices = [1]
        snap = dr._dash_sel_snapshot([a])
        assert dr._dash_sel_held(snap, [a]) == {}

    def test_a_brush_since_the_plan_is_held_by_label_and_restored(self):
        import dash_render as dr
        a, b = self._src([10, 11, 12, 13]), self._src([20, 21])
        snap = dr._dash_sel_snapshot([a, b])
        a.selected.indices = [1, 3]       # brushed while the move waits
        b.selected.indices = []
        held = dr._dash_sel_held(snap, [a, b])
        assert set(held) == {id(a)}
        assert held[id(a)][1] == frozenset({11, 13})
        # the move writes new rows and clears the selection
        a.data = {"index": [13, 12, 11], "x": [0.0, 1.0, 2.0]}
        a.selected.indices = []
        dr._dash_sel_restore(held)
        assert sorted(a.selected.indices) == [0, 2]

    def test_a_source_without_labels_is_not_held(self):
        import dash_render as dr
        from bokeh.models import ColumnDataSource
        c = ColumnDataSource({"x": [1.0, 2.0]})
        snap = dr._dash_sel_snapshot([c])
        c.selected.indices = [0]
        assert dr._dash_sel_held(snap, [c]) == {}
        assert dr._dash_sel_snapshot(None) == {}
        dr._dash_sel_restore({})


class TestABrushMadeWhileAMoveWaitsIsKept(helpers_of(_src.TestABrushMadeWhileAMoveWaitsIsKept)):
    def test_kept(self, ns, live):
        from bokeh.models import ColumnDataSource
        ss = live.session()
        slot = tw._slot_of(live, ss)

        def scatter_src():
            return next(s for s in ss.document.select(
                {"type": ColumnDataSource})
                if "index" in s.data and "weight" in s.data)
        stall = tw._Stall(ns)
        try:
            tw._move(live, ss, "1")      # Foreign: waits on the worker
            assert stall.entered.wait(10)

            def brush():
                s = scatter_src()
                s.selected.indices = list(range(len(s.data["index"])))
                return list(s.data["index"])
            brushed = live.locked(ss, brush)
        finally:
            stall.release.set()
        live.wait_for(lambda: slot.applied == slot.gen)

        def after():
            s = scatter_src()
            labels = list(s.data["index"])
            return labels, [labels[i] for i in s.selected.indices]
        labels, picked = live.on_loop(after)
        assert labels and set(labels) <= set(brushed)
        assert sorted(picked) == sorted(labels), (picked, labels)
