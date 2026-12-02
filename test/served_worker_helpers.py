"""Helpers of ``test/test_served_worker.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_served_worker`` takes
them back by name."""
import concurrent.futures
import os
import sys
import threading
import time
import urllib.request
import warnings
import pytest
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from conftest import make_spec  # noqa: E402
from serve_token_probe import TEST_TOKEN  # noqa: E402
from adversarial_matrix_helpers import (
    _SCATTER,
    _app_source,
    _kpi,
    _load_app)
from serve_token_helpers import _free_port  # noqa: E402
_SEQ = iter(range(10 ** 6))
_LOWESS = {"type": "lowess", "yvar": "mpg", "xvar": "weight", "options": {}}
_LFIT = {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}


def _spec():
    return make_spec([dict(_SCATTER), dict(_LOWESS), dict(_LFIT)],
                     filters=[{"varname": "foreign", "type": "dropdown"}],
                     kpis=[_kpi("both")])


@pytest.fixture(scope="module")
def app_src(tmp_path_factory):
    return _app_source(tmp_path_factory.mktemp("wk"), _spec())


def _fresh(app_src):
    return _load_app(app_src, "wk%d" % next(_SEQ))


@pytest.fixture
def ns(app_src):
    return _fresh(app_src)


# ===========================================================================
class _Live:
    """The app's own launcher Server, in process, its IOLoop on a thread."""

    def __init__(self, ns):
        self.ns, self.port, self.err = ns, _free_port(), None
        ready = threading.Event()

        def run():
            import asyncio
            asyncio.set_event_loop(asyncio.new_event_loop())
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    self.srv = ns["_dash_server_app"](port=self.port,
                                                      token=TEST_TOKEN)
                self.srv.start()
                self.loop = self.srv.io_loop
            except BaseException as e:  # reported by __init__
                self.err = e
                ready.set()
                return
            ready.set()
            self.loop.start()
        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()
        assert ready.wait(30) and self.err is None, self.err
        self.clients = []

    def session(self):
        from bokeh.client import pull_session
        c = pull_session(url="http://127.0.0.1:%d/" % self.port,
                         arguments={"token": TEST_TOKEN})
        self.clients.append(c)
        sid = c.id
        return self.on_loop(lambda: next(
            s for s in self.srv.get_sessions("/") if s.id == sid))

    def on_loop(self, fn, timeout=30):
        fut = concurrent.futures.Future()

        def go():
            try:
                fut.set_result(fn())
            except BaseException as e:  # handed to the caller
                fut.set_exception(e)
        self.loop.add_callback(go)
        return fut.result(timeout)

    def locked(self, ss, fn, wait=True):
        """fn() on the loop under *ss*'s document lock."""
        fut = concurrent.futures.Future()

        def go():
            try:
                fut.set_result(fn())
            except BaseException as e:  # handed to the caller
                fut.set_exception(e)
        self.loop.add_callback(
            lambda: ss.document.add_next_tick_callback(go))
        return fut.result(30) if wait else fut

    def wait_for(self, pred, timeout=20):
        t0 = time.monotonic()
        while not self.on_loop(pred):
            assert time.monotonic() - t0 < timeout, "timed out"
            time.sleep(0.02)

    def health_seconds(self):
        t0 = time.monotonic()
        try:
            urllib.request.urlopen(
                "http://127.0.0.1:%d/health" % self.port, timeout=5).read()
        except OSError as e:
            if not hasattr(e, "code"):
                return float("inf")
        return time.monotonic() - t0

    def close(self):
        for c in self.clients:
            try:
                c.close()
            except Exception:  # noqa: BLE001 -- teardown only
                pass
        w = getattr(self.ns["_DASH_STATE"], "recompute", None)
        if w is not None:
            t0 = time.monotonic()
            while w._pending and time.monotonic() - t0 < 10:
                time.sleep(0.02)
        self.loop.add_callback(self.srv.stop)
        self.loop.add_callback(self.loop.stop)
        self.thread.join(10)
        assert w is None or not w._pending, "a job was left waiting"


@pytest.fixture
def live(ns):
    st = ns["_DASH_STATE"]
    st.open.clear()
    srv = _Live(ns)
    try:
        yield srv
    finally:
        srv.close()
        st.open.clear()
