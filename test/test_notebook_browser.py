"""An exported notebook's dash frames, in headless Chrome (WP-51 TL-2).

The executed notebook_e2e.ipynb of test_notebook_e2e.py's run (one run
per process, ``executed_runs``) is exported with nbconvert's lab template
and opened from disk in headless Chrome.  Each sealed ``srcdoc`` frame
must hold a drawn Bokeh canvas and log no error, in the order the
notebook shows them, and the covered line must sit under each frame:
hidden while the frame renders, shown once the frame is gone (an
untrusted notebook).  A ``layout(bs)`` page's frame is its page's own
height (Q-5(a)).

Chrome runs every sealed frame out of process (trial M5, A-2): the probe
auto-attaches to each frame with ``waitForDebuggerOnStart``, enables
Runtime and Log in its session and resumes it, and reaches the frame
through that session; a frame Chrome keeps in process is reached through
its default execution context instead.  Errors count per frame: the top
page's own (the lab template's scripts, whose hosts this Chrome cannot
resolve, so nothing is fetched) do not.  No server runs and no test fires
a toolbar save.
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402
import range_probe  # noqa: E402
import responsive_probe  # noqa: E402
from test_notebook_e2e import (_FRAME_TITLES, _SAVED_FRAMES,  # noqa: E402
                               _covered, executed_runs)

_SANDBOX = "allow-scripts allow-downloads allow-popups"
_AUTO = {"autoAttach": True, "waitForDebuggerOnStart": True,
         "flatten": True}

_FRAME_READY_JS = ("document.readyState === 'complete' && !!window.Bokeh "
                   "&& Bokeh.documents.length > 0")

#: The drawn canvases of a page, through its shadow roots.
_CANVASES_JS = r"""
(() => {
  const c = [];
  const walk = (root) => { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot);
    if (el.tagName === 'CANVAS') { const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) c.push([r.width, r.height]); } } };
  walk(document);
  return c.length;
})()
"""

#: Each sealed frame of the top page, in document order.
_TOP_FRAMES_JS = r"""
JSON.stringify([...document.querySelectorAll('iframe[srcdoc]')].map(f =>
  [f.title, f.getAttribute('sandbox'), f.clientWidth, f.clientHeight]))
"""

#: For frame k: its covered span's text, and what sits at the span's
#: centre (after scrolling the frame into view).
_UNDER_JS = r"""
((k) => {
  const f = document.querySelectorAll('iframe[srcdoc]')[k];
  f.scrollIntoView({block: 'center'});
  const s = f.parentElement.querySelector('span');
  const r = s.getBoundingClientRect();
  const x = r.left + Math.min(r.width, 40) / 2, y = r.top + r.height / 2;
  const e = document.elementFromPoint(x, y);
  return JSON.stringify([s.textContent, e === f,
                         !!e && (e === s || s.contains(e)), x, y]);
})(%d)
"""


class _NotebookProbe(range_probe.RangeProbe):
    """The exported notebook held open in headless Chrome, with every
    sealed frame reached through the session Chrome attaches it on (A-2),
    or through its default execution context when it runs in process."""

    #: Chrome's host rules: no host resolves, so the lab template's CDN
    #: scripts are not fetched and the export is read from disk alone.
    HOST_RULES = "MAP * ~NOTFOUND"

    def __init__(self, path, timeout=120):
        super().__init__(path, timeout=timeout)
        self.attached = {}        # session id -> target id
        self.contexts = {}        # frame id -> default context id (top)
        self.events = []          # (session id or None, kind, text)

    def url(self):
        """The page the probe opens: the file at ``self.path``."""
        return "file://" + self.path

    def __enter__(self):
        port = range_probe._free_port()
        self._profile = tempfile.mkdtemp(prefix="dash_nb_export_")
        self._proc = subprocess.Popen(
            responsive_probe.chrome_argv(self.chrome) + [
                "--headless=new", "--no-first-run",
                "--no-default-browser-check", *self.CHROME_GPU_FLAGS,
                "--host-resolver-rules=" + self.HOST_RULES,
                "--user-data-dir=" + self._profile,
                "--remote-debugging-port=%d" % port,
                "--window-size=1200,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            url = self._page_ws(port)
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._ws = self._run(self._connect(url))
            for method, params in (("Runtime.enable", None),
                                   ("Log.enable", None),
                                   ("Page.enable", None),
                                   ("Target.setAutoAttach", _AUTO)):
                self._send(method, params)
            self._send("Page.navigate", {"url": self.url()})
            self._wait_for("document.readyState === 'complete'")
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def _record(self, m):
        sid = m.get("sessionId")
        method = m.get("method")
        p = m.get("params", {})
        if method == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            self.events.append((sid, "exception",
                                (d.get("exception") or {}).get("description")
                                or d.get("text") or "exception"))
        elif method == "Runtime.consoleAPICalled" and p.get("type") == "error":
            self.events.append((sid, "console", " ".join(
                str(a.get("value", a.get("description", "")))
                for a in p.get("args", []))))
        elif method == "Log.entryAdded" and \
                p.get("entry", {}).get("level") == "error":
            self.events.append((sid, "log", p["entry"].get("text", "")))
        elif method == "Runtime.executionContextCreated" and sid is None:
            aux = p.get("context", {}).get("auxData", {})
            if aux.get("isDefault") and aux.get("frameId"):
                self.contexts[aux["frameId"]] = p["context"]["id"]

    async def _call(self, method, params, session=None):
        self._seq += 1
        mid = self._seq
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        await self._ws.write_message(json.dumps(msg))
        while True:
            raw = await self._ws.read_message()
            if raw is None:
                raise RuntimeError("Chrome closed the DevTools connection")
            m = json.loads(raw)
            if m.get("method") == "Target.attachedToTarget":
                sid = m["params"]["sessionId"]
                self.attached[sid] = m["params"]["targetInfo"]["targetId"]
                for meth, p in (("Runtime.enable", {}), ("Log.enable", {}),
                                ("Target.setAutoAttach", _AUTO),
                                ("Runtime.runIfWaitingForDebugger", {})):
                    self._seq += 1
                    await self._ws.write_message(json.dumps(
                        {"id": self._seq, "method": meth, "params": p,
                         "sessionId": sid}))
            else:
                self._record(m)
            if m.get("id") == mid and m.get("sessionId") == session:
                return m

    def _evaluate(self, route, handle, expression):
        params = {"expression": expression, "returnByValue": True}
        session = None
        if route == "out-of-process":
            session = handle
        else:
            params["contextId"] = handle
        msg = self._run(self._call("Runtime.evaluate", params, session))
        res = msg.get("result", {})
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError((d.get("exception") or {}).get("description")
                               or d.get("text") or "evaluation failed")
        return res.get("result", {}).get("value")

    def _frame_id(self, k):
        """The frame id of the top page's *k*-th ``iframe[srcdoc]``: an
        out-of-process frame's id is its attached target's id."""
        obj = self._send("Runtime.evaluate", {
            "expression": "document.querySelectorAll('iframe[srcdoc]')[%d]"
                          % k})["result"]["result"].get("objectId")
        if not obj:
            return None
        node = self._send("DOM.describeNode", {"objectId": obj})
        self._send("Runtime.releaseObject", {"objectId": obj})
        return node.get("result", {}).get("node", {}).get("frameId")

    def frames(self):
        """Per ``iframe[srcdoc]`` in document order: title, sandbox, width,
        height, route ("out-of-process" or "in-process") and handle (the
        frame's session, or its context id in the top page)."""
        self._eval("0")             # reads the attach events
        top = json.loads(self._eval(_TOP_FRAMES_JS))
        by_target = {t: s for s, t in self.attached.items()}
        out = []
        for k, (title, sandbox, w, h) in enumerate(top):
            fid = self._frame_id(k)
            if fid in by_target:
                route, handle = "out-of-process", by_target[fid]
            else:
                route, handle = "in-process", self.contexts.get(fid)
            out.append({"title": title, "sandbox": sandbox, "width": w,
                        "height": h, "route": route, "handle": handle,
                        "session": by_target.get(fid)})
        return out

    def in_frame(self, k, js):
        f = self.frames()[k]
        return self._evaluate(f["route"], f["handle"], js)

    def errors_in_frame(self, k):
        f = self.frames()[k]
        key = f["session"] if f["route"] == "out-of-process" else None
        if key is None:
            return None             # an in-process frame shares the top's
        return [(kind, text) for sid, kind, text in self.events
                if sid == key]

    def wait_drawn(self, n):
        """Until each of the first *n* frames holds a drawn canvas, up to
        the probe's timeout; returns the frames."""
        end = time.time() + self.timeout
        while time.time() < end:
            fr = self.frames()
            if len(fr) >= n and all(
                    f["handle"] is not None
                    and self._evaluate(f["route"], f["handle"],
                                       _FRAME_READY_JS)
                    and self._evaluate(f["route"], f["handle"],
                                       _CANVASES_JS) > 0
                    for f in fr[:n]):
                return fr
            time.sleep(0.3)
        raise RuntimeError("the frames did not draw")


def _collapse(s):
    return " ".join(str(s).split())


@pytest.fixture(scope="module")
def exported(request, tmp_path_factory):
    """The executed notebook_e2e.ipynb exported with the lab template,
    and its run folder."""
    from nbconvert import HTMLExporter
    nb, work = executed_runs(request, tmp_path_factory)["notebook_e2e"]
    out = tmp_path_factory.mktemp("export")
    env = dict(NK.jupyter_env(out),
               JUPYTER_PATH=os.path.join(sys.base_prefix, "share", "jupyter"))
    saved = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        body, _res = HTMLExporter(template_name="lab").from_notebook_node(nb)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    path = os.path.join(str(out), "browser.html")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    keep = os.environ.get("DASH_NB_E2E_KEEP", "")
    if keep:
        os.makedirs(keep, exist_ok=True)
        with open(os.path.join(keep, "browser.html"), "w",
                  encoding="utf-8") as fh:
            fh.write(body)
    return path, work


@pytest.fixture(scope="module")
def probe(exported):
    if responsive_probe.find_chrome() is None:
        pytest.fail("headless Chrome is not installed (set DASH_CHROME)")
    with _NotebookProbe(exported[0], timeout=120) as p:
        p.wait_drawn(len(_FRAME_TITLES))
        yield p


class TestTheExport:

    def test_the_frames_in_order(self, probe):
        fr = probe.frames()
        assert [f["title"] for f in fr] == _FRAME_TITLES
        assert {f["sandbox"] for f in fr} == {_SANDBOX}
        # Chrome 157 runs each sealed frame out of process (trial M5).
        assert {f["route"] for f in fr} == {"out-of-process"}

    def test_each_frame_draws_a_canvas(self, probe):
        for k, f in enumerate(probe.frames()):
            assert probe.in_frame(k, _FRAME_READY_JS), f["title"]
            assert probe.in_frame(k, _CANVASES_JS) > 0, f["title"]

    def test_no_frame_logs_an_error(self, probe):
        time.sleep(1.0)
        probe._eval("0")
        for k, f in enumerate(probe.frames()):
            assert probe.errors_in_frame(k) == [], f["title"]

    def test_the_line_is_under_each_frame(self, probe, exported):
        work = exported[1]
        for k, f in enumerate(probe.frames()):
            text, covered, _shown, _x, _y = json.loads(
                probe._eval(_UNDER_JS % k))
            path = _SAVED_FRAMES.get(f["title"])
            want = _covered(f["title"],
                            os.path.join(work, path) if path else None)
            got = _collapse(text)
            if path:
                m = re.search(r", saved to (.*?)\. Trust", got)
                assert m and os.path.realpath(m.group(1)) == \
                    os.path.realpath(os.path.join(work, path)), got
                got = got.replace(m.group(1), os.path.join(work, path))
            assert got == _collapse(want), (f["title"], got)
            assert covered, f["title"]

    def test_the_bs_frame_is_its_page_s_height(self, probe, exported):
        (k,) = [k for k, f in enumerate(probe.frames())
                if f["title"] == "BS build"]
        f = probe.frames()[k]
        page = os.path.join(exported[1], _SAVED_FRAMES["BS build"])
        with range_probe.RangeProbe(page, timeout=120) as alone:
            alone._send("Emulation.setDeviceMetricsOverride",
                        {"width": f["width"], "height": 50,
                         "deviceScaleFactor": 1, "mobile": False})
            time.sleep(1.0)
            own = alone._eval("document.documentElement.scrollHeight")
        # The page's own probe unset the event loop; the notebook's needs it.
        asyncio.set_event_loop(probe._loop)
        assert abs(f["height"] - own) <= 4, (f["width"], f["height"], own)

    def test_the_line_shows_without_the_frame(self, probe):
        n = len(probe.frames())
        for k in range(n - 1, -1, -1):
            _t, covered, _s, x, y = json.loads(probe._eval(_UNDER_JS % k))
            assert covered, k
            shown = probe._eval(
                "((k, x, y) => { const f = document.querySelectorAll("
                "'iframe[srcdoc]')[k], s = f.parentElement.querySelector("
                "'span'); f.remove(); const e = document.elementFromPoint("
                "x, y); return !!e && (e === s || s.contains(e)); })"
                "(%d, %f, %f)" % (k, x, y))
            assert shown, k
