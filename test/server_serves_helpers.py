"""Helpers of ``test/test_server_serves.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_server_serves`` takes
them back by name."""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
from dash_render import ServerAppBuilder
from conftest import make_spec, make_data_json
from serve_token_probe import TEST_TOKEN


from common_helpers import _free_port  # noqa: E402,F401


def _build_app(tmpdir, *, title="Served Dashboard", filters=None, kpis=None,
               plots=None):
    df = pd.DataFrame({
        "mpg": np.linspace(12.0, 41.0, 20),
        "weight": np.linspace(1760.0, 4840.0, 20),
        "foreign": np.array([0.0, 1.0] * 10),
    })
    spec = make_spec(plots or [{"type": "scatter", "yvar": "mpg",
                                "xvar": "weight", "options": {}}])
    spec["build_options"]["title"] = title
    if filters:
        spec["build_options"]["filters"] = filters
    if kpis:
        spec["kpis"] = kpis
        spec["build_options"]["registry"] = "k1 g1"
    sp = os.path.join(tmpdir, "spec.json")
    dp = os.path.join(tmpdir, "data.json")
    op = os.path.join(tmpdir, "app.py")
    with open(sp, "w") as f:
        json.dump(spec, f)
    with open(dp, "w") as f:
        json.dump(make_data_json(df), f)
    ServerAppBuilder(sp, dp).build(op)
    return op


class _Served:
    """A running ``bokeh serve``, torn down on exit.

    Never passes ``--show``: starting a browser window per test would take
    over the user's desktop, which is exactly what the standalone path's
    ``nobrowser`` option exists to prevent.
    """

    def __init__(self, app_path, extra_args=(), token=TEST_TOKEN,
                 allow_127=False, ready_path="/app", deadline=60):
        self.port = _free_port()
        # Seconds __enter__ waits for an answer (WP-31 K4).
        self.deadline = deadline
        self.app = app_path
        self.proc = None
        self.extra = list(extra_args)
        # WP-29 P0.12a: the dashboard's key, set in the child's
        # DASH_SERVE_TOKEN; None leaves it unset and the app makes its own.
        self.token = token
        if allow_127:
            self.extra += ["--allow-websocket-origin",
                           f"127.0.0.1:{self.port}"]
        self.ready_path = ready_path

    def _env(self):
        env = dict(os.environ)
        if self.token is None:
            env.pop("DASH_SERVE_TOKEN", None)
        else:
            env["DASH_SERVE_TOKEN"] = self.token
        return env

    def __enter__(self):
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "bokeh", "serve", self.app,
             "--port", str(self.port),
             "--allow-websocket-origin", f"localhost:{self.port}"]
            + self.extra,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            cwd=os.path.dirname(self.app) or ".", env=self._env())
        # WP-31 K4: every failure path terminates the child before it
        # raises, so a server that never answers is not left running.
        try:
            return self._wait_ready()
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def _wait_ready(self):
        deadline = time.time() + self.deadline
        while time.time() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read() if self.proc.stdout else ""
                raise AssertionError(
                    f"bokeh serve exited early:\n{out[:3000]}")
            try:
                self.get(self.ready_path)
                return self
            except Exception:
                time.sleep(0.4)
        raise AssertionError("bokeh serve never answered")

    def __exit__(self, *exc):
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except Exception:
                self.proc.kill()
                self.proc.wait(timeout=15)
        return False

    def url(self, path, token=True):
        """The URL of *path*, with the key appended when there is one and
        *token* is true (WP-29 P0.12a)."""
        u = f"http://localhost:{self.port}{path}"
        if token and self.token:
            u += ("&" if "?" in path else "?") + "token=" + self.token
        return u

    def get(self, path, timeout=10):
        with urllib.request.urlopen(self.url(path), timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")

    def status(self, path):
        try:
            return self.get(path)[0]
        except urllib.error.HTTPError as e:
            return e.code


class _Launched:
    """The generated app running ITSELF, which is how /health exists.

    ``bokeh serve`` owns its Tornado application and gives an app script no
    supported way to register a route, so a health endpoint cannot exist on
    that path.  The app builds its own ``Server`` with ``extra_patterns``,
    and that is the launcher ``dash serve`` uses.

    ``--show`` is never passed, so no browser opens.
    """

    def __init__(self, app_path, extra_args=(), token=TEST_TOKEN,
                 deadline=60):
        self.port = _free_port()
        self.app = app_path
        self.proc = None
        self.extra = list(extra_args)
        self.token = token
        self.deadline = deadline

    _env = _Served._env

    def __enter__(self):
        self.proc = subprocess.Popen(
            [sys.executable, self.app, "--port", str(self.port)] + self.extra,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            cwd=os.path.dirname(self.app) or ".", env=self._env())
        try:
            return self._wait_ready()
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def _wait_ready(self):
        deadline = time.time() + self.deadline
        while time.time() < deadline:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read() if self.proc.stdout else ""
                raise AssertionError(f"the app exited early:\n{out[:3000]}")
            try:
                self.get("/")
                return self
            except urllib.error.HTTPError:
                return self
            except Exception:
                time.sleep(0.4)
        raise AssertionError("the app never answered")

    __exit__ = _Served.__exit__
    url = _Served.url
    get = _Served.get
    status = _Served.status

    def get_from(self, host, path, timeout=10):
        u = f"http://{host}:{self.port}{path}"
        if self.token:
            u += ("&" if "?" in path else "?") + "token=" + self.token
        with urllib.request.urlopen(u, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")


def _pull(srv):
    """The document a browser would actually receive.

    Under ``bokeh serve`` the initial HTML deliberately carries an EMPTY
    ``docs_json``; the document is delivered over the WebSocket once the page
    connects. So "docs_json is {}" in the HTML is normal Bokeh behaviour and
    cannot distinguish a working app from one that attaches nothing —
    measured: it is ``{}`` either way. ``pull_session`` opens the same session
    a browser would and returns the real document.
    """
    from bokeh.client import pull_session
    kw = {"arguments": {"token": srv.token}} if srv.token else {}
    session = pull_session(url=srv.url("/app", token=False), **kw)
    try:
        doc = session.document
        return doc, list(doc.roots)
    finally:
        session.close()
