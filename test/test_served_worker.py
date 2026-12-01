"""Served recompute off the event loop (WP-30 P1.31b).

DROPIN-REMAINING.md P1.31 and GAPS2 F3d: a served filter move recomputed
every layer redraw and KPI statistic inline, on the server's one event
loop, so one reader's lowess move at 100,000 rows held /health, every
other session's moves, brushes and downloads, and new sessions for 8.1 s
(measured at c96facd).  A served move now plans on the loop (widgets read,
masks built), computes on one worker thread per process
(_DashRecomputeWorker, kept in S46's holder as ``recompute``), and applies
in one next-tick callback under the document lock.  A document with no
Bokeh server session (tests, the warm-up, a build's trial, Stata's
process) recomputes inline as before.

The audit of every name the worker reaches (``_WORKER_AUDIT``; verdicts):

| Name reached by the worker | Verdict |
|---|---|
| ``_DASH_MAPPER``, ``_DASH_SCHEME`` | read through ``_dash_cur_mapper()`` /
  ``_dash_cur_scheme()``: the plan's mapper copy and scheme |
| ``_DASH_CTX`` | thread-private |
| the plan, ``_slot`` | the plan is the worker's alone; ``_slot.gen`` is read
  only to skip a stale job, the loop's apply decides |
| ``_df_ref``, ``_agg_srcs``, ``_fgvals``, ``_owner_rows``, ``_kpi_defs``,
  ``_kpi_divs`` (membership only), ``_kpi_qual_rows``, ``_date_vars`` | read
  only after the build |
| ``df``, ``spec``, ``graphs``, ``g``, ``plot``, ``_sort_keys``,
  ``_shared_pos_of`` (the layer redraws' closures), ``_DASH_TRANSPOSE``,
  ``_GRAPH_SCHEME_PROPS``, ``_DASH_STYLE_ROWS`` (WP-31 E10's embedded
  style rows) | read only after the build |
| ``_DASH_GRAPH_SCHEMES`` (S34's per-scheme cache) | GIL-atomic get/set of
  an equal SchemeParser per name, never iterated |
| ``_DASH_REF_SCHEMES`` (WP-31 E11's per-reference cache) | GIL-atomic
  get/set keyed on (id(scheme), ref) and checked against the scheme
  itself; at worst two equal copies, never iterated |
| ``_go`` (WP-31 D5, the redraw's graph options) | read only after the
  build |
| ``_frame_cols``, ``_df_ref_all``, ``_gfac_to_orig`` (WP-33 33-07: the
  split columns' map, the callback's frame, the panel-to-graph map) | read
  only after the build |
| ``_DASH_NOTED`` (via notes) | GIL-atomic ``in``/``add``; at worst a note
  twice |
| ``_DASH_NOTE_PLACE`` (D80 batch 7, via notes) | a ``threading.local``:
  each thread its own place, never shared |
| ``_fmt_cache`` | GIL-atomic get/set of equal transforms |
| ``_DASH_STATE.memo`` | every get and put under ``memo_lock`` (S46) |
| ``warnings`` | ``_DashWarnings``: dash's catch_warnings blocks serialised |
| ``_DASH_JS`` (ARCH-4 option B: the engine that runs the page's own
  rules, its context and memo) | its start, every call and its close
  under ``_DASH_JS_LOCK``, one thread at a time; the memo's get and put
  GIL-atomic, of equal results |
| ``_DASH_JS_LOCK`` | the engine's lock |
| ``DASH_JS_IDENTITY`` | a marker object, never written |
| ``_STORAGE_TYPES``, ``_format_kpi``, ``_dash_kpi_card``, live sources,
  ``curdoc`` | never: the apply step, on the loop |
"""
import ast
import concurrent.futures
import os
import sys
import threading
import time
import types
import urllib.request
import warnings

import pytest
from bokeh.document import Document
from bokeh.models import ColumnDataSource, Div, Select

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

from conftest import make_spec  # noqa: E402
from serve_token_probe import TEST_TOKEN  # noqa: E402
from test_adversarial_matrix import (_SCATTER, _app_source,  # noqa: E402
                                     _kpi, _load_app, _unthrottled)
from test_serve_token import _free_port  # noqa: E402

_REPO = os.path.dirname(_HERE)
_SEQ = iter(range(10 ** 6))
_LOWESS = {"type": "lowess", "yvar": "mpg", "xvar": "weight", "options": {}}
_LFIT = {"type": "lfit", "yvar": "mpg", "xvar": "weight", "options": {}}

#: Every name the worker path reaches that is not a function, class or
#: module (see the module docstring for each verdict).
_WORKER_AUDIT = {
    "_DASH_CTX", "_DASH_MAPPER", "_DASH_SCHEME", "_DASH_STATE",
    "_DASH_NOTED", "_fmt_cache", "warnings",
    # D80 batch 7: the notes' place, a threading.local (each thread its own).
    "_DASH_NOTE_PLACE",
    "_slot", "_df_ref", "_agg_srcs", "_fgvals", "_owner_rows",
    "_kpi_defs", "_kpi_divs", "_kpi_qual_rows", "_date_vars",
    # WP-31 H2l: _shared_pos became _shared_pos_of, one position map per
    # link group, built before any session and never written after.
    "df", "spec", "graphs", "g", "plot", "_sort_keys", "_shared_pos_of",
    "_DASH_TRANSPOSE", "_GRAPH_SCHEME_PROPS", "_DASH_GRAPH_SCHEMES",
    "_DASH_REF_SCHEMES", "_go", "_DASH_STYLE_ROWS",
    # WP-31 H2t: a table graph's layer carries its text columns, named
    # through _dash_table_vars, which reads by()'s grammar tables -- module
    # constants, read and never written.
    "_DASH_BY_AXES_SPELLINGS", "_DASH_BY_GRAMMAR", "_DASH_BY_SUPPORTED",
    "_DASH_BY_TEXT_SPELLINGS",
    # WP-33 33-07: a split graph's move rows (_dash_frame_rows) read the
    # spec's frame_cols map, the callback's frame and its panel-to-graph
    # map -- each built before any session and never written after.
    "_frame_cols", "_df_ref_all", "_gfac_to_orig",
    # WP-44 AX-19: a redrawn layer's rows hull names its variables through
    # the plot keys of each axis -- a module constant, read and never
    # written.
    "_DASH_AXIS_VAR_KEYS",
    # WP-47 basic:PT-4: a redrawn bar layer's outline reads the edge names
    # of each rectangle glyph -- a module constant, read and never written.
    "_DASH_STROKE_RECT_SPECS",
    # ARCH-4 option B: the engine that runs the page's own rules, its lock
    # and the identity marker the codec sends.
    "_DASH_JS", "_DASH_JS_LOCK", "DASH_JS_IDENTITY",
}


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


def _closure(fn, name, seen=None):
    """The function called *name* among *fn*'s closure cells, depth first."""
    seen = set() if seen is None else seen
    if id(fn) in seen:
        return None
    seen.add(id(fn))
    for cell in (getattr(fn, "__closure__", None) or ()):
        try:
            v = cell.cell_contents
        except ValueError:
            continue
        if callable(v) and getattr(v, "__name__", "") == name:
            return v
        if callable(v):
            hit = _closure(v, name, seen)
            if hit is not None:
                return hit
    return None


def _cell(fn, name):
    for n, c in zip(fn.__code__.co_freevars, fn.__closure__ or ()):
        if n == name:
            return c.cell_contents
    raise KeyError(name)


def _select(doc):
    return next(iter(doc.select({"type": Select})))


def _move_cb(doc):
    return _closure(_unthrottled(_select(doc), "value"), "_on_filter_change")


def _build(ns, doc=None):
    doc = Document() if doc is None else doc
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _kpi_text(doc):
    return [d.text for d in doc.select({"type": Div}) if "db-kpi" in d.text]


def _sources(doc):
    out = []
    for s in doc.select({"type": ColumnDataSource}):
        out.append(tuple(sorted(
            (k, tuple(round(v, 9) if isinstance(v, float) else v
                      for v in list(col)))
            for k, col in s.data.items() if k != "index")))
    return sorted(out, key=repr)


def _sync_after(ns, value):
    doc = _build(ns)
    _select(doc).value = value
    return doc


# ===========================================================================
class TestTheQueue:

    @staticmethod
    def _worker(ns, ceiling=20):
        return ns["_DashRecomputeWorker"](ceiling)

    @staticmethod
    def _drain(w, timeout=10):
        # Jobs run first come first served: a last one marks the end.
        done, t0 = threading.Event(), time.monotonic()
        while not w.submit(object(), done.set):
            assert time.monotonic() - t0 < timeout, "the queue stayed full"
            time.sleep(0.01)
        assert done.wait(timeout), "the worker never drained"


# ===========================================================================
class TestOneWorkerPerProcess:

    pass


# ===========================================================================
class TestTheSharedObjectsOutliveTheirModule:
    """bokeh serve clears a session's module when the session ends
    (``module.__dict__.clear()``) and runs its ``on_session_destroyed``
    callbacks after that.  What one session's module puts in the process
    must work once that module is cleared: here the module is a namespace
    and ``ns.clear()`` is Bokeh's clear.

    Bug (10nov2026): after the first session ended, a later session's build
    failed in pandas' catch_warnings (``NameError: _DASH_WARN_LOCK``), the
    worker could not start its thread, notes and the access-log redaction
    failed (the redaction silently, logging the key), and the first
    session's slot was never released."""


# ===========================================================================
class TestWhoUsesTheWorker:

    pass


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


class _Stall:
    """_compute_kpi held until released: a recompute that takes as long as
    the test needs, entered on whichever thread runs it.  Only the first
    call is held: a session drawn, or a brush made, while it waits computes
    its cards at once, rather than waiting out the 15 s bound and passing
    only because the bound ran out."""

    def __init__(self, ns):
        self.entered, self.release = threading.Event(), threading.Event()
        self.threads = []
        real = ns["_compute_kpi"]
        lock = threading.Lock()

        def stalled(*a, **k):
            self.threads.append(threading.current_thread().name)
            with lock:
                first = not self.entered.is_set()
                self.entered.set()
            if first:
                self.release.wait(15)
            return real(*a, **k)
        ns["_compute_kpi"] = stalled


def _slot_of(live, ss):
    return live.on_loop(lambda: _cell(_move_cb(ss.document), "_slot"))


def _move(live, ss, value, wait=False):
    return live.locked(ss, lambda: setattr(_select(ss.document), "value",
                                           value), wait=wait)


@pytest.mark.serve
class TestBokehThreadRules:

    pass


@pytest.mark.serve
class TestStaleResultsAreDropped:

    pass


@pytest.mark.serve
class TestAsyncEqualsSync:

    pass


@pytest.mark.serve
class TestTheCue:

    pass


@pytest.mark.serve
class TestAClosedSessionDropsItsResult:

    pass


# ===========================================================================
class TestTheTripwires:

    pass


# ===========================================================================
class TestTheWarningFilters:

    pass


# ===========================================================================
class TestTheHelp:

    def test_the_paragraph(self):
        with open(os.path.join(_REPO, "dash.sthlp"), encoding="utf-8") as fh:
            text = " ".join(fh.read().split())
        start = text.index("{ul:Recomputation.}")
        para = text[start:text.index("{pstd}", start)]
        for needle in ("one worker thread", "Updating...", "about 3 minutes"):
            assert needle in para, needle
        assert "one event loop -- runs one" not in para
