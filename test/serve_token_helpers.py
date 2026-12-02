"""Helpers of ``test/test_serve_token.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_serve_token`` takes
them back by name."""
import logging
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import warnings
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _ROOT)
sys.path.insert(0, _HERE)
from conftest import exec_app  # noqa: E402
_LOGGERS = ("tornado.access", "tornado.general", "tornado.application")


from common_helpers import _free_port  # noqa: E402,F401


def _drop_filters():
    for name in _LOGGERS:
        lg = logging.getLogger(name)
        for f in list(lg.filters):
            if getattr(f, "_dash_redacts_queries", False):
                lg.removeFilter(f)


def _status(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.headers, \
                r.reason
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), e.headers, \
            e.reason


class _Proc:
    """A live process (the app, ``bokeh serve`` or a patched start), its
    output kept by a reader thread; stopped with SIGINT, so its ``finally``
    and ``atexit`` run, then killed if it will not stop."""

    def __init__(self, cmd, env=None, ready="/health", port=None, cwd=None):
        self.cmd = cmd
        self.port = port
        self.ready = ready
        self.cwd = cwd
        self.env = {k: v for k, v in os.environ.items()
                    if k not in ("DASH_SERVE_TOKEN", "BOKEH_ALLOW_WS_ORIGIN")}
        for k, v in (env or {}).items():
            if v is None:
                self.env.pop(k, None)
            else:
                self.env[k] = v
        self.lines = []
        self.proc = None

    def _read(self):
        for line in iter(self.proc.stdout.readline, ""):
            self.lines.append(line.rstrip("\n"))

    def said(self):
        return "\n".join(self.lines)

    def __enter__(self):
        self.proc = subprocess.Popen(
            self.cmd, env=self.env, cwd=self.cwd, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            errors="replace")
        threading.Thread(target=self._read, daemon=True).start()
        try:
            deadline = time.monotonic() + 60
            while True:
                st = _status("http://127.0.0.1:%d%s" % (self.port,
                                                        self.ready))[0] \
                    if self._listening() else None
                if st == 200:
                    break
                if self.proc.poll() is not None:
                    time.sleep(0.3)
                    raise AssertionError("exited early:\n" + self.said())
                if time.monotonic() > deadline:
                    raise AssertionError("never answered:\n" + self.said())
                time.sleep(0.2)
        except BaseException:
            self.stop()
            raise
        return self

    def _listening(self):
        try:
            with socket.create_connection(("127.0.0.1", self.port), 1):
                return True
        except OSError:
            return False

    def stop(self):
        if self.proc is not None and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=15)
        time.sleep(0.2)

    def __exit__(self, *exc):
        self.stop()
        return False

    def wait_for(self, pred, seconds=15):
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            if pred(self.said()):
                return True
            time.sleep(0.1)
        return pred(self.said())


def _app_cmd(app, port, *extra):
    return [sys.executable, app, "--port", str(port)] + list(extra)


# ===========================================================================
# The generated app: Gate A, the self-made key, __main__
# ===========================================================================
def _run_main(src, argv, monkeypatch, seen):
    """Run the app's ``__main__`` with Bokeh's Server replaced by a recorder
    and its loop by a fake that records ``call_later``."""
    import bokeh.server.server as bss

    class _Loop:
        def add_callback(self, fn, *a):
            seen.setdefault("callbacks", []).append(
                getattr(fn, "__name__", ""))

        def call_later(self, delay, fn, *a):
            seen.setdefault("later", []).append((delay, fn) + a)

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
            seen["show"] = True

        def stop(self):
            seen["stopped"] = True

    monkeypatch.setattr(bss, "Server", _Server)
    monkeypatch.setattr(sys, "argv", argv)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        exec_app(src, "app.py", {"__name__": "__main__"})
