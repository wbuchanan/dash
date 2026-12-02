"""Helpers of ``test/test_csp_browser.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_csp_browser`` takes
them back by name."""
import json
import os
import subprocess
import sys
import tempfile
import time
import numpy as np
import pandas as pd
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import responsive_probe  # noqa: E402
import asyncio  # noqa: E402
import range_probe  # noqa: E402
#: Every violation the page causes, as "<directive> <blocked URI>", in
#: window.__v and on the console (where it outlives a navigation).
_LISTEN_JS = r"""
document.addEventListener('securitypolicyviolation', (e) => {
  const v = e.violatedDirective + ' ' + e.blockedURI;
  (window.__v = window.__v || []).push(v);
  console.debug('DASHCSPV ' + v + ' ' + (e.sample || ''));
});
"""
#: What an escaping fault would let into a page: an inline handler and an
#: inline script.
_INJECT_JS = r"""
(() => {
  const img = document.createElement('div');
  img.innerHTML = '<img src="data:," onerror="window.__inj_img=1">';
  document.body.appendChild(img);
  const s = document.createElement('script');
  s.text = 'window.__inj_script=1;';
  document.body.appendChild(s);
  return 0;
})()
"""
#: The view of a model, found by walking every root view's children.
_HELPERS_JS = r"""
window.__dash_view = (model) => {
  const seen = new Set();
  const walk = (v) => {
    if (!v || seen.has(v)) return null;
    seen.add(v);
    if (v.model === model) return v;
    for (const k of ['child_views', 'children_views', 'renderer_views']) {
      let c = null;
      try { c = v[k]; } catch (e) { c = null; }
      if (!c) continue;
      const arr = (c instanceof Map) ? [...c.values()]
        : (typeof c[Symbol.iterator] === 'function' ? [...c] : []);
      for (const x of arr) { const r = walk(x); if (r) return r; }
    }
    return null;
  };
  for (const v of Object.values(Bokeh.index)) {
    const r = walk(v);
    if (r) return r;
  }
  return null;
};
window.__dash_models = (type) => {
  const out = [];
  for (const d of Bokeh.documents)
    for (const m of d.all_models) if (m.type === type) out.push(m);
  return out;
};
0
"""
_READY_JS = ("document.readyState === 'complete' && !!window.Bokeh && "
             "Bokeh.documents.length > 0 && "
             "Object.keys(Bokeh.index).length > 0 && "
             "Object.values(Bokeh.index).every(v => v.has_finished())")
#: Where the first scatter's fourth point is drawn, in page pixels.
_POINT_JS = r"""
(() => {
  let fig = null, gr = null;
  for (const m of __dash_models('Figure')) { if (!fig) fig = m; }
  for (const r of fig.renderers)
    if (r.type === 'GlyphRenderer' && r.data_source.get_length() > 3) {
      gr = r; break; }
  const fv = __dash_view(fig);
  const d = gr.data_source.data;
  const sx = fv.frame.x_scale.compute(d[gr.glyph.x.field][3]);
  const sy = fv.frame.y_scale.compute(d[gr.glyph.y.field][3]);
  const r = fv.canvas_view.el.getBoundingClientRect();
  return JSON.stringify([r.left + sx, r.top + sy]);
})()
"""
#: The text of every visible tooltip, shadow roots included.
_TOOLTIP_JS = r"""
(() => {
  const out = [];
  const walk = (root) => { for (const el of root.querySelectorAll('*')) {
    if (el.shadowRoot) walk(el.shadowRoot);
    if (String(el.className || '').includes('bk-tooltip-content')) {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) out.push(el.textContent);
    } } };
  walk(document);
  return JSON.stringify(out);
})()
"""


class _CspProbe(range_probe.RangeProbe):
    """One page, file or http, held open in headless Chrome with the
    violation listener registered before it loads."""

    def __init__(self, url, downloads=None, ready=_READY_JS, timeout=60):
        super().__init__(os.devnull, timeout=timeout)
        self.url = url
        self.downloads = downloads
        self.ready = ready
        self.console = []

    def __enter__(self):
        if not self.chrome:
            raise RuntimeError("no Chrome binary (set DASH_CHROME)")
        port = range_probe._free_port()
        self._profile = tempfile.mkdtemp(prefix="dash_csp_probe_")
        self._proc = subprocess.Popen(
            responsive_probe.chrome_argv(self.chrome) + [
             "--headless=new", "--no-first-run",
             "--no-default-browser-check", *self.CHROME_GPU_FLAGS,
             "--user-data-dir=" + self._profile,
             "--remote-debugging-port=%d" % port,
             "--window-size=1400,1000", "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            ws = self._page_ws(port)
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._ws = self._run(self._connect(ws))
            self._send("Runtime.enable")
            self._send("Page.enable")
            self._send("Page.addScriptToEvaluateOnNewDocument",
                       {"source": _LISTEN_JS})
            if self.downloads:
                self._send("Browser.setDownloadBehavior",
                           {"behavior": "allow",
                            "downloadPath": self.downloads})
            self._send("Page.navigate", {"url": self.url})
            self._wait_for(self.ready)
            self._eval(_HELPERS_JS)
            time.sleep(0.3)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    async def _call(self, method, params):
        self._seq += 1
        mid = self._seq
        await self._ws.write_message(json.dumps(
            {"id": mid, "method": method, "params": params or {}}))
        while True:
            raw = await self._ws.read_message()
            if raw is None:
                raise RuntimeError("Chrome closed the DevTools connection")
            msg = json.loads(raw)
            ev = msg.get("method")
            if ev == "Runtime.exceptionThrown":
                d = msg.get("params", {}).get("exceptionDetails", {})
                self._errors.append(
                    (d.get("exception") or {}).get("description")
                    or d.get("text") or "exception")
            elif ev == "Runtime.consoleAPICalled":
                args = msg.get("params", {}).get("args", [])
                if args and str(args[0].get("value", "")).startswith(
                        "DASHCSPV "):
                    self.console.append(args[0]["value"][len("DASHCSPV "):])
            if msg.get("id") == mid:
                return msg

    # ---- what a test reads and does ---------------------------------------
    def violations(self):
        return json.loads(self._eval("JSON.stringify(window.__v || [])"))

    def inject(self):
        self._eval(_INJECT_JS)
        time.sleep(0.5)

    def ran(self):
        return self._eval("[!!window.__inj_img, !!window.__inj_script]")

    def in_task(self, js):
        """Run *js* as a page task, as a user's action runs."""
        self._eval("setTimeout(() => { %s }, 0); 0" % js)

    def read(self, js):
        return json.loads(self._eval(js))

    def wait_change(self, js, before, timeout=10.0):
        """*js*'s value once it differs from *before*, or the last one."""
        end = time.time() + timeout
        cur = self.read(js)
        while cur == before and time.time() < end:
            time.sleep(0.1)
            cur = self.read(js)
        return cur


def _frame(n=20):
    i = np.arange(n, dtype=float)
    return pd.DataFrame({
        "mpg": 12.0 + 29.0 * ((i * 7) % n) / max(n - 1, 1),
        "weight": np.linspace(1760.0, 4840.0, n),
        "foreign": (i % 2),
    })


def _graph(name, plots, **go):
    go["name"] = name
    return {"name": name, "plots": plots, "graph_options": go,
            "if_expr": "", "in_expr": ""}


def _scatter(**opts):
    return {"type": "scatter", "yvar": "mpg", "xvar": "weight",
            "options": opts}


def _url(path):
    return "file://" + path
