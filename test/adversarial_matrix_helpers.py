"""Helpers of ``test/test_adversarial_matrix.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_adversarial_matrix`` takes
them back by name."""
import base64
import json
import os
import re
import socket
import struct
import subprocess
import sys
import time
import types
import urllib.request
import warnings
import pandas as pd
from bokeh.document import Document
from bokeh.models import Div
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
import dash_render as dr
from serve_token_probe import TEST_TOKEN, token_args  # noqa: E402
from conftest import make_data_json, exec_app
_DF = pd.DataFrame({
    "mpg": [22.0, 17.0, 25.0, 30.0, 21.0, 19.0, 14.0, 28.0, 16.0, 23.0],
    "weight": [2930.0, 3350.0, 2200.0, 1800.0, 3000.0, 3100.0, 4080.0,
               2010.0, 3600.0, 2650.0],
    "foreign": [0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0],
    "price": [4099.0, 4749.0, 3799.0, 4816.0, 5788.0, 4453.0, 5189.0,
              10372.0, 4082.0, 11385.0],
})
_SCATTER = {"type": "scatter", "yvar": "mpg", "xvar": "weight", "options": {}}


def _kpi(update="both", if_expr=""):
    return {"name": "k1", "stat": "mean", "var": "mpg", "fmt": "%9.2f",
            "title": "Mean mpg", "subtitle": "", "color": "", "bgcolor": "",
            "update": update, "if_expr": if_expr, "in_expr": ""}


def _write_inputs(tmp_path, spec, df=_DF):
    sp = os.path.join(str(tmp_path), "spec.json")
    dp = os.path.join(str(tmp_path), "data.json")
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(spec, fh)
    with open(dp, "w", encoding="utf-8") as fh:
        json.dump(make_data_json(df), fh)
    return sp, dp


def _app_source(tmp_path, spec, df=_DF):
    """The generated server app's source for *spec*."""
    sp, dp = _write_inputs(tmp_path, spec, df)
    op = os.path.join(str(tmp_path), "app.py")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        dr.ServerAppBuilder(sp, dp).build(op)
    with open(op, encoding="utf-8") as fh:
        return fh.read()
_CURDOC_ATTACH = "if __name__ != '__main__':\n    make_document(curdoc())"


def _load_app(src, tag):
    """The generated app as a namespace, with everything it defines --
    make_document, the limiters, _HealthHandler, the launcher's parser and
    _dash_server_app -- and without attaching a document to curdoc() or
    running the launcher."""
    assert _CURDOC_ATTACH in src, "the generated app's curdoc attach moved"
    ns = {"__name__": "dash_matrix_app_%s" % tag}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exec_app(src.replace(_CURDOC_ATTACH, "pass"),
                 "dash_matrix_app_%s.py" % tag, ns)
    # WP-29 P0.12a: the key Gate B checks, as _dash_server_app installs it.
    ns["_DASH_SERVE_TOKEN"] = TEST_TOKEN
    return ns


class _Req:
    def __init__(self, remote_ip="10.0.0.1", arguments=None, **headers):
        self.remote_ip = remote_ip
        self.headers = headers
        # WP-29 P0.12a: a session request carries the dashboard's key.
        self.arguments = token_args() if arguments is None else arguments


class _SessionDoc(Document):
    """A Document with a session context carrying *request*, as Bokeh gives
    make_document one; a subclass, so Document itself is never patched."""

    def __init__(self, request):
        super().__init__()
        self._matrix_request = request

    @property
    def session_context(self):
        return types.SimpleNamespace(request=self._matrix_request)


def _session(ns, request=None):
    doc = _SessionDoc(request) if request is not None else Document()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        ns["make_document"](doc)
    return doc


def _texts(doc):
    return " ".join(d.text for d in doc.select({"type": Div}))


def _unthrottled(model, attr):
    """The callback registered for *attr* on *model*, unwrapped from the
    event throttle so a test drives the recompute directly."""
    cbs = model._callbacks.get(attr, [])
    assert cbs, f"no callback on {type(model).__name__}.{attr}"
    return cbs[0]


def _page_blocks(page):
    """The raw text of the document blocks a saved page embeds, as the page
    carries them -- HTML-escaped by Bokeh.  file_html (every layout but bs)
    writes a ``<script type="application/json">`` block; components()
    (layout(bs)) writes the JS string ``const docs_json = '...'``, whose
    backslashes are doubled (test_layout_tabs.py reads them the same way)."""
    blocks = re.findall(r'<script type="application/json" id="[^"]+">'
                        r'\s*(.*?)\s*</script>', page, re.S)
    blocks += [m.group(1).replace("\\\\", "\\") for m in
               re.finditer(r"const docs_json = '(.*?)';", page, re.S)]
    return blocks


def _health(ns, request):
    """(status, body) from ``_HealthHandler`` for *request*: prepare(), then
    get() when prepare() let it through."""
    seen = {"status": 200, "body": []}

    class _Handler(ns["_HealthHandler"]):
        def set_status(self, code, reason=None):
            seen["status"] = code

        def set_header(self, name, value):
            pass

        def finish(self, chunk=None):
            seen["finished"] = True
            if chunk:
                seen["body"].append(chunk)

        def write(self, chunk):
            seen["body"].append(chunk)

    handler = object.__new__(_Handler)
    handler.request = request
    handler.prepare()
    if not seen.get("finished"):
        handler.get()
    return seen["status"], "".join(seen["body"])


from common_helpers import _free_port  # noqa: E402,F401


class _LiveApp:
    """The generated app running itself -- ``python app.py --port P``, the
    launcher ``dash serve`` runs -- with ``BOKEH_ALLOW_WS_ORIGIN`` unset
    unless *env* sets it (``{port}`` in a value is the app's port).

    Stopped on every path.  test_server_serves.py's _Launched raises out of
    ``__enter__`` when the app exits early or never answers, and a context
    manager whose ``__enter__`` raises gets no ``__exit__``, so an app still
    starting was left running; here a failure while starting stops the
    process before it propagates.  The app's output goes to a file, not a
    pipe that a chatty app could fill and stall on, and is quoted when the
    app will not start.  ``--show`` is never passed: no browser opens."""

    def __init__(self, app_path, env=None):
        self.app = app_path
        self.env = dict(env or {})
        self.port = None
        self.proc = None
        self._log = None
        self._log_path = app_path + ".log"

    def __enter__(self):
        self.port = _free_port()
        env = {k: v for k, v in os.environ.items()
               if k != "BOKEH_ALLOW_WS_ORIGIN"}
        # WP-29 P0.12a: the app runs with the shared test key unless *env*
        # maps DASH_SERVE_TOKEN to None, which removes it.
        env["DASH_SERVE_TOKEN"] = TEST_TOKEN
        # WP-30 P1.31a: one shared live app serves a whole class's page
        # requests, more than the default 20 within Bokeh's 15 s unused
        # lifetime; the cap itself is test_served_resources.py's.
        env["DASH_MAX_SESSIONS"] = "1000000"
        for k, v in self.env.items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v.format(port=self.port)
        try:
            self._log = open(self._log_path, "w", encoding="utf-8")
            self.proc = subprocess.Popen(
                [sys.executable, self.app, "--port", str(self.port)],
                cwd=os.path.dirname(self.app), env=env,
                stdout=self._log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 60
            while not self._answers():
                if self.proc.poll() is not None:
                    raise AssertionError(
                        "the app exited early:\n" + self._tail())
                if time.monotonic() > deadline:
                    raise AssertionError(
                        "the app never answered:\n" + self._tail())
                time.sleep(0.2)
        except BaseException:
            self._stop()
            raise
        return self

    def __exit__(self, *exc):
        self._stop()
        return False

    def _answers(self):
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/health" % self.port,
                    timeout=5) as r:
                return r.status == 200
        except OSError:          # refused, reset, or an HTTP error status
            return False

    def _stop(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=15)
        if self._log is not None and not self._log.closed:
            self._log.close()

    def _tail(self):
        self._log.flush()
        with open(self._log_path, encoding="utf-8", errors="replace") as fh:
            return fh.read()[-3000:]

    def session(self, origin, jwt=None):
        """``(status, first message type)`` for a browser's websocket
        handshake sent with *origin* -- the page fetched for its session
        token, then ``/ws`` asked to upgrade with the Bokeh subprotocol and
        that token, as BokehJS asks.  ``(101, "ACK")`` is a session opened;
        a refusal is its status and None.  Measured 24sep2026 on this app:
        an origin it allows is answered 101 and then the server's ACK, one
        it does not is answered 403 before any upgrade."""
        if jwt is None:
            # WP-29 P0.12a: the keyed page gives the session JWT.
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/?token=%s" % (self.port, TEST_TOKEN),
                    timeout=10) as r:
                page = r.read().decode("utf-8", "replace")
            m = re.search(r'"token":\s*"([^"]+)"', page)
            assert m, "the served page carries no session token"
            jwt = m.group(1)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = ("GET /ws HTTP/1.1\r\n"
                   "Host: 127.0.0.1:%d\r\n"
                   "Upgrade: websocket\r\n"
                   "Connection: Upgrade\r\n"
                   "Sec-WebSocket-Key: %s\r\n"
                   "Sec-WebSocket-Version: 13\r\n"
                   "Sec-WebSocket-Protocol: bokeh, %s\r\n"
                   "Origin: %s\r\n\r\n") % (self.port, key, jwt, origin)
        with socket.create_connection(("127.0.0.1", self.port),
                                      timeout=10) as s:
            s.sendall(request.encode("utf-8"))
            buf = b""
            while b"\r\n\r\n" not in buf:
                chunk = s.recv(4096)
                assert chunk, "the connection closed inside the response"
                buf += chunk
            head, _, buf = buf.partition(b"\r\n\r\n")
            status = re.match(rb"HTTP/1\.[01] (\d{3}) ", head)
            assert status, head[:200]
            if int(status.group(1)) != 101:
                return int(status.group(1)), None

            def _take(n):
                nonlocal buf
                while len(buf) < n:
                    chunk = s.recv(4096)
                    assert chunk, "the connection closed inside a frame"
                    buf += chunk
                out, buf = buf[:n], buf[n:]
                return out

            # The server's first frame, unmasked: the ACK message's header.
            b0, b1 = _take(2)
            assert b0 & 0x0F == 1, "the first frame is not text: %r" % b0
            size = b1 & 0x7F
            if size == 126:
                size = struct.unpack(">H", _take(2))[0]
            elif size == 127:
                size = struct.unpack(">Q", _take(8))[0]
            return 101, json.loads(_take(size))["msgtype"]


def _launcher_said(app):
    """What a running _LiveApp's launcher has written to its console."""
    with open(app._log_path, encoding="utf-8") as fh:
        return fh.read()
