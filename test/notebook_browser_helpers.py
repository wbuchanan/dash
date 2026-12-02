"""Helpers of ``test/test_notebook_browser.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_notebook_browser`` takes
them back by name."""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import range_probe  # noqa: E402
import responsive_probe  # noqa: E402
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
