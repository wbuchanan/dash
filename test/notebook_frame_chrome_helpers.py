"""Helpers of ``test/test_notebook_frame_chrome.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_notebook_frame_chrome`` takes
them back by name."""
import json
import os
import subprocess
import sys
import tempfile
import time
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import range_probe  # noqa: E402
import responsive_probe  # noqa: E402
_AUTO = {"autoAttach": True, "waitForDebuggerOnStart": True,
         "flatten": True}
#: Each drawn Toolbar view's [autohide, computed visibility], found as the
#: page's script finds them (Bokeh.index's root views' children(),
#: toolbar_view and child_views); only views whose element is in the page.
_SHOWN_TOOLBARS_JS = r"""
(function () {
  var out = [], done = new Set();
  var walk = function (v) {
    if (!v || done.has(v)) return;
    done.add(v);
    if (v.model && v.model.type === "Toolbar" && v.el && v.el.isConnected)
      out.push([v.model.autohide, getComputedStyle(v.el).visibility]);
    if (typeof v.children === "function") for (var c of v.children()) walk(c);
    if (v.toolbar_view) walk(v.toolbar_view);
    if (v.child_views) for (var k of v.child_views) walk(k);
  };
  if (window.Bokeh && Bokeh.index) for (var v of Bokeh.index) walk(v);
  return JSON.stringify(out);
})()
"""
_FRAME_READY_JS = ("document.readyState === 'complete' && !!window.Bokeh "
                   "&& Bokeh.documents.length > 0 && "
                   "Bokeh.index.roots.length > 0 && "
                   "JSON.parse(%s).length > 0" % _SHOWN_TOOLBARS_JS.strip())


class FrameProbe(range_probe.RangeProbe):
    """A top page holding sealed frames, each reached through the session
    Chrome attaches it on (A-2)."""

    def __init__(self, path, timeout=60):
        super().__init__(path, timeout=timeout)
        self.sessions = []

    def __enter__(self):
        port = range_probe._free_port()
        self._profile = tempfile.mkdtemp(prefix="dash_nb_probe_")
        self._proc = subprocess.Popen(
            responsive_probe.chrome_argv(self.chrome) + [
                "--headless=new", "--no-first-run",
                "--no-default-browser-check", *self.CHROME_GPU_FLAGS,
                "--user-data-dir=" + self._profile,
                "--remote-debugging-port=%d" % port,
                "--window-size=1200,900", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import asyncio
            url = self._page_ws(port)
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._ws = self._run(self._connect(url))
            self._send("Runtime.enable")
            self._send("Page.enable")
            self._send("Target.setAutoAttach", _AUTO)
            self._send("Page.navigate", {"url": "file://" + self.path})
            self._wait_for("document.readyState === 'complete'")
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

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
                self.sessions.append(sid)
                for meth, p in (("Runtime.enable", {}), ("Log.enable", {}),
                                ("Target.setAutoAttach", _AUTO),
                                ("Runtime.runIfWaitingForDebugger", {})):
                    self._seq += 1
                    await self._ws.write_message(json.dumps(
                        {"id": self._seq, "method": meth, "params": p,
                         "sessionId": sid}))
            elif m.get("method") == "Runtime.exceptionThrown":
                d = m.get("params", {}).get("exceptionDetails", {})
                self._errors.append(
                    (d.get("exception") or {}).get("description")
                    or d.get("text") or "exception")
            if m.get("id") == mid:
                return m

    def eval_in(self, session, expression):
        msg = self._run(self._call("Runtime.evaluate", {
            "expression": expression, "returnByValue": True}, session))
        res = msg.get("result", {})
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError((d.get("exception") or {}).get("description")
                               or d.get("text") or "evaluation failed")
        return res.get("result", {}).get("value")

    def wait_frames(self, n=1):
        """The sessions of the first *n* frames, once each has drawn."""
        end = time.time() + self.timeout
        while time.time() < end:
            self._eval("0")       # reads the attach events
            if len(self.sessions) >= n and all(
                    self.eval_in(s, _FRAME_READY_JS)
                    for s in self.sessions[:n]):
                return self.sessions[:n]
            time.sleep(0.2)
        raise RuntimeError("the frames did not draw")
