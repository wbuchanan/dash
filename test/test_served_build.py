"""A served session's document is built off the event loop (WP-32, BUGS.md
"Served build on the event loop"; GAPS3 H3).

``make_document`` built every session's dashboard on the server's one
event loop (1.6-4.6 s at 100-200k rows), so while one reader's page was
being built /health, every other session's moves and every new session
waited.  Under ``python app.py`` (and so ``dash serve``) the app's handler
(``_DashBuildHandler``) now builds in Bokeh's ``on_session_created`` hook,
awaited before the session exists, on the process's build threads
(``_dash_build_pool``): Bokeh hands the hook the session's document
before any session holds it, so nothing else reads or writes it there.
The build draws with a mapper and scheme of its own (``_DASH_CTX``), so a
build never swaps the module's, which the loop's moves read.
``modify_document`` then has nothing left to do.  A document built
without a server session (tests, the warm-up, a build's trial, Stata's
process, ``bokeh serve``) is built inline, as before.
"""
import os
import sys
import threading
import time
import warnings

import pytest
from bokeh.document import Document

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)

import test_served_worker as tw  # noqa: E402
from test_date_axis_residuals import _digest  # noqa: E402

app_src = tw.app_src
ns = tw.ns
live = tw.live


class _FirstBuildStall:
    """The first build's first ``_compute_kpi`` held until released; every
    other call passes.  Records the thread each call ran on."""

    def __init__(self, ns):
        self.entered, self.release = threading.Event(), threading.Event()
        self.threads, self._first = [], True
        real = ns["_compute_kpi"]

        def stalled(*a, **k):
            self.threads.append(threading.current_thread().name)
            if self._first:
                self._first = False
                self.entered.set()
                self.release.wait(20)
            return real(*a, **k)
        ns["_compute_kpi"] = stalled


def _pull(live, out):
    try:
        out.append(live.session())
    except BaseException as e:  # reported by the test
        out.append(e)


@pytest.mark.serve
class TestTheLoopAnswersWhileASessionBuilds:

    pass


class TestTheBuildOffTheLoopDrawsTheSameDocument:

    pass


# ===========================================================================
# bokeh serve (WP-32, BUGS.md "Under bokeh serve a session's dashboard is
# still drawn on the event loop")
# ===========================================================================

class TestBokehServeAwaitsNoHook:
    """Why bokeh serve still draws on the loop, measured 19oct2026 under
    bokeh 3.8 and 3.9 by `bokeh serve <dir>` on a directory app: a script
    app has no session hook (ScriptHandler keeps Handler's no-op) and runs
    the whole app script for each session in initialize_document, on the
    loop; a directory app's server_lifecycle.py on_session_created is
    called but its result is not awaited (LifecycleHandler returns it from
    an async method), so an async hook never runs ("coroutine ... was never
    awaited") and a plain one runs on the loop.  `bokeh serve` builds only
    these handlers.  dash serve and python app.py are the supported path;
    the day Bokeh awaits a directory app's hook, these fail."""

    def test_a_script_app_has_no_session_hook(self):
        from bokeh.application.handlers.handler import Handler
        from bokeh.application.handlers.script import ScriptHandler
        assert (ScriptHandler.on_session_created
                is Handler.on_session_created)

    def test_a_directory_apps_async_hook_is_never_run(self, tmp_path):
        import asyncio
        import inspect
        from bokeh.application.handlers.directory import DirectoryHandler
        (tmp_path / "main.py").write_text("x = 1\n", encoding="utf-8")
        (tmp_path / "server_lifecycle.py").write_text(
            "RAN = []\n"
            "async def on_session_created(session_context):\n"
            "    RAN.append(session_context)\n", encoding="utf-8")
        h = DirectoryHandler(filename=str(tmp_path))
        got = asyncio.run(h.on_session_created(object()))
        # What Bokeh's Application awaits hands back the hook's coroutine,
        # unrun: the hook's body never executes.
        assert inspect.iscoroutine(got)
        got.close()
        mod = h._lifecycle_handler._module
        assert mod.RAN == []

    def test_the_help_names_dash_serve_as_the_supported_path(self):
        import re
        with open(os.path.join(_HERE, "..", "dash.sthlp"),
                  encoding="utf-8") as fh:
            text = re.sub(r"\s+", " ", fh.read())
        assert ("{cmd:dash serve} and {cmd:python app.py} are the supported "
                "way to serve the dashboard" in text)
        assert ("under {cmd:bokeh serve} each session's dashboard is drawn "
                "on the loop" in text)


# ===========================================================================
# A brush made while a move waits (WP-32, the third part of the entry)
# ===========================================================================

class TestTheSelectionHelpers:

    def _src(self, labels):
        from bokeh.models import ColumnDataSource
        return ColumnDataSource({"index": list(labels),
                                 "x": [float(i) for i in range(len(labels))]})


@pytest.mark.serve
class TestABrushMadeWhileAMoveWaitsIsKept:

    pass
