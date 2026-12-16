"""The end-to-end notebook in JupyterLab and Notebook 7, live (WP-51 TL-3).

G3, the maintainer's front-end check, automated (index Q-10).  One
Jupyter server (``notebook_kernel.jupyter_server``: 127.0.0.1, a random
token, a fresh root holding only these notebooks, isolated settings,
shut down and its root deleted after; index Q-9) serves JupyterLab 4.4
and Notebook 7.4 to headless Chrome.  In each front-end:

* the executed notebook_e2e.ipynb of test_notebook_e2e.py's run, written
  as dash's tooling writes it (``write_executed``: consecutive streams
  merged, Q-11), opens untrusted and shows the covered line where each
  frame goes; trusted, it shows each cell's frames once, in order; saved
  through the front-end, the file still holds them once (the front-ends
  doubled the frames of a cell with consecutive stdout outputs, G3);
* notebook_e2e.ipynb itself runs live on the project's kernel (Run All,
  one Stata slot held): each cell shows the frames test_notebook_e2e.py's
  run showed, in order, once, also in the file the front-end saves;
* every frame, scrolled on screen, lays its toolbar's row out whole (A-3;
  Bokeh kept a row cut down to the overflow button when it drew the
  toolbar while the front-end hid the frame, G3), keeps the one toolbar
  laid over a page hidden until the pointer is over it, as a browser does
  (Q-12; shown always, it covered a title), and logs no error;
* in the JupyterLab Dark theme each frame stays white.

Chrome runs each sealed frame out of process (A-2); every frame is
reached through the session Chrome attaches it on.  The front-ends hide
a cell scrolled out of view, so each frame is scrolled on screen before
it is read.  Set DASH_NB_FRONTENDS_SHOTS=<folder> to keep a screenshot of
each frame's cell in each view there.
"""
import base64
import copy
import json
import os
import re
import struct
import sys
import time
import zlib

import pytest

pytestmark = pytest.mark.notebook_e2e

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)

import notebook_kernel as NK  # noqa: E402
import responsive_probe  # noqa: E402
from notebook_browser_helpers import _NotebookProbe  # noqa: E402
from notebook_e2e_helpers import (
    _FIXTURES,
    _FRAME_TITLES,
    _INNER_DO,
    _SAVED_FRAMES,
    _covered,
    _substitute,
    _titles,
    executed_runs)

#: The front-ends: JupyterLab's and Notebook 7's page of a notebook.
FRONTS = {"lab": "lab/tree/", "nb7": "notebooks/"}
_SHOTS = os.environ.get("DASH_NB_FRONTENDS_SHOTS", "")

#: The notebook panel showing *path*, kept as ``window.__panel``; false
#: until the front-end has loaded it.
_READY_JS = r"""
((path) => { const a = window.jupyterapp;
  if (!a || !a.shell || !a.shell.widgets) return false;
  const w = [...a.shell.widgets('main')].find(
    w => w.context && w.context.path === path);
  if (!w || !w.context.isReady || !w.content || !w.content.widgets
      || !w.content.widgets.length) return false;
  window.__panel = () => w; return true; })(%s)
"""
_IDLE_JS = r"""
(() => { const s = __panel().sessionContext;
  return !!(s && s.isReady && s.session && s.session.kernel
            && s.session.kernel.status === 'idle'); })()
"""
#: Run All, as the Run menu does (the deliberate error cells are tagged
#: raises-exception, so it goes on past them).
_RUN_JS = r"""
(() => { jupyterapp.shell.activateById(__panel().id);
  jupyterapp.commands.execute('notebook:run-all-cells'); return 1; })()
"""
_DONE_JS = r"""
(() => { const w = __panel(), k = w.sessionContext.session.kernel;
  return k.status === 'idle' && w.content.widgets.every(
    c => c.model.type !== 'code' || c.model.executionCount !== null); })()
"""
_TRUST_JS = r"""
(() => { jupyterapp.shell.activateById(__panel().id);
  jupyterapp.commands.execute('notebook:trust'); return 1; })()
"""
_ACCEPT_JS = r"""
(() => { const b = document.querySelector(
    '.jp-Dialog .jp-Dialog-footer .jp-mod-accept');
  if (!b) return false; b.click(); return true; })()
"""
#: Per cell: its tag and the titles of the frames its outputs hold.
_MODEL_JS = r"""
(() => JSON.stringify(__panel().content.widgets.map(c => {
  const m = c.model, t = [];
  if (m.outputs) for (let k = 0; k < m.outputs.length; k++) {
    const d = m.outputs.get(k).toJSON().data || {};
    let h = d['text/html'] || '';
    if (Array.isArray(h)) h = h.join('');
    const x = h.match(/<iframe title="([^"]*)"/) || h.match(
      /class="dash-nb-host" role="group" aria-label="([^"]*)"/);
    if (x) t.push(x[1]); }
  return [m.getMetadata('dash_e2e'), t]; })))()
"""
#: Cell *i* brought into the front-end's window: its frames' titles and
#: its covered lines' text, as its page shows them.
_CELL_JS = r"""
(async (i) => { const nb = __panel().content;
  await nb.scrollToItem(i, 'start');
  await new Promise(r => setTimeout(r, 150));
  const n = nb.widgets[i].node;
  await __settled(n);
  return JSON.stringify([
    __graphs(n).map(__title),
    [...n.querySelectorAll('.dash-nb span')].map(s => s.textContent)]); })(%d)
"""
#: Every cell, where it is: its tag, its frames' titles and its covered
#: lines' text (the front-end holds a cell out of view in the page,
#: hidden).
_ALL_CELLS_JS = r"""
(() => JSON.stringify(__panel().content.widgets.map(c => [
  c.model.getMetadata('dash_e2e'), [
    __graphs(c.node).map(__title),
    [...c.node.querySelectorAll('.dash-nb span')].map(s => s.textContent)]
  ])))()
"""
#: Cell *i*'s covered lines, each scrolled to the window's middle: is it
#: what a reader sees at its own middle (not clipped, not covered)?
_COVERED_SHOWN_JS = r"""
(async (i) => { const nb = __panel().content;
  await nb.scrollToItem(i, 'start');
  await new Promise(r => setTimeout(r, 150));
  const out = [];
  for (const s of nb.widgets[i].node.querySelectorAll('.dash-nb span')) {
    s.scrollIntoView({block: 'center'});
    await new Promise(r => setTimeout(r, 50));
    const r = s.getBoundingClientRect();
    const e = document.elementFromPoint(r.left + Math.min(r.width, 40) / 2,
                                        r.top + r.height / 2);
    out.push(!!e && (e === s || s.contains(e))); }
  return JSON.stringify(out); })(%d)
"""
#: Cell *i*'s first covered line, scrolled to the window's middle.
_COVERED_ON_SCREEN_JS = r"""
(async (i) => { const nb = __panel().content;
  await nb.scrollToItem(i, 'start');
  await new Promise(r => setTimeout(r, 150));
  nb.widgets[i].node.querySelector('.dash-nb').scrollIntoView(
    {block: 'center'});
  return 1; })(%d)
"""
#: The *j*-th graph of cell *i*, scrolled to the window's middle.
_FRAME_EL = "__graphs(__panel().content.widgets[%d].node)[%d]"
#: A cell's graphs as shown: each sealed frame, and each graph drawn in the
#: notebook's page (a host with its shadow root; WP-61); and a graph's
#: title.  Defined in the page once, by _open.
_GRAPHS_JS = r"""
window.__graphs = (n) => [...n.querySelectorAll(
    'iframe[srcdoc], .dash-nb-host')].filter(
  f => f.tagName === 'IFRAME' || !!f.shadowRoot);
window.__title = (f) => f.tagName === 'IFRAME' ? f.title
  : f.getAttribute('aria-label');
// A cell the front-end has just brought on screen draws its shared
// graphs then: wait for each (up to 10 s).
window.__settled = async (n) => { for (let k = 0; k < 100; k++) {
  if ([...n.querySelectorAll('.dash-nb-shared')].every(
      b => b.hasAttribute('data-dash-drawn') || b.hasAttribute('data-dash-err')))
    return; await new Promise(r => setTimeout(r, 100)); } };
1
"""
_ON_SCREEN_JS = r"""
(async (i, j) => { const nb = __panel().content;
  await nb.scrollToItem(i, 'start');
  await new Promise(r => setTimeout(r, 150));
  await __settled(nb.widgets[i].node);
  const f = __graphs(nb.widgets[i].node)[j];
  f.scrollIntoView({block: 'center'});
  await new Promise(r => setTimeout(r, 100));
  const r = f.getBoundingClientRect();
  return JSON.stringify([__title(f), r.left, r.top, r.width, r.height,
                         getComputedStyle(f).backgroundColor,
                         f.tagName === 'IFRAME' ? 'frame' : 'shared']);
})(%d, %d)
"""
#: In a frame: each Toolbar view's location, its items, how many of them
#: its row shows (the rest are in its overflow menu) and its computed
#: visibility (no pointer is over the frame).
_TOOLBARS_JS = r"""
(() => { const out = [], seen = new Set();
  const walk = (v) => { if (!v || seen.has(v)) return; seen.add(v);
    if (v.model && v.model.type === 'Toolbar') out.push(v);
    if (typeof v.children === 'function') for (const c of v.children()) walk(c);
    if (v.toolbar_view) walk(v.toolbar_view);
    const kids = v.child_views; if (kids) for (const k of kids) walk(k); };
  if (window.Bokeh && Bokeh.index) for (const v of Bokeh.index) walk(v);
  // (A toolbar given no room is one dash does not show: a panel grid's
  // inner one, under dash's own over the whole grid.)
  return JSON.stringify(out.filter(t => { const r = t.el.getBoundingClientRect();
      return r.width > 0 && r.height > 0; })
    .map(t => [t.model.location, t._items.length,
    t._items.filter(e => t.shadow_el.contains(e)).length,
    getComputedStyle(t.el).visibility])); })()
"""
#: The same of the *j*-th graph of cell *i* when it is drawn in the
#: notebook's page: the toolbars of dash's own library whose views are
#: inside its shadow root.
_TOOLBARS_SHARED_JS = r"""
((i, j) => { const sh = __graphs(__panel().content.widgets[i].node)[j].shadowRoot;
  const B = window._dashnb_bk[Object.keys(window._dashnb_bk)[0]];
  const inside = (el) => { let n = el; while (n) { if (n === sh) return true;
    n = n.parentNode || n.host; } return false; };
  const out = [], seen = new Set();
  const walk = (v) => { if (!v || seen.has(v)) return; seen.add(v);
    if (v.model && v.model.type === 'Toolbar' && inside(v.el)) out.push(v);
    if (typeof v.children === 'function') for (const c of v.children()) walk(c);
    if (v.toolbar_view) walk(v.toolbar_view);
    const kids = v.child_views; if (kids) for (const k of kids) walk(k); };
  for (const v of B.index) walk(v);
  // (A toolbar given no room is one dash does not show: a panel grid's
  // inner one, under dash's own over the whole grid.)
  return JSON.stringify(out.filter(t => { const r = t.el.getBoundingClientRect();
      return r.width > 0 && r.height > 0; })
    .map(t => [t.model.location, t._items.length,
    t._items.filter(e => t.shadow_el.contains(e)).length,
    getComputedStyle(t.el).visibility])); })(%d, %d)
"""
#: Run cell *i* again and wait for its new graph: the documents dash's
#: library holds before and after (the replaced output's is cleared up).
#: Cell *on* is run first: the notebook's last cells turned the switch off.
_RERUN_JS = r"""
(async (on, i) => { const nb = __panel().content;
  nb.activeCellIndex = on;
  await jupyterapp.commands.execute('notebook:run-cell');
  const B = window._dashnb_bk[Object.keys(window._dashnb_bk)[0]];
  await nb.scrollToItem(i, 'start');
  await new Promise(r => setTimeout(r, 300));
  const old = nb.widgets[i].node.querySelector('.dash-nb-shared');
  const before = B.documents.length;
  nb.activeCellIndex = i;
  await jupyterapp.commands.execute('notebook:run-cell');
  for (let k = 0; k < 240; k++) { await new Promise(r => setTimeout(r, 250));
    const now = nb.widgets[i].node.querySelector('.dash-nb-shared');
    if (now && now !== old && now.hasAttribute('data-dash-drawn')) break; }
  return JSON.stringify([before, B.documents.length, old.isConnected]);
})(%d, %d)
"""
_THEME_JS = r"""
((t) => { jupyterapp.commands.execute('apputils:change-theme', {theme: t});
  return 1; })(%s)
"""


class _FrontEndProbe(_NotebookProbe):
    """A front-end's page held open in headless Chrome, with every sealed
    frame reached through the session Chrome attaches it on (A-2).  Only
    the local server resolves."""

    HOST_RULES = "MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"

    def __init__(self, page, timeout=180):
        super().__init__(os.devnull, timeout=timeout)
        self.page = page

    def url(self):
        return self.page

    def js(self, expression, session=None, wait=False):
        """*expression*'s value, in the page or in the frame *session*;
        a promise is awaited when *wait*."""
        msg = self._run(self._call("Runtime.evaluate", {
            "expression": expression, "returnByValue": True,
            "awaitPromise": wait}, session))
        res = msg.get("result", {})
        if "exceptionDetails" in res:
            d = res["exceptionDetails"]
            raise RuntimeError((d.get("exception") or {}).get("description")
                               or d.get("text") or "evaluation failed")
        return res.get("result", {}).get("value")

    def until(self, expression, timeout, step=0.25):
        end = time.time() + timeout
        while time.time() < end:
            if self.js(expression):
                return True
            time.sleep(step)
        raise RuntimeError("the page never answered %s" % expression[:120])

    def session_of(self, expression):
        """The attached session of the frame the element *expression*
        names, or None."""
        obj = self._send("Runtime.evaluate", {"expression": expression})[
            "result"]["result"].get("objectId")
        if not obj:
            return None
        node = self._send("DOM.describeNode", {"objectId": obj})
        self._send("Runtime.releaseObject", {"objectId": obj})
        fid = node.get("result", {}).get("node", {}).get("frameId")
        return {t: s for s, t in self.attached.items()}.get(fid)

    def png(self, clip=None):
        params = {"format": "png"}
        if clip:
            params["clip"] = dict(clip, scale=1)
        return base64.b64decode(self._send("Page.captureScreenshot", params)[
            "result"]["data"])

    def pixel(self, x, y):
        """The colour at (*x*, *y*) of the page as drawn, as (r, g, b)."""
        return _one_pixel(self.png({"x": x, "y": y, "width": 1,
                                    "height": 1}))

    def shot(self, name):
        if _SHOTS:
            os.makedirs(_SHOTS, exist_ok=True)
            with open(os.path.join(_SHOTS, name + ".png"), "wb") as fh:
                fh.write(self.png())


def _one_pixel(png):
    """(r, g, b) of a 1 x 1 PNG: its one row's first pixel, which every
    PNG filter leaves as it is (each predictor reads zeros there)."""
    pos, data = 8, b""
    while pos < len(png):
        n, kind = struct.unpack(">I4s", png[pos:pos + 8])
        if kind == b"IDAT":
            data += png[pos + 8:pos + 8 + n]
        pos += 12 + n
    return tuple(zlib.decompress(data)[1:4])


from notebook_browser_helpers import _collapse  # noqa: E402,F401


def _covered_line(text, title, work):
    """*text* as the covered line of frame *title* names it, its saved
    path (a dash build page) compared after ``os.path.realpath``."""
    got = _collapse(text)
    name = _SAVED_FRAMES.get(title)
    if name:
        want = os.path.join(work, name)
        m = re.search(r", saved to (.*?)\. Trust", got)
        if m and os.path.realpath(m.group(1)) == os.path.realpath(want):
            got = got.replace(m.group(1), want)
        return got == _collapse(_covered(title, want))
    return got == _collapse(_covered(title, None))


def _saved_titles(base, token, name):
    """Per tag, the frame titles of the file the front-end saved."""
    got = NK.server_call(base, token, "api/contents/%s?content=1"
                         "&type=notebook" % name, timeout=120)["content"]
    out = {}
    for c in got["cells"]:
        t = []
        for o in c.get("outputs", []):
            h = (o.get("data") or {}).get("text/html", "")
            h = "".join(h) if isinstance(h, list) else h
            m = re.search(r'<iframe title="([^"]*)"', h) or re.search(
                r'class="dash-nb-host" role="group" aria-label="([^"]*)"', h)
            if m:
                t.append(m.group(1))
        out[c["metadata"].get("dash_e2e")] = t
    return out


def _saved_libraries(base, token, name):
    """The keys of the library parts the file the front-end saved holds,
    one per script that writes a part."""
    got = NK.server_call(base, token, "api/contents/%s?content=1"
                         "&type=notebook" % name, timeout=120)["content"]
    keys = []
    for c in got["cells"]:
        for o in c.get("outputs", []):
            h = (o.get("data") or {}).get("text/html", "")
            h = "".join(h) if isinstance(h, list) else h
            keys += re.findall(r'k=w\._dashnb_bk=w\._dashnb_bk\|\|\{\}[^;]*;'
                               r'if\(k\["(\w+)"\]', h)
    return keys


def _frames_on_screen(p, model, front, view):
    """Each frame of each cell scrolled on screen in turn: its title, its
    toolbars once they settle (up to 3 s) and its session."""
    out = []
    for i, (tag, titles) in enumerate(model):
        for j in range(len(titles)):
            where = json.loads(p.js(_ON_SCREEN_JS % (i, j), wait=True))
            shared = where[6] == "shared"
            s = None if shared else p.session_of(_FRAME_EL % (i, j))
            bars = []
            end = time.time() + 3.0
            while (s or shared) and time.time() < end:
                bars = json.loads(p.js(_TOOLBARS_SHARED_JS % (i, j))
                                  if shared else
                                  p.js(_TOOLBARS_JS, session=s))
                if bars and all(b[2] > 0 for b in bars):
                    break
                time.sleep(0.1)
            out.append({"tag": tag, "title": where[0], "rect": where[1:5],
                        "background": where[5], "session": s,
                        "kind": where[6], "toolbars": bars})
            if j == 0:
                p.shot("%s-%s-%02d-%s" % (front, view, i, tag))
    return out


def _open(base, token, front, name):
    p = _FrontEndProbe("%s%s%s?token=%s" % (base, FRONTS[front], name,
                                           token))
    p.__enter__()
    try:
        p.until(_READY_JS % json.dumps(name), 120)
        p.js(_GRAPHS_JS)
    except BaseException:
        p.__exit__(None, None, None)
        raise
    return p


def _the_executed_copy(base, token, front, name, model):
    """Untrusted, then trusted, then saved: what the front-end shows.  It
    is trusted from the top, as soon as it shows, and its frames are then
    scrolled on screen one by one, as a reader who has just trusted it
    reads on (the order G3's missing toolbar was seen in)."""
    got = {}
    p = _open(base, token, front, name)
    try:
        time.sleep(2.0)
        got["untrusted"] = {tag: v for tag, v in json.loads(
            p.js(_ALL_CELLS_JS)) if tag in dict(model) and dict(model)[tag]}
        got["iframes_untrusted"] = p.js(
            "document.querySelectorAll('iframe').length")
        got["covered_shown"] = {
            tag: json.loads(p.js(_COVERED_SHOWN_JS % i, wait=True))
            for i, (tag, titles) in enumerate(model) if titles}
        if _SHOTS:
            for i, (tag, titles) in enumerate(model):
                if titles:
                    p.js(_COVERED_ON_SCREEN_JS % i, wait=True)
                    p.shot("%s-untrusted-%02d-%s" % (front, i, tag))
        # Trusted from the top, as a reader who has just opened it.
        p.js("__panel().content.scrollToItem(0, 'start').then(() => 1)",
             wait=True)
        time.sleep(0.5)
        p.js(_TRUST_JS)
        p.until(_ACCEPT_JS, 30)
        p.until("__graphs(document).length > 0", 60)
        time.sleep(3.0)
        got["trusted_frames"] = _frames_on_screen(p, model, front,
                                                  "trusted")
        got["trusted"] = {}
        for i, (tag, titles) in enumerate(model):
            if titles:
                got["trusted"][tag] = json.loads(
                    p.js(_CELL_JS % i, wait=True))[0]
        p.js("__panel().context.save()", wait=True)
        got["saved"] = _saved_titles(base, token, name)
    finally:
        p.__exit__(None, None, None)
    return got


def _the_live_run(base, token, front, name):
    """Run All on the project's kernel, then what the front-end shows,
    the toolbars, the dark theme and the saved file."""
    got = {}
    p = _open(base, token, front, name)
    try:
        p.until(_IDLE_JS, 120)
        start = time.time()
        p.js(_RUN_JS)
        p.until(_DONE_JS, 300, step=0.5)
        got["run_seconds"] = round(time.time() - start, 1)
        model = json.loads(p.js(_MODEL_JS))
        got["model"] = model
        got["dom"] = {tag: json.loads(p.js(_CELL_JS % i, wait=True))[0]
                      for i, (tag, t) in enumerate(model) if t}
        got["frames"] = _frames_on_screen(p, model, front, "live")
        sessions = {f["session"] for f in got["frames"] if f["session"]}
        # A shared graph runs in the front-end's own page: its uncaught
        # exceptions and console errors count there.
        got["errors"] = [(kind, text) for sid, kind, text in p.events
                         if sid in sessions or (
                             sid is None and kind in ("exception", "console")
                             and ("dash" in text or "Bokeh" in text
                                  or "bokeh" in text))]
        # The cell that holds the library, run again (WP-61).
        first = next(i for i, (_tag, t) in enumerate(model) if t)
        on = [tag for tag, _t in model].index("on")
        got["rerun"] = json.loads(p.js(_RERUN_JS % (on, first), wait=True))
        got["rerun_dom"] = json.loads(p.js(_CELL_JS % first, wait=True))[0]
        p.js(_THEME_JS % json.dumps("JupyterLab Dark"))
        p.until("document.body.dataset.jpThemeLight === 'false'", 30)
        time.sleep(1.0)
        first = next(i for i, (_tag, t) in enumerate(model) if t)
        left, top, _w, _h, bg = json.loads(
            p.js(_ON_SCREEN_JS % (first, 0), wait=True))[1:6]
        time.sleep(0.5)
        got["dark"] = {"frame_background": bg,
                       "inside": p.pixel(left + 4, top + 4),
                       "outside": p.pixel(max(left - 12, 1), top + 4)}
        p.shot("%s-dark-%02d-%s" % (front, first, model[first][0]))
        p.js(_THEME_JS % json.dumps("JupyterLab Light"))
        p.until("document.body.dataset.jpThemeLight === 'true'", 30)
        p.js("__panel().context.save()", wait=True)
        got["saved"] = _saved_titles(base, token, name)
        got["libraries"] = _saved_libraries(base, token, name)
    finally:
        p.__exit__(None, None, None)
    return got


@pytest.fixture(scope="module")
def checked(request, tmp_path_factory):
    """The front-end check's findings, per front-end: ``executed`` (the
    executed copy) and ``live`` (Run All); plus ``expected``, each tag's
    frames in test_notebook_e2e.py's run, and the server's root."""
    if responsive_probe.find_chrome() is None:
        pytest.fail("headless Chrome is not installed (set DASH_CHROME)")
    import nbformat
    nb, work = executed_runs(request, tmp_path_factory)["notebook_e2e"]
    expected = [(c.metadata.get("dash_e2e"),
                 _titles(nb, c.metadata.get("dash_e2e"))) for c in nb.cells]
    tmp = str(tmp_path_factory.mktemp("frontends"))
    books = []
    for front in FRONTS:
        # Jupyter trusts a notebook by its content's signature: each
        # front-end's copy differs, so trusting one leaves the other
        # untrusted.
        mine = copy.deepcopy(nb)
        mine.metadata["dash_frontend"] = front
        books.append(NK.write_executed(mine, os.path.join(
            tmp, "executed_%s.ipynb" % front)))
        live = os.path.realpath(os.path.join(tmp, "work_%s" % front))
        os.makedirs(live)
        with open(os.path.join(live, "inner.do"), "w",
                  encoding="utf-8") as fh:
            fh.write(_INNER_DO)
        fresh = _substitute(nbformat.read(os.path.join(
            _FIXTURES, "notebook_e2e.ipynb"), as_version=4), live)
        path = os.path.join(tmp, "live_%s.ipynb" % front)
        nbformat.write(fresh, path)
        books.append(path)
    out = {"expected": expected, "work": work, "fronts": {}}
    started = time.time()
    with NK.stata_slot():
        with NK.jupyter_server(tmp, books) as (base, token, root):
            out["root"] = root
            for front in FRONTS:
                out["fronts"][front] = {
                    "executed": _the_executed_copy(
                        base, token, front, "executed_%s.ipynb" % front,
                        expected),
                    "live": _the_live_run(base, token, front,
                                          "live_%s.ipynb" % front)}
                for k in NK.server_call(base, token, "api/kernels") or []:
                    NK.server_call(base, token, "api/kernels/" + k["id"],
                                   "DELETE")
    out["seconds"] = round(time.time() - started, 1)
    return out


def _expected(checked):
    return {tag: t for tag, t in checked["expected"] if t}


@pytest.mark.parametrize("front", sorted(FRONTS))
class TestTheFrontEnds:

    def test_the_run_it_checks_is_test_notebook_e2e_s(self, checked, front):
        assert [t for _tag, ts in checked["expected"]
                for t in ts] == _FRAME_TITLES

    def test_untrusted_each_frame_is_its_covered_line(self, checked, front):
        got = checked["fronts"][front]["executed"]
        assert got["iframes_untrusted"] == 0
        for tag, titles in _expected(checked).items():
            frames, lines = got["untrusted"][tag]
            assert frames == [], tag
            assert len(lines) == len(titles), (tag, lines)
            for line, title in zip(lines, titles):
                assert _covered_line(line, title, checked["work"]), (
                    tag, line)

    def test_untrusted_each_covered_line_shows(self, checked, front):
        # The front-ends' sanitizer drops a padding-bottom given with
        # calc(), so a stretching frame's box kept no height and clipped
        # its line (G3 automated, 20nov2026).
        shown = checked["fronts"][front]["executed"]["covered_shown"]
        assert shown == {tag: [True] * len(titles)
                         for tag, titles in _expected(checked).items()}

    def test_trusted_each_cell_shows_its_frames_once(self, checked, front):
        got = checked["fronts"][front]["executed"]
        assert got["trusted"] == _expected(checked)

    def test_a_save_keeps_each_frame_once(self, checked, front):
        # At the base (streams as nbclient wrote them) the saved file held
        # each frame of a cell with consecutive stdout outputs twice (Q-11).
        saved = checked["fronts"][front]["executed"]["saved"]
        assert {t: v for t, v in saved.items() if v} == _expected(checked)

    def test_a_live_run_shows_each_frame_once(self, checked, front):
        live = checked["fronts"][front]["live"]
        assert [(tag, t) for tag, t in live["model"]] == \
            [(tag, t) for tag, t in checked["expected"]]
        assert live["dom"] == _expected(checked)
        assert {t: v for t, v in live["saved"].items() if v} == \
            _expected(checked)

    @pytest.mark.parametrize("view", ["executed", "live"])
    def test_every_frame_shows_its_toolbar(self, checked, front, view):
        got = checked["fronts"][front][view]
        frames = got["trusted_frames"] if view == "executed" \
            else got["frames"]
        assert [f["title"] for f in frames] == _FRAME_TITLES
        assert [f["title"] for f in frames if f["kind"] == "frame"] == \
            ["Framed one"]
        for f in frames:
            assert f["session"] or f["kind"] == "shared", f["title"]
            assert f["toolbars"], f["title"]
            for loc, items, shown, vis in f["toolbars"]:
                # Not the overflow button alone (A-3, G3).
                assert shown > 0, (f["title"], loc, items, shown)
                if loc == "above":
                    # dash's one toolbar over a grid: its whole row, which
                    # Bokeh shows as every tool but the last (D67, A-3),
                    # hidden until the pointer is over the frame, so it
                    # covers no title (Q-12; "Named two", G3 recheck).
                    assert shown >= items - 1, (f["title"], items, shown)
                    assert vis == "hidden", (f["title"], loc, vis)

    def test_no_frame_logs_an_error(self, checked, front):
        assert checked["fronts"][front]["live"]["errors"] == []

    def test_the_library_cell_run_again_keeps_one_library(self, checked,
                                                          front):
        """The first graph's cell holds the library.  Run again, its old
        graph's document is cleared up, its new graph draws, and the
        saved file still holds each library part once (WP-61)."""
        live = checked["fronts"][front]["live"]
        before, after, old_connected = live["rerun"]
        assert before == after and old_connected is False, live["rerun"]
        assert live["rerun_dom"] == ["Switch one"]
        assert live["libraries"] and \
            len(live["libraries"]) == len(set(live["libraries"]))

    def test_a_frame_stays_white_in_the_dark_theme(self, checked, front):
        dark = checked["fronts"][front]["live"]["dark"]
        assert dark["frame_background"] == "rgb(255, 255, 255)"
        assert min(dark["inside"]) >= 240, dark
        assert max(dark["outside"]) <= 80, dark


class TestTheServer:

    def test_its_root_is_gone(self, checked):
        assert checked["root"] and not os.path.exists(checked["root"])
